#!/usr/bin/env python3
"""GoldenNugget CLI entry shim.

The unified CLI logic lives in :mod:`src.cli`; this top-level script is only
a thin executable shim so PyInstaller and ``python nugget_cli.py ...`` keep
working unchanged. See ``src/cli/main.py`` for the dispatcher.
"""

import sys

if sys.version_info < (3, 15):
    raise SystemExit("GoldenNugget requires Python 3.15 or newer")

from src.cli import main

if __name__ == "__main__":
    # Frozen builds always open a console (see src/utils/console_bootstrap).
    from src.utils.console_bootstrap import ensure_console

    if ensure_console():
        sys.exit(0)
    sys.exit(main())
