from fldesktop.include.subsystems import (
    fs3, ui, configmgr, pkgmgr, appserver, extsvinit,
    requestproxy
)


subsystems = {
    "ui": ui,
    "fs3": fs3,
    "cfgmgr": configmgr,
    "pkgmgr": pkgmgr,
    "appserver": appserver,
    "extsvinit": extsvinit,
    "requestproxy": requestproxy
}


init_seq = [
    "extsvinit",
    "requestproxy",

    "extsvinit.udev",
    "extsvinit.weston",

    "ui",
    "ui.desktop",
    "ui.superfx",
    "ui.thememgr",
    "ui.fadeeffect",
    "ui.startupscreen",

    "extsvinit.dbus",
    "extsvinit.networkmanager",
    "extsvinit.pipewire",
    "extsvinit.wireplumber",
    "extsvinit.cups",

    "fs3",
    "pkgmgr",
    "cfgmgr",
    "appserver",

    "ui.localemgr",
    "ui.inputmgr",
    "ui.iconmgr",
    "ui.appletmgr",
    "ui.search",
    "ui.panel",
    "ui.uikit",
    "ui.background",
    "ui.wm",
    "ui.systemsounds",
    "ui.lockscreen"
]


cleanup_seq = list(init_seq)
cleanup_seq.reverse()
