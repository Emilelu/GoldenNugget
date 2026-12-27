"""Guarantee a console for the frozen build (Qt-free).

A frozen GoldenNugget must always open a console window: double-clicking
the executable (or the macOS .app bundle) must not leave the app running
headless with its log output going nowhere.

- Windows: the executable is built with the console subsystem, so Explorer
  already gives it a console. If it somehow starts console-less (windowed
  bootloader, detached shortcut), allocate one in-process.
- macOS: the .app bundle is created by PyInstaller's windowed mode, which
  has no console at all. A bundle launch has no tty, so re-launch the same
  executable inside Terminal.app and let the bundle process exit.
- Linux/other POSIX: a file-manager launch has no tty either; re-launch
  inside the first available terminal emulator.

Only GUI launches are re-launched. CLI subcommands, ``-m``/``.py``
worker invocations and piped output keep the inherited stdio untouched,
so scripting and CI smoke runs are unaffected. The
``GOLDENNUGGET_IN_CONSOLE`` env marker (set in the terminal child and
inherited by every descendant) prevents re-launch loops and keeps
internal worker subprocesses out of this path.
"""

import os
import shlex
import subprocess
import sys

CONSOLE_ENV = "GOLDENNUGGET_IN_CONSOLE"

# Arguments that make up a plain GUI launch (double-click, desktop entry).
_GUI_FLAGS = frozenset({"--debug", "--test-mode"})


def _is_gui_launch(argv):
    """True when argv is a GUI launch, not a CLI/worker invocation."""
    for arg in argv:
        if arg in _GUI_FLAGS:
            continue
        if arg.endswith((".tendies", ".batter")):
            continue
        return False
    return True


def _stdout_is_tty():
    stream = sys.stdout
    if stream is None:
        return False
    try:
        return bool(stream.isatty())
    except (AttributeError, ValueError, OSError):
        return False


def _set_env():
    os.environ[CONSOLE_ENV] = "1"


def _ensure_windows_console():
    """Allocate a console in-process when the process has none."""
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        if kernel32.GetConsoleWindow():
            return False
        if not kernel32.AllocConsole():
            return False
        # Point the std streams (possibly None under a windowed
        # bootloader) at the new console.
        import msvcrt

        for name, std_handle in (("stdin", -10), ("stdout", -11), ("stderr", -12)):
            try:
                handle = kernel32.GetStdHandle(std_handle)
                fd = msvcrt.get_osfhandle(handle)
                stream = os.fdopen(fd, "w" if name != "stdin" else "r", closefd=False)
                setattr(sys, name, stream)
            except (OSError, ValueError):
                pass
    except Exception:  # noqa: BLE001 - console is best-effort, never block the GUI
        return False
    _set_env()
    return False


def _relaunch_in_terminal(argv):
    """Re-run this executable inside Terminal.app; True when relaunched."""
    exe = os.path.abspath(sys.executable)
    command = " ".join(
        [f"{CONSOLE_ENV}=1"] + [shlex.quote(exe)] + [shlex.quote(a) for a in argv]
    )
    script = (
        'tell application "Terminal" to do script '
        + '"' + command.replace("\\", "\\\\").replace('"', '\\"') + '"'
    )
    try:
        result = subprocess.run(  # noqa: S603 - fixed argv, exe is sys.executable
            ["osascript", "-e", script],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return result.returncode == 0


def _relaunch_in_posix_terminal(argv):
    """Re-run inside the first available terminal emulator (Linux)."""
    exe = os.path.abspath(sys.executable)
    env = dict(os.environ)
    env[CONSOLE_ENV] = "1"
    candidates = []
    terminal = env.get("TERMINAL", "")
    if terminal:
        candidates.append(shlex.split(terminal))
    candidates += [
        ["x-terminal-emulator"],
        ["gnome-terminal"],
        ["konsole"],
        ["xfce4-terminal"],
        ["mate-terminal"],
        ["lxterminal"],
        ["xterm"],
    ]
    for term in candidates:
        try:
            subprocess.Popen(  # noqa: S603 - emulator name from fixed list / $TERMINAL
                term + ["-e", exe, *argv],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                env=env,
                start_new_session=True,
                close_fds=True,
            )
        except OSError:
            continue
        return True
    return False


def ensure_console(argv=None):
    """Open a console for a frozen GUI launch.

    Returns True when the process was re-launched inside a terminal
    window and the caller must exit immediately (the child continues
    there). Source runs and terminal launches are untouched.
    """
    if argv is None:
        argv = list(sys.argv[1:])
    if not getattr(sys, "frozen", False):
        return False
    if os.environ.get(CONSOLE_ENV) == "1":
        return False
    if not _is_gui_launch(argv):
        return False
    if _stdout_is_tty():
        _set_env()
        return False
    if sys.platform == "win32":
        return _ensure_windows_console()
    if sys.platform == "darwin":
        return _relaunch_in_terminal(argv)
    return _relaunch_in_posix_terminal(argv)
