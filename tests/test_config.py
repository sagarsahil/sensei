"""Config loading and example file sanity."""
import json
import os
import tempfile
import unittest
from unittest import mock

from core import adapters, config
from core.config import DEFAULTS, load_config, ui_defaults
from core.util import BASE_DIR


class ConfigTests(unittest.TestCase):
    def test_defaults_have_expected_shape(self):
        self.assertEqual(DEFAULTS["bind"], "127.0.0.1")
        self.assertEqual(DEFAULTS["port"], 8765)
        self.assertIn("scan", DEFAULTS)
        self.assertIn("adapters", DEFAULTS)
        self.assertIn("limits", DEFAULTS)

    def test_example_config_parses_and_covers_adapter_keys(self):
        path = os.path.join(BASE_DIR, "config.example.json")
        with open(path) as f:
            example = json.load(f)
        self.assertIsInstance(example, dict)
        for key in adapters.BY_KEY:
            self.assertIn(key, example["adapters"], f"config.example.json missing adapters.{key}")
            self.assertIn(key, DEFAULTS["adapters"], f"DEFAULTS missing adapters.{key}")

    def test_load_config_cli_overrides(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = load_config({"port": 9001, "bind": "127.0.0.1", "no_browser": True, "no_scan": True}, base_dir=tmp)
        self.assertEqual(cfg["port"], 9001)
        self.assertFalse(cfg["open_browser"])
        self.assertFalse(cfg["scan_on_start"])
        self.assertTrue(os.path.isabs(cfg["data_dir"]))

    def test_load_config_from_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "config.json"), "w") as f:
                json.dump({"port": 9111, "scan": {"ping_workers": 8}}, f)
            cfg = load_config(base_dir=tmp)
        self.assertEqual(cfg["port"], 9111)
        self.assertEqual(cfg["scan"]["ping_workers"], 8)
        # Unrelated defaults preserved
        self.assertEqual(cfg["bind"], "127.0.0.1")

    def test_env_overrides(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, {"SENSEI_PORT": "8222", "SENSEI_NO_BROWSER": "1"}):
                cfg = load_config(base_dir=tmp)
        self.assertEqual(cfg["port"], 8222)
        self.assertFalse(cfg["open_browser"])

    def test_ui_defaults(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = load_config(base_dir=tmp)
        ui = ui_defaults(cfg)
        self.assertEqual(set(ui), {
            "monitoring", "scanIntervalMin", "presenceIntervalSec",
            "quickPorts", "notifyNewDevices", "theme",
        })

    def test_adapter_enabled(self):
        cfg = {"adapters": {"roku": False, "sonos": True}}
        self.assertFalse(config.adapter_enabled(cfg, "roku"))
        self.assertTrue(config.adapter_enabled(cfg, "sonos"))
        self.assertTrue(config.adapter_enabled(cfg, "unknown_defaults_true"))


if __name__ == "__main__":
    unittest.main()
