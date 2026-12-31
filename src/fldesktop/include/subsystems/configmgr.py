import os
import sys
sys.path.insert(0, os.getcwd())


from fldesktop.include.subsystem import Subsystem
from fldesktop.include.subsystems.ui.thememgr import STD_COLORS
import json
import logging


FALLBACK_CONFIG = {
    "background-type": "singlecolor",
    "background-color": STD_COLORS["black"],
    "wallpaper": "",
    "glass-tint-color": "#151515",
    "glass-tint-alpha": 125,
    "glass-blur-strength": 0.35,
    "language": "en_US",
    "kb_locales": ["us"],
    "auth-type": "passwordless",
    "auth-pwhash": ""
}


CFGN_FILTER = [{"op": "=", "attr": "Attr.System.Name", "value": "flcfg"}]


class ConfigurationManager(Subsystem):
    def __init__(self):
        super().__init__("cfgmgr")

        self.config = {}

        self.comm.register(
            "cfgmgr", {
                "get": self.get_value,
                "reload": self.reload,
                "fs3reload": self.fs3reload
            }
        )

        self.comm.request(
            "fs3", "register_handler", CFGN_FILTER,
            "cfgmgr", "fs3reload", proxy=True
        )

        self.reload()

        self.mainloop()

    def find_cfg_node(self):

        cnds = self.comm.request("fs3", "query", CFGN_FILTER)

        if len(cnds) < 1:
            # Create new config node
            ndid = self.comm.request(
                "fs3", "create_node",
                {
                    "Attr.System.Type": "Node.Container.Configuration",
                    "Attr.System.Name": "flcfg"
                }
            )
        else:
            ndid = cnds[0]

        return ndid
    
    def reload(self):

        logging.info("Reloading config")

        ndid = self.find_cfg_node()
        path = self.comm.request("fs3", "open", ndid)

        with open(path) as f:
            try:
                self.config = json.load(f)
                self.fix_config()
            except json.decoder.JSONDecodeError as e:
                logging.critical(
                    f"Failed to load config, default used: {str(e)}"
                )
                self.config = {}
                self.fix_config()

        self.comm.emit("reload_config")

    def fs3reload(self, *args, **kwargs):

        self.reload()

    def fix_config(self):

        logging.debug("Fixing config")

        if not isinstance(self.config, dict):
            self.config = {}

        good = True

        for key, val in FALLBACK_CONFIG.items():
            if key in self.config:
                if type(val) != type(self.config[key]):
                    self.config[key] = val
                    good = False
            else:
                self.config[key] = val
                good = False

        if not good:
            logging.debug("Writing fixed config")
            ndid = self.find_cfg_node()
            path = self.comm.request("fs3", "open", ndid)
            with open(path, "w") as f:
                json.dump(self.config, f, indent=4)
    
    def get_value(self, key: str):
        "Return value"

        if key in self.config:
            return self.config[key]
        else:
            if key in FALLBACK_CONFIG:
                return FALLBACK_CONFIG[key]
            else:
                return None


if __name__ == "__main__":
    ConfigurationManager()
