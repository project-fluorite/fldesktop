from PySide6.QtWidgets import (QWidget, QHBoxLayout, QVBoxLayout,
                               QLabel, QToolButton, QGraphicsDropShadowEffect) 
from PySide6.QtCore import Qt, QPoint, QSize, Signal
from PySide6.QtGui import QIcon

from fldesktop.include.subsystems.ui.widgets.surface import Surface
from fldesktop.include.subsystems.ui.widgets.animation import Animation
from fldesktop.include.subsystems.ui.widgets.window_effects import WindowEffects
from fldesktop.include.subsystems.ui.thememgr import STD_COLORS

import logging


class Window(Surface):
    on_close = Signal()

    def __init__(self, identificator: int, props: dict, widget, comm) -> None:
        super().__init__(comm, auto_attach=False)

        self.setObjectName("surface")
        self.setAttribute(Qt.WA_DeleteOnClose)

        self.id = identificator
        self.comm = comm
        self.props = props
        self.widget = widget

        self.overlays = []

        # Effects manager
        self.effects = WindowEffects(self)

        # Setup gui
        size = self.props["size"]
        parent = self.comm.request("desktop", "get_instance")
        self.resize(size[0], size[1])
        self.move(
            (parent.width() - size[0]) // 2,
            (parent.height() - size[1]) // 2
        )
        self.setMouseTracking(True)

        # Layouts
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(3, 3, 3, 3)
        self.layout.setSpacing(1)
        self.tlayout = QHBoxLayout() # Title layout
        self.tlayout.setContentsMargins(0, 0, 0, 0)
        self.layout.addLayout(self.tlayout)

        # Title widgets
        self.icon = QLabel()

        self.title = QLabel()
        title_sh = QGraphicsDropShadowEffect(self.title)
        title_sh.setOffset(1, 1)
        title_sh.setColor(Qt.GlobalColor.black)
        title_sh.setBlurRadius(10)
        self.title.setGraphicsEffect(title_sh)

        self.iconify_btn = QToolButton(
            icon=self.comm.request("iconmgr", "get", "window-minimize")
        )
        self.maximize_btn = QToolButton(
            icon=self.comm.request("iconmgr", "get", "window-maximize")
        )
        self.close_btn = QToolButton(
            icon=self.comm.request("iconmgr", "get", "window-close")
        )
        self.iconify_btn.clicked.connect(self.toggle_minimized)
        self.maximize_btn.clicked.connect(self.toggle_maximized)
        self.close_btn.clicked.connect(self.close_window)

        self.tlayout.addWidget(self.icon)
        self.tlayout.addSpacing(3)
        self.tlayout.addWidget(self.title)

        self.tlayout.addStretch()
        
        for i in [self.iconify_btn, self.maximize_btn, self.close_btn]:
            self.tlayout.addWidget(i)
            i.setObjectName("flatbtn")
            i.setFixedSize(24, 24)

        self.close_btn.setStyleSheet(
            f"""QToolButton::hover {{background-color: {STD_COLORS["red"]};}}
                QToolButton::pressed {{background-color: {STD_COLORS["darkred"]};}}"""
        )

        self.layout.addWidget(self.widget)
        
        self.widget.setMouseTracking(True)

        self.cur_mapping = {
            "l": Qt.CursorShape.SizeHorCursor,
            "tl": Qt.CursorShape.SizeFDiagCursor,
            "t": Qt.CursorShape.SizeVerCursor,
            "tr": Qt.CursorShape.SizeBDiagCursor,
            "r": Qt.CursorShape.SizeHorCursor,
            "br": Qt.CursorShape.SizeFDiagCursor,
            "b": Qt.CursorShape.SizeVerCursor,
            "bl": Qt.CursorShape.SizeBDiagCursor,
            "": Qt.CursorShape.ArrowCursor
        }
        self.prev_cur_rd = ""

        # General window management flags
        self.minimized = False
        self.maximized = False
        self.prev_pos_mx = None
        self.prev_size_mx = None
        self.prev_pos_mi = None
        self.prev_size_mi = None

        # Geometry management flags
        self.resizing_allowed = True
        self.resizing = False
        self.dragging = False
        self.resizing_dir = ""
        self.resize_handle_size = 5
        self.resize_start_pos = QPoint(0, 0)
        self.resize_start_size = QSize(600, 400)
        self.drag_start_pos = QPoint(0, 0)
        self.min_size = QSize(100, 100)

        self.apply_props()

        # Show window
        self.animate_open()

    def apply_props(self) -> None:

        self.title.setText(self.props["title"])

        self.icon.setPixmap(self.props["icon"].pixmap(QSize(24, 24)))

        abtns = [self.iconify_btn, self.maximize_btn, self.close_btn]

        match self.props["type"]:
            case "normal":
                btns = [self.iconify_btn, self.maximize_btn, self.close_btn]
            case "toolwindow":
                btns = [self.iconify_btn, self.close_btn]
            case "messagebox":
                btns = [self.close_btn]
            case "importantdialog":
                btns = []
            case _:
                btns = [self.close_btn]

        for i in abtns:
            if i in btns:
                i.show()
            else:
                i.hide()

        self.resizing_allowed = (self.props["type"] == "normal")
    
    def close_window(self) -> None:
        "Closes the window"

        if not self.minimized:
            Animation(
                self.comm, self.parent(), self.grab(), "wclose",
                {"pos": self.pos(), "size": self.size()},
                lambda: ...
            )

        self.on_close.emit()
        self.close()

        self.comm.request("panel", "rm_btn", self.id)

    def replace_widget(self, new_widget: QWidget) -> None:

        self.layout.removeWidget(self.widget)
        self.layout.addWidget(new_widget)
        new_widget.setMouseTracking(True)
        self.widget = new_widget
   
    def toggle_minimized(self) -> None:
        if not self.minimized:
            self.prev_pos_mi = self.pos()
            self.prev_size_mi = self.size()
            self.animate_minimize()
            self.minimized = True
            self.comm.request("wm", "change_focus")
        else:
            self.animate_unminimize()
            self.minimized = False
            self.comm.request("wm", "change_focus", self.id)
    
    def toggle_maximized(self) -> None:
        if not self.maximized:
            self.prev_pos_mx = self.pos()
            self.prev_size_mx = self.size()
            self.animate_maximize()
            self.maximize_btn.setIcon(
                self.comm.request("iconmgr", "get", "window-restore")
            )

            self.maximized = True
        else:
            self.animate_unmaximize()

            self.maximize_btn.setIcon(
                self.comm.request("iconmgr", "get", "window-maximize")
            )


            self.maximized = False
        
    def animate_minimize(self) -> None:

        self.hide()
        
        Animation(
            self.comm, self.parent(), self.grab(), "wminimize",
            {"pos": self.pos(), "size": self.size()},
            lambda: ...
        )

    def animate_maximize(self) -> None:

        sbv = self.comm.request("appletmgr", "is_sidebar_visible")
        
        pos = QPoint(0, 26)
        size = QSize(self.parent().size().width() - sbv * 175,
                     self.parent().size().height() - 26)
        self.hide()
        self.resize(size)
        self.move(pos)
        Animation(
            self.comm, self.parent(), self.grab(), "wmaximize",
            {"pos": pos, "size": size},
            self.show
        )

    def animate_unminimize(self) -> None:

        Animation(
            self.comm, self.parent(), self.grab(), "wunminimize",
            {"pos": self.prev_pos_mi, "size": self.prev_size_mi},
            self.show
        )

    
    def animate_unmaximize(self) -> None:
        
        self.hide()
        self.resize(self.prev_size_mx)
        self.move(self.prev_pos_mx)
        Animation(
            self.comm, self.parent(), self.grab(), "wunmaximize",
            {"pos": self.prev_pos_mx, "size": self.prev_size_mx},
            self.show
        )
    
    def animate_open(self) -> None:

        def on_finished(self):
            try:
                self.show()
                self.raise_()
            except RuntimeError:
                logging.warning("RuntimeError in on_finished() of a window")

        Animation(
            self.comm, self.parent(), self.grab(), "wopen",
            {"pos": self.pos(), "size": self.size()},
            lambda: on_finished(self)
        ) 

    def get_resizing_dir(self, x, y) -> str:
        w = self.width()
        h = self.height()
        resizing_dir = ""

        if x <= self.resize_handle_size and\
            y <= self.resize_handle_size:
            resizing_dir = "tl"
        elif x <= self.resize_handle_size and\
            y >= h - self.resize_handle_size:
            resizing_dir = "bl"
        elif x >= w - self.resize_handle_size and\
            y <= self.resize_handle_size:
            resizing_dir = "tr"
        elif x >= w - self.resize_handle_size and\
            y >= h - self.resize_handle_size:
            resizing_dir = "br"
        elif x <= self.resize_handle_size:
            resizing_dir = "l"
        elif x >= w - self.resize_handle_size:
            resizing_dir = "r"
        elif y <= self.resize_handle_size:
            resizing_dir = "t"
        elif y >= h - self.resize_handle_size:
            resizing_dir = "b"
        
        return resizing_dir

    def on_activate(self):
        self.raise_()
        self.comm.request("wm", "change_focus", self.id)
        self.comm.request("panel", "raise")
    
    def mousePressEvent(self, event) -> None:

        if event.button() != Qt.MouseButton.LeftButton:
            return

        if not self.maximized:
            x = event.pos().x()
            y = event.pos().y()
            self.resizing_dir = self.get_resizing_dir(x, y)
            
            if self.resizing_dir and self.resizing_allowed:
                self.resizing = True
                self.resize_start_pos = event.globalPos()
                self.resize_start_size = self.size()

            else:#if event.pos().y() < self.tlayout.sizeHint().height() + 5:
                self.dragging = True
                self.drag_start_pos = event.pos()
    
    def mouseMoveEvent(self, event) -> None:

        if self.resizing_allowed:
            if self.resizing_dir:
                rd = self.resizing_dir
            else:
                rd = self.get_resizing_dir(event.pos().x(), event.pos().y())
            
            if rd != self.prev_cur_rd:
                self.setCursor(self.cur_mapping[rd])
                self.prev_cur_rd = rd
        
        if self.resizing:
            # Calculate new width and height based on mouse movement
            
            new_width = self.width()
            new_height = self.height()
            new_x = self.x()
            new_y = self.y()
            
            if "r" in self.resizing_dir:
                new_width = self.resize_start_size.width() + \
                    (event.globalPos().x() - self.resize_start_pos.x())
            if "b" in self.resizing_dir:
                new_height = self.resize_start_size.height() + \
                    (event.globalPos().y() - self.resize_start_pos.y())
            
            if "l" in self.resizing_dir:
                new_x = event.globalPos().x()
                new_width = self.resize_start_size.width() + \
                    (self.resize_start_pos.x() - new_x)
            if "t" in self.resizing_dir:
                new_y = event.globalPos().y()
                new_height = self.resize_start_size.height() + \
                    (self.resize_start_pos.y() - new_y)
            
            if new_width > self.min_size.width() and \
                new_height > self.min_size.height():
                self.move(new_x, new_y)
                self.resize(new_width, new_height)
                
        elif self.dragging:
            # Calculate the new position based on the mouse movement
            delta = event.pos() - self.drag_start_pos
            new_pos = self.pos() + delta
            final_pos = QPoint()

            sbv = self.comm.request("appletmgr", "is_sidebar_visible")

            if new_pos.y() > 26:
                final_pos.setY(new_pos.y())
            else:
                final_pos.setY(26)
            if sbv:
                mx = self.parent().width() - self.width() - 175
                if new_pos.x() < mx:
                    final_pos.setX(new_pos.x())
                else:
                    final_pos.setX(mx)
            else:
                final_pos.setX(new_pos.x())
                
            self.move(final_pos)
        
    def mouseReleaseEvent(self, event) -> None:
        if self.resizing:
            self.resizing = False
            self.resizing_dir = ""
        elif self.dragging:
            self.dragging = False
        super().mouseReleaseEvent(event)
    
    def resizeEvent(self, event):
        #self.overlay.resize(event.size())

        for i in self.overlays:
            i.resize(self.widget.size())
        
        return super().resizeEvent(event)

    def invoke_materialize(self, kind):

        focus = self.comm.request("wm", "get_focus")

        if focus == self.id:
            return True

        if kind == "click":
            self.comm.request("wm", "change_focus", self.id)
            return True

        return False


