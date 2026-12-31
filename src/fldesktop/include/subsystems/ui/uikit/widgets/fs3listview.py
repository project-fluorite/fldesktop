from PySide6.QtCore import Qt

from fldesktop.include.subsystems.ui.uikit.widgets.base import Widget
from fldesktop.include.subsystems.ui.widgets.fs3listview import FS3ListView as LV


class FS3ListView(Widget):
    def __init__(self, comm, name, attrs):

        self.qwidget = LV(comm)

        super().__init__(
            comm, name, attrs,
            {
                "Attr.UI.Widget.FS3ListView.Filters": [],
                "Attr.UI.Widget.FS3ListView.Mode": "list"
            }
        )

        self.type = "Node.UI.Widget.FS3ListView"

        self._setup()

        self.qwidget.doubleClicked.connect(self.handle_dclick)

    def apply_attrs(self):
        super().apply_attrs()

        self.qwidget.set_filters(
            self.attrs["Attr.UI.Widget.FS3ListView.Filters"]
        )

        if self.attrs["Attr.UI.Widget.FS3ListView.Mode"] == "icon":
            self.qwidget.set_icon_mode()
        else:
            self.qwidget.set_list_mode()

    def handle_dclick(self, index):

        nodeid = index.data(Qt.UserRole)
        self.event(
            type="fs3listview_doubleclicked",
            item=nodeid
        )
