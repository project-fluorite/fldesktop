import os
import time
import logging


class Lifecycle:
    def __init__(self, core):

        self.core = core
        self.core.comm.local_register(
            "lifecycle", {
                "quit": lambda: self.core.comm.request(
                    "tasksched", "schedule", self.quit),
                "shutdown": lambda: self.core.comm.request(
                    "tasksched", "schedule", self.shutdown),
                "reboot": lambda: self.core.comm.request(
                    "tasksched", "schedule", self.reboot),
                "panic": self.panic,
                "is_dev_environment": self.get_is_dev_env,
                "is_ready": self.get_is_ready,
                "is_task_done": self.is_task_done
            }
        )

        self.is_dev_environment = any(
            os.path.exists(p) for p in (
                "/run/systemd/system",
                "/run/runit",
                "/run/openrc"
            )
        )

        self.setup_env()

        self.alive = True

    def mainloop(self):

        self.core.comm.collect()
        self.core.init.start()

        while self.alive:

            try:
                self.tick()
            except KeyboardInterrupt:
                self.shutdown()

    def tick(self):

        self.core.tasksched.tick()

        time.sleep(0.001)

    def setup_env(self):
        if not self.is_dev_environment:
            os.environ["XDG_RUNTIME_DIR"] = "/run/user/0/"
            os.makedirs(os.environ["XDG_RUNTIME_DIR"], exist_ok=True)
            os.chmod(os.environ["XDG_RUNTIME_DIR"], 0o700)
            os.chown(os.environ["XDG_RUNTIME_DIR"], 0, 0)

    def quit(self):

        self.alive = False

    def panic(self, reason: str = ""):

        logging.critical(
            "Something very bad had occured, " +
            "fldesktop is now halting. " + str(reason)
        )

        while True:
            time.sleep(1)

    def get_is_dev_env(self):
        return self.is_dev_environment

    def get_is_ready(self):
        return self.core.init.is_ready

    def is_task_done(self, task: str):
        return task in self.core.init.done_tasks

    def logout(self):

        self.core.init.stop()
        self.core.comm.request("tasksched", "schedule", self.core.socket.stop)

    def shutdown(self):
        self.logout()

        if not self.is_dev_environment:
            self.core.comm.request(
                "tasksched", "schedule",
                lambda: self.core.comm.request("osmgr", "poweroff")
            )
        else:
            self.core.comm.request("tasksched", "schedule", self.quit)

    def reboot(self):
        self.logout()

        if not self.is_dev_environment:
            self.core.comm.request(
                "tasksched", "schedule",
                lambda: self.core.comm.request("osmgr", "reboot")
            )
        else:
            self.core.comm.request("tasksched", "schedule", self.quit)
