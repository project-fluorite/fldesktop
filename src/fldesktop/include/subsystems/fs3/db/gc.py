import uuid


class GarbageCollector:
    def __init__(self, db):

        self.db = db

    def is_save_needed(self, tr):
        "Prevent saving unneccesary nodes"

        if "wal_load" in tr or tr["attrs"] is None:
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

    def node_deleted(self, id: str):

        # temporary solution

        if getattr(self, "_gc_busy", False):
            self._gc_pending.append(id)
            return

        if not hasattr(self, "_gc_relations"):
            self._gc_relations = {}
            self._gc_refs = {}
            for ndid, node in self.db.db.items():
                attrs = node.attrs
                if attrs.get("Attr.System.Type") == "Node.Relation":
                    rfrom = attrs.get("Attr.Relation.From")
                    rto = attrs.get("Attr.Relation.To")
                    if rfrom is not None and rto is not None:
                        self._gc_relations[ndid] = (rfrom, rto)
                        self._gc_refs.setdefault(rfrom, set()).add(ndid)
                        self._gc_refs.setdefault(rto, set()).add(ndid)

        self._gc_busy = True
        self._gc_pending = [id]
        ignored = set()

        try:
            while self._gc_pending:
                nid = self._gc_pending.pop()

                for rel in self._gc_refs.pop(nid, ()):
                    if rel not in ignored:
                        ignored.add(rel)
                        self._gc_pending.append(rel)

                pair = self._gc_relations.pop(nid, None)
                if pair is not None:
                    rfrom, rto = pair
                    s = self._gc_refs.get(rfrom)
                    if s: s.discard(nid)
                    s = self._gc_refs.get(rto)
                    if s: s.discard(nid)

                    has_from = (rfrom in self.db.db) and (rfrom not in ignored)
                    has_to = (rto in self.db.db) and (rto not in ignored)

                    if not has_from and has_to and rto not in ignored:
                        ignored.add(rto)
                        self._gc_pending.append(rto)

            for ndid in ignored:
                node = self.db.db.get(ndid)
                if node is not None:
                    self.delete_node(ndid, node.attrs)
        finally:
            self._gc_busy = False
            self._gc_pending = []


    def delete_node(self, id: str, attrs: dict):

        tr_id = str(uuid.uuid4())

        self.db.sched_transaction(
            method="delete_node", id=id,
            attrs=attrs, tr_id=tr_id,
            reply=False
        )
