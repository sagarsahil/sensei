"""Generic network tools and the temporary LAN media share."""
import mimetypes
import os
import re
import secrets
import socket
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .discovery import EXTRA_DEEP_PORTS, QUICK_PORTS, http_probe, port_name, scan_ports
from .util import norm_mac, run


def ping_stats(ip, count=5):
    out = run(["ping", "-c", str(count), "-i", "0.3", "-W", "1000", "-n", ip], timeout=count * 2 + 5)
    times = [float(t) for t in re.findall(r"time=([\d.]+) ms", out)]
    loss = re.search(r"([\d.]+)% packet loss", out)
    return {
        "sent": count, "received": len(times),
        "loss": float(loss.group(1)) if loss else 100.0,
        "min": min(times) if times else None, "avg": round(sum(times) / len(times), 1) if times else None,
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


def deep_scan(ip):
    ports = sorted(set(range(1, 1025)) | set(QUICK_PORTS) | set(EXTRA_DEEP_PORTS))
    found = scan_ports([ip], ports, timeout=0.6, workers=200)[ip]
    return [{"port": p, "service": port_name(p)} for p in found]


def http_check(ip, port, tls=None):
    return http_probe(ip, int(port), tls)


def wol(mac, broadcast="255.255.255.255"):
    mac = norm_mac(mac)
    if not mac:
        raise ValueError("A valid MAC address is needed for Wake-on-LAN.")
    payload = b"\xff" * 6 + bytes.fromhex(mac.replace(":", "")) * 16
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        for port in (9, 7):
            s.sendto(payload, (broadcast, port))
    return True


class Tools:
    ping = staticmethod(ping_stats)
    traceroute = staticmethod(traceroute)
    deep_scan = staticmethod(deep_scan)
    http = staticmethod(http_check)
    wol = staticmethod(wol)


# ---------------------------------------------------------------- media share

class MediaShare:
    """Serves chosen local files to devices on the LAN (needed for casting local media).

    Bound to the LAN address only while something is shared; each file gets an unguessable
    URL and expires after a few hours.
    """
    TTL = 4 * 3600

    def __init__(self, lan_ip):
        self.lan_ip = lan_ip
        self.files = {}
        self.server = None
        self.lock = threading.Lock()

    def _start(self):
        share = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_HEAD(self):
                self._serve(head=True)

            def do_GET(self):
                self._serve()

            def _serve(self, head=False):
                key = self.path.strip("/").split("/")[0]
                entry = share.files.get(key)
                if not entry or entry["expires"] < time.time() or not os.path.isfile(entry["path"]):
                    self.send_error(404)
                    return
                path = entry["path"]
                size = os.path.getsize(path)
                start, end = 0, size - 1
                rng = self.headers.get("Range")
                m = re.match(r"bytes=(\d*)-(\d*)", rng or "")
                if m:
                    if m.group(1):
                        start = int(m.group(1))
                        if m.group(2):
                            end = min(int(m.group(2)), size - 1)
                    elif m.group(2):
                        start = max(0, size - int(m.group(2)))
                    self.send_response(206)
                    self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
                else:
                    self.send_response(200)
                self.send_header("Content-Type", mimetypes.guess_type(path)[0] or "application/octet-stream")
                self.send_header("Content-Length", str(end - start + 1))
                self.send_header("Accept-Ranges", "bytes")
                self.end_headers()
                if head:
                    return
                with open(path, "rb") as f:
                    f.seek(start)
                    left = end - start + 1
                    try:
                        while left > 0:
                            chunk = f.read(min(262144, left))
                            if not chunk:
                                break
                            self.wfile.write(chunk)
                            left -= len(chunk)
                    except (BrokenPipeError, ConnectionResetError):
                        pass

        self.server = ThreadingHTTPServer((self.lan_ip, 0), H)
        self.server.daemon_threads = True
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def share(self, path):
        path = os.path.abspath(os.path.expanduser(path))
        if not os.path.isfile(path):
            raise FileNotFoundError(f"No file at {path}")
        with self.lock:
            if not self.server:
                self._start()
            key = secrets.token_urlsafe(18)
            self.files[key] = {"path": path, "expires": time.time() + self.TTL}
        port = self.server.server_address[1]
        return f"http://{self.lan_ip}:{port}/{key}/{urllib.parse.quote(os.path.basename(path))}"

    def list(self):
        now = time.time()
        return [{"file": os.path.basename(v["path"]), "expiresIn": int(v["expires"] - now)}
                for v in self.files.values() if v["expires"] > now]

    def stop(self):
        with self.lock:
            self.files.clear()
            if self.server:
                self.server.shutdown()
                self.server.server_close()
                self.server = None
