"""Roku External Control Protocol (port 8060)."""
import re
import urllib.parse

from ..util import http

KEY = "roku"
LABEL = "Roku"
KEYS = ["Home", "Back", "Up", "Down", "Left", "Right", "Select", "Play", "Rev", "Fwd", "InstantReplay",
        "Info", "VolumeUp", "VolumeDown", "VolumeMute", "PowerOff", "PowerOn"]


def detect(dev, app):
    st = {s["type"] for s in dev.get("services", [])}
    return 8060 in (dev.get("ports") or []) and ("_roku-rcp._tcp" in st or "roku" in
                                                  dev.get("classification", {}).get("manufacturer", "").lower())


def info(dev, app):
    _, _, body = http(f"http://{dev['ip']}:8060/query/device-info", timeout=3)
    g = lambda t: (re.search(rf"<{t}>(.*?)</{t}>", body) or [None, None])[1]
    _, _, apps = http(f"http://{dev['ip']}:8060/query/apps", timeout=3)
    return {"name": g("user-device-name"), "model": g("model-name"), "power": g("power-mode"),
            "software": g("software-version"),
            "apps": [{"id": i, "name": n} for i, n in re.findall(r'<app id="(\d+)"[^>]*>(.*?)</app>', apps)],
            "keys": KEYS}


def action(dev, app, act, p):
    base = f"http://{dev['ip']}:8060"
    if act == "key":
        if p["key"] not in KEYS:
            raise ValueError("Unknown key")
        http(f"{base}/keypress/{p['key']}", b"", method="POST", timeout=3)
    elif act == "launch":
        http(f"{base}/launch/{urllib.parse.quote(str(p['appId']))}", b"", method="POST", timeout=3)
    else:
        raise ValueError(f"Unknown action {act}")
    return {"ok": True}
