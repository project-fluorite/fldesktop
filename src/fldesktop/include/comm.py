import logging
import uuid
import time
import threading
import queue
from concurrent.futures import ThreadPoolExecutor


class GlobalComm:
    def __init__(self, core):
        self.core = core

        self.services = {}
        self.local_services = {}
        self.subsystem_mapping = {}

        self.replies = {}
        self._reply_lock = threading.Lock()
        self._service_events = {}

        self._request_sem = threading.Semaphore(64)
        self._executor = ThreadPoolExecutor(max_workers=64)

    def register(self, subsystem: str, name: str, methods: list):
        self.services[name] = methods
        self.subsystem_mapping[name] = subsystem
        logging.debug(f"Registered service {name}")

        ev = self._service_events.get(name)
        if ev:
            ev.set()

    def local_register(self, name: str, methods: dict):
        self.local_services[name] = methods
        logging.debug(f"Registered local service {name}")

    def request(self, service: str, method: str, *args, **kwargs):
        if service in self.local_services:
            if method in self.local_services[service]:
                return self.local_services[service][method](*args, **kwargs)

        if service in self.services:
            if method in self.services[service]:
                subsystem = self.subsystem_mapping[service]
                return self.send(
                    "request", {
                        "service": service,
                        "method": method,
                        "args": args,
                        "kwargs": kwargs,
                    }, subsystem, True,
                )
        return None

    def emit(self, signal: str, *args, **kwargs):
        for ssn in list(self.core.init.subsystems.keys()):
            self.send(
                "emit", {"signal": signal, "args": args, "kwargs": kwargs},
                ssn,
            )

    def wait_for_sv(self, service: str, timeout: float = 5):
        ev = self._service_events.setdefault(service, threading.Event())
        st = time.time()
        while not ev.is_set():
            if time.time() - st > timeout:
                self.request(
                    "lifecycle", "panic",
                    f"Timeout reached while waiting for service {service}",
                )
                return
            self.collect()
            ev.wait(timeout=0.001)

    def collect(self, schedule_new=True):
        try:
            while (msg := self.core.socket.collect()):
                try:
                    self.process_message(msg, msg["subsystem"])
                except Exception:
                    logging.exception("process_message failed")
        finally:
            if schedule_new:
                self.request("tasksched", "schedule", self.collect)

    def process_message(self, msg: dict, subsystem: str):
        for i in ("type", "args", "id"):
            if i not in msg:
                return

        match msg["type"]:
            case "register":
                self.register(
                    subsystem,
                    msg["args"]["service"], msg["args"]["methods"],
                )

            case "request":
                if self._request_sem.acquire(blocking=False):
                    self._executor.submit(
                        self._handle_remote_request, msg, subsystem
                    )
                else:
                    logging.warning(
                        f"Request concurrency limit reached from {subsystem}"
                    )
                    self.send(
                        "reply", {"reply": None}, subsystem, False, msg["id"]
                    )

            case "emit":
                self.emit(
                    msg["args"]["signal"],
                    *msg["args"]["args"], **msg["args"]["kwargs"],
                )

            case "reply":
                with self._reply_lock:
                    q = self.replies.pop(msg["id"], None)
                if q is not None:
                    q.put(msg["args"])

            case "log":
                logging.log(
                    msg["args"]["level"],
                    f"{subsystem}: {msg['args']['text']}",
                )

    def _handle_remote_request(self, msg: dict, subsystem: str):
        try:
            r = self.request(
                msg["args"]["service"], msg["args"]["method"],
                *msg["args"]["args"], **msg["args"]["kwargs"],
            )
        except Exception:
            logging.exception(f"request handler failed: {msg!r}")
            r = None
        finally:
            self._request_sem.release()

        if isinstance(r, dict):
            r = r.get("reply")
        try:
            self.send("reply", {"reply": r}, subsystem, False, msg["id"])
        except Exception:
            logging.exception(f"Failed to send reply: {msg!r}")

    def send(self, type: str, args: dict, ss: str,
             blocking: bool = False, reqid: str = ""):

        if not reqid:
            reqid = str(uuid.uuid4())
        req = {"type": type, "args": args, "id": reqid}

        reply_q = None
        if blocking:
            reply_q = queue.Queue()
            with self._reply_lock:
                self.replies[reqid] = reply_q

        if ss in self.core.init.subsystems:
            sent = self.request("socketserver", "send", ss, req)
            if not sent:
                logging.warning(
                    f"No client handler for {ss!r}, message dropped"
                )
                if blocking:
                    with self._reply_lock:
                        self.replies.pop(reqid, None)
                return None

        if blocking:
            st = time.time()
            try:
                while True:
                    try:
                        return reply_q.get(timeout=0.01)
                    except queue.Empty:
                        if time.time() - st > 5:
                            logging.warning(
                                f"Timeout reached while waiting {ss} answer"
                            )
                            return None
                        self.collect(False)
            finally:
                with self._reply_lock:
                    self.replies.pop(reqid, None)
        return None
