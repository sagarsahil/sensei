"""AirPlay 1 video/photo receivers (Apple TV 2nd/3rd gen and compatible)."""
import http.client
import plistlib
import threading
import uuid

KEY = "airplay"
LABEL = "AirPlay"

_sessions = {}
_lock = threading.Lock()


def _airplay_svc(dev):
    for s in dev.get("services", []):
        if s["type"] == "_airplay._tcp":
            return s
    return None


def detect(dev, app):
    s = _airplay_svc(dev)
    if not s or dev.get("isSelf"):
        return False
    model = str(s.get("txt", {}).get("model", "")).lower()
    # Sonos and TVs also advertise AirPlay (audio / AirPlay 2) but don't speak the AirPlay 1 video API.
    return model.startswith("appletv")


class _Session:
    def __init__(self, ip, port):
        self.ip, self.port = ip, port
        self.sid = str(uuid.uuid4()).upper()
        self.conn = None
        self.lock = threading.Lock()

    def req(self, method, path, body=None, headers=None):
        h = {"User-Agent": "MediaControl/1.0", "X-Apple-Session-ID": self.sid}
        h.update(headers or {})
        with self.lock:
            for attempt in (1, 2):
                try:
                    if self.conn is None:
                        self.conn = http.client.HTTPConnection(self.ip, self.port, timeout=10)
                    self.conn.request(method, path, body=body, headers=h)
                    r = self.conn.getresponse()
                    data = r.read()
                    break
                except (OSError, http.client.HTTPException):
                    # Stale keep-alive connection: reconnect once.
                    self.conn = None
                    if attempt == 2:
                        raise
            if r.status in (401, 403):
                raise RuntimeError("The Apple TV requires a password or on-screen code for AirPlay. "
                                   "Turn that off in Settings → AirPlay → Security on the Apple TV.")
            if r.status >= 400:
                raise RuntimeError(f"Apple TV answered HTTP {r.status} for {path}")
            return data


def _session(dev):
    s = _airplay_svc(dev)
    port = s.get("port", 7000) if s else 7000
    with _lock:
        sess = _sessions.get(dev["id"])
        if not sess or sess.ip != dev["ip"]:
            sess = _sessions[dev["id"]] = _Session(dev["ip"], port)
        return sess


def _plist(data):
    try:
        return plistlib.loads(data)
    except Exception:
        return {}


def info(dev, app):
    s = _session(dev)
    server = _plist(s.req("GET", "/server-info"))
    pb = _plist(s.req("GET", "/playback-info"))
    out = {
        "model": server.get("model"), "os": server.get("osBuildVersion"), "deviceId": server.get("deviceid"),
        "protocol": server.get("protovers"), "readyToPlay": pb.get("readyToPlay", False),
        "rate": pb.get("rate", 0), "position": pb.get("position", 0), "duration": pb.get("duration", 0),
        "playing": bool(pb.get("duration")),
    }
    return out


def action(dev, app, act, p):
    s = _session(dev)
    if act == "play_url":
        url = p["url"]
        body = f"Content-Location: {url}\nStart-Position: {float(p.get('start', 0))}\n".encode()
        s.req("POST", "/play", body, {"Content-Type": "text/parameters"})
        app.store.event("action", f"Started AirPlay video on {dev.get('name')}", dev["id"])
    elif act == "play_file":
        url = app.media.share(p["path"])
        body = f"Content-Location: {url}\nStart-Position: 0\n".encode()
        s.req("POST", "/play", body, {"Content-Type": "text/parameters"})
        app.store.event("action", f"Sent a local video to {dev.get('name')}", dev["id"])
        return {"ok": True, "url": url}
    elif act == "photo":
        data = p["_body"]
        s.req("PUT", "/photo", data, {"Content-Type": "image/jpeg", "X-Apple-Transition": "Dissolve"})
        app.store.event("action", f"Showed a photo on {dev.get('name')}", dev["id"])
    elif act == "pause":
        s.req("POST", "/rate?value=0.000000")
    elif act == "resume":
        s.req("POST", "/rate?value=1.000000")
    elif act == "stop":
        s.req("POST", "/stop")
    elif act == "seek":
        s.req("POST", f"/scrub?position={float(p['position'])}")
    else:
        raise ValueError(f"Unknown action {act}")
    return {"ok": True}
