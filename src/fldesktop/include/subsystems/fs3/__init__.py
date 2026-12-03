import os
import sys
sys.path.insert(0, os.getcwd())


from fldesktop.include.subsystem import Subsystem
from fldesktop.include.subsystems.fs3 import db, resolver, handlermgr


class FS3(Subsystem):
    def __init__(self):
        super().__init__("fs3")

        self.db = db.DatabaseManager(self)
        self.resolver = resolver.Resolver(self, self.db)
        self.handlermgr = handlermgr.HandlerManager(self.comm)

        self.comm.register(
            "fs3", {
                "create_node": self.resolver.create_node,
                "delete_node": self.resolver.delete_node,
                "set_attrs": self.resolver.set_attrs,
                "del_attrs": self.resolver.del_attrs,
                "get_attr": self.resolver.get_attr,
                "get_attrs": self.resolver.get_attrs,
                "query": self.resolver.query,
                "open": self.resolver.open,
                "request": self.request_,
                "register_handler": self.handlermgr.register,
                "unregister_handler": self.handlermgr.unregister
            }
        )

        self.mainloop()

    def emit_event(self, type: str = "modified", **kwargs):

        self.comm.emit(
            f"fs3_node_{type}", **kwargs
        )

    def request_(self, id: str, rmethod: str, args: dict):

        print(f"Requested request_! {id}, {rmethod}, {args}")

        ntype = self.resolver.get_attr(id, "Attr.System.Type")

        print(f"Ntype is {ntype}")

        if not ntype:
            return

        return self.handlermgr.request(id, rmethod, args, ntype)

    def srv_cleanup(self):

        self.db.stop_thread()


if __name__ == "__main__":
    FS3()
