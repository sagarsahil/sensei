"""Network discovery primitives. OS details live in core.platform; SSDP/ports are portable."""
import ipaddress
import socket
import time
import urllib.parse
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

from . import platform as osplat
from .util import html_title, http, pmap, strip_ns, with_timeout

# Ports checked on every device during a scan, with friendly names.
QUICK_PORTS = {
    21: "FTP", 22: "SSH", 23: "Telnet", 53: "DNS", 80: "HTTP", 139: "NetBIOS", 443: "HTTPS",
    445: "SMB", 548: "AFP", 554: "RTSP", 631: "IPP printing", 1400: "Sonos", 1883: "MQTT",
    3000: "Dev web server", 3306: "MySQL", 3389: "Remote Desktop", 5000: "AirPlay/UPnP",
    5432: "PostgreSQL", 5900: "VNC", 6379: "Redis", 7000: "AirPlay", 8001: "Samsung TV API",
    8002: "Samsung TV API (TLS)", 8008: "Google Cast", 8009: "Google Cast (TLS)", 8060: "Roku ECP",
    8080: "HTTP alt", 8443: "HTTPS alt", 9100: "Raw printing", 9197: "DLNA renderer",
    9999: "TP-Link Kasa", 27017: "MongoDB", 62078: "Apple device sync",
}

EXTRA_DEEP_PORTS = [
    1080, 1194, 1433, 1521, 1723, 1900, 2049, 2181, 2323, 3001, 3128, 3260, 3478, 4000, 4443,
    4444, 5001, 5060, 5353, 5555, 5601, 5672, 5683, 5984, 6000, 6443, 6466, 6467, 7001, 7070,
    7100, 7443, 7547, 7676, 7678, 8000, 8081, 8082, 8083, 8086, 8088, 8089, 8123, 8181, 8200,
    8291, 8500, 8554, 8761, 8843, 8880, 8888, 9000, 9001, 9080, 9090, 9091, 9110, 9200, 9300,
    9443, 9999, 10000, 10001, 11211, 15672, 18789, 32400, 32469, 41641, 49152, 49153, 49154,
    50000, 51820, 55443,
]

DEEP_PORT_NAMES = {
    1194: "OpenVPN", 1433: "MS SQL", 1521: "Oracle DB", 1723: "PPTP VPN", 1900: "UPnP", 2049: "NFS",
    2323: "Telnet alt", 3128: "HTTP proxy", 5001: "Synology/HTTPS", 5060: "SIP", 5555: "Android ADB",
    5672: "RabbitMQ", 6443: "Kubernetes API", 6466: "Android TV remote", 7547: "TR-069 (ISP mgmt)",
    8081: "HTTP alt", 8083: "HTTP alt", 8123: "Home Assistant", 8291: "MikroTik", 8888: "HTTP alt",
    9000: "HTTP alt", 9090: "Web console", 9200: "Elasticsearch", 10000: "Webmin", 11211: "Memcached",
    15672: "RabbitMQ admin", 18789: "OpenClaw gateway", 32400: "Plex", 41641: "Tailscale",
    51820: "WireGuard", 7676: "Samsung UPnP", 7678: "Samsung UPnP",
}


def port_name(p):
    return QUICK_PORTS.get(p) or DEEP_PORT_NAMES.get(p) or ""


# ---------------------------------------------------------------- local network (OS-specific)

def network_info(iface=None, cidr_override=None, max_subnet_hosts=1024):
    return osplat.network_info(iface=iface, cidr_override=cidr_override,
                               max_subnet_hosts=max_subnet_hosts)


def ping(ip, timeout_ms=800):
    return osplat.ping(ip, timeout_ms=timeout_ms)


def ping_sweep(cidr, progress=None, workers=96):
    hosts = [str(h) for h in ipaddress.IPv4Network(cidr).hosts()]
    results = {}
    done = [0]

    def one(ip):
        lat = ping(ip)
        done[0] += 1
        if progress and done[0] % 16 == 0:
            progress(done[0] / len(hosts))
        return ip, lat

    with ThreadPoolExecutor(max_workers=max(1, min(workers, len(hosts) or 1))) as ex:
        for ip, lat in ex.map(one, hosts):
            if lat is not None:
                results[ip] = lat
    return results


def arp_table():
    return osplat.arp_table()


def reverse_dns(ips):
    def one(ip):
        name = with_timeout(lambda: socket.gethostbyaddr(ip)[0], 2.5)
        return ip, name

    return {ip: n for ip, n in pmap(one, ips, 48) if n and n != ip}


# ---------------------------------------------------------------- Bonjour / mDNS (OS-specific)

def mdns_service_types(seconds=3.0):
    return osplat.mdns_service_types(seconds=seconds)


def mdns_browse(types, seconds=3.5):
    """Returns list of {type,name,host,port,txt,ip} for every advertised instance."""
    return osplat.mdns_browse(types, seconds=seconds)


# ---------------------------------------------------------------- SSDP / UPnP

