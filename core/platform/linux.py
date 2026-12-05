"""Linux network discovery and basic host posture."""
import re
import shutil
import socket

from ..util import norm_mac, now, run, run_for
from . import common

NAME = "linux"
HOST_LABEL = "This computer"


def open_browser(url):
    for cmd in (["xdg-open", url], ["gio", "open", url]):
        if shutil.which(cmd[0]):
            run(cmd, timeout=5)
            return


def _default_route():
    out = run(["ip", "-4", "route", "show", "default"])
    m = re.search(r"default via (\S+) dev (\S+)", out)
    if m:
        return m.group(1), m.group(2)
    # Fallback: /proc/net/route
    try:
        with open("/proc/net/route") as f:
            next(f)
            for line in f:
                parts = line.split()
                if len(parts) >= 8 and parts[1] == "00000000":
                    gw = socket.inet_ntoa(bytes.fromhex(parts[2])[::-1])
                    return gw, parts[0]
    except OSError:
        pass
    return None, None


def _iface_addr(iface):
    out = run(["ip", "-4", "-o", "addr", "show", "dev", iface])
    m = re.search(r"inet (\d+\.\d+\.\d+\.\d+)/(\d+)", out)
    if m:
        return m.group(1), m.group(2)
    return None, None


def _iface_mac(iface):
    path = f"/sys/class/net/{iface}/address"
    try:
        with open(path) as f:
            return f.read().strip()
    except OSError:
        out = run(["ip", "link", "show", "dev", iface])
        m = re.search(r"link/\S+ ([0-9a-f:]{17})", out, re.I)
        return m.group(1) if m else None


def _dns_servers():
    servers = []
    try:
        with open("/etc/resolv.conf") as f:
            for line in f:
                if line.startswith("nameserver"):
                    parts = line.split()
                    if len(parts) >= 2 and not parts[1].startswith("127."):
                        servers.append(parts[1])
    except OSError:
        pass
    # systemd-resolved stub is 127.0.0.53 — try resolvectl
    if not servers or all(s.startswith("127.") for s in servers):
        out = run(["resolvectl", "dns"], timeout=3)
        servers.extend(re.findall(r"\b(\d+\.\d+\.\d+\.\d+)\b", out))
    return [s for s in servers if not s.startswith("127.")]


def _ssid(iface):
    if not shutil.which("iwgetid"):
        out = run(["nmcli", "-t", "-f", "ACTIVE,SSID", "dev", "wifi"], timeout=3)
        for line in out.splitlines():
            if line.startswith("yes:"):
                return line.split(":", 1)[1]
        return ""
    return run(["iwgetid", "-r", iface], timeout=3).strip()


def network_info(iface=None, cidr_override=None, max_subnet_hosts=1024):
    gw, detected = _default_route()
    iface = iface or detected
    ip, prefix = (None, None)
    if iface:
        ip, prefix = _iface_addr(iface)
    if not ip:
        ip = common.guess_primary_ip()
        prefix = prefix or "24"
        if not iface:
            # Find iface that owns this IP
            out = run(["ip", "-4", "-o", "addr", "show"])
            for line in out.splitlines():
                if ip and ip in line:
                    iface = line.split()[1]
                    m = re.search(rf"{re.escape(ip)}/(\d+)", line)
                    if m:
                        prefix = m.group(1)
                    break
    mask = prefix or "24"
    mac = _iface_mac(iface) if iface else None
    return common.finalize_network(
        ip=ip, mask=mask, iface=iface or "unknown",
        gateway=gw, mac=mac, dns=_dns_servers(),
        ssid=_ssid(iface) if iface else "",
        computer_name=common.hostname_short(),
        cidr_override=cidr_override, max_subnet_hosts=max_subnet_hosts,
    )


def ping(ip, timeout_ms=800):
    # Linux ping -W is seconds (integer); use at least 1s for short probes.
    wait_s = max(1, int(round(timeout_ms / 1000.0)))
    out = run(["ping", "-c", "1", "-W", str(wait_s), "-n", ip], timeout=wait_s + 2)
    times = common.parse_ping_times(out)
    return round(times[0], 1) if times else None


def ping_stats(ip, count=5):
    out = run(["ping", "-c", str(count), "-i", "0.3", "-W", "1", "-n", ip], timeout=count * 2 + 5)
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
    cmd = ["traceroute", "-n", "-w", "1", "-q", "1", "-m", "20", ip]
    if not shutil.which("traceroute"):
        cmd = ["tracepath", "-n", ip]
    out = run(cmd, timeout=60)
    hops = []
    for line in out.splitlines():
        m = re.match(r"\s*(\d+)[:.]?\s+(\S+)(?:\s+([\d.]+)\s*ms)?", line)
        if m and m.group(1).isdigit():
            dest = m.group(2)
            if dest in ("*", "???"):
                dest = None
            hops.append({"hop": int(m.group(1)), "ip": dest,
                         "ms": float(m.group(3)) if m.group(3) else None})
    return hops


