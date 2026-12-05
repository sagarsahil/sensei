"""Security posture of the machine running Sensei (read-only; changes need admin)."""
from .. import platform as osplat

KEY = "thismac"
LABEL = "This computer"  # overridden at runtime via host_label()


def detect(dev, app):
    return bool(dev.get("isSelf"))


def posture():
    return osplat.host_posture()


def info(dev, app):
    p = posture()
    app.store.data["posture"] = p
    return p


def action(dev, app, act, p):
    label = (app.store.data.get("posture") or {}).get("label") or osplat.host_label()
    raise ValueError(
        f"Changes to {label} need your admin password. "
        "Copy the suggested command into a terminal instead."
    )
