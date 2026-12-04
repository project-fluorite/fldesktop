from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout,
                               QProgressBar, QLabel)
from PySide6.QtGui import QPainter, QColor, QBrush, QRadialGradient, QPixmap, QFont
from PySide6.QtCore import Qt, QTimer, QPointF

from fldesktop.include.subsystems.ui.widgets.surface import Surface

import subprocess
import math
import os
import platform


class ProgressBarBk(QWidget):
    def __init__(self):
        super().__init__()

        self.setFixedHeight(50)

        self._x = 0
        self._color = Qt.white
        self._adv_timer = QTimer(self, interval=10)
        self._adv_timer.timeout.connect(self._adv)

    def _adv(self):

        if self._x < self.width():
            self._x += 1
        else:
            self._x = 0

        self.update()

    def paintEvent(self, event):
        if self.width() <= 0 or self.height() <= 0: return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        center_x = self._x
        center_y = self.height() / 2
        progress = center_x / self.width()
        
        sin_value = math.sin(progress * math.pi)
        
        radius = max(1.0, (self.height() * 0.85) * sin_value)

        gradient = QRadialGradient(QPointF(center_x, center_y), radius)

        for i in range(16):
            pos = i / 15.0
            color = QColor(self._color)

            alpha_factor = (1.0 - pos) ** 4.0
            color.setAlphaF(sin_value * alpha_factor)
            
            gradient.setColorAt(pos, color)

        painter.setBrush(QBrush(gradient))
        painter.setPen(Qt.PenStyle.NoPen)

        painter.drawRect(self.rect())

    def showEvent(self, event):
        self._adv_timer.start()
        return super().showEvent(event)

    def hideEvent(self, event):
        self._adv_timer.stop()
        return super().hideEvent(event)


class ProgressBar(QWidget):
    def __init__(self, comm):
        super().__init__()

        self.comm = comm

        self.vl = QVBoxLayout(self)
        self.hl = QHBoxLayout()

        self.pb = QProgressBar()
        self.pb.setTextVisible(False)
        self.vl.addWidget(self.pb)

        self.status = QLabel()
        self.hl.addWidget(self.status)
        self.hl.addStretch()

        self.vl.addLayout(self.hl)

        self.comm.subscribe("init_started_task", self.istrtt)
        self.comm.subscribe("init_stopped_task", self.istpt)

    def istrtt(self, task: str, n: int, of: int):

        self.pb.setValue(int((n / of) * 100))
        self.status.setText(f"{n}/{of} ({task})")

    def istpt(self, task: str, n: int, of: int):

        self.pb.setValue(int((n / of) * 100))
        self.status.setText(f"{n}/{of} ({task})")


class StartupScreen(Surface):
    def __init__(self, comm):
        super().__init__(comm, glass=False, auto_attach=False, layer=996)

        self.comm = comm
        self.comm.subscribe("desktop_size_changed", self.refresh_geometry)

        self.setAttribute(Qt.WA_StyledBackground, True)

        self.layout = QVBoxLayout(self)
        self.layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.l = QLabel(pixmap=self.load_dist_logo())
        self.l.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.pb = ProgressBar(self.comm)
        self.pb.setFixedWidth(250)

        self.layout.addWidget(self.l)
        self.layout.addWidget(self.pb)

    def load_dist_logo(self):

        logo = platform.freedesktop_os_release().get(
            "LOGO", platform.freedesktop_os_release().get("ID", "")
        )

        for ext in (".svg", ".png"):
            path = f"/usr/share/pixmaps/{logo}{ext}"
            if os.path.exists(path):
                return QPixmap(path).scaledToWidth(
                    128, Qt.TransformationMode.SmoothTransformation
                )
                
        return QPixmap()

    def refresh_geometry(self):
        self.setFixedSize(self.comm.request("desktop", "get_instance").size())

    def showEvent(self, event):
        QTimer.singleShot(1000, lambda: self.comm.emit("startupscreen_shown"))
        return super().showEvent(event)
    
    def paintEvent(self, event):

        p = QPainter(self)
        p.fillRect(self.rect(), Qt.GlobalColor.black)
        p.end()


class ShutdownScreen(Surface):
    def __init__(self, comm):
        super().__init__(comm, glass=False, auto_attach=False, layer=995)

        self.comm = comm
        self.comm.subscribe("desktop_size_changed", self.refresh_geometry)

        self.setAttribute(Qt.WA_StyledBackground, True)

        self.layout = QVBoxLayout(self)
        self.layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.l = QLabel()
        self.set_reboot(False)
        f = self.l.font()
        f.setPointSize(20)
        self.l.setFont(f)
        self.l.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.pb = ProgressBar(self.comm)
        self.pb.setFixedWidth(250)

        self.layout.addWidget(self.l)
        self.layout.addWidget(self.pb)

    def refresh_geometry(self):
        self.setFixedSize(self.comm.request("desktop", "get_instance").size())

    def set_reboot(self, reboot: bool):
        if reboot:
            self.l.setText(
                self.comm.request("localemgr", "tr", "Rebooting")
            )
        else:
            self.l.setText(
                self.comm.request("localemgr", "tr", "Shutting down")
            )

    def showEvent(self, event):
        QTimer.singleShot(500, lambda: self.comm.emit("shutdownscreen_shown"))
        return super().showEvent(event)

    def paintEvent(self, event):

        p = QPainter(self)
        p.fillRect(self.rect(), Qt.GlobalColor.black)
        p.end()


class StartupScreenManager:
    def __init__(self, comm):

        self.comm = comm
        self.comm.register(
            "ssmgr", {
                "show_startup": self.show_startup,
                "show_shutdown": self.show_shutdown
            }
        )

        self.startup = StartupScreen(self.comm)
        self.shutdown = ShutdownScreen(self.comm)

        self.poll_timer = QTimer(interval=500)
        self.poll_timer.timeout.connect(self.do_poll)

        self.show_startup()

    def show_startup(self):

        self.startup.show()
        self.startup.raise_()
        self.startup.refresh_geometry()

        self.comm.request("fade_effect", "fadein")

        self.poll_timer.start()

    def do_poll(self):
        state = self.comm.request("lifecycle", "is_ready")
        if state:
            self.poll_timer.stop()
            self.comm.request("fade_effect", "fadeout")
            self.startup.hide()
            self.comm.request("fade_effect", "fadein")

    def show_shutdown(self, reboot: bool = False):

        self.comm.request("fade_effect", "fadeout")

        self.shutdown.set_reboot(reboot)
        self.shutdown.show()
        self.shutdown.raise_()
        self.shutdown.refresh_geometry()

        self.comm.request("fade_effect", "fadein")

        self.poll_timer.start()
