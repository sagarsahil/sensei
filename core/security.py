"""Security findings and score."""
from .util import now

RISKY_PORTS = {
    23: ("high", "Telnet is open", "Telnet sends everything, including passwords, unencrypted and is a top target for IoT malware.",
         "Turn off Telnet in the device's settings, or replace/update the device."),
    2323: ("high", "Telnet (alt port) is open", "Often used by IoT malware such as Mirai.", "Update the firmware or isolate the device."),
    3389: ("high", "Remote Desktop is reachable", "RDP is frequently brute-forced and has had serious vulnerabilities.",
           "Turn off Remote Desktop unless you use it; prefer a VPN such as Tailscale."),
    3306: ("high", "MySQL database is reachable from the network", "Databases should only listen on localhost.",
           "Bind it to 127.0.0.1 (for Docker: publish as 127.0.0.1:3306:3306)."),
    5432: ("high", "PostgreSQL database is reachable from the network", "Anyone on your Wi-Fi can try to log in to it.",
           "Bind it to 127.0.0.1 (for Docker: publish as 127.0.0.1:5432:5432)."),
    6379: ("high", "Redis is reachable from the network", "Redis often has no password and can be abused to run code.",
           "Bind Redis to 127.0.0.1 and set a password."),
    27017: ("high", "MongoDB is reachable from the network", "Exposed MongoDB instances are routinely wiped or ransomed.",
            "Bind to 127.0.0.1 and enable authentication."),
    9200: ("high", "Elasticsearch is reachable", "Usually has no authentication.", "Bind to localhost or enable security."),
    11211: ("medium", "Memcached is reachable", "No authentication.", "Bind to localhost."),
    5555: ("high", "Android debug bridge (ADB) is open", "Gives full control of the device to anyone on the network.",
           "Turn off network debugging in Developer options."),
    21: ("medium", "FTP is open", "FTP sends passwords unencrypted.", "Disable FTP or switch to SFTP."),
    5900: ("medium", "VNC screen sharing is open", "VNC passwords are weak by design.", "Turn off screen sharing when not needed."),
    445: ("low", "Windows file sharing (SMB) is open", "Normal for computers that share folders; a risk on anything else.",
          "Turn off file sharing if you don't use it."),
    1883: ("medium", "MQTT broker without TLS", "Smart-home messages can be read or injected.", "Require a password and TLS."),
    7547: ("medium", "ISP remote management (TR-069) is open", "Used by your ISP to manage the router; has been exploited before.",
           "Usually fine on an ISP router; keep firmware updated."),
}

SEVERITY_WEIGHT = {"high": 15, "medium": 7, "low": 2, "info": 0}


def _f(fid, severity, title, detail, fix, device=None, action=None, category="device"):
    return {"id": fid, "severity": severity, "title": title, "detail": detail, "fix": fix,
            "device": device, "action": action, "category": category}


