"""Generic UPnP/DLNA MediaRenderer: cast a media URL, transport, volume."""
import mimetypes
from xml.sax.saxutils import escape

from ..util import soap

KEY = "dlna"
LABEL = "Media renderer"

AVT = "urn:schemas-upnp-org:service:AVTransport:1"
RC = "urn:schemas-upnp-org:service:RenderingControl:1"


def _services(dev):
    out = {}
    for d in (dev.get("upnp") or {}).get("descriptions", []):
        for s in d.get("services", []):
            if "AVTransport" in s["type"]:
                out.setdefault("avt", s)
            elif "RenderingControl" in s["type"]:
                out.setdefault("rc", s)
    return out


def detect(dev, app):
    # Sonos has its own richer adapter.
    return "avt" in _services(dev) and 1400 not in (dev.get("ports") or [])


def didl(url, title, kind=None):
    mime = mimetypes.guess_type(url.split("?")[0])[0] or ("audio/mpeg" if kind == "audio" else "video/mp4")
    kind = kind or mime.split("/")[0]
    cls = {"audio": "object.item.audioItem.musicTrack", "image": "object.item.imageItem.photo"}.get(
        kind, "object.item.videoItem")
    return ('<DIDL-Lite xmlns="urn:schemas-upnp-org:metadata-1-0/DIDL-Lite/" '
            'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:upnp="urn:schemas-upnp-org:metadata-1-0/upnp/">'
            f'<item id="0" parentID="-1" restricted="1"><dc:title>{escape(title)}</dc:title>'
            f'<upnp:class>{cls}</upnp:class><res protocolInfo="http-get:*:{mime}:*">{escape(url)}</res>'
            '</item></DIDL-Lite>')


def _avt(dev, action, args=None):
    s = _services(dev)["avt"]
    a = {"InstanceID": 0}
    a.update(args or {})
    return soap(s["control"], s["type"], action, a)


def _rc(dev, action, args=None):
    s = _services(dev).get("rc")
    if not s:
        raise RuntimeError("This device does not expose volume control over UPnP.")
    a = {"InstanceID": 0, "Channel": "Master"}
    a.update(args or {})
    return soap(s["control"], s["type"], action, a)


def info(dev, app):
    out = {"hasVolume": "rc" in _services(dev)}
    try:
        t = _avt(dev, "GetTransportInfo")
        out["state"] = t.get("CurrentTransportState")
        pos = _avt(dev, "GetPositionInfo")
        out["position"] = pos.get("RelTime")
        out["duration"] = pos.get("TrackDuration")
        out["uri"] = pos.get("TrackURI")
    except Exception as e:
        out["error"] = str(e)
    if out["hasVolume"]:
        try:
            out["volume"] = int(_rc(dev, "GetVolume").get("CurrentVolume", 0))
            out["mute"] = _rc(dev, "GetMute").get("CurrentMute") == "1"
        except Exception:
            pass
    return out


def action(dev, app, act, p):
    if act == "cast":
        url = p["url"]
        try:
            _avt(dev, "Stop")
        except Exception:
            pass
        _avt(dev, "SetAVTransportURI", {"CurrentURI": url, "CurrentURIMetaData": didl(url, p.get("title") or "Sensei")})
        _avt(dev, "Play", {"Speed": 1})
        app.store.event("action", f"Cast media to {dev.get('name')}", dev["id"])
    elif act == "play":
        _avt(dev, "Play", {"Speed": 1})
    elif act == "pause":
        _avt(dev, "Pause")
    elif act == "stop":
        _avt(dev, "Stop")
    elif act == "seek":
        _avt(dev, "Seek", {"Unit": "REL_TIME", "Target": p["target"]})
    elif act == "volume":
        _rc(dev, "SetVolume", {"DesiredVolume": max(0, min(100, int(p["value"])))})
    elif act == "mute":
        _rc(dev, "SetMute", {"DesiredMute": 1 if p.get("on") else 0})
    else:
        raise ValueError(f"Unknown action {act}")
    return {"ok": True}
