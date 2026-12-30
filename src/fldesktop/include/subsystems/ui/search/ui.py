from PySide6.QtWidgets import (QPushButton, QStackedWidget, QVBoxLayout, QWidget,
                               QScrollArea, QLineEdit, QHBoxLayout,
                               QLabel, QTabWidget, QStackedLayout)
from PySide6.QtGui import QIcon, QFont
from PySide6.QtCore import Qt, Signal, QSize

from fldesktop.include.subsystems.ui.menu import Menu
from fldesktop.include.subsystems.ui.widgets.fs3listview import FS3ListView

import time


class SearchBtn(QPushButton):
    def __init__(self, comm):
        super().__init__()
        
        self.comm = comm
        
        self.setText(self.comm.request("localemgr", "tr", "Search"))
        self.setIcon(self.comm.request("iconmgr", "get", "search"))
        self.setObjectName("traybtn")

        self.search_ui = SearchUI(self.comm)

        self.search_menu = Menu(
            self.comm, self.search_ui, self,
            self.comm.request("desktop", "get_instance")
        )

        self.clicked.connect(self.search_menu.open)
        self.search_ui.close_menu.connect(self.search_menu.close_menu)


class SearchTab(QWidget):
    def __init__(self, comm, callback):
        super().__init__()

        self.comm = comm
        self.callback = callback

        self.l1 = QVBoxLayout(self)

        self.stack = QStackedWidget()

        self.flv = FS3ListView(self.comm)
        self.flv.doubleClicked.connect(self.on_clicked)
        self.flv.set_icon_mode()
        self.stack.addWidget(self.flv)

        self.nf = QLabel(
            self.comm.request("localemgr", "tr", "Nothing found"),
            alignment=Qt.AlignmentFlag.AlignCenter,
            font=QFont("Sans Serif", 14, QFont.Bold, italic=True)
        )
        self.stack.addWidget(self.nf)

        self.scroller = QScrollArea(widgetResizable=True)
        self.scroller.setWidget(self.stack)

        self.entry = QLineEdit()
        self.entry.setPlaceholderText(
            self.comm.request("localemgr", "tr", "Type here to search...")
        )
        self.entry.setClearButtonEnabled(True)
        self.entry.addAction(
            self.comm.request("iconmgr", "get", "search"),
            QLineEdit.ActionPosition.LeadingPosition
        ).setEnabled(False)

        self.l1.addWidget(self.entry)
        self.l1.addWidget(self.scroller)

        self.entry.textChanged.connect(self.query)

        self.query()

    def query(self):

        q = [
            {
                "op": "contains",
                "attr": "Attr.System.Name",
                "value": self.entry.text()
            }
        ]

        self.flv.set_filters(q)

        if self.flv.has_smth:
            self.stack.setCurrentIndex(0)
        else:
            self.stack.setCurrentIndex(1)

    def on_clicked(self, index):

        nodeid = index.data(Qt.UserRole)

        self.comm.request(
            "requestproxy", "request",
            "fs3", "request", nodeid, "open"
        )


class GenericROTab(QWidget):
    def __init__(self, comm, callback, placeholder):
        super().__init__()

        self.comm = comm
        self.callback = callback

        self.l1 = QVBoxLayout(self)

        self.stack = QStackedWidget()

        self.flv = FS3ListView(self.comm)
        self.flv.doubleClicked.connect(self.on_clicked)
        self.flv.set_icon_mode()
        self.stack.addWidget(self.flv)

        self.nf = QLabel(
            self.comm.request("localemgr", "tr", placeholder),
            alignment=Qt.AlignmentFlag.AlignCenter,
            font=QFont("Sans Serif", 14, QFont.Bold, italic=True)
        )
        self.stack.addWidget(self.nf)

        self.scroller = QScrollArea(widgetResizable=True)
        self.scroller.setWidget(self.stack)

        self.l1.addWidget(self.scroller)

    def get_filters(self):

        return []

    def refresh(self):

        self.flv.set_filters(self.get_filters())

        if self.flv.has_smth:
            self.stack.setCurrentIndex(0)
        else:
            self.stack.setCurrentIndex(1)

    def on_clicked(self, index):

        nodeid = index.data(Qt.UserRole)

        self.comm.request(
            "requestproxy", "request",
            "fs3", "request", nodeid, "open"
        )

    def showEvent(self, event):
        super().showEvent(event)
        if not event.spontaneous():
            self.refresh()


class RecentTab(GenericROTab):
    def __init__(self, comm, callback):
        super().__init__(
            comm, callback,
            "Recent nodes will be shown here"
        )

    def get_filters(self):

        tfrom = int(time.time()) - 86400

        return [
            {"op": ">=", "attr": "Attr.System.AccessTime", "value": tfrom}
        ]


class SearchUI(QWidget):
    close_menu = Signal()

    def __init__(self, comm):
        super().__init__()

        self.comm = comm

        self.setFixedSize(500, 400)
        
        self.l = QVBoxLayout(self)

        self.tw = QTabWidget()
        self.l.addWidget(self.tw)

        self.tw.setTabPosition(QTabWidget.TabPosition.West)

        self.searchtab = SearchTab(self.comm, self.callback_handler)
        self.tw.addTab(
            self.searchtab,
            self.comm.request("localemgr", "tr", "Search")
        )

        self.recenttab = RecentTab(self.comm, self.callback_handler)
        self.tw.addTab(
            self.recenttab,
            self.comm.request("localemgr", "tr", "Recent")
        )

    
    def callback_handler(self, callback):
        self.close_menu.emit()
        callback()
