import os
import subprocess
import signal


class OSManager:
    def __init__(self, comm):

        self.comm = comm

        self.comm.local_register(
            "osmgr", {
                "get_path": self.get_path,
                "poweroff": self.poweroff,
                "reboot": self.reboot
            }
        )

        signal.signal(signal.SIGCHLD, self.reap_zombies)
    
    def get_path(self, postfix) -> str | None:
        "Get data path (useful for testing)"

        prefixes = [
            "/usr/lib/python3/dist-packages/fldesktop/",
            "/",
            "/home/",
            "~/",
            "./",
            "../",
            "/tmp/"
        ] # ^^^^^ Prefixes are sorted like this for security reasons

        for p in prefixes:
            path = p + postfix
            if os.path.exists(path):
                return path
            
        return None

    def poweroff(self):

        subprocess.run(["/usr/sbin/poweroff", "-f"])

    def reboot(self):

        subprocess.run(["/usr/sbin/reboot", "-f"])

    def reap_zombies(self, signum, frame):

        while True:
            try:
                pid, status = os.waitpid(-1, os.WNOHANG)
            except ChildProcessError:
                break
            if pid == 0:
                break
