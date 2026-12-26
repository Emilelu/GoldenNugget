# QML-MIGRATION (to be rewritten): QtWidgets UI -> QtQuick/QML. See docs/QML_MIGRATION.md.

from PySide6.QtCore import (
    Property,
    QCoreApplication,
    QLocale,
    QObject,
    QRegularExpression,
    Qt,
    Signal,
    Slot,
)
from PySide6.QtGui import (
    QDoubleValidator,
    QIntValidator,
    QRegularExpressionValidator,
    QValidator,
)
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from awesomeui.controls import (
    IOSSearchEmpty,
    IOSSectionHeader,
    IOSSegmentedFilter,
    IOSSettingsAction,
    IOSValueRow,
    _auto_retheme,
)
from awesomeui.liquid.controls import LiquidCard, LiquidSwitch
from src.gui.ios.risk_panel import _RiskController
from src.gui.qml_support import QmlPage
from src.gui.theme import ColorThemeManager, t, theme_pixmap
from src.gui.theme.theme_manager import connect_visible_theme
from src.gui.widgets import IOSSearchField

# This module is also the shared import point for the iOS widgets: the tweaks,
# daemons, status-bar, preset-catalog and control-guide pages import these
# names from here. Keep them in ``__all__`` so they read as deliberate
# re-exports rather than unused imports.
__all__ = [
    "IOSSearchEmpty",
    "IOSSearchField",
    "IOSSectionHeader",
    "IOSSegmentedFilter",
    "IOSSettingsAction",
    "IOSValueRow",
    "LiquidCard",
    "LiquidSwitch",
    "TextInputDialog",
    "decimals_for_step",
    "compact_number_text",
    "NumericEntryValidator",
    "NumberInputDialog",
    "IOSSummaryDialog",
]


class TextInputDialog(QDialog):
    """iOS-style text input dialog."""
    def __init__(self, title: str, current_value: str = "", parent=None, *,
                 bundle_identifier=False, pattern: str = None, placeholder: str = None):
        super().__init__(parent)
        ColorThemeManager.instance().theme_changed.connect(self._retheme)
        self.setWindowTitle(title)
        self.setModal(True)
        self.setMinimumWidth(320)
        self._retheme()

        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        self.input = QLineEdit()
        self.input.setText(current_value)
        if bundle_identifier:
            from src.tweaks.preference_validation import BUNDLE_IDENTIFIER_PATTERN
            self.input.setMaxLength(255)
            self.input.setValidator(QRegularExpressionValidator(
                QRegularExpression(BUNDLE_IDENTIFIER_PATTERN), self.input))
        elif pattern:
            self.input.setValidator(QRegularExpressionValidator(
                QRegularExpression(pattern), self.input))
        self.input.setAccessibleName(title)
        self.input.setPlaceholderText(
            placeholder or QCoreApplication.translate("TextInputDialog", "Enter value..."))
        layout.addWidget(self.input)
        if bundle_identifier:
            self.input.setPlaceholderText("com.example.app")
            hint = QLabel(self.tr("Leave empty to remove this app override."))
            hint.setWordWrap(True)
            layout.addWidget(hint)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        buttons.setStyleSheet(t("text_input_dialog"))
        self._ok_button = buttons.button(QDialogButtonBox.Ok)
        self.input.textChanged.connect(self._update_input_state)
        self._update_input_state()
        layout.addWidget(buttons)

    def _update_input_state(self):
        self._ok_button.setEnabled(self.input.hasAcceptableInput())

    def accept(self):
        if self.input.hasAcceptableInput():
            super().accept()

    def _retheme(self):
        self.setStyleSheet(t("text_input_dialog"))

    def showEvent(self, event):
        super().showEvent(event)
        self.input.setFocus(Qt.OtherFocusReason)

    def get_value(self) -> str:
        return self.input.text()


def decimals_for_step(step) -> int:
    """Decimal places needed to express ``step`` (0.5 -> 1, 1 -> 0, 0.25 -> 2)."""
    try:
        text = f"{float(step):.6f}".rstrip("0")
    except (TypeError, ValueError):
        return 0
    if text.endswith("."):
        return 0
    return len(text.split(".", 1)[1])


