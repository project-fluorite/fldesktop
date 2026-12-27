from fldesktop.include.subsystems.ui.appletmgr.std_applets import (
    calendar, battery, ime, network, power, volume, apps
)


APPLETS = [
    volume.Volume,
    network.Network,
    calendar.Calendar,
    apps.Apps,
    ime.InputMethod,
    power.Power
]
