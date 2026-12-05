"""Device adapters. Each module exposes KEY, LABEL, detect(dev, app), info(dev, app), action(dev, app, act, params).

New adapters are welcome — see CONTRIBUTING.md, then import the module here and append it to ALL.
"""
from . import airplay, chromecast, dlna, kasa, printer, roku, router, samsung, sonos, thismac
from ..config import adapter_enabled

ALL = [samsung, sonos, airplay, dlna, roku, chromecast, printer, router, kasa, thismac]
BY_KEY = {a.KEY: a for a in ALL}


def detect_all(dev, app):
    cfg = getattr(app, "config", None) or {}
    out = []
    for a in ALL:
        if not adapter_enabled(cfg, a.KEY):
            continue
        try:
            if a.detect(dev, app):
                out.append(a.KEY)
        except Exception:
            pass
    return out
