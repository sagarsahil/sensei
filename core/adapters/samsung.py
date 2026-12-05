"""Samsung Tizen Smart TV (2016+): remote keys, apps, browser, text, power."""
import base64
import json
import threading
import time

from ..util import http, http_json
from ..ws import WebSocket, WSClosed

KEY = "samsung"
LABEL = "Samsung TV"
CLIENT_NAME = base64.b64encode(b"Sensei").decode()

KEYS = {
    "power": "KEY_POWER", "volup": "KEY_VOLUP", "voldown": "KEY_VOLDOWN", "mute": "KEY_MUTE",
    "chup": "KEY_CHUP", "chdown": "KEY_CHDOWN", "up": "KEY_UP", "down": "KEY_DOWN", "left": "KEY_LEFT",
    "right": "KEY_RIGHT", "enter": "KEY_ENTER", "back": "KEY_RETURN", "home": "KEY_HOME",
    "source": "KEY_SOURCE", "menu": "KEY_MENU", "info": "KEY_INFO", "guide": "KEY_GUIDE",
    "play": "KEY_PLAY", "pause": "KEY_PAUSE", "stop": "KEY_STOP", "ff": "KEY_FF", "rewind": "KEY_REWIND",
    "hdmi1": "KEY_HDMI1", "hdmi2": "KEY_HDMI2", "hdmi3": "KEY_HDMI3", "hdmi4": "KEY_HDMI4",
    "tv": "KEY_TV", "exit": "KEY_EXIT",
}

# Fallback list if the TV does not report installed apps.
COMMON_APPS = [
    {"appId": "11101200001", "name": "Netflix", "app_type": 2},
    {"appId": "111299001912", "name": "YouTube", "app_type": 2},
    {"appId": "3201512006785", "name": "Prime Video", "app_type": 2},
    {"appId": "3201901017640", "name": "Disney+", "app_type": 2},
    {"appId": "3201601007625", "name": "Hulu", "app_type": 2},
    {"appId": "3201606009684", "name": "Spotify", "app_type": 2},
    {"appId": "3201807016597", "name": "Apple TV", "app_type": 2},
    {"appId": "3201512006963", "name": "Plex", "app_type": 2},
    {"appId": "org.tizen.browser", "name": "Internet", "app_type": 4},
]

_sessions = {}
_lock = threading.Lock()


def detect(dev, app):
    st = {s["type"] for s in dev.get("services", [])}
    return "_samsungmsf._tcp" in st or (8001 in (dev.get("ports") or []) and
                                         "samsung" in (dev.get("classification", {}).get("manufacturer", "") + (dev.get("vendor") or "")).lower())


def _rest_info(ip):
    return http_json(f"http://{ip}:8001/api/v2/", timeout=3)


class _Session:
    def __init__(self, ip, token):
        self.ip, self.token, self.ws = ip, token, None
        self.lock = threading.Lock()

    def connect(self, wait=30):
        url = (f"wss://{self.ip}:8002/api/v2/channels/samsung.remote.control?name={CLIENT_NAME}"
               + (f"&token={self.token}" if self.token else ""))
        ws = WebSocket(url, timeout=6)
        deadline = time.time() + wait
        while time.time() < deadline:
            try:
                msg = json.loads(ws.recv(timeout=max(0.5, deadline - time.time())))
            except Exception as e:
                ws.close()
                raise RuntimeError("No answer from the TV. If a pop-up is showing, press Allow and try again.") from e
            ev = msg.get("event")
            if ev == "ms.channel.connect":
                tok = (msg.get("data") or {}).get("token")
                if tok:
                    self.token = tok
                self.ws = ws
                return self.token
            if ev in ("ms.channel.unauthorized", "ms.channel.timeOut"):
                ws.close()
                raise RuntimeError("The TV refused the connection. Press Allow on the TV pop-up, or allow "
                                   "Sensei under Settings → General → External Device Manager → Device Connection Manager.")
        ws.close()
        raise RuntimeError("Timed out waiting for the TV. Press Allow on the TV pop-up.")

    def send(self, payload, retry=True):
        with self.lock:
            try:
                if not self.ws:
                    self.connect()
                self.ws.send(json.dumps(payload))
            except (WSClosed, OSError):
                self.ws = None
                if not retry:
                    raise
                self.connect()
                self.ws.send(json.dumps(payload))

    def request(self, payload, event, timeout=6):
        """Send and wait for a matching event."""
        with self.lock:
            if not self.ws:
                self.connect()
            self.ws.send(json.dumps(payload))
            deadline = time.time() + timeout
            while time.time() < deadline:
                msg = json.loads(self.ws.recv(timeout=max(0.5, deadline - time.time())))
                if msg.get("event") == event:
                    return msg.get("data")
        raise RuntimeError("The TV did not answer in time.")


