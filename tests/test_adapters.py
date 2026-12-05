"""Adapter contract and registration."""
import unittest
from unittest import mock

from core import adapters
from core.adapters import roku


class AdapterRegistryTests(unittest.TestCase):
    def test_all_registered_unique_keys(self):
        keys = [a.KEY for a in adapters.ALL]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(set(keys), set(adapters.BY_KEY))

    def test_each_adapter_exports_contract(self):
        for mod in adapters.ALL:
            with self.subTest(adapter=mod.KEY):
                self.assertTrue(isinstance(mod.KEY, str) and mod.KEY)
                self.assertTrue(isinstance(mod.LABEL, str) and mod.LABEL)
                self.assertTrue(callable(mod.detect))
                self.assertTrue(callable(mod.info))
                self.assertTrue(callable(mod.action))

    def test_detect_all_respects_config_disable(self):
        app = mock.Mock()
        app.config = {"adapters": {"roku": False}}
        dev = {
            "ports": [8060],
            "services": [{"type": "_roku-rcp._tcp", "name": "Roku", "txt": {}}],
            "classification": {"manufacturer": "Roku"},
            "isSelf": False,
        }
        self.assertIn("roku", adapters.detect_all(dev, mock.Mock(config={"adapters": {"roku": True}})))
        self.assertNotIn("roku", adapters.detect_all(dev, app))

    def test_roku_detect_true_and_false(self):
        app = mock.Mock()
        good = {
            "ports": [8060],
            "services": [{"type": "_roku-rcp._tcp", "name": "TV", "txt": {}}],
            "classification": {"manufacturer": ""},
        }
        bad = {"ports": [80], "services": [], "classification": {"manufacturer": ""}}
        self.assertTrue(roku.detect(good, app))
        self.assertFalse(roku.detect(bad, app))

    def test_thismac_detects_self_only(self):
        from core.adapters import thismac
        app = mock.Mock()
        self.assertTrue(thismac.detect({"isSelf": True}, app))
        self.assertFalse(thismac.detect({"isSelf": False}, app))

    def test_roku_action_rejects_unknown(self):
        app = mock.Mock()
        with self.assertRaises(ValueError):
            roku.action({"ip": "127.0.0.1"}, app, "not-a-real-action", {})


if __name__ == "__main__":
    unittest.main()
