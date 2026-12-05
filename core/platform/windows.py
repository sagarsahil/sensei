"""Windows network discovery and basic host posture."""
import re
import shutil
import socket

from ..util import norm_mac, now, pmap, run, run_for
from . import common

NAME = "win32"
HOST_LABEL = "This PC"


def open_browser(url):
    # os.startfile is Windows-only; fall back to cmd start.
    try:
        os_start = __import__("os").startfile  # type: ignore[attr-defined]
        os_start(url)
        return
    except Exception:
        pass
    run(["cmd", "/c", "start", "", url], timeout=5)


def _powershell(script, timeout=15):
    return run([
        "powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
        "-Command", script,
    ], timeout=timeout)


def network_info(iface=None, cidr_override=None, max_subnet_hosts=1024):
    # Prefer PowerShell for structured data; fall back to ipconfig parsing.
    ps = _powershell(
        "$c=Get-NetIPConfiguration -Detailed | Where-Object {$_.IPv4DefaultGateway -and $_.NetAdapter.Status -eq 'Up'} "
        "| Select-Object -First 1; if(-not $c){exit 0}; "
        "$ip=($c.IPv4Address | Select-Object -First 1); "
        "$gw=$c.IPv4DefaultGateway.NextHop; "
        "$dns=($c.DNSServer.ServerAddresses | Where-Object {$_ -match '^\\d'}) -join ','; "
        "$mac=$c.NetAdapter.MacAddress; $if=$c.InterfaceAlias; $pref=$ip.PrefixLength; "
        "Write-Output \"IP=$($ip.IPAddress)\"; Write-Output \"PREFIX=$pref\"; Write-Output \"GW=$gw\"; "
        "Write-Output \"IFACE=$if\"; Write-Output \"MAC=$mac\"; Write-Output \"DNS=$dns\""
    )
    data = {}
    for line in ps.splitlines():
        if "=" in line:
            k, _, v = line.partition("=")
            data[k.strip()] = v.strip()

    ip = data.get("IP") or common.guess_primary_ip()
    prefix = data.get("PREFIX") or "24"
    gateway = data.get("GW") or None
    detected_iface = data.get("IFACE") or iface
    mac = data.get("MAC", "").replace("-", ":")
    dns = [x.strip() for x in (data.get("DNS") or "").split(",") if x.strip()]

    if not data.get("IP"):
        # ipconfig fallback
        cfg = run(["ipconfig", "/all"])
        blocks = re.split(r"\r?\n\r?\n", cfg)
        for block in blocks:
            if "IPv4 Address" not in block and "IP Address" not in block:
                continue
            m_ip = re.search(r"IPv4 Address[^:]*:\s*([\d.]+)", block) or re.search(r"IP Address[^:]*:\s*([\d.]+)", block)
            m_mask = re.search(r"Subnet Mask[^:]*:\s*([\d.]+)", block)
            m_gw = re.search(r"Default Gateway[^:]*:\s*([\d.]+)", block)
            m_mac = re.search(r"Physical Address[^:]*:\s*([0-9A-Fa-f-]+)", block)
            if m_ip:
                ip = m_ip.group(1)
                if m_mask:
                    prefix = m_mask.group(1)
                if m_gw:
                    gateway = m_gw.group(1)
                if m_mac:
                    mac = m_mac.group(1).replace("-", ":")
                dns = re.findall(r"DNS Servers[^:]*:\s*([\d.]+)", block) or dns
                break

    ssid = _powershell("(Get-NetConnectionProfile | Select-Object -First 1).Name", timeout=5).strip()
    if ssid.lower() in ("", "none", "null"):
        ssid = ""

    return common.finalize_network(
        ip=ip, mask=prefix, iface=iface or detected_iface or "Ethernet",
        gateway=gateway, mac=mac, dns=dns, ssid=ssid,
        computer_name=socket.gethostname(),
        cidr_override=cidr_override, max_subnet_hosts=max_subnet_hosts,
    )


