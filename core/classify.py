"""Turn raw discovery evidence into a device type, display name and model."""
import re

from .util import is_random_mac

TYPES = {
    "router": "Router", "network": "Network / Wi-Fi", "tv": "TV", "streamer": "Streaming box",
    "speaker": "Speaker", "camera": "Camera", "printer": "Printer", "computer": "Computer",
    "phone": "Phone", "tablet": "Tablet", "wearable": "Wearable", "smarthome": "Smart home",
    "plug": "Smart plug", "game": "Game console", "nas": "Storage / NAS", "server": "Server",
    "unknown": "Unknown",
}

# Service types whose instance names make good display names, best first.
NAME_SERVICES = ["_airplay._tcp", "_googlecast._tcp", "_ipp._tcp", "_ipps._tcp", "_printer._tcp",
                 "_uscan._tcp", "_sonos._tcp", "_spotify-connect._tcp", "_hap._tcp", "_raop._tcp",
                 "_companion-link._tcp", "_smb._tcp", "_device-info._tcp", "_ssh._tcp", "_http._tcp"]


def _service_types(dev):
    return {s["type"] for s in dev.get("services", [])}


def _txt(dev, stype, key):
    for s in dev.get("services", []):
        if s["type"] == stype and key in s.get("txt", {}):
            return s["txt"][key]
    return None


def _ssdp(dev):
    descs = (dev.get("upnp") or {}).get("descriptions", [])
    man = " ".join(d.get("manufacturer", "") for d in descs).lower()
    model = " ".join(f"{d.get('modelName', '')} {d.get('modelDescription', '')}" for d in descs).lower()
    dtypes = " ".join(" ".join(d.get("devices", [])) for d in descs).lower()
    server = " ".join(r.get("server", "") for r in (dev.get("upnp") or {}).get("responses", [])).lower()
    return man, model, dtypes, server


