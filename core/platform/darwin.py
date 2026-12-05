"""macOS network discovery and host posture."""
import re
import shutil

from ..util import now, pmap, run, run_for
from . import common

NAME = "darwin"
HOST_LABEL = "This Mac"


def open_browser(url):
    run(["open", url], timeout=5)


def network_info(iface=None, cidr_override=None, max_subnet_hosts=1024):
    route = run(["route", "-n", "get", "default"])
    gw = re.search(r"gateway: (\S+)", route)
    detected = re.search(r"interface: (\S+)", route)
    iface = iface or (detected.group(1) if detected else "en0")
    ip = run(["ipconfig", "getifaddr", iface]).strip()
    mask = run(["ipconfig", "getoption", iface, "subnet_mask"]).strip() or "255.255.255.0"
    ifc = run(["ifconfig", iface])
    mac = re.search(r"ether ([0-9a-f:]{17})", ifc)
    ssid = ""
    out = run(["ipconfig", "getsummary", iface], timeout=5)
    m = re.search(r"\bSSID : (.+)", out)
    if m:
        ssid = m.group(1).strip()
    dns = sorted(set(re.findall(r"nameserver\[\d+\] : (\S+)", run(["scutil", "--dns"]))))
    return common.finalize_network(
        ip=ip, mask=mask, iface=iface,
        gateway=gw.group(1) if gw else None,
        mac=mac.group(1) if mac else None,
        dns=dns, ssid=ssid,
        computer_name=run(["scutil", "--get", "ComputerName"]).strip(),
        cidr_override=cidr_override, max_subnet_hosts=max_subnet_hosts,
    )


def ping(ip, timeout_ms=800):
    out = run(["ping", "-c", "1", "-W", str(timeout_ms), "-n", ip], timeout=3)
    times = common.parse_ping_times(out)
    return round(times[0], 1) if times else None


def ping_stats(ip, count=5):
    out = run(["ping", "-c", str(count), "-i", "0.3", "-W", "1000", "-n", ip], timeout=count * 2 + 5)
    times = common.parse_ping_times(out)
    loss = re.search(r"([\d.]+)% packet loss", out)
    return {
        "sent": count, "received": len(times),
        "loss": float(loss.group(1)) if loss else 100.0,
        "min": min(times) if times else None,
        "avg": round(sum(times) / len(times), 1) if times else None,
        "max": max(times) if times else None, "samples": times,
    }


def traceroute(ip):
    out = run(["traceroute", "-n", "-w", "1", "-q", "1", "-m", "20", ip], timeout=60)
    hops = []
    for line in out.splitlines()[1:]:
        m = re.match(r"\s*(\d+)\s+(\S+)(?:\s+([\d.]+) ms)?", line)
        if m:
            hops.append({"hop": int(m.group(1)), "ip": None if m.group(2) == "*" else m.group(2),
                         "ms": float(m.group(3)) if m.group(3) else None})
    return hops


def arp_table():
    entries = {}
    for line in run(["arp", "-an"]).splitlines():
        m = re.match(r"\? \((\d+\.\d+\.\d+\.\d+)\) at ([0-9a-f:]+) on (\S+)(.*)", line)
        if not m:
            continue
        mac = m.group(2)
        if common.skip_arp_mac(mac):
            continue
        ip = m.group(1)
        if common.skip_arp_ip(ip):
            continue
        from ..util import norm_mac
        entries[ip] = {"mac": norm_mac(mac), "permanent": "permanent" in m.group(4)}
    return entries


def mdns_available():
    return bool(shutil.which("dns-sd"))


def mdns_service_types(seconds=3.0):
    if not mdns_available():
        return []
    return common.parse_dns_sd_browse(run_for(["dns-sd", "-B", "_services._dns-sd._udp", "local."], seconds))


def mdns_browse(types, seconds=3.5):
    if not mdns_available() or not types:
        return []

    def zone(t):
        return t, run_for(["dns-sd", "-Z", t, "local."], seconds)

    return common.attach_ips(common.parse_dns_sd_zone(pmap(zone, types, 24)))


def listening():
    from ..discovery import port_name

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


def host_posture():
    fw_bin = "/usr/libexec/ApplicationFirewall/socketfilterfw"
    fw = run([fw_bin, "--getglobalstate"])
    stealth = run([fw_bin, "--getstealthmode"])
    sip = run(["csrutil", "status"])
    gk = run(["spctl", "--status"])
    fv = run(["fdesetup", "status"])
    firewall = "enabled" in fw.lower() or "state = 1" in fw.lower() or "state = 2" in fw.lower()
    stealth_on = "enabled" in stealth.lower() or "on" in stealth.lower().split()
    sip_on = "enabled" in sip.lower()
    gk_on = "enabled" in gk.lower()
    fv_on = "on" in fv.lower() and "off" not in fv.lower()
    checks = [
        {"key": "firewall", "label": "Firewall", "ok": firewall},
        {"key": "stealth", "label": "Stealth", "ok": stealth_on},
        {"key": "filevault", "label": "FileVault", "ok": fv_on},
        {"key": "sip", "label": "SIP", "ok": sip_on},
        {"key": "gatekeeper", "label": "Gatekeeper", "ok": gk_on},
    ]
    return {
        "updated": now(),
        "platform": NAME,
        "label": HOST_LABEL,
        "firewall": firewall,
        "stealth": stealth_on,
        "sip": sip_on,
        "gatekeeper": gk_on,
        "filevault": fv_on,
        "listening": listening(),
        "checks": checks,
        "fixFirewall": f"sudo {fw_bin} --setglobalstate on",
    }
