"""Security posture of the Mac running Sensei (read-only; changes need admin)."""
import re

from ..discovery import port_name
from ..util import now, run

KEY = "thismac"
LABEL = "This Mac"
FW = "/usr/libexec/ApplicationFirewall/socketfilterfw"


def detect(dev, app):
    return bool(dev.get("isSelf"))


def listening():
    out = []
    seen = set()
    for line in run(["lsof", "-nP", "-iTCP", "-sTCP:LISTEN"], timeout=10).splitlines()[1:]:
        f = line.split()
        if len(f) < 9:
            continue
        proc, pid, addr = f[0], f[1], f[8]
        m = re.match(r"(.*):(\d+)$", addr)
        if not m:
            continue
        host, port = m.group(1), int(m.group(2))
        exposed = host not in ("127.0.0.1", "[::1]", "localhost")
        key = (proc, port, exposed)
        if key in seen:
            continue
        seen.add(key)
        out.append({"process": proc.replace("\\x20", " "), "pid": int(pid), "port": port, "address": host,
                    "exposed": exposed, "service": port_name(port)})
    return sorted(out, key=lambda x: (not x["exposed"], x["port"]))


def posture():
    fw = run([FW, "--getglobalstate"])
    stealth = run([FW, "--getstealthmode"])
    sip = run(["csrutil", "status"])
    gk = run(["spctl", "--status"])
    fv = run(["fdesetup", "status"])
    return {
        "updated": now(),
        "firewall": "enabled" in fw.lower() or "state = 1" in fw.lower() or "state = 2" in fw.lower(),
        "stealth": "enabled" in stealth.lower() or "on" in stealth.lower().split(),
        "sip": "enabled" in sip.lower(),
        "gatekeeper": "enabled" in gk.lower(),
        "filevault": "on" in fv.lower() and "off" not in fv.lower(),
        "listening": listening(),
    }


def info(dev, app):
    p = posture()
    app.store.data["posture"] = p
    return p


def action(dev, app, act, p):
    raise ValueError("Changes to this Mac need your admin password. Copy the suggested command into Terminal instead.")
