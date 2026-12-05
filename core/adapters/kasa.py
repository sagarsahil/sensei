"""TP-Link Kasa smart plugs/switches (legacy local protocol on TCP 9999)."""
import json
import socket
import struct

KEY = "kasa"
LABEL = "Smart plug"


def _enc(s):
    key, out = 171, bytearray()
    for c in s.encode():
        key ^= c
        out.append(key)
    return struct.pack(">I", len(out)) + bytes(out)


def _dec(b):
    key, out = 171, bytearray()
    for c in b:
        out.append(key ^ c)
        key = c
    return out.decode("utf-8", "replace")


def query(ip, cmd, timeout=3):
    with socket.create_connection((ip, 9999), timeout=timeout) as s:
        s.settimeout(timeout)
        s.sendall(_enc(json.dumps(cmd)))
        head = b""
        while len(head) < 4:
            chunk = s.recv(4 - len(head))
            if not chunk:
                raise RuntimeError("Plug closed the connection (newer firmware may block local control).")
            head += chunk
        n = struct.unpack(">I", head)[0]
        data = b""
        while len(data) < n:
            chunk = s.recv(n - len(data))
            if not chunk:
                break
            data += chunk
    return json.loads(_dec(data))


def sysinfo(ip):
    return query(ip, {"system": {"get_sysinfo": {}}})["system"]["get_sysinfo"]


def detect(dev, app):
    return 9999 in (dev.get("ports") or [])


def info(dev, app):
    si = sysinfo(dev["ip"])
    return {"alias": si.get("alias"), "model": si.get("model"), "on": si.get("relay_state") == 1,
            "onTime": si.get("on_time"), "ledOn": si.get("led_off") == 0, "rssi": si.get("rssi"),
            "firmware": si.get("sw_ver"), "hardware": si.get("hw_ver"), "mac": si.get("mac")}


def action(dev, app, act, p):
    ip = dev["ip"]
    if act == "power":
        on = bool(p.get("on"))
        query(ip, {"system": {"set_relay_state": {"state": 1 if on else 0}}})
        app.store.event("action", f"Turned {dev.get('name')} {'on' if on else 'off'}", dev["id"])
    elif act == "led":
        query(ip, {"system": {"set_led_off": {"off": 0 if p.get("on") else 1}}})
    elif act == "reboot":
        query(ip, {"system": {"reboot": {"delay": 1}}})
        app.store.event("action", f"Rebooted {dev.get('name')}", dev["id"], "warn")
    else:
        raise ValueError(f"Unknown action {act}")
    return {"ok": True}
