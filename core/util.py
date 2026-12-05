"""Shared helpers: shell commands, HTTP, SOAP, MAC/vendor handling."""
import csv
import html
import io
import json
import os
import re
import socket
import ssl
import subprocess
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from xml.sax.saxutils import escape as xml_escape

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")


def set_data_dir(path):
    """Point runtime storage at path (created if missing). Call before Store/App init."""
    global DATA_DIR, _OUI_PATH, _oui_cache
    DATA_DIR = os.path.abspath(os.path.expanduser(path))
    os.makedirs(DATA_DIR, exist_ok=True)
    _OUI_PATH = os.path.join(DATA_DIR, "oui.json")
    _oui_cache = None
    return DATA_DIR


os.makedirs(DATA_DIR, exist_ok=True)

INSECURE_TLS = ssl.create_default_context()
INSECURE_TLS.check_hostname = False
INSECURE_TLS.verify_mode = ssl.CERT_NONE


def now():
    return time.time()


def run(cmd, timeout=10):
    """Run a command and return stdout ('' on any failure)."""
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.stdout
    except Exception:
        return ""


def run_for(cmd, seconds):
    """Run a long-lived command (e.g. dns-sd browse) for N seconds and return its output."""
    try:
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    except Exception:
        return ""
    time.sleep(seconds)
    p.terminate()
    try:
        out, _ = p.communicate(timeout=2)
    except Exception:
        p.kill()
        out = ""
    return out or ""


def with_timeout(fn, timeout, default=None):
    """Run fn() in a thread and give up after timeout seconds."""
    result = [default]

    def target():
        try:
            result[0] = fn()
        except Exception:
            pass

    t = threading.Thread(target=target, daemon=True)
    t.start()
    t.join(timeout)
    return result[0]


def pmap(fn, items, workers=32):
    items = list(items)
    if not items:
        return []
    with ThreadPoolExecutor(max_workers=min(workers, len(items))) as ex:
        return list(ex.map(fn, items))


# ---------------------------------------------------------------- HTTP / SOAP

def http(url, data=None, headers=None, method=None, timeout=4, raw=False):
    """Returns (status, headers, body). Raises urllib errors."""
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    ctx = INSECURE_TLS if url.startswith("https") else None
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
        body = r.read()
        return r.status, dict(r.headers), (body if raw else body.decode("utf-8", "replace"))


def http_json(url, timeout=4, **kw):
    _, _, body = http(url, timeout=timeout, **kw)
    return json.loads(body)


def strip_ns(tag):
    return tag.split("}", 1)[-1]


def soap(url, service, action, args=None, timeout=6):
    args = args or {}
    arg_xml = "".join(f"<{k}>{xml_escape(str(v))}</{k}>" for k, v in args.items())
    body = (
        '<?xml version="1.0" encoding="utf-8"?>'
        '<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" '
        's:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/"><s:Body>'
        f'<u:{action} xmlns:u="{service}">{arg_xml}</u:{action}></s:Body></s:Envelope>'
    )
    headers = {"Content-Type": 'text/xml; charset="utf-8"', "SOAPAction": f'"{service}#{action}"'}
    try:
        _, _, resp = http(url, body.encode(), headers, "POST", timeout)
    except urllib.error.HTTPError as e:
        txt = e.read().decode("utf-8", "replace")
        code = re.search(r"<errorCode>(\d+)</errorCode>", txt)
        desc = re.search(r"<errorDescription>(.*?)</errorDescription>", txt)
        raise RuntimeError(
            f"{action} failed: UPnP error {code.group(1) if code else e.code}"
            + (f" ({desc.group(1)})" if desc else "")
        )
    m = re.search(rf"<(?:\w+:)?{action}Response[^>]*>(.*)</(?:\w+:)?{action}Response>", resp, re.S)
    inner = m.group(1) if m else ""
    out = {}
    for mm in re.finditer(r"<(\w+)>(.*?)</\1>", inner, re.S):
        out[mm.group(1)] = html.unescape(mm.group(2))
    for mm in re.finditer(r"<(\w+)\s*/>", inner):
        out.setdefault(mm.group(1), "")
    return out