def compact_number_text(value, locale, decimals):
    if float(value) == 0:
        return locale.toString(0)
    text = locale.toString(float(value), 'f', decimals)
    if locale.decimalPoint() in text:
        text = text.rstrip(locale.zeroDigit()).rstrip(locale.decimalPoint())
    return text


class NumericEntryValidator(QValidator):
    def __init__(self, range_validator, integral, parent):
        super().__init__(parent)
        self.range_validator = range_validator
        self.integral = integral

    def validate(self, text, position):
        allowed = '0123456789-+' if self.integral else '0123456789.-+'
        if any(character not in allowed for character in text):
            return QValidator.Invalid, text, position
        return self.range_validator.validate(text, position)


class NumberInputDialog(QDialog):
    """Number entry with integer or decimal validation based on the step."""

    def __init__(self, title: str, current_value: int = 0, min_val: int = 0, max_val: int = 999,
                 parent=None, step: float = 1.0):
        super().__init__(parent)
        ColorThemeManager.instance().theme_changed.connect(self._retheme)
        self.setWindowTitle(title)
        self.setModal(True)
        self.setMinimumWidth(320)
        self._retheme()
        self._decimals = decimals_for_step(step)
        self._integral = self._decimals == 0

        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        self.input = QLineEdit(self)
        self.input.setAccessibleName(title)
        locale=QLocale.c()
        locale.setNumberOptions(QLocale.RejectGroupSeparator)
        self.input.setLocale(locale)
        self.input.setInputMethodHints(Qt.ImhFormattedNumbersOnly | Qt.ImhNoPredictiveText)
        self.input.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        if self._integral:
            validator = QIntValidator(int(min_val), int(max_val), self.input)
            text = self.input.locale().toString(int(current_value))
        else:
            validator = QDoubleValidator(float(min_val), float(max_val), self._decimals, self.input)
            validator.setNotation(QDoubleValidator.StandardNotation)
            text = compact_number_text(current_value, self.input.locale(), self._decimals)
        validator.setLocale(self.input.locale())
        self._number_validator = NumericEntryValidator(validator, self._integral, self.input)
        self.input.setValidator(self._number_validator)
        self.input.setText(text)
        layout.addWidget(self.input)
        if not self._integral:
            hint = QLabel(QCoreApplication.translate("Nugget", "Range: {0} – {1} · Step: {2}").format(
                compact_number_text(min_val, self.input.locale(), self._decimals),
                compact_number_text(max_val, self.input.locale(), self._decimals),
                compact_number_text(step, self.input.locale(), self._decimals)))
            hint.setWordWrap(True)
            hint.setStyleSheet(t("home_subtitle"))
            layout.addWidget(hint)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        self._ok_button = buttons.button(QDialogButtonBox.Ok)
        self.input.textChanged.connect(self._update_input_state)
        self._update_input_state()
        layout.addWidget(buttons)

    def _update_input_state(self):
        self._ok_button.setEnabled(self.input.hasAcceptableInput())

    def _retheme(self):
        self.setStyleSheet(t("text_input_dialog"))

    def showEvent(self, event):
        super().showEvent(event)
        self.input.setFocus(Qt.OtherFocusReason)
        self.input.selectAll()

    def accept(self):
        if self.input.hasAcceptableInput():
            super().accept()

    def get_value(self):
        locale = self.input.locale()
        value, valid = (locale.toInt(self.input.text()) if self._integral
                        else locale.toDouble(self.input.text()))
        if not valid or not self.input.hasAcceptableInput():
            raise ValueError("Enter a number within the allowed range.")
        return int(value) if self._integral else round(float(value), self._decimals)