def arp_table():
    entries = {}
    # Prefer `ip neigh`
    out = run(["ip", "-4", "neigh"])
    if out.strip():
        for line in out.splitlines():
            m = re.match(r"(\d+\.\d+\.\d+\.\d+)\s+.*\slladdr\s+([0-9a-f:]+)", line, re.I)
            if not m:
                continue
            ip, mac = m.group(1), m.group(2)
            if common.skip_arp_ip(ip) or common.skip_arp_mac(mac):
                continue
            entries[ip] = {"mac": norm_mac(mac), "permanent": "PERMANENT" in line.upper()}
        return entries
    # /proc/net/arp
    try:
        with open("/proc/net/arp") as f:
            next(f)
            for line in f:
                parts = line.split()
                if len(parts) < 4:
                    continue
                ip, mac = parts[0], parts[3]
                if mac == "00:00:00:00:00:00" or common.skip_arp_ip(ip) or common.skip_arp_mac(mac):
                    continue
                entries[ip] = {"mac": norm_mac(mac), "permanent": False}
    except OSError:
        pass
    return entries


def mdns_available():
    return bool(shutil.which("avahi-browse"))


def mdns_service_types(seconds=3.0):
    if not mdns_available():
        return []
    out = run(["avahi-browse", "-a", "-t", "-p"], timeout=max(4, seconds + 2))
    types = set()
    for line in out.splitlines():
        parts = line.split(";")
        if len(parts) >= 5 and parts[0] in ("+", "="):
            st = parts[4]
            if st.startswith("_"):
                types.add(st)
    return sorted(types)


def mdns_browse(types, seconds=3.5):
    """Best-effort: full Avahi browse (types list used as a soft filter when present)."""
    if not mdns_available():
        return []
    out = run(["avahi-browse", "-a", "-r", "-t", "-p"], timeout=max(6, int(seconds) + 4))
    want = set(types or [])
    recs = []
    seen = set()
    for line in out.splitlines():
        if not line.startswith("="):
            continue
        parts = line.split(";")
        if len(parts) < 9:
            continue
        # =;iface;proto;name;type;domain;host;address;port;[txt...]
        name, stype, host, address, port = parts[3], parts[4], parts[6], parts[7], parts[8]
        if want and stype not in want:
            continue
        if not address or ":" in address:  # skip IPv6 for now
            continue
        key = (stype, name, address, port)
        if key in seen:
            continue
        seen.add(key)
        txt = {}
        if len(parts) > 9 and parts[9]:
            # Avahi TXT is quoted "key=value" pairs separated by spaces sometimes as one field
            for piece in re.findall(r'"([^"]*)"', ";".join(parts[9:])):
                if "=" in piece:
                    k, _, v = piece.partition("=")
                    txt[k] = v
                elif piece:
                    txt[piece] = True
        try:
            port_i = int(port)
        except ValueError:
            port_i = 0
        recs.append({
            "type": stype, "name": name, "host": host.rstrip("."),
            "port": port_i, "txt": txt, "ip": address,
        })
    return recs


def _firewall_status():
    if shutil.which("ufw"):
        out = run(["ufw", "status"], timeout=5).lower()
        if "status: active" in out:
            return True
        if "status: inactive" in out:
            return False
    if shutil.which("firewall-cmd"):
        out = run(["firewall-cmd", "--state"], timeout=5).lower()
        if "running" in out:
            return True
        if "not running" in out:
            return False
    # nft/iptables presence is not the same as "on"; unknown
    return None


def listening():
    from ..discovery import port_name

    out = []
    seen = set()
    # ss is preferred on modern Linux
    raw = run(["ss", "-lntp"], timeout=10)
    if raw.strip():
        for line in raw.splitlines()[1:]:
            m = re.search(r"LISTEN\s+\S+\s+\S+\s+(\S+):(\d+)\s+", line)
            if not m:
                continue
            host, port = m.group(1), int(m.group(2))
            proc = ""
            pid = 0
            pm = re.search(r'users:\(\("([^"]+)",pid=(\d+)', line)
            if pm:
                proc, pid = pm.group(1), int(pm.group(2))
            exposed = host not in ("127.0.0.1", "[::1]", "::1", "localhost")
            key = (proc or host, port, exposed)
            if key in seen:
                continue
            seen.add(key)
            out.append({"process": proc or "unknown", "pid": pid, "port": port, "address": host,
                        "exposed": exposed, "service": port_name(port)})
        return sorted(out, key=lambda x: (not x["exposed"], x["port"]))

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
        out.append({"process": proc, "pid": int(pid), "port": port, "address": host,
                    "exposed": exposed, "service": port_name(port)})
    return sorted(out, key=lambda x: (not x["exposed"], x["port"]))


def host_posture():
    fw = _firewall_status()
    checks = [{"key": "firewall", "label": "Firewall", "ok": fw}]
    fix = None
    if fw is False:
        if shutil.which("ufw"):
            fix = "sudo ufw enable"
        elif shutil.which("firewall-cmd"):
            fix = "sudo systemctl enable --now firewalld"
    return {
        "updated": now(),
        "platform": NAME,
        "label": HOST_LABEL,
        "firewall": fw,
        "stealth": None,
        "sip": None,
        "gatekeeper": None,
        "filevault": None,
        "listening": listening(),
        "checks": checks,
        "fixFirewall": fix,
    }
