import logging


REQ_TYPES = {
    "create_node": {
        "attrs": dict
    },
    "delete_node": {
        "id": str
    },
    "set_attrs": {
        "id": str,
        "attrs": dict
    },
    "del_attrs": {
        "id": str,
        "attrs": list
    },
    "get_attr": {
        "id": str,
        "attr": str
    },
    "get_attrs": {
        "id": str
    },
    "query": {
        "filters": list
    },
    "open": {
        "id": str
    },
    "request": {
        "id": str,
        "method": str,
        "args": dict
    }
}


class ClientManager:
    def __init__(self, comm):

        self.comm = comm
        self.comm.register("clientmgr", {
            "process_event": self.process_event,
            "del_client_objects": self.del_client_objects
        })

    def process_event(self, data: dict, handler_uuid: str, callback):

        logging.debug(f"Processing data {data}")

        if not self.check_integrity(data):
            callback({"status": "not ok"})

        reply = None

        if data["cmd"] in [
            "create_node", "delete_node",
            "set_attrs", "del_attrs",
            "get_attr", "get_attrs",
            "query", "open", "request"
        ]:
            args_needed = REQ_TYPES[data["cmd"]]
            args = {k: v for k, v in data.items() if k in args_needed}
            if "attrs" in args:
                if "Attr.System.Type" in args["attrs"]:
                    if args["attrs"]["Attr.System.Type"] \
                        .startswith("Node.UI"):
                        args["attrs"]["Attr.UI.ClientHandlerUUID"] \
                            = handler_uuid
            if "method" in args:
                args["rmethod"] = args.pop("method")
                        
            reply = self.comm.request(
                "fs3", data["cmd"], **args
            )

        else:
            callback({"status": "invalid_command"})

        if reply is not None:
            callback({"status": "ok", "reply": reply})
        else:
            callback({"status": "ok"})
        
    def check_integrity(self, event: dict):

        if not isinstance(event, dict):
            return False

        if "cmd" not in event:
            return False

        if not isinstance(event["cmd"], str):
            return False

        if event["cmd"] not in REQ_TYPES:
            return False

        for t in REQ_TYPES:
            if event["cmd"] == t:
                for key, value in REQ_TYPES[t].items():
                    if key not in event:
                        return False
                    if not isinstance(event[key], value):
                        return False

        return True

    def del_client_objects(self, handler_uuid: str):

        objects = self.comm.request(
            "fs3", "query", [{"op": "=", "attr": "Attr.UI.ClientHandlerUUID", "value": handler_uuid}]
        )
        for obj in objects:
            self.comm.request("fs3", "delete_node", obj)
