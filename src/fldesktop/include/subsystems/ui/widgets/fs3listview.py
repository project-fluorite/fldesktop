from PySide6.QtWidgets import QListView
from PySide6.QtGui import QStandardItemModel, QStandardItem, QAction
from PySide6.QtCore import QSize, Qt, Signal, QModelIndex, QAbstractItemModel

import re


ICONS = [
    "node-relation",
    "node-container-media-image"
]


def tokenize(text: str):
    return [t for t in re.split(r'[._/-]+', text.lower()) if t]


def find_icon(target: str):
    target_tokens = tokenize(target)

    best_match = None
    max_len = 0

    for cand in ICONS:
        cand_tokens = tokenize(cand)
        cand_len = len(cand_tokens)

        if cand_len <= len(target_tokens) and \
            target_tokens[:cand_len] == cand_tokens:
            if cand_len > max_len:
                max_len = cand_len
                best_match = cand

    return best_match


class FS3ListView(QListView):
    def __init__(self, comm, filters = []):
        super().__init__()

        self.comm = comm
        self.filters = filters

        self.setResizeMode(QListView.ResizeMode.Adjust)
        self.setMovement(QListView.Movement.Static)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)

        self.refresh()

    def refresh(self):

        r = self.comm.request("fs3", "query", self.filters)

        self.has_smth = bool(r)

        mdl = QStandardItemModel()

        for node in r:
            attrs = self.comm.request("fs3", "get_attrs", node)

            if not isinstance(attrs, dict):
                continue

            if "Attr.System.Type" in attrs:
                icon = find_icon(attrs["Attr.System.Type"])
            else:
                icon = None

            if "Attr.System.Name" in attrs:
                name = attrs["Attr.System.Name"]
            else:
                name = node

            if icon:
                icon = self.comm.request("iconmgr", "get", icon)
            else:
                icon = self.comm.request("iconmgr", "get", "application-generic") #idk???

            item = QStandardItem(icon, name)
            item.setEditable(False)
            item.setData(node, Qt.UserRole)
            mdl.appendRow(item)

        self.setModel(mdl)


    def set_filters(self, filters: list):

        self.filters = filters

        self.refresh()

    def set_icon_mode(self):

        self.setViewMode(QListView.ViewMode.IconMode)
        self.setIconSize(QSize(48, 48))
        self.setGridSize(QSize(95, 95))
        self.setWordWrap(True)

    def set_list_mode(self):

        self.setViewMode(QListView.ViewMode.ListMode)
        self.setIconSize(QSize(24, 24))
        self.setGridSize(QSize())
        self.setWordWrap(False)
