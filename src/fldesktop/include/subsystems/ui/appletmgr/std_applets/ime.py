from PySide6.QtWidgets import QWidget, QVBoxLayout, QRadioButton, QScrollArea
from PySide6.QtCore import Qt, Signal

from fldesktop.include.subsystems.ui.uikit.applet import Applet


class IMEWidget(QWidget):

    locale_changed = Signal(str)

    def __init__(self, comm):
        super().__init__()

        self.comm = comm

        self.l = QVBoxLayout(self)

        self.scroller = QScrollArea()
        self.scroller.setStyleSheet("QScrollArea { border: none; }")
        self.scroller.setWidgetResizable(True)
        self.l.addWidget(self.scroller)

        self.scrollable = QWidget()
        self.scroller.setWidget(self.scrollable)

        self.loc_l = QVBoxLayout(self.scrollable)
        self.loc_l.setAlignment(Qt.AlignmentFlag.AlignVCenter)

    def load_locales(self):

        for i in range(self.loc_l.count()):
            w = self.loc_l.itemAt(i).widget()
            w.close()
            w.deleteLater()

        locs = self.comm.request("inputmgr", "get_locales")
        clc = self.comm.request("inputmgr", "get_current_locale")

        for l in locs:
            w = QRadioButton(l)
            w.toggled.connect(lambda c, loc=l: self.set_locale(c, loc))
            w.setChecked(l == clc)
            self.loc_l.addWidget(w)

    def set_locale(self, c: bool, locale: str):

        if not c:
            return

        self.comm.request("localemgr", "set_locale", locale)
        self.locale_changed.emit(locale)


class InputMethod(Applet):
    def __init__(self, comm):
        super().__init__(comm, "", {})

        self.iw = IMEWidget(comm)
        self.iw.locale_changed.connect(self.on_locale_changed)
        self.iw.load_locales()

        self.qlayout.addWidget(self.iw)

        self.widget.setFixedHeight(100)
        self.widget.setMaximumWidth(200)

        self.menu.sync_size()

    def on_locale_changed(self, locale: str):

        self.attrs["Attr.UI.Applet.ButtonText"] = locale
        self.apply_attrs()
