"""Device classification heuristics."""
import unittest

from core.classify import TYPES, classify, display_name


def _dev(**kw):
    base = {
        "id": "x", "ip": "192.168.1.50", "mac": "00:11:22:33:44:55",
        "hostname": None, "vendor": None, "ports": [], "services": [],
        "upnp": {}, "isSelf": False,
    }
    base.update(kw)
    return base


class ClassifyTests(unittest.TestCase):
    def test_types_include_unknown(self):
        self.assertIn("unknown", TYPES)
        self.assertIn("router", TYPES)

    def test_self_is_computer(self):
        c = classify(_dev(isSelf=True))
        self.assertEqual(c["type"], "computer")
        self.assertEqual(c["confidence"], 100)

    def test_gateway_is_router(self):
        c = classify(_dev(ip="192.168.1.1"), gateway="192.168.1.1")
        self.assertEqual(c["type"], "router")

    def test_roku_by_service(self):
        c = classify(_dev(services=[{"type": "_roku-rcp._tcp", "name": "Living Room", "txt": {}}], ports=[8060]))
        self.assertEqual(c["type"], "streamer")

    def test_sonos_by_vendor(self):
        c = classify(_dev(vendor="Sonos", ports=[1400],
                          upnp={"responses": [{"server": "Linux UPnP/1.0 Sonos/1"}], "descriptions": []}))
        self.assertEqual(c["type"], "speaker")

    def test_printer_by_ipp(self):
        c = classify(_dev(services=[{"type": "_ipp._tcp", "name": "HP", "txt": {}}], ports=[631]))
        self.assertEqual(c["type"], "printer")

    def test_kasa_by_port(self):
        c = classify(_dev(hostname="hs100", ports=[9999]))
        self.assertEqual(c["type"], "plug")

    def test_samsung_tv_ports(self):
        c = classify(_dev(ports=[8001, 8002]))
        self.assertEqual(c["type"], "tv")

    def test_display_name_prefers_custom(self):
        d = _dev(hostname="foo")
        d["customName"] = "Kitchen TV"
        d["classification"] = classify(d)
        d["type"] = d["classification"]["type"]
        self.assertEqual(display_name(d), "Kitchen TV")


if __name__ == "__main__":
    unittest.main()