def compute(store, network):
    findings = []
    devices = store.devices
    gateway = network.get("gateway")

    for d in devices.values():
        if not d.get("online"):
            continue
        for p in d.get("ports") or []:
            if p in RISKY_PORTS:
                sev, title, detail, fix = RISKY_PORTS[p]
                if p == 445 and d.get("type") != "computer":
                    sev = "medium"
                findings.append(_f(f"port-{d['id']}-{p}", sev, f"{title} on {d['name']}",
                                   f"Port {p} is open on {d['name']} ({d['ip']}). {detail}", fix, d["id"]))
        if d.get("type") != "router" and 22 in (d.get("ports") or []) and d.get("type") in ("camera", "smarthome", "plug", "tv", "printer"):
            findings.append(_f(f"ssh-{d['id']}", "medium", f"SSH open on a {d['type']} ({d['name']})",
                               "Smart devices rarely need SSH; it can mean debug firmware or compromise.",
                               "Check the device's firmware and settings.", d["id"]))
        first = d.get("firstSeen") or 0
        if now() - first < 86400 and not d.get("acknowledged") and store.data.get("lastScan") and first > (store.data.get("baseline") or 0):
            findings.append(_f(f"new-{d['id']}", "low", f"New device: {d['name']}",
                               f"{d['name']} ({d['ip']}, {d.get('vendor') or 'unknown maker'}) joined in the last 24 hours.",
                               "If you don't recognise it, change your Wi-Fi password.", d["id"],
                               {"kind": "ack", "label": "Mark as known"}, "inventory"))
        if d.get("type") == "unknown" and not d.get("acknowledged"):
            findings.append(_f(f"unknown-{d['id']}", "info", f"Unidentified device at {d['ip']}",
                               "Sensei couldn't work out what this is" + (f" (maker: {d['vendor']})." if d.get("vendor") else "."),
                               "Open it to run a deep port scan, then name it or mark it as known.", d["id"],
                               {"kind": "ack", "label": "Mark as known"}, "inventory"))

    # Router port forwards
    for m in (store.data.get("router") or {}).get("mappings", []):
        target = next((x for x in devices.values() if x.get("ip") == m["internalClient"]), None)
        tname = target["name"] if target else m["internalClient"]
        tailscale = m["externalPort"] == 41641 and m["protocol"] == "UDP"
        findings.append(_f(
            f"upnp-{m['protocol']}-{m['externalPort']}", "low" if tailscale else "medium",
            f"Router forwards {m['protocol']} {m['externalPort']} to {tname}",
            ("This is Tailscale's default port, opened automatically for direct VPN connections. Expected if Tailscale is in use. "
             if tailscale else "A device opened this port to the internet through UPnP. ")
            + f"Description: “{m.get('description') or 'none'}”.",
            "Remove it if you don't recognise it. Consider turning off UPnP in the router if you don't need it.",
            target["id"] if target else None,
            {"kind": "adapter", "device": next((x["id"] for x in devices.values() if x.get("ip") == gateway), None),
             "adapter": "router", "action": "delete_mapping", "label": "Remove forward",
             "params": {"protocol": m["protocol"], "externalPort": m["externalPort"]}, "danger": True},
            "router"))

    # DNS
    host_label = network.get("hostLabel") or (store.data.get("posture") or {}).get("label") or "This computer"
    dns = network.get("dns") or []
    odd = [s for s in dns if s != gateway and not s.startswith(("fe80", "192.168.", "10.", "172."))]
    if odd:
        known = {"1.1.1.1": "Cloudflare", "1.0.0.1": "Cloudflare", "8.8.8.8": "Google", "8.8.4.4": "Google",
                 "9.9.9.9": "Quad9", "208.67.222.222": "OpenDNS", "100.100.100.100": "Tailscale"}
        unknown = [s for s in odd if s not in known]
        if unknown:
            findings.append(_f("dns-unknown", "high", "DNS goes to an unrecognised server",
                               f"{host_label} resolves names through {', '.join(unknown)}. DNS hijacking is a common malware trick.",
                               "Check this computer's DNS settings, and the router's DNS settings.", category="network"))
        else:
            findings.append(_f("dns-public", "info", "Custom DNS in use",
                               "DNS goes to " + ", ".join(f"{s} ({known[s]})" for s in odd) + ".", "No action needed.", category="network"))

    # Host running Sensei
    p = store.data.get("posture") or {}
    self_dev = next((x for x in devices.values() if x.get("isSelf")), None)
    sid = self_dev["id"] if self_dev else None
    host_label = p.get("label") or host_label
    plat = p.get("platform") or network.get("platform") or ""
    if p:
        if p.get("firewall") is False:
            findings.append(_f("host-firewall", "medium", f"{host_label}'s firewall is off",
                               f"Any service on {host_label} that listens on all interfaces is reachable by every device on your Wi-Fi.",
                               p.get("fixFirewall") or "Turn on the system firewall.", sid, category="host"))
        # macOS-only integrity checks
        if plat == "darwin":
            if p.get("filevault") is False:
                findings.append(_f("mac-filevault", "medium", "FileVault disk encryption is off",
                                   "If this Mac is lost or stolen, its data can be read.",
                                   "System Settings → Privacy & Security → FileVault.", sid, category="host"))
            if p.get("sip") is False:
                findings.append(_f("mac-sip", "high", "System Integrity Protection is disabled",
                                   "SIP protects macOS system files from tampering.",
                                   "Re-enable from Recovery: csrutil enable", sid, category="host"))
            if p.get("gatekeeper") is False:
                findings.append(_f("mac-gatekeeper", "medium", "Gatekeeper is disabled",
                                   "Unsigned apps can run without warning.",
                                   "sudo spctl --master-enable", sid, category="host"))
        for l in p.get("listening", []):
            if l["exposed"] and l["port"] in RISKY_PORTS and RISKY_PORTS[l["port"]][0] == "high":
                pass  # already reported via port scan of this host
            elif l["exposed"] and l["process"].lower().startswith(("node", "python", "python3", "com.docke", "java", "ruby")):
                findings.append(_f(f"host-listen-{l['port']}", "low",
                                   f"{l['process']} on port {l['port']} is open to the network",
                                   f"Development servers usually only need to be reachable from {host_label}.",
                                   f"Start it bound to 127.0.0.1 (port {l['port']}).", sid, category="host"))

    order = {"high": 0, "medium": 1, "low": 2, "info": 3}
    findings.sort(key=lambda f: (order[f["severity"]], f["title"]))
    score = max(0, 100 - sum(SEVERITY_WEIGHT[f["severity"]] for f in findings))
    grade = "A" if score >= 90 else "B" if score >= 75 else "C" if score >= 60 else "D" if score >= 40 else "F"
    return findings, score, grade
