class Handler:
    def __init__(self, comm, filters: list, sv: str, method: str,
                 incf: bool = False, proxy: bool = False):
        self.comm = comm
        self.filters = filters
        self.sv = sv
        self.method = method
        self.incf = incf
        self.proxy = proxy

    def handle(self, id: str, rmethod: str, args: dict):

        cargs = [self.sv, self.method, id, rmethod, args]

        if self.incf:
            cargs.append(self.filters)

        if self.proxy:
            cargs.insert(0, "request")
            cargs.insert(0, "requestproxy")

        return self.comm.request(*cargs)


class HandlerManager:
    def __init__(self, comm):
        self.comm = comm

        self.handlers = []

    def register(self, filters: list, sv: str, method: str,
                 incf: bool = False, proxy: bool = False):
        "Register a handler"

        self.handlers.append(
            Handler(self.comm, filters, sv, method, incf, proxy)
        )

    def unregister(self, sv: str, method: str):
        "Unregister a handler"

        for h in self.handlers:
            if h.sv == sv and h.method == method:
                self.handlers.remove(h)

    def request(self, id: str, method: str, args: dict):
        "Perform a request"

        h = self._find_handler(id)

        if h is None:
            return

        print(f"Found handler: {h.filters}, {h.sv}, {h.method}")

        return h.handle(id, method, args)

    def _find_handler(self, id: str):
        "Find suitable handler for id"

        for h in self.handlers:
            ids = self.comm.request("fs3", "query", h.filters)

            if id in ids:
                return h
