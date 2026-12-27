from PySide6.QtCore import QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPainterPath
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from src.gui.theme import ColorThemeManager

from .controls import GlassPanel, LiquidButton
from .placement import panel_rect


class DeviceDrawer(GlassPanel):
    def __init__(self,window):
        super().__init__(window)
        self.window=window
        outer=QVBoxLayout(self)
        outer.setContentsMargins(20,18,20,18)
        outer.setSpacing(12)
        top=QHBoxLayout()
        self.title=QLabel('Devices')
        close=LiquidButton('×')
        close.setFixedSize(30,30)
        close.setAccessibleName('Close device information')
        close.clicked.connect(self.hide)
        top.addWidget(self.title,1)
        top.addWidget(close)
        outer.addLayout(top)
        self.area=QScrollArea()
        self.area.setWidgetResizable(True)
        self.area.setFrameShape(QScrollArea.NoFrame)
        self.area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.area.setStyleSheet('background:transparent;border:none;')
        body=QWidget()
        body.setStyleSheet('background:transparent;')
        self.area.setWidget(body)
        outer.addWidget(self.area,1)
        column=QVBoxLayout(body)
        column.setContentsMargins(0,0,0,0)
        column.setSpacing(16)
        self.empty=QWidget()
        empty=QVBoxLayout(self.empty)
        empty.setContentsMargins(0,0,0,0)
        empty.setSpacing(14)
        device_heading=QHBoxLayout()
        device_heading.setSpacing(14)
        self.symbol=QLabel()
        self.symbol.setFixedSize(44,58)
        self.symbol.setAlignment(Qt.AlignCenter)
        device_heading.addWidget(self.symbol)
        device_text=QVBoxLayout()
        device_text.setSpacing(4)
        self.empty_title=QLabel('No device connected')
        self.empty_title.setWordWrap(True)
        device_text.addWidget(self.empty_title)
        self.device_hint=QLabel('iPhone or iPad · USB connection')
        self.device_hint.setWordWrap(True)
        device_text.addWidget(self.device_hint)
        device_heading.addLayout(device_text,1)
        empty.addLayout(device_heading)
        self.instructions=[]
        for index,text in enumerate(('Connect with a USB data cable.',
                                     'Unlock your device.',
                                     'Tap Trust if prompted.'),1):
            row=QHBoxLayout()
            row.setSpacing(12)
            number=QLabel(str(index))
            number.setFixedSize(22,22)
            number.setAlignment(Qt.AlignCenter)
            label=QLabel(text)
            label.setWordWrap(True)
            row.addWidget(number)
            row.addWidget(label,1)
            empty.addLayout(row)
            self.instructions.append((number,label))
        column.addWidget(self.empty)
        self.connected=QWidget()
        connected=QVBoxLayout(self.connected)
        connected.setContentsMargins(0,0,0,0)
        connected.setSpacing(16)
        summary=QHBoxLayout()
        summary.setSpacing(18)
        info=QVBoxLayout()
        info.setAlignment(Qt.AlignVCenter)
        info.setSpacing(8)
        self.device_name=QLabel()
        self.device_name.setWordWrap(True)
        info.addWidget(self.device_name)
        self.device_software=QLabel()
        self.device_software.setWordWrap(True)
        info.addWidget(self.device_software)
        self.connection=QLabel()
        self.connection.setWordWrap(True)
        info.addWidget(self.connection)
        summary.addLayout(info,1)
        connected.addLayout(summary)
        column.addWidget(self.connected)
        column.addStretch()
        self.status=QLabel()
        self.status.setWordWrap(True)
        outer.addWidget(self.status)
        self.check=LiquidButton('Check connection')
        self.check.setFixedHeight(42)
        self.check.clicked.connect(self.check_connection)
        outer.addWidget(self.check)
        ColorThemeManager.instance().theme_changed.connect(self.retheme)
        self.retheme()
        self.refresh()
        self.hide()

    def paintEvent(self,event):
        from .controls import paint_dock_glass
        painter=QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        shape=QPainterPath()
        shape.addRoundedRect(QRectF(self.rect()).adjusted(.5,.5,-.5,-.5),18,18)
        painter.fillPath(shape,QColor(ColorThemeManager.instance().colors.bg_secondary))
        paint_dock_glass(painter,shape)

    def retheme(self):
        from src.gui.theme import theme_pixmap
        c=ColorThemeManager.instance().colors
        self.title.setStyleSheet(f'font-size:17px;font-weight:600;color:{c.text_primary};background:transparent;')
        self.empty_title.setStyleSheet(f'font-size:16px;font-weight:600;color:{c.text_primary};background:transparent;')
        self.device_hint.setStyleSheet(f'font-size:12px;color:{c.text_secondary};background:transparent;')
        self.device_name.setStyleSheet(f'font-size:16px;font-weight:600;color:{c.text_primary};background:transparent;')
        self.connection.setStyleSheet(f'font-size:12px;color:{c.text_secondary};background:transparent;')
        self.status.setStyleSheet(f'font-size:12px;color:{c.text_secondary};background:transparent;')
        self.symbol.setPixmap(theme_pixmap(':/icon/phone.svg',c.text_secondary,42,self.devicePixelRatioF()))
        from src.gui.theme import theme_icon
        self.check.setIcon(theme_icon(':/icon/arrow-clockwise.svg',c.text_primary))
        self.check.setStyleSheet(f'QPushButton#liquidButton{{color:{c.text_primary};background:{c.bg_tertiary};border:1px solid rgba(255,255,255,35);border-radius:8px;padding:8px 12px;font-weight:600;}} QPushButton#liquidButton:hover{{border-color:rgba(255,255,255,90);}}')
        for number,label in self.instructions:
            number.setStyleSheet(f'font-size:12px;font-weight:600;color:{c.text_secondary};background:transparent;')
            label.setStyleSheet(f'font-size:13px;color:{c.text_secondary};background:transparent;')

    def check_connection(self):
        if not self.window.refresh_in_progress:
            self.window.refresh_devices()
        self.refresh()

    def toggle(self):
        if self.isVisible():
            self.hide()
            return
        self.open()

    def panel_size(self):
        height=430 if self.window.device_manager.data_singleton.current_device is not None else 350
        return QSize(min(420,self.window.width()-32),min(height,self.window.height()-110))

    def _panel_rect(self):
        size=self.panel_size()
        anchor=self.window.liquid.device_button
        return panel_rect(self.window,anchor,size,'bottom')

    def open(self):
        if self.isVisible():
            return
        self.window.bottom_navigation.popup.hide()
        self.window.liquid.peek.dismiss()
        self.setGeometry(self._panel_rect())
        self.clearMask()
        self.show()
        self.raise_()
        QTimer.singleShot(0,self.refresh)

    def reposition(self):
        self.clearMask()
        self.setGeometry(self._panel_rect())

    def refresh(self):
        dm=self.window.device_manager
        dev=dm.data_singleton.current_device
        connected=dev is not None
        self.empty.setVisible(not connected)
        self.connected.setVisible(connected)
        scanning=bool(getattr(self.window,'refresh_in_progress',False))
        self.check.setEnabled(not scanning)
        self.check.setText('Checking connection...' if scanning else 'Check connection')
        self.status.setText('Checking for connected devices...' if scanning else
                            'No device detected. Check your cable and USB port.' if not connected else
                            'Keep your device connected during changes.')
        if connected:
            kind=str(getattr(dev,'connection_type','USB'))
            self.connection.setText('USB connection' if 'USB' in kind.upper() else 'Network connection')
            home=self.window.ios_home
            self.device_name.setText(home.device_name_text() or 'Connected device')
            self.device_software.setText(home.device_software_text())