class WindowManager:
    def __init__(self, comm):

        self.comm = comm
        self.comm.register("wm", {
            "create_window": self.create_window,
            "close_window": self.close_window,
            "update_window_props": self.update_window_props,
            "change_focus": self.change_focus,
            "get_focus": self.get_focus,
            "set_window_menu": self.set_window_menu,
            "append_window_title": self.append_window_title,
            "spawn_effect": self.spawn_effect,
            "add_window_overlay": self.add_window_overlay,
            "rm_window_overlay": self.rm_window_overlay
        })

        self.windows = []
        self.curid = 0

        self.focus = None

    
    def create_window(self, name: str, widget: QWidget, 
                      icon: QIcon = None, package: str = "internal",
                      size: tuple[int, int] = (400, 400),
                      type: str = "normal") -> tuple:
        "Creates an window"
        
        self.curid += 1

        logging.info(f"Creating a window with id {self.curid}")

        if icon is None:
            icon = self.comm.request("iconmgr", "get", "application-generic")
        else:
            if icon.isNull():
                icon = self.comm.request(
                    "iconmgr", "get", "application-generic"
                )

        props = {
            "title": name,
            "icon": icon,
            "package": package,
            "size": size,
            "type": type
        }
        
        win = Window(self.curid, props, widget, self.comm)

        self.windows.append(win)

        win.on_close.connect(lambda: self.windows.remove(win))

        self.comm.request("panel", "add_btn", self.curid, icon, name, lambda _, i=self.curid: self.on_window_btn_pressed(i))

        self.change_focus(win.id)

        return win.id, win.on_close

    def close_window(self, id: int) -> None:
        "Closes a window"

        logging.info(f"Closing window with id {id}")

        for win in self.windows:
            if win.id == id:
                win.close_window()

    def update_window_props(self, winid: int, props: dict):
        "Update window props"

        for win in self.windows:
            if win.id == winid:
                win.props.update(props)
                win.apply_props()
            
    def change_focus(self, id: int = None) -> None:
        "Change window focus"

        for win in self.windows:
            if win.id == self.focus:
                self.comm.request("panel", "highlight_btn", win.id, False)
        
        if id != None:
            self.focus = id

            for win in self.windows:
                if win.id == id:
                    win.raise_()
                    self.comm.request("panel", "highlight_btn", win.id, True)
                
    def get_focus(self) -> int:
        "Get focused window's ID"

        return self.focus

    def on_window_btn_pressed(self, winid: int):

        for win in self.windows:
            if win.id == winid:
                if win.minimized:
                    win.toggle_minimized()
                elif self.get_focus() == win.id:
                    win.toggle_minimized()
                else:
                    self.change_focus(win.id)
    
    def set_window_menu(self, data: tuple) -> None:

        btn = QToolButton()
        btn.setObjectName("flatbtn")
        btn.setFixedSize(24, 24)
        btn.setIcon(QIcon.fromTheme("application-menu-symbolic"))
        menu = data[1]
        btn.clicked.connect(lambda: menu.exec(btn.mapToGlobal(QPoint(0, btn.height()))))
        
        for win in self.windows:
            if win.id == data[0]:
                if win.tlayout.itemAt(4).widget() != win.iconify_btn:
                    w = win.tlayout.takeAt(4).widget()
                    w.close()
                win.tlayout.insertWidget(4, btn)
    
    def append_window_title(self, id: int, title: str) -> None:

        for win in self.windows:
            if win.id == id:
                if title:
                    win.title.setText(f"{win.name} - {title}")
                else:
                    win.title.setText(win.name)

    def spawn_effect(self, id: int, effect: str) -> None:

        logging.debug(f"Spawning effect {effect} for window {id}")

        for win in self.windows:
            if win.id == id:
                win.effects.effect(effect)

    def add_window_overlay(self, id: int, overlay: QWidget) -> None:

        for win in self.windows:
            if win.id == id:
                overlay.setParent(win.widget)
                overlay.show()
                overlay.move(QPoint(0, 0))
                overlay.resize(win.widget.size())
                win.overlays.append(overlay)

    def rm_window_overlay(self, id: int, overlay: QWidget,
                          close: bool = True) -> None:

        for win in self.windows:
            if win.id == id:
                if overlay in win.overlays:
                    win.overlays.remove(overlay)
                    if close:
                        overlay.close()
                        overlay.deleteLater()
