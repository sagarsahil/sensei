"""Shared helpers for OS-specific network discovery."""
import ipaddress
import re
import socket

from ..util import norm_mac, with_timeout


def hostname_short():
    return socket.gethostname().split(".")[0]


def guess_primary_ip():
    """Best-effort local IPv4 via a UDP connect (no packets sent to the peer)."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
        finally:
            s.close()
    except OSError:
        return None


def finalize_network(ip, mask, iface, gateway, mac, dns, ssid="", computer_name="",
                     cidr_override=None, max_subnet_hosts=1024):
    if not ip:
        raise RuntimeError(
            f"No IPv4 address on {iface or 'any interface'}. Are you connected to a network?"
        )
    mask = mask or "255.255.255.0"
    if cidr_override:
        net = ipaddress.IPv4Network(cidr_override, strict=False)
    else:
        net = ipaddress.IPv4Network(f"{ip}/{mask}", strict=False)
        if net.num_addresses > max_subnet_hosts:
            net = ipaddress.IPv4Network(f"{ip}/24", strict=False)
    return {
        "iface": iface,
        "ip": ip,
        "mask": str(mask) if not str(mask).isdigit() else str(ipaddress.IPv4Network(f"0.0.0.0/{mask}").netmask),
        "cidr": str(net),
        "gateway": gateway,
        "mac": norm_mac(mac) if mac else None,
        "hostname": hostname_short(),
        "computerName": computer_name or hostname_short(),
        "ssid": ssid or "",
        "dns": sorted(set(dns or [])),
    }


def resolve_local(host, cache):
    host = host.rstrip(".")
    if host in cache:
        return cache[host]

    def go():
        return socket.getaddrinfo(host, None, socket.AF_INET)[0][4][0]

    ip = with_timeout(go, 2.5)
    cache[host] = ip
    return ip


def unescape_dns(s):
    s = re.sub(r"\\(\d{3})", lambda m: chr(int(m.group(1))), s)
    s = re.sub(r"\\(.)", r"\1", s)
    try:
        s = s.encode("latin-1").decode("utf-8")
    except Exception:
        pass
    return s


def parse_dns_sd_browse(out):
    """Parse `dns-sd -B` output into service type strings."""
    types = set()
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 7 and parts[1] == "Add":
            proto = parts[5].replace(".local.", "").rstrip(".")
            name = parts[6]
            if name.startswith("_") and proto in ("_tcp", "_udp"):
                types.add(f"{name}.{proto}")
    return sorted(types)


def parse_dns_sd_zone(types_and_outputs):
    """Parse `dns-sd -Z` zone dumps into service records (without IPs)."""
    records = {}
    for t, out in types_and_outputs:
        for line in out.splitlines():
            if not line or line.startswith(";"):
                continue
            m = re.match(r"^(\S+)\s+(PTR|SRV|TXT)\s+(.*)$", line)
            if not m:
                continue
            name, rtype, rest = m.groups()
            if rtype == "PTR":
                continue
            inst = name[: -len(t) - 1] if name.endswith("." + t) else name
            key = (t, inst)
            rec = records.setdefault(key, {"type": t, "name": unescape_dns(inst), "txt": {}})
            if rtype == "SRV":
                f = rest.split(";")[0].split()
                if len(f) >= 4:
                    rec["port"] = int(f[2])
                    rec["host"] = f[3].rstrip(".")
            else:
                for v in re.findall(r'"((?:[^"\\]|\\.)*)"', rest):
                    v = unescape_dns(v)
                    if "=" in v:
                        k, _, val = v.partition("=")
                        rec["txt"][k] = val
                    elif v:
                        rec["txt"][v] = True
    return list(records.values())


def attach_ips(recs):
    from ..util import pmap

    cache = {}
    with_host = [r for r in recs if r.get("host")]
    for r, ip in zip(with_host, pmap(lambda r: resolve_local(r["host"], cache), with_host, 24)):
        r["ip"] = ip
    return [r for r in with_host if r.get("ip")]


def parse_ping_times(out):
    return [float(t) for t in re.findall(r"time[=<]([\d.]+)\s*ms", out, re.I)]


def skip_arp_ip(ip):
    return (
        not ip
        or ip.endswith(".255")
        or ip.startswith("224.")
        or ip.startswith("239.")
        or ip.startswith("169.254.")
    )


def skip_arp_mac(mac):
    mac = norm_mac(mac)
    if not mac or mac == "ff:ff:ff:ff:ff:ff" or mac.startswith("01:00:5e"):
        return True
    return False
