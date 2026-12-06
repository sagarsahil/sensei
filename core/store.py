"""Persistent state (data/state.json) and a small pub/sub bus for live updates."""
import copy
import itertools
import json
import os
import queue
import threading

from .util import DATA_DIR, now

DEFAULT_SETTINGS = {
    "monitoring": True,          # background re-scans
    "scanIntervalMin": 15,       # full scan cadence
    "presenceIntervalSec": 60,   # latency/presence pings
    "quickPorts": True,          # light port fingerprint during scans
    "notifyNewDevices": True,
    "theme": "light",
}

MAX_EVENTS = 1000
MAX_HISTORY = 720  # 12h at 60s


class Bus:
    def __init__(self):
        self._subs = set()
        self._lock = threading.Lock()

    def subscribe(self):
        q = queue.Queue(maxsize=1000)
        with self._lock:
            self._subs.add(q)
        return q

    def unsubscribe(self, q):
        with self._lock:
            self._subs.discard(q)

    def publish(self, kind, data=None):
        with self._lock:
            subs = list(self._subs)
        for q in subs:
            try:
                q.put_nowait((kind, data))
            except queue.Full:
                pass


class Store:
    def __init__(self, bus, path=None, settings_defaults=None, max_events=None, max_history=None):
        self.bus = bus
        self.path = path or os.path.join(DATA_DIR, "state.json")
        self.lock = threading.RLock()
        self._ids = itertools.count(1)
        self.max_events = max_events or MAX_EVENTS
        self.max_history = max_history or MAX_HISTORY
        defaults = dict(DEFAULT_SETTINGS)
        if settings_defaults:
            defaults.update(settings_defaults)
        self.data = {
            "devices": {},
            "events": [],
            "settings": defaults,
            "tokens": {},        # per-device pairing tokens (e.g. Samsung)
            "network": {},
            "router": {},
            "posture": {},
            "lastScan": None,
        }
        self._load()

    def _load(self):
        if not os.path.exists(self.path):
            return
        try:
            with open(self.path) as f:
                saved = json.load(f)
            for k, v in saved.items():
                if k == "settings":
                    self.data["settings"].update(v)
                else:
                    self.data[k] = v
            if self.data["events"]:
                self._ids = itertools.count(max(e.get("id", 0) for e in self.data["events"]) + 1)
        except Exception as e:
            print(f"[store] could not read {self.path}: {e}")

    def save(self):
        with self.lock:
            snapshot = json.dumps(self.data)
            os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w") as f:
            f.write(snapshot)
        os.replace(tmp, self.path)

    # ------------------------------------------------------------- accessors
    @property
    def devices(self):
        return self.data["devices"]

    @property
    def settings(self):
        return self.data["settings"]

    def device(self, dev_id):
        return self.data["devices"].get(dev_id)

    def snapshot(self):
        with self.lock:
            return copy.deepcopy(self.data)

    def event(self, kind, message, device=None, level="info", extra=None):
        ev = {"id": next(self._ids), "ts": now(), "kind": kind, "message": message,
              "device": device, "level": level}
        if extra:
            ev.update(extra)
        with self.lock:
            self.data["events"].append(ev)
            if len(self.data["events"]) > self.max_events:
                del self.data["events"][: len(self.data["events"]) - self.max_events]
        self.bus.publish("event", ev)
        return ev

    def add_sample(self, dev, online, latency):
        h = dev.setdefault("history", [])
        h.append([round(now()), 1 if online else 0, latency])
        if len(h) > self.max_history:
            del h[: len(h) - self.max_history]

    def reset(self):
        """Wipe devices/events/tokens and re-seed settings defaults already on self."""
        with self.lock:
            settings = dict(self.data["settings"])
            self.data = {
                "devices": {},
                "events": [],
                "settings": settings,
                "tokens": {},
                "network": {},
                "router": {},
                "posture": {},
                "lastScan": None,
                "baseline": None,
            }
            self._ids = itertools.count(1)
        self.save()