def _session(dev, app):
    with _lock:
        s = _sessions.get(dev["id"])
        tok = app.store.data["tokens"].get(dev["id"])
        if not s or s.ip != dev["ip"]:
            s = _sessions[dev["id"]] = _Session(dev["ip"], tok)
        return s


def _save_token(dev, app, token):
    if token and app.store.data["tokens"].get(dev["id"]) != token:
        app.store.data["tokens"][dev["id"]] = token
        app.store.save()


def info(dev, app):
    out = {"paired": bool(app.store.data["tokens"].get(dev["id"])), "keys": list(KEYS)}
    try:
        d = _rest_info(dev["ip"])
        dd = d.get("device", {})
        out.update(online=True, name=dd.get("name"), model=dd.get("modelName"), os=dd.get("OS"),
                   resolution=dd.get("resolution"), network=dd.get("networkType"), wifiMac=dd.get("wifiMac"),
                   powerState=dd.get("PowerState", "on"), tokenAuth=dd.get("TokenAuthSupport") == "true",
                   frameTV=dd.get("FrameTVSupport") == "true", apiVersion=d.get("version"))
    except Exception:
        out.update(online=False, powerState="off or standby")
    out["apps"] = app.cache.get(f"samsung-apps-{dev['id']}") or []
    return out


def action(dev, app, act, p):
    s = _session(dev, app)
    if act == "pair":
        s.ws = None
        s.token = None
        tok = s.connect(wait=45)
        _save_token(dev, app, tok)
        app.store.event("action", f"Paired with {dev.get('name')}", dev["id"])
        return {"ok": True, "paired": True}
    if act == "unpair":
        app.store.data["tokens"].pop(dev["id"], None)
        app.store.save()
        _sessions.pop(dev["id"], None)
        return {"ok": True}
    if act == "power_on":
        mac = p.get("mac") or dev.get("samsungInfo", {}).get("wifiMac") or dev.get("mac")
        app.tools.wol(mac)
        return {"ok": True, "note": "Wake-on-LAN sent. Over Wi-Fi this only works if the TV's network standby is on."}
    if act == "key":
        k = KEYS.get(p.get("key"), p.get("key"))
        if not str(k).startswith("KEY_"):
            raise ValueError("Unknown key")
        s.send({"method": "ms.remote.control", "params": {
            "Cmd": "Click", "DataOfCmd": k, "Option": "false", "TypeOfRemote": "SendRemoteKey"}})
        _save_token(dev, app, s.token)
        return {"ok": True}
    if act == "text":
        txt = base64.b64encode(p.get("text", "").encode()).decode()
        s.send({"method": "ms.remote.control", "params": {
            "Cmd": txt, "DataOfCmd": "base64", "TypeOfRemote": "SendInputString"}})
        return {"ok": True, "note": "Text is only accepted while an on-screen keyboard is open."}
    if act == "apps":
        try:
            data = s.request({"method": "ms.channel.emit", "params": {
                "event": "ed.installedApp.get", "to": "host"}}, "ed.installedApp.get")
            apps = (data or {}).get("data") or []
        except Exception:
            apps = []
        apps = apps or COMMON_APPS
        _save_token(dev, app, s.token)
        app.cache[f"samsung-apps-{dev['id']}"] = apps
        return {"ok": True, "apps": apps}
    if act == "launch":
        app_id = p["appId"]
        app_type = int(p.get("appType", 2))
        s.send({"method": "ms.channel.emit", "params": {
            "event": "ed.apps.launch", "to": "host",
            "data": {"appId": app_id, "action_type": "NATIVE_LAUNCH" if app_type == 4 else "DEEP_LINK",
                     **({"metaTag": p["metaTag"]} if p.get("metaTag") else {})}}})
        app.store.event("action", f"Launched {p.get('name', app_id)} on {dev.get('name')}", dev["id"])
        return {"ok": True}
    if act == "open_url":
        url = p["url"]
        s.send({"method": "ms.channel.emit", "params": {
            "event": "ed.apps.launch", "to": "host",
            "data": {"appId": "org.tizen.browser", "action_type": "NATIVE_LAUNCH", "metaTag": url}}})
        return {"ok": True}
    if act == "app_status":
        try:
            return {"ok": True, "status": http_json(f"http://{dev['ip']}:8001/api/v2/applications/{p['appId']}", timeout=3)}
        except Exception as e:
            return {"ok": False, "error": str(e)}
    raise ValueError(f"Unknown action {act}")
