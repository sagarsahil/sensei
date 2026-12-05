"""Google Cast devices: read-only details (control needs Google's Cast protocol)."""
KEY = "chromecast"
LABEL = "Google Cast"


def _svc(dev):
    for s in dev.get("services", []):
        if s["type"] == "_googlecast._tcp":
            return s
    return None


def detect(dev, app):
    return bool(_svc(dev))


def info(dev, app):
    t = (_svc(dev) or {}).get("txt", {})
    return {"name": t.get("fn"), "model": t.get("md"), "id": t.get("id"), "status": t.get("rs") or "Idle",
            "note": "Casting to this device is done from apps that support Google Cast."}


def action(dev, app, act, p):
    raise ValueError("No local actions for Google Cast devices.")
