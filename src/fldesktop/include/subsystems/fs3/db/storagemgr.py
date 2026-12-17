from pathlib import Path
import msgpack
import uuid


class StorageManager:
    def __init__(self, db, path):

        self.db = db

        self.workdir_path = Path(path)
        self.wal_path = self.workdir_path / "wal"
        self.blobs_path = self.workdir_path / "blobs"

        self.prepare()

    def prepare(self) -> None:
        "Prepare working dir and files"

        self.workdir_path.mkdir(parents=True, exist_ok=True)
        self.blobs_path.mkdir(parents=True, exist_ok=True)
        self.wal_path.touch(exist_ok=True)

    def load(self) -> None:
        "Load transactions from WAL"

        with open(self.wal_path, "r+b") as f:
            unpacker = msgpack.Unpacker(f, raw=False)
            for tr in unpacker:
                if isinstance(tr, dict):
                    tr["wal_load"] = True
                    self.db.run_transaction(**tr)

    def append(self, tr) -> None:
        "Append WAL by one transaction"

        with open(self.wal_path, "a+b") as f:
            f.write(msgpack.dumps(tr))

    def shrink(self) -> None:
        "Shrink DB atomically"

        data = {}

        for node in self.db.db:
            data[node] = self.db.db[node].attrs

        trs = {
            "id": str(uuid.uuid4()),
            "method": "bulk_load",
            "data": data
        }

        tp = self.workdir_path / "wal.new"

        with open(tp, "wb") as f:
            f.write(msgpack.dumps(trs))

        tp.replace(self.wal_path)

    def open(self, id: str) -> str:
        "Touch blob and return its path"

        path = self.blobs_path / id

        path.touch(exist_ok=True)

        return str(path)
