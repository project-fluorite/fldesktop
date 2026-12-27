from fldesktop.include.subsystems.ui.uikit.ui import UI


class Application(UI):
    def __init__(self, comm, name, attrs):
        super().__init__(comm, name, attrs, {
            "Attr.UI.Application.Name": "",
            "Attr.UI.Application.Icon": \
                comm.request("iconmgr", "get_src", "application-generic"),
            "Attr.UI.Package": "",
        })

        self.callables = {
            "new_window": self.new_window,
            "close": self.close
        }

        self.apply_attrs()

        self.comm.request("appapplet", "add_app", self)

    def apply_attrs(self):
        super().apply_attrs()

        ...

    def delete(self):

        self.comm.request("appapplet", "rm_app", self)

    def new_window(self):

        self.event(type="new_window")

    def close(self):

        self.event(type="close")
