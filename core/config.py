"""Load Sensei configuration: defaults → config.json → env → CLI."""
import copy
import json
import os

from .util import BASE_DIR

DEFAULTS = {
    "bind": "127.0.0.1",
    "port": 8765,
    "open_browser": True,
    "scan_on_start": True,
    "data_dir": None,
    "iface": None,
    "cidr_override": None,
    "monitoring": True,
    "notify_new_devices": True,
    "theme": "light",
    "scan": {
        "interval_min": 15,
        "presence_interval_sec": 60,
        "quick_ports": True,
        "ping_workers": 96,
        "port_workers": 64,
        "mdns_seconds": 3.5,
        "ssdp_seconds": 3.0,
        "max_subnet_hosts": 1024,
    },
    "limits": {
        "max_events": 1000,
        "max_history": 720,
    },
    "adapters": {
        "samsung": True,
        "sonos": True,
        "airplay": True,
        "dlna": True,
        "roku": True,
        "kasa": True,
        "printer": True,
        "router": True,
        "chromecast": True,
        "thismac": True,
    },
}

CONFIG_FILENAMES = ("config.json", "config.local.json")


def _deep_merge(base, overlay):
    out = copy.deepcopy(base)
    for k, v in (overlay or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        elif v is not None:
            out[k] = v
    return out


def _load_file(path):
    if not path or not os.path.isfile(path):
        return {}
    with open(path) as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError(f"Config must be a JSON object: {path}")
    return data


def config_paths(base_dir=None):
    root = base_dir or BASE_DIR
    return [os.path.join(root, name) for name in CONFIG_FILENAMES]


def load_config(cli=None, base_dir=None):
    """Merge defaults, optional config files, env vars, and CLI overrides."""
    cfg = copy.deepcopy(DEFAULTS)
    root = base_dir or BASE_DIR
    for path in config_paths(root):
        cfg = _deep_merge(cfg, _load_file(path))

    env_port = os.environ.get("SENSEI_PORT")
    if env_port:
        cfg["port"] = int(env_port)
    env_bind = os.environ.get("SENSEI_BIND")
    if env_bind:
        cfg["bind"] = env_bind
    env_data = os.environ.get("SENSEI_DATA_DIR")
    if env_data:
        cfg["data_dir"] = env_data
    if os.environ.get("SENSEI_NO_BROWSER", "").lower() in ("1", "true", "yes"):
        cfg["open_browser"] = False
    if os.environ.get("SENSEI_NO_SCAN", "").lower() in ("1", "true", "yes"):
        cfg["scan_on_start"] = False

    cli = cli or {}
    if cli.get("port") is not None:
        cfg["port"] = cli["port"]
    if cli.get("bind") is not None:
        cfg["bind"] = cli["bind"]
    if cli.get("data_dir") is not None:
        cfg["data_dir"] = cli["data_dir"]
    if cli.get("no_browser"):
        cfg["open_browser"] = False
    if cli.get("no_scan"):
        cfg["scan_on_start"] = False
    if cli.get("config"):
        cfg = _deep_merge(cfg, _load_file(cli["config"]))

    data_dir = cfg.get("data_dir") or os.path.join(root, "data")
    cfg["data_dir"] = os.path.abspath(os.path.expanduser(data_dir))
    cfg["port"] = int(cfg["port"])
    cfg["scan"]["ping_workers"] = max(1, int(cfg["scan"]["ping_workers"]))
    cfg["scan"]["port_workers"] = max(1, int(cfg["scan"]["port_workers"]))
    cfg["scan"]["max_subnet_hosts"] = max(2, int(cfg["scan"]["max_subnet_hosts"]))
    cfg["limits"]["max_events"] = max(100, int(cfg["limits"]["max_events"]))
    cfg["limits"]["max_history"] = max(60, int(cfg["limits"]["max_history"]))
    return cfg


def ui_defaults(cfg):
    """Settings keys persisted in state.json / shown in the UI."""
    return {
        "monitoring": bool(cfg.get("monitoring", True)),
        "scanIntervalMin": int(cfg["scan"]["interval_min"]),
        "presenceIntervalSec": int(cfg["scan"]["presence_interval_sec"]),
        "quickPorts": bool(cfg["scan"]["quick_ports"]),
        "notifyNewDevices": bool(cfg.get("notify_new_devices", True)),
        "theme": cfg.get("theme") or "dark",
    }


def adapter_enabled(cfg, key):
    return bool((cfg.get("adapters") or {}).get(key, True))
