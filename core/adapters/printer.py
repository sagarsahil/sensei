"""Network printers: IPP status/ink, test page, eSCL scanning, HP LEDM ink fallback."""
import os
import re
import struct
import time
import urllib.error
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime

from ..util import DATA_DIR, http, strip_ns

KEY = "printer"
LABEL = "Printer"


def _scan_dir():
    path = os.path.join(DATA_DIR, "scans")
    os.makedirs(path, exist_ok=True)
    return path


# Kept for server imports; recomputed when modules load after set_data_dir().
SCAN_DIR = os.path.join(DATA_DIR, "scans")


def _svc(dev, *types):
    for t in types:
        for s in dev.get("services", []):
            if s["type"] == t:
                return s
    return None


def detect(dev, app):
    return bool(_svc(dev, "_ipp._tcp", "_ipps._tcp", "_uscan._tcp", "_uscans._tcp")) or 631 in (dev.get("ports") or [])


# ---------------------------------------------------------------- IPP

def _attr(tag, name, value):
    n = name.encode()
    v = value if isinstance(value, bytes) else str(value).encode()
    return bytes([tag]) + struct.pack(">H", len(n)) + n + struct.pack(">H", len(v)) + v


def _ipp_endpoint(dev):
    s = _svc(dev, "_ipp._tcp")
    tls = False
    if not s:
        s = _svc(dev, "_ipps._tcp")
        tls = bool(s)
    port = (s or {}).get("port", 631)
    rp = (s or {}).get("txt", {}).get("rp", "ipp/print")
    scheme = "https" if tls else "http"
    url = f"{scheme}://{dev['ip']}:{port}/{rp}"
    uri = f"{'ipps' if tls else 'ipp'}://{dev['ip']}:{port}/{rp}"
    return url, uri


def _ipp(dev, op, extra=b"", doc=b""):
    url, uri = _ipp_endpoint(dev)
    body = (b"\x02\x00" + struct.pack(">H", op) + struct.pack(">I", int(time.time()) & 0xFFFF) + b"\x01"
            + _attr(0x47, "attributes-charset", "utf-8") + _attr(0x48, "attributes-natural-language", "en")
            + _attr(0x45, "printer-uri", uri) + extra + b"\x03" + doc)
    _, _, resp = http(url, body, {"Content-Type": "application/ipp"}, "POST", timeout=15, raw=True)
    return _parse_ipp(resp)


def _parse_ipp(data):
    status = struct.unpack(">H", data[2:4])[0]
    i = 8
    attrs, last = {}, None
    while i < len(data):
        tag = data[i]
        i += 1
        if tag == 0x03:
            break
        if tag < 0x10:
            continue
        nl = struct.unpack(">H", data[i:i + 2])[0]
        i += 2
        name = data[i:i + nl].decode("utf-8", "replace")
        i += nl
        vl = struct.unpack(">H", data[i:i + 2])[0]
        i += 2
        raw = data[i:i + vl]
        i += vl
        if tag in (0x21, 0x23) and vl == 4:
            val = struct.unpack(">i", raw)[0]
        elif tag == 0x22:
            val = raw != b"\x00"
        elif 0x40 <= tag <= 0x49 or tag in (0x35, 0x36):
            val = raw.decode("utf-8", "replace")
        else:
            val = raw.hex()
        if name:
            last = name
            attrs[name] = [val]
        elif last:
            attrs[last].append(val)
    return status, attrs


STATES = {3: "Idle", 4: "Printing", 5: "Stopped"}
COLORS = {"cyan": "#06b6d4", "magenta": "#d946ef", "yellow": "#facc15", "black": "#111827",
          "photo-black": "#111827", "tri-color": "linear-gradient(90deg,#06b6d4,#d946ef,#facc15)"}


def _marker_color(c):
    """IPP marker-colors look like '#00FFFF' or '#00FFFF#FF00FF#FFFF00' (tri-colour)."""
    cols = re.findall(r"#[0-9A-Fa-f]{6}", c or "")
    if len(cols) > 1:
        return f"linear-gradient(90deg,{','.join(cols)})"
    return cols[0] if cols else "#64748b"


