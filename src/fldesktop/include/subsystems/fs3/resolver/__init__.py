from fldesktop.include.subsystems.fs3.db import DatabaseManager

import time


class Resolver:
    def __init__(self, core, db: DatabaseManager):

        self.core = core
        self.db = db

    def create_node(self, attrs: dict):

        attrs["Attr.System.CreationTime"] = int(time.time())
        attrs["Attr.System.AccessTime"] = int(time.time())

        return self.db.create_node(attrs)

    def delete_node(self, id: str):

        self.db.delete_node(id)

    def set_attrs(self, id: str, attrs: dict):

        attrs["Attr.System.AccessTime"] = int(time.time())

        self.db.set_attrs(id, attrs)

    def del_attrs(self, id: str, attrs: list):

        oldattrs = self.db.get_node(id)
        newattrs = {k: v for k, v in oldattrs.items() if k not in attrs}

        attrs["Attr.System.AccessTime"] = int(time.time())

        self.db.set_attrs(id, newattrs)

    def get_attr(self, id: str, attr: str):

        nodeattrs = self.db.get_node(id)

        if isinstance(nodeattrs, dict):

            nodeattrs["Attr.System.AccessTime"] = int(time.time())
            self.db.set_attrs(id, nodeattrs, False)

            if attr in nodeattrs:
                return nodeattrs[attr]

    def get_attrs(self, id: str):

        attrs = self.db.get_node(id)

        if isinstance(attrs, dict):
            attrs["Attr.System.AccessTime"] = int(time.time())
            self.db.set_attrs(id, attrs, False)

        return attrs

    def query(self, filters: list):

        return self.db.query(filters)

    def open(self, id: str):

        attrs = self.db.get_node(id)

        if isinstance(attrs, dict):
            attrs["Attr.System.AccessTime"] = int(time.time())
            self.db.set_attrs(id, attrs, False)

        return self.db.open(id)
