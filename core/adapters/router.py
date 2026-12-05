"""Router via UPnP IGD: public IP, uptime, port forwards (list + delete)."""
from ..util import now, soap

KEY = "router"
LABEL = "Router"


def _wan_services(dev):
    seen, out = set(), []
    for d in (dev.get("upnp") or {}).get("descriptions", []):
        for s in d.get("services", []):
            if ("WANIPConnection" in s["type"] or "WANPPPConnection" in s["type"]) and s["control"] not in seen:
                seen.add(s["control"])
                out.append(s)
    return out


def detect(dev, app):
    return dev.get("ip") == app.network.get("gateway")


def mappings(dev):
    out = []
    for s in _wan_services(dev):
        for i in range(256):
            try:
                r = soap(s["control"], s["type"], "GetGenericPortMappingEntry", {"NewPortMappingIndex": i}, timeout=4)
            except Exception:
                break
            out.append({
                "protocol": r.get("NewProtocol"), "externalPort": int(r.get("NewExternalPort") or 0),
                "internalClient": r.get("NewInternalClient"), "internalPort": int(r.get("NewInternalPort") or 0),
                "description": r.get("NewPortMappingDescription"), "enabled": r.get("NewEnabled") != "0",
                "remoteHost": r.get("NewRemoteHost") or "", "lease": int(r.get("NewLeaseDuration") or 0),
                "control": s["control"], "service": s["type"],
            })
    return out


def refresh(dev, app):
    """Called after each scan so the security engine has current port forwards."""
    data = {"updated": now(), "upnp": bool(_wan_services(dev))}
    for s in _wan_services(dev):
        try:
            data["externalIp"] = soap(s["control"], s["type"], "GetExternalIPAddress", timeout=4).get("NewExternalIPAddress")
            st = soap(s["control"], s["type"], "GetStatusInfo", timeout=4)
            data["status"] = st.get("NewConnectionStatus")
            data["uptime"] = int(st.get("NewUptime") or 0)
            break
        except Exception:
            continue
    data["mappings"] = mappings(dev) if data["upnp"] else []
    app.store.data["router"] = data
    return data


def info(dev, app):
    data = refresh(dev, app)
    admin = None
    for d in (dev.get("upnp") or {}).get("descriptions", []):
        if d.get("presentationURL"):
            admin = d["presentationURL"]
    data["adminUrl"] = admin or f"http://{dev['ip']}/"
    data["mappings"] = [{k: v for k, v in m.items() if k not in ("control", "service")} for m in data["mappings"]]
    return data


def action(dev, app, act, p):
    if act == "delete_mapping":
        for m in mappings(dev):
            if m["protocol"] == p["protocol"] and m["externalPort"] == int(p["externalPort"]):
                soap(m["control"], m["service"], "DeletePortMapping", {
                    "NewRemoteHost": m["remoteHost"], "NewExternalPort": m["externalPort"], "NewProtocol": m["protocol"]})
                app.store.event("action", f"Removed router port forward {m['protocol']} {m['externalPort']} → "
                                          f"{m['internalClient']}:{m['internalPort']}", dev["id"], "warn")
                refresh(dev, app)
                app.recompute_findings()
                return {"ok": True}
        raise RuntimeError("That port forward no longer exists.")
    raise ValueError(f"Unknown action {act}")
