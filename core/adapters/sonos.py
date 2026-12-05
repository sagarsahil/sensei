"""Sonos speakers over local UPnP (port 1400)."""
import html
import re
import xml.etree.ElementTree as ET
from urllib.parse import urlparse

from ..util import http, soap, strip_ns

KEY = "sonos"
LABEL = "Sonos"

AVT = "urn:schemas-upnp-org:service:AVTransport:1"
RC = "urn:schemas-upnp-org:service:RenderingControl:1"
ZGT = "urn:schemas-upnp-org:service:ZoneGroupTopology:1"


def detect(dev, app):
    st = {s["type"] for s in dev.get("services", [])}
    return 1400 in (dev.get("ports") or []) and ("_sonos._tcp" in st or "sonos" in (
        (dev.get("vendor") or "") + dev.get("classification", {}).get("manufacturer", "")).lower())


def _u(ip, path):
    return f"http://{ip}:1400{path}"


def _avt(ip, action, args=None):
    a = {"InstanceID": 0}
    a.update(args or {})
    return soap(_u(ip, "/MediaRenderer/AVTransport/Control"), AVT, action, a)


def _rc(ip, action, args=None):
    a = {"InstanceID": 0, "Channel": "Master"}
    a.update(args or {})
    return soap(_u(ip, "/MediaRenderer/RenderingControl/Control"), RC, action, a)


def description(ip):
    _, _, body = http(_u(ip, "/xml/device_description.xml"), timeout=3)
    root = ET.fromstring(body.encode())
    out = {}
    for el in root.iter():
        t = strip_ns(el.tag)
        if t in ("roomName", "modelName", "displayVersion", "softwareVersion", "UDN", "serialNum", "hardwareVersion") and t not in out:
            out[t] = (el.text or "").strip()
    out["uuid"] = out.get("UDN", "").replace("uuid:", "")
    return out


def topology(ip):
    res = soap(_u(ip, "/ZoneGroupTopology/Control"), ZGT, "GetZoneGroupState")
    xml = res.get("ZoneGroupState", "")
    root = ET.fromstring(xml.encode())
    groups = []
    for g in root.iter():
        if strip_ns(g.tag) != "ZoneGroup":
            continue
        members = []
        for m in g:
            if strip_ns(m.tag) != "ZoneGroupMember" or m.get("Invisible") == "1":
                continue
            members.append({"uuid": m.get("UUID"), "name": m.get("ZoneName"),
                            "ip": urlparse(m.get("Location", "")).hostname})
        if members:
            groups.append({"id": g.get("ID"), "coordinator": g.get("Coordinator"), "members": members})
    return groups


def _coordinator_ip(ip, uuid, groups=None):
    groups = groups or topology(ip)
    for g in groups:
        if any(m["uuid"] == uuid for m in g["members"]):
            for m in g["members"]:
                if m["uuid"] == g["coordinator"]:
                    return m["ip"], g
    return ip, None


def _track(ip):
    pos = _avt(ip, "GetPositionInfo")
    meta = pos.get("TrackMetaData", "")
    t = {"position": pos.get("RelTime"), "duration": pos.get("TrackDuration"), "uri": pos.get("TrackURI")}
    if meta and meta != "NOT_IMPLEMENTED":
        for tag, key in (("dc:title", "title"), ("dc:creator", "artist"), ("upnp:album", "album"),
                         ("upnp:albumArtURI", "art"), ("r:streamContent", "stream")):
            m = re.search(rf"<{tag}[^>]*>(.*?)</{tag}>", meta, re.S)
            if m:
                t[key] = html.unescape(m.group(1))
        if t.get("art", "").startswith("/"):
            t["art"] = _u(ip, t["art"])
    return t


def info(dev, app):
    ip = dev["ip"]
    d = description(ip)
    groups = topology(ip)
    cip, group = _coordinator_ip(ip, d["uuid"], groups)
    state = _avt(cip, "GetTransportInfo").get("CurrentTransportState")
    vol = int(_rc(ip, "GetVolume").get("CurrentVolume", 0))
    mute = _rc(ip, "GetMute").get("CurrentMute") == "1"
    return {
        "room": d.get("roomName"), "model": d.get("modelName"), "version": d.get("displayVersion"),
        "uuid": d["uuid"], "state": state, "volume": vol, "mute": mute, "track": _track(cip),
        "isCoordinator": group is None or group["coordinator"] == d["uuid"],
        "group": group, "groups": groups,
    }


def action(dev, app, act, p):
    ip = dev["ip"]
    d = description(ip)
    cip, _ = _coordinator_ip(ip, d["uuid"])
    if act == "play":
        _avt(cip, "Play", {"Speed": 1})
    elif act == "pause":
        _avt(cip, "Pause")
    elif act == "stop":
        _avt(cip, "Stop")
    elif act == "next":
        _avt(cip, "Next")
    elif act == "previous":
        _avt(cip, "Previous")
    elif act == "volume":
        v = max(0, min(100, int(p["value"])))
        _rc(ip, "SetVolume", {"DesiredVolume": v})
    elif act == "mute":
        _rc(ip, "SetMute", {"DesiredMute": 1 if p.get("on") else 0})
    elif act == "join":
        _avt(ip, "SetAVTransportURI", {"CurrentURI": f"x-rincon:{p['coordinatorUuid']}", "CurrentURIMetaData": ""})
        app.store.event("action", f"{d.get('roomName')} joined a Sonos group", dev["id"])
    elif act == "leave":
        _avt(ip, "BecomeCoordinatorOfStandaloneGroup")
        app.store.event("action", f"{d.get('roomName')} left its Sonos group", dev["id"])
    elif act == "play_url":
        from .dlna import didl
        url = p["url"]
        _avt(cip, "SetAVTransportURI", {"CurrentURI": url, "CurrentURIMetaData": didl(url, p.get("title") or "Sensei", "audio")})
        _avt(cip, "Play", {"Speed": 1})
        app.store.event("action", f"Playing a URL on {d.get('roomName')}", dev["id"])
    else:
        raise ValueError(f"Unknown action {act}")
    return {"ok": True}
