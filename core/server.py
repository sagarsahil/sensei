"""Local web server: static UI + JSON API + Server-Sent Events. Listens on 127.0.0.1 only."""
import json
import os
import queue
import re
import secrets
import traceback
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import adapters, util
from .adapters import printer as printer_adapter
from .util import BASE_DIR

WEB_DIR = os.path.join(BASE_DIR, "web")
MAX_BODY = 25 * 1024 * 1024
STATIC = {"/": ("index.html", "text/html; charset=utf-8"), "/app.js": ("app.js", "application/javascript"),
          "/styles.css": ("styles.css", "text/css")}


class ApiError(Exception):
    def __init__(self, status, msg):
        super().__init__(msg)
        self.status = status


def make_handler(app, token, port, bind="127.0.0.1"):
    allowed_hosts = {f"127.0.0.1:{port}", f"localhost:{port}", f"{bind}:{port}"}

    class Handler(BaseHTTPRequestHandler):
        server_version = "Sensei"
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt, *args):
            pass

        # ---------------------------------------------------------- helpers
        def _send(self, status, body, ctype="application/json", extra=None):
            if isinstance(body, (dict, list)):
                body = json.dumps(body, default=str).encode()
            elif isinstance(body, str):
                body = body.encode()
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def _guard(self, api):
            if self.headers.get("Host") not in allowed_hosts:
                raise ApiError(403, "Bad host")  # blocks DNS-rebinding
            origin = self.headers.get("Origin")
            if origin and urllib.parse.urlparse(origin).netloc not in allowed_hosts:
                raise ApiError(403, "Cross-origin request refused")
            if api:
                q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
                supplied = self.headers.get("X-Sensei-Token") or (q.get("t") or [""])[0]
                if not secrets.compare_digest(supplied, token):
                    raise ApiError(401, "Missing or wrong session token. Reload the page.")

        def _body(self):
            n = int(self.headers.get("Content-Length") or 0)
            if n > MAX_BODY:
                raise ApiError(413, "Upload too large")
            return self.rfile.read(n) if n else b""

        def _json(self):
            raw = self._body()
            if not raw:
                return {}
            try:
                return json.loads(raw)
            except ValueError:
                raise ApiError(400, "Invalid JSON")

        def _dispatch(self, method):
            path = urllib.parse.urlparse(self.path).path
            try:
                if path in STATIC and method == "GET":
                    self._guard(api=False)
                    return self._static(path)
                if not path.startswith("/api/"):
                    raise ApiError(404, "Not found")
                self._guard(api=True)
                return self._api(method, path)
            except ApiError as e:
                self._send(e.status, {"error": str(e)})
            except (KeyError, ValueError, FileNotFoundError) as e:
                self._send(400, {"error": str(e).strip("'\"")})
            except (BrokenPipeError, ConnectionResetError):
                pass
            except Exception as e:
                traceback.print_exc()
                self._send(500, {"error": str(e) or e.__class__.__name__})

        def do_GET(self):
            self._dispatch("GET")

        def do_POST(self):
            self._dispatch("POST")

        # ---------------------------------------------------------- static
        def _static(self, path):
            name, ctype = STATIC[path]
            with open(os.path.join(WEB_DIR, name), "rb") as f:
                body = f.read()
            if name == "index.html":
                body = body.replace(b"__SENSEI_TOKEN__", token.encode())
            csp = ("default-src 'self'; img-src 'self' http: https: data: blob:; "
                   "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
                   "font-src 'self' https://fonts.gstatic.com data:; "
                   "script-src 'self'; connect-src 'self'; frame-ancestors 'none'")
            self._send(200, body, ctype, {"Content-Security-Policy": csp})

        # ---------------------------------------------------------- api
        def _api(self, method, path):
            parts = [urllib.parse.unquote(p) for p in path.split("/")[2:]]
            route = (method, parts[0] if parts else "")

            if route == ("GET", "state"):
                return self._send(200, app.public_state())
            if route == ("GET", "stream"):
                return self._stream()
            if route == ("POST", "scan"):
                started = app.start_scan("manual")
                return self._send(200, {"started": started})
            if route == ("POST", "settings"):
                body = self._json()
                allowed = {"monitoring": bool, "scanIntervalMin": int, "presenceIntervalSec": int,
                           "quickPorts": bool, "notifyNewDevices": bool, "theme": str}
                for k, v in body.items():
                    if k in allowed:
                        app.store.settings[k] = allowed[k](v)
                app.store.save()
                app.bus.publish("state")
                return self._send(200, app.store.settings)
            if parts[0] == "device" and len(parts) >= 2:
                return self._device(method, parts[1], parts[2:])
            if route == ("POST", "tools") and len(parts) == 2:
                return self._tool(parts[1], self._json())
            if route == ("GET", "scans") and len(parts) == 2:
                name = os.path.basename(parts[1])
                fp = os.path.join(printer_adapter._scan_dir(), name)
                if not os.path.isfile(fp):
                    raise ApiError(404, "No such scan")
                with open(fp, "rb") as f:
                    data = f.read()
                ctype = "application/pdf" if name.endswith(".pdf") else "image/jpeg"
                return self._send(200, data, ctype, {"Content-Disposition": f'inline; filename="{name}"'})
            if route == ("GET", "report.html"):
                return self._send(200, app.report_html(), "text/html; charset=utf-8",
                                  {"Content-Disposition": 'attachment; filename="network-report.html"'})
            if route == ("GET", "export.json"):
                snap = app.public_state()
                return self._send(200, json.dumps(snap, indent=2, default=str), "application/json",
                                  {"Content-Disposition": 'attachment; filename="network-export.json"'})
            if route == ("POST", "vendor-db"):
                n = util.update_vendor_db()
                for d in app.store.devices.values():
                    d["vendor"] = util.vendor_for(d.get("mac")) or d.get("vendor")
                app.store.save()
                app.bus.publish("state")
                return self._send(200, {"ok": True, "entries": n})
            if route == ("GET", "vendor-db"):
                return self._send(200, {"entries": util.vendor_db_size()})
            if route == ("POST", "media-stop"):
                if app.media:
                    app.media.stop()
                return self._send(200, {"ok": True})
            if route == ("POST", "reset"):
                app.store.reset()
                app.network = {}
                app.recompute_findings()
                app.start_scan("reset")
                return self._send(200, {"ok": True})
            raise ApiError(404, "Unknown endpoint")

        def _device(self, method, dev_id, rest):
            dev = app.store.device(dev_id)
            if not dev:
                raise ApiError(404, "Unknown device")
            if method == "POST" and rest == ["update"]:
                app.update_device(dev_id, self._json())
                return self._send(200, {"ok": True})
            if method == "POST" and rest == ["forget"]:
                app.forget_device(dev_id)
                return self._send(200, {"ok": True})
            if method == "GET" and rest == ["history"]:
                return self._send(200, dev.get("history", []))
            if len(rest) >= 2 and rest[0] == "adapter":
                key = rest[1]
                if key not in adapters.BY_KEY or key not in (dev.get("adapters") or []):
                    raise ApiError(400, "That control is not available for this device")
                if method == "GET" and len(rest) == 2:
                    try:
                        return self._send(200, app.adapter_info(dev_id, key))
                    except Exception as e:
                        return self._send(502, {"error": f"Could not reach the device: {e}"})
                if method == "POST" and len(rest) == 3:
                    ctype = self.headers.get("Content-Type", "")
                    if ctype.startswith("image/") or ctype == "application/octet-stream":
                        params = {"_body": self._body()}
                    else:
                        params = self._json()
                    try:
                        return self._send(200, app.adapter_action(dev_id, key, rest[2], params))
                    except (ValueError, KeyError) as e:
                        raise
                    except Exception as e:
                        return self._send(502, {"error": str(e) or e.__class__.__name__})
            raise ApiError(404, "Unknown device endpoint")

        def _tool(self, name, p):
            ip = p.get("ip", "")
            if name != "wol" and not re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", ip):
                raise ApiError(400, "A valid IPv4 address is required")
            if name == "ping":
                return self._send(200, app.tools.ping(ip, int(p.get("count", 5))))
            if name == "traceroute":
                return self._send(200, {"hops": app.tools.traceroute(ip)})
            if name == "portscan":
                res = app.tools.deep_scan(ip)
                d = next((x for x in app.store.devices.values() if x.get("ip") == ip), None)
                if d:
                    d["ports"] = sorted({r["port"] for r in res} | set(d.get("ports") or []))
                    d["deepScanned"] = util.now()
                    d["adapters"] = adapters.detect_all(d, app)
                    app.store.event("tool", f"Deep port scan of {d.get('name')}: {len(res)} open", d["id"])
                    app.store.save()
                    app.recompute_findings()
                return self._send(200, {"open": res})
            if name == "http":
                return self._send(200, app.tools.http(ip, int(p.get("port", 80)), p.get("tls")) or {"error": "No HTTP response"})
            if name == "wol":
                app.tools.wol(p.get("mac"))
                return self._send(200, {"ok": True})
            raise ApiError(404, "Unknown tool")

        def _stream(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "keep-alive")
            self.end_headers()
            q = app.bus.subscribe()
            try:
                self.wfile.write(b"event: hello\ndata: {}\n\n")
                self.wfile.flush()
                while True:
                    try:
                        kind, data = q.get(timeout=15)
                        msg = f"event: {kind}\ndata: {json.dumps(data, default=str)}\n\n"
                    except queue.Empty:
                        msg = ": keepalive\n\n"
                    self.wfile.write(msg.encode())
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, OSError):
                pass
            finally:
                app.bus.unsubscribe(q)
                self.close_connection = True

    return Handler


def serve(app, port, bind="127.0.0.1"):
    token = secrets.token_urlsafe(24)
    # Bind first so port=0 (ephemeral) gets a real port before Host allow-listing.
    httpd = ThreadingHTTPServer((bind, port), make_handler(app, token, port, bind=bind))
    actual_port = httpd.server_address[1]
    if actual_port != port:
        httpd.RequestHandlerClass = make_handler(app, token, actual_port, bind=bind)
    httpd.daemon_threads = True
    return httpd