def classify(dev, gateway=None):
    """Returns dict(type, confidence, evidence[list], model, manufacturer)."""
    best = {"type": "unknown", "confidence": 0}
    evidence = []

    def hit(t, conf, why):
        evidence.append({"type": t, "why": why, "confidence": conf})
        if conf > best["confidence"]:
            best.update(type=t, confidence=conf)

    host = (dev.get("hostname") or "").lower()
    # Everything name-like we know, for pattern matching (hostname, Bonjour names, UPnP names).
    corpus = " ".join([host] + [s.get("name", "") for s in dev.get("services", [])] + [
        f"{d.get('friendlyName', '')} {d.get('modelName', '')}" for d in (dev.get("upnp") or {}).get("descriptions", [])]).lower()
    vendor = (dev.get("vendor") or "").lower()
    st = _service_types(dev)
    ports = set(dev.get("ports") or [])
    man, model, dtypes, server = _ssdp(dev)
    airplay_model = _txt(dev, "_airplay._tcp", "model") or _txt(dev, "_raop._tcp", "am") or ""

    if dev.get("isSelf"):
        hit("computer", 100, "This computer (running Sensei)")
    if gateway and dev.get("ip") == gateway:
        hit("router", 98, "Default gateway for this network")
    if "internetgatewaydevice" in dtypes:
        hit("router", 80, "Advertises a UPnP Internet Gateway")
    if re.search(r"e3200|extender|mesh|eero|orbi|deco|velop|repeater|\bap\b", corpus):
        hit("network", 85, "Name looks like a Wi-Fi extender / mesh node")
    if "arcadyan" in vendor and not (gateway and dev.get("ip") == gateway):
        hit("network", 60, "Arcadyan hardware (Verizon router/extender maker)")

    if "_samsungmsf._tcp" in st or (("samsung" in man or "samsung" in server) and
                                    ("mediarenderer" in dtypes or "tv" in model or 8001 in ports)):
        hit("tv", 95, "Samsung Smart TV services (MSF / DLNA renderer)")
    if 8001 in ports and 8002 in ports:
        hit("tv", 70, "Samsung TV API ports 8001/8002 open")
    if airplay_model.lower().startswith("appletv"):
        hit("streamer", 95, f"AirPlay model {airplay_model}")
    if "_googlecast._tcp" in st:
        md = (_txt(dev, "_googlecast._tcp", "md") or "").lower()
        if "tv" in md or "chromecast" in md:
            hit("streamer", 90, f"Google Cast device ({md})")
        elif "speaker" in md or "home" in md or "nest" in md:
            hit("speaker", 85, f"Google Cast speaker ({md})")
        else:
            hit("streamer", 70, "Google Cast receiver")
    if "_roku-rcp._tcp" in st or ("roku" in man) or (8060 in ports and "roku" in server):
        hit("streamer", 90, "Roku")
    if "_sonos._tcp" in st or "sonos" in man or "sonos" in vendor or 1400 in ports and "sonos" in server:
        hit("speaker", 95, "Sonos speaker")
    if re.search(r"\b(echo|amazon-)", host) or host.startswith("amazon"):
        hit("smarthome", 65, "Amazon device (Echo/Fire family)")

    if st & {"_ipp._tcp", "_ipps._tcp", "_printer._tcp", "_pdl-datastream._tcp", "_uscan._tcp"} or 9100 in ports:
        hit("printer", 92, "Advertises printing/scanning services")
    if re.search(r"^hp[0-9a-f]{6}|printer|epson|brother|canon", host):
        hit("printer", 70, "Printer-style hostname")

    if re.search(r"blink|camera|cam\b|-cam|ring-|arlo|wyze|eufy|reolink", corpus):
        hit("camera", 88, "Camera name")
    if 554 in ports and best["type"] == "unknown":
        hit("camera", 50, "RTSP video port open")
    if re.search(r"myq", host) or "chamberlain" in vendor:
        hit("smarthome", 88, "Chamberlain myQ garage controller")
    if re.search(r"hs1\d\d|kp\d{3}|kasa|plug|wemo", host) or 9999 in ports:
        hit("plug", 88, "TP-Link Kasa / smart plug")
    if "nest" in vendor or re.fullmatch(r"[0-9a-f]{14}[a-z0-9]{2}", host or ""):
        hit("smarthome", 70, "Google Nest device")
    if "_matter._tcp" in st or "_hap._tcp" in st:
        hit("smarthome", 55, "Matter / HomeKit accessory")
    if "philips hue" in vendor or "_hue._tcp" in st:
        hit("smarthome", 85, "Philips Hue bridge")

    if re.search(r"iphone|android|galaxy|pixel|oneplus|redmi", corpus):
        hit("phone", 88, "Phone name")
    if re.search(r"ipad|tablet|kindle|fire-", corpus):
        hit("tablet", 85, "Tablet name")
    if re.search(r"watch", host):
        hit("wearable", 85, "Watch hostname")
    if re.fullmatch(r"mac(-\d+)?|.*s-mac", host):
        hit("computer", 75, "Mac hostname")
    if re.search(r"familyhub|fridge|refrigerator|washer|dryer|oven|dishwasher|thermostat|ecobee", corpus):
        hit("smarthome", 82, "Smart appliance")
    if re.search(r"macbook|imac|mac-?mini|mac-?studio|-air\b|-pro\b|desktop-|laptop|-pc\b|thinkpad|surface|m\d-plus", corpus):
        hit("computer", 80, "Computer name")
    if 62078 in ports:
        hit("phone", 72, "Apple mobile sync port (iPhone / iPad)")
    if 139 in ports and 445 in ports:
        hit("computer", 62, "Windows file sharing (SMB + NetBIOS)")
    if "_spotify-connect._tcp" in st and best["type"] == "unknown":
        hit("speaker", 45, "Spotify Connect speaker")
    if st & {"_smb._tcp", "_afpovertcp._tcp", "_rfb._tcp", "_sftp-ssh._tcp"} or 445 in ports and 3389 in ports:
        hit("computer", 55, "File sharing / remote desktop services")
    if re.search(r"xbox|playstation|ps[45]|nintendo|switch", host):
        hit("game", 85, "Game console hostname")
    if re.search(r"synology|qnap|nas\b|diskstation", host) or 5001 in ports and "synology" in server:
        hit("nas", 85, "NAS")
    if "raspberry" in vendor:
        hit("server", 60, "Raspberry Pi")
    if 22 in ports and best["type"] == "unknown":
        hit("server", 35, "SSH server")

    if dev.get("mac") and is_random_mac(dev["mac"]) and best["type"] == "unknown":
        hit("phone", 40, "Private (randomized) Wi-Fi address: usually a phone, tablet or watch")

    # Model / manufacturer summary
    model_name = ""
    manufacturer = ""
    for d in (dev.get("upnp") or {}).get("descriptions", []):
        if d.get("modelName") and not model_name:
            model_name = d.get("modelName") + (f" {d['modelNumber']}" if d.get("modelNumber") and d["modelNumber"] not in d["modelName"] else "")
        if d.get("manufacturer") and not manufacturer:
            manufacturer = d["manufacturer"]
    if airplay_model and not model_name:
        model_name = airplay_model
    am = _txt(dev, "_airplay._tcp", "manufacturer")
    if am:
        manufacturer = am
    ty = _txt(dev, "_ipp._tcp", "ty") or _txt(dev, "_printer._tcp", "ty")
    if ty:
        model_name = ty
    if dev.get("samsungInfo"):
        model_name = dev["samsungInfo"].get("modelName") or model_name
        manufacturer = "Samsung"
    if dev.get("kasa"):
        model_name = dev["kasa"].get("model") or model_name
        manufacturer = "TP-Link"
    if not manufacturer and dev.get("vendor"):
        manufacturer = dev["vendor"]

    return {
        "type": best["type"],
        "confidence": best["confidence"],
        "evidence": sorted(evidence, key=lambda e: -e["confidence"])[:6],
        "model": model_name.strip(),
        "manufacturer": manufacturer,
    }


