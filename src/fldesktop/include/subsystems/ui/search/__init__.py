from PySide6.QtGui import QIcon
from fldesktop.include.subsystems.ui.search.ui import SearchBtn

import logging


class Search:
    def __init__(self, comm):
        self.comm = comm

        self.comm.register("search", {
            "get_btn": self.get_btn
        })
    
    def get_btn(self) -> SearchBtn:
        "Create and return search button"
        self.btn = SearchBtn(self.comm)

        return self.btn