SSDP_ADDR = ("239.255.255.250", 1900)


def ssdp_search(seconds=3.0):
    """Returns {ip: [{location, server, st, usn}]}."""
    found = {}
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)
    s.settimeout(0.4)
    for st in ("ssdp:all", "upnp:rootdevice", "urn:schemas-upnp-org:device:MediaRenderer:1",
               "urn:schemas-upnp-org:device:InternetGatewayDevice:1"):
        msg = ("M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\nMAN: \"ssdp:discover\"\r\n"
               f"MX: 2\r\nST: {st}\r\n\r\n").encode()
        try:
            s.sendto(msg, SSDP_ADDR)
        except OSError:
            pass
    deadline = time.time() + seconds
    while time.time() < deadline:
        try:
            data, (ip, _) = s.recvfrom(8192)
        except socket.timeout:
            continue
        except OSError:
            break
        hdr = {}
        for line in data.decode("utf-8", "replace").split("\r\n")[1:]:
            k, _, v = line.partition(":")
            if k:
                hdr[k.strip().lower()] = v.strip()
        loc = hdr.get("location")
        if not loc:
            continue
        lst = found.setdefault(ip, [])
        if not any(x["location"] == loc for x in lst):
            lst.append({"location": loc, "server": hdr.get("server", ""), "st": hdr.get("st", ""),
                        "usn": hdr.get("usn", "")})
    s.close()
    return found


def upnp_description(location):
    """Fetch and flatten a UPnP device description."""
    try:
        _, _, body = http(location, timeout=4)
        root = ET.fromstring(body.encode("utf-8"))
    except Exception:
        return None
    base = location
    for el in root.iter():
        if strip_ns(el.tag) == "URLBase" and el.text:
            base = el.text.strip()
    out = {"location": location, "services": [], "devices": []}
    first = True
    for dev in root.iter():
        if strip_ns(dev.tag) != "device":
            continue
        info = {}
        for child in dev:
            t = strip_ns(child.tag)
            if t in ("friendlyName", "manufacturer", "modelName", "modelNumber", "modelDescription",
                     "deviceType", "serialNumber", "presentationURL", "UDN", "roomName"):
                info[t] = (child.text or "").strip()
            if t == "serviceList":
                for svc in child:
                    sv = {strip_ns(c.tag): (c.text or "").strip() for c in svc}
                    if sv.get("serviceType"):
                        out["services"].append({
                            "type": sv["serviceType"],
                            "control": urllib.parse.urljoin(base, sv.get("controlURL", "")),
                            "scpd": urllib.parse.urljoin(base, sv.get("SCPDURL", "")),
                        })
        if first:
            out.update(info)
            first = False
        out["devices"].append(info.get("deviceType", ""))
    if out.get("presentationURL"):
        out["presentationURL"] = urllib.parse.urljoin(base, out["presentationURL"])
    return out


def ssdp_discover(seconds=3.0):
    """Returns {ip: {'responses': [...], 'descriptions': [...]}}."""
    found = ssdp_search(seconds)
    locs = sorted({r["location"] for lst in found.values() for r in lst})
    descs = dict(zip(locs, pmap(upnp_description, locs, 16)))
    result = {}
    for ip, lst in found.items():
        result[ip] = {
            "responses": lst,
            "descriptions": [descs[r["location"]] for r in lst if descs.get(r["location"])],
        }
    return result


# ---------------------------------------------------------------- port fingerprint

def scan_ports(targets, ports, timeout=0.5, workers=160):
    """targets: list of ips. Returns {ip: sorted open ports}."""
    tasks = [(ip, p) for ip in targets for p in ports]
    res = {ip: [] for ip in targets}

    def check(t):
        ip, p = t
        try:
            with socket.create_connection((ip, p), timeout=timeout):
                return t
        except Exception:
            return None

    with ThreadPoolExecutor(max_workers=workers) as ex:
        for r in ex.map(check, tasks):
            if r:
                res[r[0]].append(r[1])
    for ip in res:
        res[ip].sort()
    return res


def http_probe(ip, port, tls=None):
    tls = port in (443, 8443, 8002, 8009, 9443, 7443) if tls is None else tls
    url = f"{'https' if tls else 'http'}://{ip}:{port}/"
    try:
        st, hdr, body = http(url, timeout=2.5, headers={"User-Agent": "Mozilla/5.0 Sensei"})
    except Exception as e:
        code = getattr(e, "code", None)
        if code:
            hdrs = dict(getattr(e, "headers", {}) or {})
            return {"port": port, "url": url, "status": code, "server": hdrs.get("Server", ""), "title": ""}
        return None
    return {"port": port, "url": url, "status": st, "server": hdr.get("Server", ""), "title": html_title(body)}


def banner(ip, port, timeout=1.5):
    try:
        with socket.create_connection((ip, port), timeout=timeout) as s:
            s.settimeout(timeout)
            return s.recv(200).decode("utf-8", "replace").strip()
    except Exception:
        return ""