GENERIC_NAME = re.compile(r"^(spotifyconnect|spotify connect)( #?\d+)?$|^[0-9A-F]{12}$", re.I)


def _pretty_host(h):
    h = h.split(".")[0]
    if re.fullmatch(r"[0-9a-f\-]{12,}", h) or re.fullmatch(r"[0-9a-f]{14}[a-z0-9]{2}", h):
        return ""  # serial-number style names (e.g. Nest) aren't helpful
    h = re.sub(r"-[0-9a-f]{12}$", "", h)  # e3200-04a222de302b -> e3200
    return h


def display_name(dev):
    if dev.get("customName"):
        return dev["customName"]
    if dev.get("isSelf"):
        if dev.get("computerName"):
            return dev["computerName"]
        for s in dev.get("services", []):
            if s["type"] in ("_companion-link._tcp", "_airplay._tcp", "_raop._tcp"):
                return s["name"].split("@")[-1]
    if dev.get("samsungInfo", {}).get("name"):
        return re.sub(r"^\[TV\]\s*", "", dev["samsungInfo"]["name"])
    if dev.get("kasa", {}).get("alias"):
        return dev["kasa"]["alias"]
    if dev.get("sonosRoom"):
        return dev["sonosRoom"]
    services = dev.get("services", [])
    for stype in NAME_SERVICES:
        for s in services:
            if s["type"] == stype:
                if stype == "_googlecast._tcp" and s.get("txt", {}).get("fn"):
                    return s["txt"]["fn"]
                n = s["name"].split("@")[-1].strip()
                if n and not re.fullmatch(r"[0-9a-f\-]{16,}", n, re.I) and not GENERIC_NAME.match(n):
                    return n
    for d in (dev.get("upnp") or {}).get("descriptions", []):
        fn = d.get("friendlyName", "")
        if fn and not fn.startswith(dev.get("ip", "~")):
            return re.sub(r"^\[TV\]\s*", "", fn)
    h = _pretty_host(dev.get("hostname") or "")
    if h:
        return h
    if dev.get("vendor"):
        return f"{dev['vendor']} device"
    return dev.get("ip") or "Unknown device"