def _ink_ledm(dev):
    """HP LEDM fallback for ink levels."""
    try:
        _, _, body = http(f"http://{dev['ip']}/DevMgmt/ConsumableConfigDyn.xml", timeout=4)
        root = ET.fromstring(body.encode())
    except Exception:
        return []
    out = []
    for el in root.iter():
        if strip_ns(el.tag) != "ConsumableInfo":
            continue
        d = {strip_ns(c.tag): (c.text or "").strip() for c in el.iter()}
        if d.get("ConsumablePercentageLevelRemaining"):
            color = d.get("MarkerColor", d.get("ConsumableLabelCode", "")).lower()
            out.append({"name": d.get("ConsumableLabelCode") or color.title(), "level": int(d["ConsumablePercentageLevelRemaining"]),
                        "color": COLORS.get(color.replace("cyanmagentayellow", "tri-color"), "#64748b")})
    return out


def info(dev, app):
    out = {"canPrint": bool(_svc(dev, "_ipp._tcp", "_ipps._tcp")) or 631 in (dev.get("ports") or []),
           "canScan": bool(_svc(dev, "_uscan._tcp", "_uscans._tcp"))}
    if out["canPrint"]:
        try:
            _, a = _ipp(dev, 0x000B, _attr(0x44, "requested-attributes", "all"))
            g = lambda k, d=None: (a.get(k) or [d])[0]
            out.update(
                state=STATES.get(g("printer-state"), "Unknown"),
                reasons=[r for r in a.get("printer-state-reasons", []) if r != "none"],
                makeModel=g("printer-make-and-model"), location=g("printer-location"),
                adminUrl=g("printer-more-info"), accepting=g("printer-is-accepting-jobs"),
                queued=g("queued-job-count", 0), formats=a.get("document-format-supported", []),
                firmware=g("printer-firmware-string-version"), message=g("printer-state-message"),
            )
            names, levels, colors = a.get("marker-names", []), a.get("marker-levels", []), a.get("marker-colors", [])
            out["ink"] = [{"name": n, "level": levels[i] if i < len(levels) else None,
                           "color": _marker_color(colors[i] if i < len(colors) else "")}
                          for i, n in enumerate(names)]
        except Exception as e:
            out["error"] = f"IPP query failed: {e}"
    if not out.get("ink"):
        out["ink"] = _ink_ledm(dev)
    if out["canScan"]:
        try:
            out["scanner"] = _scanner_status(dev)
        except Exception as e:
            out["scanner"] = {"state": "unreachable", "error": str(e)}
    sd = _scan_dir()
    out["scans"] = sorted((f for f in os.listdir(sd) if not f.startswith(".")), reverse=True)[:10] if os.path.isdir(sd) else []
    return out