def ping(ip, timeout_ms=800):
    # Windows ping -w is milliseconds.
    out = run(["ping", "-n", "1", "-w", str(int(timeout_ms)), ip], timeout=3)
    times = common.parse_ping_times(out)
    if not times:
        # Some locales use "time<1ms"
        m = re.search(r"time[<|=]([\d.]+)ms", out, re.I)
        if m:
            return round(float(m.group(1)), 1)
        if "time<1ms" in out.lower():
            return 0.5
    return round(times[0], 1) if times else None


def ping_stats(ip, count=5):
    out = run(["ping", "-n", str(count), "-w", "1000", ip], timeout=count * 2 + 5)
    times = common.parse_ping_times(out)
    loss = re.search(r"\((\d+)%\s*(?:loss|perdidos|verloren)", out, re.I) or re.search(r"Lost\s*=\s*\d+\s*\((\d+)%", out, re.I)
    return {
        "sent": count, "received": len(times),
        "loss": float(loss.group(1)) if loss else (100.0 if not times else 0.0),
        "min": min(times) if times else None,
        "avg": round(sum(times) / len(times), 1) if times else None,
        "max": max(times) if times else None, "samples": times,
    }


def traceroute(ip):
    out = run(["tracert", "-d", "-w", "1000", "-h", "20", ip], timeout=60)
    hops = []
    for line in out.splitlines():
        m = re.match(r"\s*(\d+)\s+(?:<?([\d*]+)\s*ms\s+){0,3}([\d.]+|\*)", line)
        if not m:
            # Simpler: hop number then IP at end
            m2 = re.match(r"\s*(\d+)\s+(.+)$", line)
            if not m2:
                continue
            hop = int(m2.group(1))
            rest = m2.group(2)
            ipm = re.search(r"(\d+\.\d+\.\d+\.\d+)", rest)
            msm = re.search(r"([\d]+)\s*ms", rest)
            hops.append({"hop": hop, "ip": ipm.group(1) if ipm else None,
                         "ms": float(msm.group(1)) if msm else None})
            continue
        hops.append({"hop": int(m.group(1)), "ip": None if m.group(3) == "*" else m.group(3),
                     "ms": None})
    return hops


def arp_table():
    entries = {}
    for line in run(["arp", "-a"]).splitlines():
        m = re.match(r"\s*(\d+\.\d+\.\d+\.\d+)\s+([0-9a-f-]{17})\s+(\w+)", line, re.I)
        if not m:
            continue
        ip, mac_raw, kind = m.group(1), m.group(2), m.group(3)
        mac = mac_raw.replace("-", ":")
        if common.skip_arp_ip(ip) or common.skip_arp_mac(mac):
            continue
        entries[ip] = {"mac": norm_mac(mac), "permanent": kind.lower() == "static"}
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


def _firewall_status():
    out = _powershell("(Get-NetFirewallProfile | Measure-Object -Property Enabled -Sum).Sum", timeout=10).strip()
    try:
        # 0=all off, 1-3=some/all on
        return int(out) > 0
    except ValueError:
        return None


def listening():
    from ..discovery import port_name

    out = []
    seen = set()
    raw = _powershell(
        "Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue | "
        "Select-Object LocalAddress,LocalPort,OwningProcess | "
        "ForEach-Object { $p=Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue; "
        "\"$($_.LocalAddress)`t$($_.LocalPort)`t$($_.OwningProcess)`t$($p.ProcessName)\" }",
        timeout=20,
    )
    for line in raw.splitlines():
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        host, port_s, pid_s = parts[0], parts[1], parts[2]
        proc = parts[3] if len(parts) > 3 else "unknown"
        try:
            port, pid = int(port_s), int(pid_s)
        except ValueError:
            continue
        exposed = host not in ("127.0.0.1", "::1", "localhost")
        key = (proc, port, exposed)
        if key in seen:
            continue
        seen.add(key)
        out.append({"process": proc, "pid": pid, "port": port, "address": host,
                    "exposed": exposed, "service": port_name(port)})
    return sorted(out, key=lambda x: (not x["exposed"], x["port"]))


def host_posture():
    fw = _firewall_status()
    checks = [{"key": "firewall", "label": "Firewall", "ok": fw}]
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
        "fixFirewall": "Start Windows Security → Firewall & network protection → turn on domain/private/public firewalls"
        if fw is False else None,
    }