def html_title(body):
    m = re.search(r"<title[^>]*>(.*?)</title>", body or "", re.S | re.I)
    return html.unescape(m.group(1)).strip()[:120] if m else ""


# ---------------------------------------------------------------- MAC / vendor

def norm_mac(mac):
    if not mac:
        return None
    parts = re.split(r"[:-]", mac.strip().lower())
    if len(parts) != 6:
        return None
    try:
        return ":".join(f"{int(p, 16):02x}" for p in parts)
    except ValueError:
        return None


def is_random_mac(mac):
    """Locally administered bit set: usually a phone/tablet/watch 'private Wi-Fi address'."""
    try:
        return bool(int(mac.split(":")[0], 16) & 0x02)
    except Exception:
        return False


# A small seed table. Use Settings -> "Update vendor database" for the full IEEE list.
SEED_OUI = {
    "48A6B8": "Sonos", "5CAAFD": "Sonos", "949F3E": "Sonos", "B8E937": "Sonos", "000E58": "Sonos",
    "704F57": "TP-Link", "50C7BF": "TP-Link", "1C3BF3": "TP-Link", "B09575": "TP-Link",
    "D49DC0": "Samsung",
    "6C02E0": "HP",
    "0C9505": "Chamberlain (myQ)",
    "641666": "Google Nest", "18B430": "Google Nest",
    "B8F853": "Arcadyan (Verizon)", "04A222": "Arcadyan (Verizon)", "3CBDC5": "Arcadyan (Verizon)",
    "DC54D7": "Amazon", "08C224": "Amazon", "44D5CC": "Amazon (Blink)",
    "B827EB": "Raspberry Pi", "DCA632": "Raspberry Pi", "E45F01": "Raspberry Pi", "28CDC1": "Raspberry Pi",
    "001788": "Philips Hue", "ECB5FA": "Philips Hue",
    "245A4C": "Ubiquiti", "FCECDA": "Ubiquiti", "788A20": "Ubiquiti",
    "B0A737": "Roku",
    "005056": "VMware", "000C29": "VMware",
    "240AC4": "Espressif (IoT)", "30AEA4": "Espressif (IoT)", "A4CF12": "Espressif (IoT)", "84F3EB": "Espressif (IoT)",
}

_OUI_PATH = os.path.join(DATA_DIR, "oui.json")
_oui_cache = None


def _oui_table():
    global _oui_cache
    if _oui_cache is None:
        table = dict(SEED_OUI)
        if os.path.exists(_OUI_PATH):
            try:
                with open(_OUI_PATH) as f:
                    table.update(json.load(f))
            except Exception:
                pass
        _oui_cache = table
    return _oui_cache


def vendor_for(mac):
    if not mac or is_random_mac(mac):
        return None
    return _oui_table().get(mac.replace(":", "").upper()[:6])


def vendor_db_size():
    return len(_oui_table())


def clean_org(name):
    name = re.sub(r"[,.]?\s*(Co\.?,?\s*Ltd\.?|Inc\.?|Corporation|Corp\.?|LLC|Ltd\.?|GmbH|Limited|S\.A\.)\s*$", "", name.strip(), flags=re.I)
    return name.strip(" ,.")


def update_vendor_db():
    """Download the official IEEE OUI registry (about 6 MB)."""
    _, _, body = http("https://standards-oui.ieee.org/oui/oui.csv", timeout=60,
                      headers={"User-Agent": "Sensei/1.0"})
    table = {}
    for row in csv.DictReader(io.StringIO(body)):
        a = (row.get("Assignment") or "").upper()
        if len(a) == 6:
            table[a] = clean_org(row.get("Organization Name") or "")
    with open(_OUI_PATH, "w") as f:
        json.dump(table, f)
    global _oui_cache
    _oui_cache = None
    return len(table)


# ---------------------------------------------------------------- misc

def tcp_open(ip, port, timeout=0.5):
    try:
        with socket.create_connection((ip, port), timeout=timeout):
            return True
    except Exception:
        return False


def safe_filename(name):
    return re.sub(r"[^A-Za-z0-9._-]", "_", name)[:120]