def _test_pdf(lines):
    def esc(s):
        s = s.encode("ascii", "replace").decode()
        return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    c = ["BT /F1 26 Tf 72 712 Td (Sensei test page) Tj ET"]
    y = 670
    for ln in lines:
        c.append(f"BT /F1 12 Tf 72 {y} Td ({esc(ln)}) Tj ET")
        y -= 20
    for i, rgb in enumerate(("0 1 1", "1 0 1", "1 1 0", "0 0 0")):
        c.append(f"{rgb} rg {72 + i * 120} 420 100 60 re f")
    c.append("0 0 0 rg BT /F1 10 Tf 72 400 Td (Cyan          Magenta          Yellow          Black) Tj ET")
    content = "\n".join(c)
    objs = ["<< /Type /Catalog /Pages 2 0 R >>", "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
            f"<< /Length {len(content)} >>\nstream\n{content}\nendstream",
            "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out = b"%PDF-1.4\n"
    offs = []
    for n, o in enumerate(objs, 1):
        offs.append(len(out))
        out += f"{n} 0 obj\n{o}\nendobj\n".encode()
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    out += "".join(f"{o:010d} 00000 n \n" for o in offs).encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return out


# ---------------------------------------------------------------- eSCL scanning

def _escl_base(dev):
    s = _svc(dev, "_uscan._tcp") or _svc(dev, "_uscans._tcp")
    if not s:
        raise RuntimeError("This printer does not advertise a network scanner (eSCL).")
    tls = s["type"] == "_uscans._tcp"
    rs = str(s.get("txt", {}).get("rs", "eSCL")).strip("/")
    return f"{'https' if tls else 'http'}://{dev['ip']}:{s.get('port', 80)}/{rs}"


def _scanner_status(dev):
    _, _, body = http(_escl_base(dev) + "/ScannerStatus", timeout=4)
    st = re.search(r"<pwg:State>(\w+)</pwg:State>", body)
    adf = re.search(r"<scan:AdfState>(\w+)</scan:AdfState>", body)
    return {"state": st.group(1) if st else "Unknown", "adf": adf.group(1) if adf else None}


def _scan(dev, p):
    base = _escl_base(dev)
    fmt = "application/pdf" if p.get("format", "pdf") == "pdf" else "image/jpeg"
    color = {"color": "RGB24", "gray": "Grayscale8", "bw": "BlackAndWhite1"}.get(p.get("color", "color"), "RGB24")
    res = int(p.get("resolution", 300))
    source = "Feeder" if p.get("source") == "adf" else "Platen"
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<scan:ScanSettings xmlns:scan="http://schemas.hp.com/imaging/escl/2011/05/03" xmlns:pwg="http://www.pwg.org/schemas/2010/12/sm">
<pwg:Version>2.0</pwg:Version>
<pwg:ScanRegions><pwg:ScanRegion><pwg:ContentRegionUnits>escl:ThreeHundredthsOfInches</pwg:ContentRegionUnits>
<pwg:XOffset>0</pwg:XOffset><pwg:YOffset>0</pwg:YOffset><pwg:Width>2550</pwg:Width><pwg:Height>3300</pwg:Height></pwg:ScanRegion></pwg:ScanRegions>
<pwg:InputSource>{source}</pwg:InputSource>
<scan:ColorMode>{color}</scan:ColorMode>
<scan:XResolution>{res}</scan:XResolution><scan:YResolution>{res}</scan:YResolution>
<pwg:DocumentFormat>{fmt}</pwg:DocumentFormat><scan:DocumentFormatExt>{fmt}</scan:DocumentFormatExt>
</scan:ScanSettings>"""
    try:
        st, hdr, _ = http(base + "/ScanJobs", xml.encode(), {"Content-Type": "text/xml"}, "POST", timeout=20)
    except urllib.error.HTTPError as e:
        if e.code == 503:
            raise RuntimeError("The scanner is busy. Try again in a moment.")
        raise RuntimeError(f"Scanner refused the job (HTTP {e.code}).")
    loc = hdr.get("Location") or hdr.get("location")
    if not loc:
        raise RuntimeError("Scanner did not return a job location.")
    loc = urllib.parse.urljoin(base + "/", loc)
    data = None
    for _ in range(40):
        try:
            _, _, data = http(loc.rstrip("/") + "/NextDocument", timeout=120, raw=True)
            break
        except urllib.error.HTTPError as e:
            if e.code in (503, 409):
                time.sleep(1.5)
                continue
            raise RuntimeError(f"Scan failed (HTTP {e.code}).")
    if not data:
        raise RuntimeError("Scan timed out.")
    sd = _scan_dir()
    name = f"scan-{datetime.now():%Y%m%d-%H%M%S}.{'pdf' if fmt == 'application/pdf' else 'jpg'}"
    with open(os.path.join(sd, name), "wb") as f:
        f.write(data)
    return name


def action(dev, app, act, p):
    if act == "test_page":
        _, info_attrs = _ipp(dev, 0x000B, _attr(0x44, "requested-attributes", "document-format-supported"))
        if "application/pdf" not in info_attrs.get("document-format-supported", []):
            raise RuntimeError("This printer does not accept PDF over IPP, so Sensei can't send a test page.")
        lines = [f"Printer: {dev.get('name')} ({dev.get('ip')})", f"Sent by Sensei on {datetime.now():%Y-%m-%d %H:%M}",
                 "If you can read this, network printing works.", "Colour bars below show each ink."]
        extra = (_attr(0x42, "requesting-user-name", "Sensei") + _attr(0x42, "job-name", "Sensei test page")
                 + _attr(0x49, "document-format", "application/pdf"))
        status, attrs = _ipp(dev, 0x0002, extra, _test_pdf(lines))
        if status >= 0x0400:
            raise RuntimeError(f"Printer rejected the job (IPP status 0x{status:04x}).")
        app.store.event("action", f"Printed a test page on {dev.get('name')}", dev["id"])
        return {"ok": True, "jobId": (attrs.get("job-id") or [None])[0]}
    if act == "scan":
        name = _scan(dev, p)
        app.store.event("action", f"Scanned a document from {dev.get('name')}", dev["id"])
        return {"ok": True, "file": name}
    raise ValueError(f"Unknown action {act}")
