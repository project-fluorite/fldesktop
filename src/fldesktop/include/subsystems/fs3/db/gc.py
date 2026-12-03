import uuid
import time


class GarbageCollector:
    def __init__(self, db):

        self.db = db

    def is_save_needed(self, tr):
        "Prevent saving unneccesary nodes"

        if "wal_load" in tr:
            return False
        
        if tr["method"] in ["create_node", "delete_node"]:
            if "Attr.System.Type" in tr["attrs"]:
                if str(tr["attrs"]["Attr.System.Type"]).startswith("Node.UI"):
                    return False
                
                if str(tr["attrs"]["Attr.System.Type"]) == "Node.Relation":
                    if "Attr.Relation.From" in tr["attrs"] \
                        and "Attr.Relation.To" in tr["attrs"]:
                        rfrom = tr["attrs"]["Attr.Relation.From"]
                        rto = tr["attrs"]["Attr.Relation.To"]
                        if rfrom in self.db.db:
                            if self.db.db[rfrom].attrs["Attr.System.Type"] \
                                .startswith("Node.UI"):
                                return False
                        if rto in self.db.db:
                            if self.db.db[rto].attrs["Attr.System.Type"] \
                                .startswith("Node.UI"):
                                return False

        return True

    def run(self):
        "Run garbage collection"
        ignored = set()

        while True:
            deleted_any = False

            for ndid, node in self.db.db.items():
                if ndid in ignored:
                    continue

                if node.attrs.get("Attr.System.Type") == "Node.Relation":
                    rfrom = node.attrs.get("Attr.Relation.From")
                    rto = node.attrs.get("Attr.Relation.To")

                    if rfrom is not None and rto is not None:
                        has_from = (rfrom in self.db.db) and (rfrom not in ignored)
                        has_to = (rto in self.db.db) and (rto not in ignored)

                        if not has_from or not has_to:
                            self.delete_node(ndid, node.attrs)
                            ignored.add(ndid)
                            deleted_any = True

                            if not has_from and has_to:
                                self.delete_node(rto, self.db.db[rto].attrs)
                                ignored.add(rto)

            if not deleted_any:
                break

    def delete_node(self, id: str, attrs: dict):

        tr_id = str(uuid.uuid4())

        self.db.sched_transaction(
            method="delete_node", id=id,
            attrs=attrs, tr_id=tr_id,
            reply=False
        )
