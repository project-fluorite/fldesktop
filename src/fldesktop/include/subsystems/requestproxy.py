import os
import sys
sys.path.insert(0, os.getcwd())


from fldesktop.include.subsystem import Subsystem
import queue
import time


class RequestProxy(Subsystem):
    def __init__(self):
        super().__init__("requestproxy")

        self.comm.register(
            "requestproxy", {
                "request": self.do_request
            }
        )

        self.requests = queue.Queue()

        self.mainloop()

    def do_request(self, sv: str, method: str, *args, **kwargs):

        self.requests.put(
            {
                "sv": sv,
                "method": method,
                "args": args,
                "kwargs": kwargs
            }
        )

    def tick(self, _):
        super().tick()

        try:
            self.send(self.requests.get_nowait())
        except:
            pass

        time.sleep(0.01)

    def send(self, request: dict):

        self.comm.request(
            request["sv"], request["method"],
            *request["args"], **request["kwargs"]
        )


if __name__ == "__main__":
    RequestProxy()
