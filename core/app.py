"""Application core: scanning pipeline, monitoring loop, adapter dispatch, reports."""
import html
import ipaddress
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from . import adapters, discovery, platform as osplat, security
from .adapters import kasa as kasa_adapter
from .classify import TYPES, classify, display_name
from .config import DEFAULTS, ui_defaults
from .store import Bus, Store
from .tools import MediaShare, Tools
from .util import is_random_mac, now, pmap, vendor_for

STAGES = [("network", "Reading network settings"), ("sweep", "Finding devices"), ("names", "Looking up names"),
          ("bonjour", "Listening for Bonjour services"), ("upnp", "Querying UPnP devices"),
          ("ports", "Fingerprinting open ports"), ("identify", "Identifying devices"), ("security", "Running security checks")]


class App:
    def __init__(self, config=None):
        self.config = config or dict(DEFAULTS)
        self.bus = Bus()
        limits = self.config.get("limits") or {}
        self.store = Store(
            self.bus,
            settings_defaults=ui_defaults(self.config),
            max_events=limits.get("max_events"),
            max_history=limits.get("max_history"),
        )
        self.tools = Tools()
        self.cache = {}
        self.network = self.store.data.get("network") or {}
        self.network.setdefault("platform", osplat.platform_id())
        self.network.setdefault("hostLabel", osplat.host_label())
        self.network.setdefault("mdnsAvailable", osplat.mdns_available())
        self.media = MediaShare(self.network["ip"]) if self.network.get("ip") else None
        self.scan_lock = threading.Lock()
        self.scan_state = {"running": False, "stage": None, "progress": 0, "label": ""}
        self.findings, self.score, self.grade = [], 100, "A"
        self._stop = threading.Event()
        self.recompute_findings(publish=False)

    # ------------------------------------------------------------ public state
    def public_state(self):
        with self.store.lock:
            devs = []
            for d in self.store.devices.values():
                x = {k: v for k, v in d.items() if k not in ("history", "upnp")}
                x["upnpSummary"] = [
                    {k: desc.get(k) for k in ("friendlyName", "manufacturer", "modelName", "modelNumber", "deviceType", "location", "presentationURL")}
                    for desc in (d.get("upnp") or {}).get("descriptions", [])]
                x["upnpServer"] = sorted({r.get("server", "") for r in (d.get("upnp") or {}).get("responses", []) if r.get("server")})
                x["history"] = d.get("history", [])[-180:]
                devs.append(x)
            return {
                "devices": devs,
                "events": self.store.data["events"][-300:],
                "settings": self.store.settings,
                "network": self.network,
                "router": {k: v for k, v in (self.store.data.get("router") or {}).items() if k != "mappings"} | {
                    "mappings": [{k: v for k, v in m.items() if k not in ("control", "service")}
                                 for m in (self.store.data.get("router") or {}).get("mappings", [])]},
                "posture": self.store.data.get("posture") or {},
                "findings": self.findings, "score": self.score, "grade": self.grade,
                "scan": self.scan_state, "lastScan": self.store.data.get("lastScan"),
                "types": TYPES, "shares": self.media.list() if self.media else [],
            }

    def recompute_findings(self, publish=True):
        try:
            self.findings, self.score, self.grade = security.compute(self.store, self.network)
        except Exception:
            traceback.print_exc()
        if publish:
            self.bus.publish("state")

    # ------------------------------------------------------------ scanning
    def _progress(self, stage, frac=0.0):
        idx = [s[0] for s in STAGES].index(stage)
        self.scan_state.update(stage=stage, label=dict(STAGES)[stage],
                               progress=round((idx + min(1.0, frac)) / len(STAGES) * 100))
        self.bus.publish("scan", dict(self.scan_state))

    def start_scan(self, reason="manual"):
        if self.scan_state["running"]:
            return False
        threading.Thread(target=self.scan, args=(reason,), daemon=True).start()
        return True

    def scan(self, reason="manual"):
        if not self.scan_lock.acquire(blocking=False):
            return
        t0 = time.time()
        self.scan_state.update(running=True, progress=0, error=None)
        try:
            self._scan()
            dur = time.time() - t0
            online = sum(1 for d in self.store.devices.values() if d.get("online"))
            self.store.event("scan", f"Scan finished: {online} devices online ({dur:.0f}s)", extra={"reason": reason})
        except Exception as e:
            traceback.print_exc()
            self.scan_state["error"] = str(e)
            self.store.event("error", f"Scan failed: {e}", level="error")
        finally:
            self.scan_state.update(running=False, progress=100, stage=None, label="")
            self.scan_lock.release()
            self.store.save()
            self.bus.publish("scan", dict(self.scan_state))
            self.bus.publish("state")

    def _scan(self):
        st = self.store
        scan_cfg = self.config.get("scan") or {}
        self._progress("network")
        net = discovery.network_info(
            iface=self.config.get("iface"),
            cidr_override=self.config.get("cidr_override"),
            max_subnet_hosts=int(scan_cfg.get("max_subnet_hosts") or 1024),
        )
        self.network = net
        st.data["network"] = net
        if not self.media or self.media.lan_ip != net["ip"]:
            self.media = MediaShare(net["ip"])

        # Run sweep, Bonjour and SSDP concurrently.
        self._progress("sweep")
        mdns_s = float(scan_cfg.get("mdns_seconds") or 3.5)
        ssdp_s = float(scan_cfg.get("ssdp_seconds") or 3.0)
        ping_workers = int(scan_cfg.get("ping_workers") or 96)
        with ThreadPoolExecutor(max_workers=3) as ex:
            f_sweep = ex.submit(
                discovery.ping_sweep, net["cidr"],
                lambda f: self._progress("sweep", f), ping_workers)
            f_mdns = ex.submit(lambda: discovery.mdns_browse(
                discovery.mdns_service_types(seconds=min(3.0, mdns_s)), seconds=mdns_s))
            f_ssdp = ex.submit(lambda: discovery.ssdp_discover(ssdp_s))
            latencies = f_sweep.result()
            arp = discovery.arp_table()
            # macOS hides the ARP table from some Python builds (e.g. Anaconda) for privacy.
            net["arpAvailable"] = bool(arp)
            net["mdnsAvailable"] = osplat.mdns_available()
            net["platform"] = osplat.platform_id()
            net["hostLabel"] = osplat.host_label()
            self._progress("names")
            names = discovery.reverse_dns(list(arp) + [net["ip"]])
            self._progress("bonjour")
            mdns = f_mdns.result()
            self._progress("upnp")
            ssdp = f_ssdp.result()

        # Build the live set keyed by IP
        live = {}
        for ip, a in arp.items():
            live[ip] = {"mac": a["mac"]}
        live[net["ip"]] = {"mac": net["mac"], "isSelf": True}
        for ip in latencies:
            live.setdefault(ip, {"mac": None})
        for r in mdns:
            live.setdefault(r["ip"], {"mac": None})
        for ip in ssdp:
            live.setdefault(ip, {"mac": None})
        subnet = ipaddress.IPv4Network(net["cidr"])
        live = {ip: v for ip, v in live.items() if ipaddress.IPv4Address(ip) in subnet}

        # Ports
        self._progress("ports")
        ports = {}
        port_workers = int(scan_cfg.get("port_workers") or 64)
        if st.settings.get("quickPorts", True):
            ports = discovery.scan_ports(
                list(live), list(discovery.QUICK_PORTS), timeout=0.5, workers=port_workers)
        http_targets = [(ip, p) for ip, ps in ports.items() for p in ps if p in (80, 443, 8080, 8443, 3000, 5000)]
        http_info = {}
        for (ip, p), res in zip(http_targets, pmap(lambda t: discovery.http_probe(*t), http_targets, 32)):
            if res:
                http_info.setdefault(ip, []).append(res)
        ssh_targets = [ip for ip, ps in ports.items() if 22 in ps]
        ssh = dict(zip(ssh_targets, pmap(lambda ip: discovery.banner(ip, 22), ssh_targets, 16)))
        kasa_targets = [ip for ip, ps in ports.items() if 9999 in ps]
        kasa = {}
        for ip, info in zip(kasa_targets, pmap(lambda ip: _try(lambda: kasa_adapter.sysinfo(ip)), kasa_targets, 8)):
            if info:
                kasa[ip] = info
        samsung_ips = [ip for ip, ps in ports.items() if 8001 in ps]
        samsung = {}
        for ip, info in zip(samsung_ips, pmap(lambda ip: _try(lambda: adapters.samsung._rest_info(ip)), samsung_ips, 4)):
            if info:
                samsung[ip] = info.get("device", {})

        # Merge
        self._progress("identify")
        t = now()
        by_ip = {}
        with st.lock:
            ip_index = {d.get("ip"): d for d in st.devices.values()}
            seen_ids = set()
            for ip, base in live.items():
                mac = base.get("mac")
                if not mac and ip in samsung and samsung[ip].get("wifiMac"):
                    mac = samsung[ip]["wifiMac"].lower()
                dev_id = (mac or f"ip-{ip}").replace(":", "")
                dev = st.devices.get(dev_id)
                if not dev and not mac and ip in ip_index:
                    dev = ip_index[ip]
                    dev_id = dev["id"]
                is_new = dev is None
                if is_new:
                    dev = st.devices[dev_id] = {"id": dev_id, "firstSeen": t, "tags": [], "notes": ""}
                seen_ids.add(dev_id)
                prev_ip = dev.get("ip")
                dev.update({
                    "ip": ip, "mac": mac, "online": True, "lastSeen": t, "missed": 0,
                    "latency": latencies.get(ip), "hostname": (names.get(ip) or "").split(".")[0] or dev.get("hostname"),
                    "fqdn": names.get(ip), "vendor": vendor_for(mac) or dev.get("vendorOverride"),
                    "randomMac": bool(mac and is_random_mac(mac)), "isSelf": bool(base.get("isSelf")),
                    "services": [r for r in mdns if r["ip"] == ip] or dev.get("services", []),
                    "upnp": ssdp.get(ip) or dev.get("upnp") or {},
                    "http": http_info.get(ip, []),
                    "sshBanner": ssh.get(ip, ""),
                })
                if st.settings.get("quickPorts", True):
                    dev["ports"] = ports.get(ip, [])
                if ip in kasa:
                    dev["kasa"] = {"alias": kasa[ip].get("alias"), "model": kasa[ip].get("model")}
                if ip in samsung:
                    dev["samsungInfo"] = samsung[ip]
                if base.get("isSelf"):
                    dev["hostname"] = net["hostname"]
                    dev["computerName"] = net.get("computerName")
                cls = classify(dev, net.get("gateway"))
                dev["classification"] = cls
                dev["type"] = dev.get("typeOverride") or cls["type"]
                dev["name"] = display_name(dev)
                dev["adapters"] = adapters.detect_all(dev, self)
                st.add_sample(dev, True, latencies.get(ip))
                by_ip[ip] = dev
                if is_new:
                    if st.data.get("baseline"):
                        st.event("device_new", f"New device joined: {dev['name']} ({ip})", dev_id, "warn")
                        if st.settings.get("notifyNewDevices"):
                            self.bus.publish("notify", {"title": "New device on your network",
                                                        "body": f"{dev['name']} ({ip}, {dev.get('vendor') or 'unknown maker'})",
                                                        "device": dev_id})
                elif prev_ip and prev_ip != ip:
                    st.event("device_ip", f"{dev['name']} moved from {prev_ip} to {ip}", dev_id)
                if dev.get("wasOffline"):
                    dev["wasOffline"] = False
                    st.event("device_online", f"{dev['name']} is back online", dev_id)

            for dev_id, dev in st.devices.items():
                if dev_id in seen_ids:
                    continue
                dev["missed"] = dev.get("missed", 0) + 1
                st.add_sample(dev, False, None)
                if dev.get("online") and dev["missed"] >= 2:
                    dev["online"] = False
                    dev["wasOffline"] = True
                    st.event("device_offline", f"{dev.get('name')} went offline", dev_id)

        # Router + this Mac posture feed the security engine
        self._progress("security")
        gw = by_ip.get(net.get("gateway"))
        if gw:
            _try(lambda: adapters.router.refresh(gw, self))
        _try(lambda: st.data.__setitem__("posture", adapters.thismac.posture()))
        st.data["lastScan"] = now()
        if not st.data.get("baseline"):
            st.data["baseline"] = now()
        self.recompute_findings(publish=False)

    # ------------------------------------------------------------ monitoring
    def start_monitor(self):
        threading.Thread(target=self._monitor, daemon=True).start()

    def _monitor(self):
        last_presence = 0
        while not self._stop.wait(5):
            s = self.store.settings
            try:
                if s.get("monitoring") and not self.scan_state["running"]:
                    last = self.store.data.get("lastScan") or 0
                    if now() - last > max(2, int(s.get("scanIntervalMin", 15))) * 60:
                        self.scan(reason="scheduled")
                        continue
                if s.get("monitoring") and now() - last_presence > max(20, int(s.get("presenceIntervalSec", 60))):
                    last_presence = now()
                    self._presence()
            except Exception:
                traceback.print_exc()

    def _presence(self):
        devs = [d for d in self.store.devices.values() if d.get("ip") and not self.scan_state["running"]]
        workers = int((self.config.get("scan") or {}).get("ping_workers") or 96)
        results = pmap(lambda d: (d, discovery.ping(d["ip"], 700)), devs, min(48, workers))
        with self.store.lock:
            for d, lat in results:
                # Phones often ignore pings while asleep; presence only refines latency for online devices.
                if lat is not None:
                    d["latency"] = lat
                    d["lastSeen"] = now()
                    self.store.add_sample(d, True, lat)
                    if not d.get("online"):
                        d["online"], d["missed"], d["wasOffline"] = True, 0, False
                        self.store.event("device_online", f"{d.get('name')} is back online", d["id"])
        self.bus.publish("presence", {d["id"]: d.get("latency") for d, _ in results})

    # ------------------------------------------------------------ device ops
    def update_device(self, dev_id, patch):
        d = self.store.device(dev_id)
        if not d:
            raise KeyError("Unknown device")
        with self.store.lock:
            if "name" in patch:
                d["customName"] = patch["name"].strip() or None
            if "type" in patch:
                d["typeOverride"] = patch["type"] or None
                d["type"] = d["typeOverride"] or d.get("classification", {}).get("type", "unknown")
            if "tags" in patch:
                d["tags"] = [t.strip() for t in patch["tags"] if t.strip()][:12]
            if "notes" in patch:
                d["notes"] = patch["notes"][:4000]
            if "acknowledged" in patch:
                d["acknowledged"] = bool(patch["acknowledged"])
            d["name"] = display_name(d)
        self.store.save()
        self.recompute_findings()
        return d

    def forget_device(self, dev_id):
        with self.store.lock:
            d = self.store.devices.pop(dev_id, None)
        if d:
            self.store.event("device_forget", f"Forgot {d.get('name')}", dev_id)
            self.store.save()
            self.recompute_findings()

    def adapter_info(self, dev_id, key):
        d = self.store.device(dev_id)
        if not d:
            raise KeyError("Unknown device")
        return adapters.BY_KEY[key].info(d, self)

    def adapter_action(self, dev_id, key, act, params):
        d = self.store.device(dev_id)
        if not d:
            raise KeyError("Unknown device")
        res = adapters.BY_KEY[key].action(d, self, act, params or {})
        self.bus.publish("state")
        return res

    # ------------------------------------------------------------ report
    def report_html(self):
        s = self.public_state()
        esc = html.escape
        ts = datetime.now().strftime("%Y-%m-%d %H:%M")
        sev_color = {"high": "#e11d48", "medium": "#d97706", "low": "#0284c7", "info": "#64748b"}
        rows = "".join(
            f"<tr><td>{esc(d.get('name') or '')}</td><td>{esc(TYPES.get(d.get('type'), ''))}</td><td>{esc(d.get('ip') or '')}</td>"
            f"<td><code>{esc(d.get('mac') or '')}</code></td><td>{esc(d.get('vendor') or d.get('classification', {}).get('manufacturer') or '')}</td>"
            f"<td>{esc(d.get('classification', {}).get('model') or '')}</td><td>{', '.join(map(str, d.get('ports') or []))}</td>"
            f"<td>{'Online' if d.get('online') else 'Offline'}</td></tr>"
            for d in sorted(s["devices"], key=lambda d: tuple(int(x) for x in (d.get("ip") or "0.0.0.0").split(".")))
        )
        finds = "".join(
            f"<li><b style='color:{sev_color[f['severity']]}'>{f['severity'].upper()}</b> {esc(f['title'])}"
            f"<div class=m>{esc(f['detail'])}</div><div class=m>Fix: {esc(f['fix'])}</div></li>" for f in s["findings"]
        ) or "<li>No findings.</li>"
        n = s["network"]
        return f"""<!DOCTYPE html><html><head><meta charset=utf-8><title>Network report {ts}</title>
<style>body{{font:14px -apple-system,system-ui,sans-serif;margin:40px;color:#0f172a}}h1{{margin:0}}
table{{border-collapse:collapse;width:100%;margin-top:12px}}td,th{{border-bottom:1px solid #e2e8f0;padding:6px 8px;text-align:left;font-size:13px}}
th{{background:#f8fafc}}.m{{color:#475569;font-size:13px;margin:2px 0 0}}li{{margin:10px 0}}.k{{display:inline-block;margin-right:24px}}
code{{font-size:12px}}</style></head><body>
<h1>Network report</h1><p class=m>Generated by Sensei on {ts}</p>
<p><span class=k>Network <b>{esc(n.get('cidr', ''))}</b></span><span class=k>Gateway <b>{esc(n.get('gateway') or '')}</b></span>
<span class=k>Devices <b>{len(s['devices'])}</b></span><span class=k>Security score <b>{s['score']} ({s['grade']})</b></span></p>
<h2>Security findings</h2><ul>{finds}</ul>
<h2>Devices</h2><table><tr><th>Name</th><th>Type</th><th>IP</th><th>MAC</th><th>Maker</th><th>Model</th><th>Open ports</th><th>Status</th></tr>{rows}</table>
</body></html>"""


def _try(fn):
    try:
        return fn()
    except Exception:
        return None