class _SummaryController(QObject):
    changed = Signal()

    def __init__(self, title, lines, muted, confirm_text, extra_text,
                 acknowledge_text, has_details, has_preview,
                 risk_controller=None, details_callback=None,
                 preview_callback=None, parent=None):
        super().__init__(parent)
        self._title = title
        self._lines = list(lines)
        self._muted = muted
        self._confirm_text = confirm_text or QCoreApplication.translate(
            "IOSSummaryDialog", "Confirm")
        self._cancel_text = QCoreApplication.translate("IOSSummaryDialog", "Cancel")
        self._extra_text = extra_text
        self._acknowledge_text = acknowledge_text
        self._has_details = has_details
        self._has_preview = has_preview
        self._risk_controller = risk_controller
        self._details_callback = details_callback
        self._preview_callback = preview_callback
        self._details_text = QCoreApplication.translate("ApplyPreview", "View changes")
        self._preview_text = QCoreApplication.translate("DeviceTwin", "Preview on iPhone")
        self._confirm_enabled = not acknowledge_text
        self._confirmed = False
        self._cancelled = False
        self._extra = False

    @Property(str, notify=changed)
    def title(self):
        return self._title

    @Property("QVariantList", notify=changed)
    def lines(self):
        return list(self._lines)

    @Property(str, notify=changed)
    def muted(self):
        return self._muted

    @Property(str, notify=changed)
    def confirmText(self):
        return self._confirm_text

    @Property(str, notify=changed)
    def cancelText(self):
        return self._cancel_text

    @Property(str, notify=changed)
    def extraText(self):
        return self._extra_text

    @Property(str, notify=changed)
    def acknowledgeText(self):
        return self._acknowledge_text

    @Property(bool, notify=changed)
    def hasDetails(self):
        return self._has_details

    @Property(bool, notify=changed)
    def hasPreview(self):
        return self._has_preview

    @Property(bool, notify=changed)
    def hasRisk(self):
        return self._risk_controller is not None

    @Property(str, notify=changed)
    def detailsText(self):
        return self._details_text

    @Property(str, notify=changed)
    def previewText(self):
        return self._preview_text

    @Property(bool, notify=changed)
    def confirmEnabled(self):
        return self._confirm_enabled

    @Slot(bool)
    def setAcknowledged(self, checked):
        self._confirm_enabled = bool(checked) or not self._acknowledge_text
        self.changed.emit()

    @Slot()
    def confirm(self):
        self._confirmed = True
        self.changed.emit()

    @Slot()
    def cancel(self):
        self._cancelled = True
        self.changed.emit()

    @Slot()
    def chooseExtra(self):
        self._extra = True
        self.changed.emit()

    @Slot()
    def showDetails(self):
        if self._details_callback is not None:
            self._details_callback(self)

    @Slot()
    def showPreview(self):
        if self._preview_callback is not None:
            self._preview_callback(self)


class _SummaryContent(QmlPage):
    """Pre-apply summary QML content shown inside the bottom card."""

    def __init__(self, controller, risk_controller=None, window=None,
                 parent=None):
        props = {"summaryController": controller}
        if risk_controller is not None:
            props["riskController"] = risk_controller
        engine = window.ios_pages.qml_engine() if window else None
        super().__init__(
            engine, "apply_summary.qml", props,
            parent=parent or window,
        )
        self.item.setProperty("inCard", True)
        connect_visible_theme(self)

    def _retheme(self):
        self.apply_theme()


class IOSSummaryDialog:
    """Pre-apply summary shown inside the bottom card.

    ``exec()`` shows the summary in the shared bottom card (modal, via a local
    event loop) and returns 1 when the user confirms, 0 when cancelled,
    or ``extra_result`` (default 2) when the extra button (e.g. "Update
    Cache") is clicked.
    """
    def __init__(self, title: str, lines: list[str], muted: str = "",
                 confirm_text: str = "", extra_button: str = "",
                 extra_result: int = 2, parent=None, details_callback=None,
                 risk_controller=None, acknowledge_text: str = "",
                 preview_callback=None, window=None):
        self._title = title
        self._extra_result = extra_result
        self._window = window or parent
        self._controller = _SummaryController(
            title, lines, muted, confirm_text, extra_button,
            acknowledge_text, details_callback is not None,
            preview_callback is not None,
            risk_controller=risk_controller,
            details_callback=details_callback,
            preview_callback=preview_callback)
        self._content = _SummaryContent(
            self._controller, risk_controller=risk_controller,
            window=self._window, parent=self._window)

    def exec(self) -> int:
        dock = getattr(self._window, "bottom_navigation", None) if self._window else None
        card = getattr(dock, "bottom_card", None) if dock else None
        if card is None:
            return -1
        return card.show_content_modal(
            self._title, self._content.item)

    @property
    def controller(self):
        return self._controller
