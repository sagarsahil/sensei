"""OS-specific networking, mDNS, and host posture."""
import sys

_IMPL = None


def _load():
    global _IMPL
    if _IMPL is not None:
        return _IMPL
    if sys.platform == "darwin":
        from . import darwin as impl
    elif sys.platform == "win32":
        from . import windows as impl
    else:
        # linux and other unix-likes
        from . import linux as impl
    _IMPL = impl
    return _IMPL


def platform_id():
    return _load().NAME


def host_label():
    return _load().HOST_LABEL


def open_browser(url):
    return _load().open_browser(url)


def network_info(iface=None, cidr_override=None, max_subnet_hosts=1024):
    return _load().network_info(iface=iface, cidr_override=cidr_override,
                                max_subnet_hosts=max_subnet_hosts)


def ping(ip, timeout_ms=800):
    return _load().ping(ip, timeout_ms=timeout_ms)


def ping_stats(ip, count=5):
    return _load().ping_stats(ip, count=count)


def traceroute(ip):
    return _load().traceroute(ip)


def arp_table():
    return _load().arp_table()


def mdns_available():
    return _load().mdns_available()


def mdns_service_types(seconds=3.0):
    return _load().mdns_service_types(seconds=seconds)


def mdns_browse(types, seconds=3.5):
    return _load().mdns_browse(types, seconds=seconds)


def host_posture():
    return _load().host_posture()
