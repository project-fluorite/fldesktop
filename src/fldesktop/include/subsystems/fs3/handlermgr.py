class Handler:
    def __init__(self, comm, ntype: str, sv: str, method: str):
        self.comm = comm
        self.ntype = ntype
        self.sv = sv
        self.method = method

    def handle(self, id: str, rmethod: str, args: dict):
        return self.comm.request(
            self.sv, self.method,
            id, rmethod, args
        )


class HandlerManager:
    def __init__(self, comm):
        self.comm = comm

        self.handlers = []

    def register(self, ntype: str, sv: str, method: str):
        "Register a handler"

        self.handlers.append(Handler(self.comm, ntype, sv, method))

    def unregister(self, sv: str, method: str):
        "Unregister a handler"

        for h in self.handlers:
            if h.sv == sv and h.method == method:
                self.handlers.remove(h)

    def request(self, id: str, method: str, args: dict, ntype: str):
        "Perform a request"

        h = self._find_handler(ntype)

        if h is None:
            return

        print(f"Found handler: {h.ntype}, {h.sv}, {h.method}")

        return h.handle(id, method, args)

    def _find_handler(self, target: str):
        "Find suitable handler"

        target_parts = tuple(target.split("."))

        valid_prefixes = [
            hnd for hnd in self.handlers \
                if target_parts[: len(hnd.ntype.split("."))] \
                    == tuple(hnd.ntype.split("."))
        ]

        return max(
            valid_prefixes, key=lambda x: len(x.ntype.split(".")),
            default=None
        )

