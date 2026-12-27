"""Test menu controller shown in place of the Device Picker during test mode.

A QML menu mounted as an overlay on the page stack root, above every page.
Buttons map to Python actions: rescan, switch mock device, navigate pages,
show dialogs, trigger a test crash.
"""

from PySide6.QtCore import QCoreApplication, Slot

from src.gui.qml_support import QmlPage


class TestMenu(QmlPage):
    """Full test menu replacing the Device Picker in --test-mode."""

    def __init__(self, engine, window, parent=None):
        self.window = window
        super().__init__(engine, "test_menu.qml", parent=parent)
        self.item.setProperty("controller", self)
        self.item.setZ(20)  # above the dock (z=10)
        self._visible = False
        self.item.setProperty("visible", False)

    # ---- public API -------------------------------------------------------

    @Slot()
    def show_card(self, title: str = "", placeholder: str = "") -> None:
        """Show the menu (slide up)."""
        self.item.setProperty("visible", True)
        self._visible = True

    @Slot()
    def hide_card(self) -> None:
        """Hide the menu (slide down)."""
        self.item.setProperty("visible", False)
        self._visible = False

    @Slot(result=bool)
    def is_visible(self) -> bool:
        return self._visible

    # ---- test actions -----------------------------------------------------

    def _bottom_card(self):
        dock = getattr(self.window, "bottom_navigation", None)
        return getattr(dock, "bottom_card", None)

    @Slot()
    def showBottomCard(self):
        bc = self._bottom_card()
        if bc is not None:
            bc.show_card(title="test", placeholder="placeholder")

    @Slot()
    def hideBottomCard(self):
        bc = self._bottom_card()
        if bc is not None:
            bc.hide_card()

    @Slot()
    def rescanDevices(self):
        self.window.refresh_devices()

    @Slot(int)
    def switchDevice(self, index: int):
        dm = self.window.device_manager
        devices = list(dm.devices)
        if 0 <= index < len(devices):
            self.window.change_selected_device(index, warn_for_beta=False)
            home = self.window.built_page("ios_home")
            if home is not None:
                home.populate_device_picker()
                home.update_device_info()

    @Slot(int)
    def navTo(self, page_index: int):
        self.window.show_ios_page(page_index)

    @Slot()
    def showConfirmation(self):
        from src.gui.dialogs.confirmation import ask_confirmation
        ask_confirmation(
            self.window,
            QCoreApplication.translate("TestMenu", "Test confirmation"),
            QCoreApplication.translate(
                "TestMenu", "This is a test confirmation dialog from the test menu."),
            QCoreApplication.translate("TestMenu", "OK"),
        )

    @Slot()
    def triggerCrash(self):
        raise RuntimeError("Test crash from test menu")
