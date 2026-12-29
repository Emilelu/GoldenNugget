"""Cover the first paint of the main window without waiting for background work.

The overlay is a child widget so it can also cover the app on Wayland.
It filters input to the window until the first paint has completed.
"""
from PySide6.QtCore import (
    Property,
    QEvent,
    QObject,
    QSize,
    Qt,
    QTimer,
    Signal,
    Slot,
)
from PySide6.QtGui import QImage
from PySide6.QtQuick import QQuickImageProvider
from PySide6.QtWidgets import QApplication, QWidget

from src.gui.qml_support import QmlView

PULSE_MS = 30
# Safety net for platforms where a completely obscured parent skips paint.
READY_MAX_MS = 1000
RAISE_EVERY_TICKS = 10  # keep the overlay above anything the window raises

# Input the phase swallows: the interface behind it is half-built, so a click,
# a key or a scroll must not reach a page, the dock or the window buttons.
_BLOCKED_EVENTS = frozenset({
    QEvent.Type.MouseButtonPress,
    QEvent.Type.MouseButtonRelease,
    QEvent.Type.MouseButtonDblClick,
    QEvent.Type.MouseMove,
    QEvent.Type.Wheel,
    QEvent.Type.ContextMenu,
    QEvent.Type.KeyPress,
    QEvent.Type.KeyRelease,
    QEvent.Type.ShortcutOverride,
    QEvent.Type.TouchBegin,
    QEvent.Type.TouchUpdate,
    QEvent.Type.TouchEnd,
    QEvent.Type.TouchCancel,
})


def _top_level(widget: QWidget):
    """Walk to the window that owns ``widget``.

    Never call ``QWidget.window()`` here: several pages keep their own
    ``self.window`` attribute, which shadows the Qt method and raises
    ``TypeError: 'MainWindow' object is not callable``.
    """
    # ``isWindow`` (not the parent chain alone): a dialog keeps its parent
    # widget, so walking only parents would report the main window for every
    # startup dialog and swallow its input.
    while not widget.isWindow():
        parent = widget.parentWidget()
        if parent is None:
            return widget
        widget = parent
    return widget


class _AppIconProvider(QQuickImageProvider):
    """``image://appicon/...`` returns the current application icon."""

    def __init__(self):
        super().__init__(QQuickImageProvider.Image)

    def requestImage(self, image_id, size, requested_size=None):
        app = QApplication.instance()
        icon = app.windowIcon() if app is not None else None
        image = icon.pixmap(64, 64).toImage() if icon is not None and not icon.isNull() else QImage()
        if isinstance(size, QSize):
            size.setWidth(image.width())
            size.setHeight(image.height())
        return image


class _LoadingController(QObject):
    changed = Signal()

    def __init__(self, stage: str, parent=None):
        super().__init__(parent)
        self._stage = stage or ""
        self._phase = 0.0
        self._icon_source = ""

    @Property(str, notify=changed)
    def stage(self) -> str:
        return self._stage

    @Property(float, notify=changed)
    def phase(self) -> float:
        return self._phase

    @Property(str, notify=changed)
    def iconSource(self) -> str:
        return self._icon_source

    def set_stage(self, text: str) -> None:
        self._stage = text or ""
        self.changed.emit()

    def set_phase(self, phase: float) -> None:
        self._phase = float(phase)
        self.changed.emit()

    def set_icon_source(self, source: str) -> None:
        if self._icon_source != source:
            self._icon_source = source
            self.changed.emit()


class LoadingOverlay(QmlView):
    """Covers the main window's surface with a "loading" phase."""

    finished = Signal()

    def __init__(self, parent: QWidget, stage: str = ""):
        self._stage = stage or ""
        self._phase = 0.0
        self._closing = False
        self._icon_key = None
        self._app = QApplication.instance()
        self._ticks = 0
        self._controller = _LoadingController(self._stage)
        super().__init__("loading_overlay.qml",
                         {"loadingController": self._controller},
                         parent=parent, clear_color="bg_primary")
        self.quick.engine().addImageProvider("appicon", _AppIconProvider())
        self._sync_icon()
        self.setFocusPolicy(Qt.NoFocus)
        self._timer = QTimer(self)
        self._timer.setInterval(PULSE_MS)
        self._timer.timeout.connect(self._tick)
        self._deadline = QTimer(self)
        self._deadline.setSingleShot(True)
        self._deadline.timeout.connect(self.finish)
        parent.installEventFilter(self)
        self._match_parent()

    # ---------- public ----------

    def set_stage(self, text: str) -> None:
        """Replace the line under the title (what the app is doing now)."""
        self._stage = text or ""
        self._controller.set_stage(self._stage)

    @Slot()
    def finish(self) -> None:
        if self._closing:
            return
        self._closing = True
        self._deadline.stop()
        self.hide()
        self.finished.emit()
        self.deleteLater()

    # ---------- behaviour ----------

    def _match_parent(self) -> None:
        parent = self.parentWidget()
        if parent is None:
            return
        try:
            self.setGeometry(parent.rect())
        except RuntimeError:
            # The window is gone (shutdown); keep the current geometry.
            pass

    def eventFilter(self, watched, event):
        parent = self.parentWidget()
        # Queue the dismissal after Qt finishes painting the window and its
        # children. Hiding inside a paint handler can cause recursive repaints.
        if watched is parent and event.type() == QEvent.Type.Paint and self._deadline.isActive():
            self._deadline.stop()
            QTimer.singleShot(0, self, self.finish)
        if parent is not None and watched is parent and event.type() in (
                QEvent.Type.Resize, QEvent.Type.Move):
            self._match_parent()
            self.raise_()
            return False
        # Application-wide filter: while this phase is up nothing behind it
        # may react. Only events for this window are swallowed, so a startup
        # dialog (its own top-level window) still works normally.
        if self.isVisible() and isinstance(watched, QWidget) \
                and event.type() in _BLOCKED_EVENTS \
                and _top_level(watched) is parent:
            return True
        return False

    def showEvent(self, event):
        super().showEvent(event)
        self._match_parent()
        self.raise_()
        self._timer.start()
        self._deadline.start(READY_MAX_MS)
        if self._app is not None:
            self._app.installEventFilter(self)

    def hideEvent(self, event):
        self._timer.stop()
        if self._app is not None:
            self._app.removeEventFilter(self)
        super().hideEvent(event)

    def _tick(self) -> None:
        self._phase = (self._phase + 0.025) % 1.0
        self._ticks += 1
        # The window chrome raises its buttons on every relayout, so the
        # overlay has to win that race repeatedly instead of once at show().
        if self._ticks % RAISE_EVERY_TICKS == 0:
            self.raise_()
        self._sync_icon()
        self._controller.set_phase(self._phase)

    def _sync_icon(self) -> None:
        app = QApplication.instance()
        icon = app.windowIcon() if app is not None else None
        key = 0 if icon is None or icon.isNull() else icon.cacheKey()
        if key != self._icon_key:
            self._icon_key = key
            source = f"image://appicon/icon?v={key}" if key else ""
            self._controller.set_icon_source(source)

    def _retheme(self) -> None:
        self.apply_theme()


def attach_loading_overlay(window: QWidget, stage: str = "") -> LoadingOverlay:
    """Cover ``window`` with the loading phase and return the overlay."""
    overlay = LoadingOverlay(window, stage)
    overlay.show()
    overlay.raise_()
    return overlay
