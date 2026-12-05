#!/usr/bin/env python3
"""Sensei: local network discovery, monitoring and device control.

Run:  python3 sensei.py            (opens http://127.0.0.1:8765)
      python3 sensei.py --port 9000 --no-browser
      python3 sensei.py --config /path/to/config.json
"""
import argparse
import os
import resource
import subprocess
import sys
import threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core import util  # noqa: E402
from core.config import load_config  # noqa: E402


def _open_browser(url):
    if sys.platform == "darwin":
        subprocess.run(["open", url], check=False)
    elif sys.platform.startswith("linux"):
        subprocess.run(["xdg-open", url], check=False)
    else:
        subprocess.run(["open", url], check=False)


def main():
    ap = argparse.ArgumentParser(description="Sensei network manager")
    ap.add_argument("--port", type=int, default=None, help="HTTP port (default 8765)")
    ap.add_argument("--bind", default=None, help="Bind address (default 127.0.0.1)")
    ap.add_argument("--config", default=None, help="Path to a JSON config file")
    ap.add_argument("--data-dir", default=None, help="Directory for state.json and scans")
    ap.add_argument("--no-browser", action="store_true", help="don't open the browser")
    ap.add_argument("--no-scan", action="store_true", help="don't scan at startup")
    args = ap.parse_args()

    cfg = load_config({
        "port": args.port,
        "bind": args.bind,
        "data_dir": args.data_dir,
        "no_browser": args.no_browser,
        "no_scan": args.no_scan,
        "config": args.config,
    })
    util.set_data_dir(cfg["data_dir"])

    # Import after data_dir is set so Store/printer paths resolve correctly.
    from core.app import App  # noqa: E402
    from core.server import serve  # noqa: E402

    if sys.platform != "darwin":
        print(
            "Sensei currently targets macOS (dns-sd, arp, ipconfig).\n"
            "Linux/Windows support is planned; discovery may fail on this platform.",
            flush=True,
        )

    # Port fingerprinting opens many sockets at once.
    soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    try:
        resource.setrlimit(resource.RLIMIT_NOFILE, (min(4096, hard), hard))
    except (ValueError, OSError):
        pass

    app = App(cfg)
    try:
        httpd = serve(app, cfg["port"], bind=cfg["bind"])
    except OSError as e:
        sys.exit(
            f"Could not listen on {cfg['bind']}:{cfg['port']} ({e}). "
            "Is Sensei already running? Try --port."
        )

    url = f"http://{cfg['bind']}:{cfg['port']}/"
    print(f"\n  Sensei is running at {url}\n  Data: {cfg['data_dir']}\n  Press Ctrl+C to stop.\n", flush=True)
    if cfg["scan_on_start"]:
        app.start_scan("startup")
    app.start_monitor()
    if cfg["open_browser"]:
        threading.Timer(0.6, lambda: _open_browser(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Sensei…")
    finally:
        if app.media:
            app.media.stop()
        app.store.save()


if __name__ == "__main__":
    main()
