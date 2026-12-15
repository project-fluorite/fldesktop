from PySide6.QtWidgets import (QVBoxLayout, QHBoxLayout, QWidget,
                               QLabel, QScrollArea)
from PySide6.QtCore import Qt

from fldesktop.include.subsystems.ui.uikit.applet import Applet
from fldesktop.include.subsystems.ui.uikit.application import Application


class AppItem(QWidget):
    def __init__(self, comm, app: Application):
        super().__init__()

        self.hlayout = QHBoxLayout(self)

        self.icon = QLabel()
        self.icon.setFixedSize(24, 24)
        self.icon.setPixmap(
            comm.request(
                "iconmgr", "parse", app.attrs["Attr.UI.Application.Icon"]
            ).pixmap(24, 24)
        )
        self.hlayout.addWidget(self.icon)

        self.title = QLabel(app.attrs["Attr.UI.Application.Name"])
        self.hlayout.addWidget(self.title)

        self.hlayout.addStretch()


class RunningAppList(QScrollArea):
    def __init__(self, comm):
        super().__init__()

        self.comm = comm

        self.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.setStyleSheet("QScrollArea { border: none; }")

        self.scrollable = QWidget()
        self.slayout = QVBoxLayout(self.scrollable)
        self.slayout.setContentsMargins(0, 0, 0, 0)

        self.setWidgetResizable(True)
        self.setWidget(self.scrollable)

        self.items = {}

    def add(self, app: Application):

        self.items[app] = AppItem(self.comm, app)
        self.slayout.addWidget(self.items[app])

    def remove(self, app: Application):

        if app in self.items:
            w = self.items.pop(app)
            w.close()
            w.deleteLater()


class Apps(Applet):
    def __init__(self, comm):
        super().__init__(comm, "", {})

        self.comm.register(
            "appapplet",
            {
                "add_app": self.add_app,
                "rm_app": self.rm_app
            }
        )

        self.widget.setMaximumSize(200, 200)
        self.menu.sync_size()

        self.lbl = QLabel(
            self.comm.request("localemgr", "tr", "Running applications")
        )
        self.qlayout.addWidget(self.lbl)

        self.rlist = RunningAppList(self.comm)
        self.qlayout.addWidget(self.rlist)

    def add_app(self, app: Application):

        self.rlist.add(app)

    def rm_app(self, app: Application):

        self.rlist.remove(app)
