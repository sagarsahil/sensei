# Sensei

A local network manager: discovers every device on your network, identifies it, watches it, flags security problems, and lets you control the devices that speak a local protocol.

No third-party dependencies. Python 3 standard library + a small web UI.

## Platforms

| OS | Support | Notes |
|---|---|---|
| **macOS** | Full | Prefer `/usr/bin/python3` so the ARP table is readable. |
| **Linux** | Full (best-effort mDNS) | Needs `ip`/`ping`. Install **Avahi** (`avahi-browse`) for Bonjour/mDNS names. |
| **Windows** | Full (best-effort mDNS) | Needs Python 3. Install **Bonjour Print Services** for mDNS; otherwise ARP/UPnP/ports still work. |

Host security posture: full on macOS; basic (firewall + listening ports) on Linux/Windows.

## Run

**macOS**

```bash
./start.command
# or
./start.sh
# or
/usr/bin/python3 sensei.py
```

**Linux**

```bash
./start.sh
# optional mDNS:
# sudo apt install avahi-utils   # Debian/Ubuntu
# sudo dnf install avahi-tools   # Fedora
```

**Windows**

```bat
start.bat
```

```powershell
.\start.ps1
```

```bat
python sensei.py
```

It opens `http://127.0.0.1:8765`. Useful flags:

| Flag | Meaning |
|---|---|
| `--port 9000` | Listen on another port |
| `--bind 127.0.0.1` | Bind address (default localhost only) |
| `--no-browser` | Don't open a browser tab |
| `--no-scan` | Skip the startup scan |
| `--config path.json` | Load an extra JSON config file |
| `--data-dir path` | Where to write `state.json` and scans |

On macOS, prefer Apple's Python (`/usr/bin/python3`). Some other builds (Anaconda, for example) are blocked from reading the ARP table, which hides hardware addresses and makers. Sensei shows a warning if that happens.

## Configuration

Copy the example and edit locally (the real file is gitignored):

```bash
cp config.example.json config.json
```

Highlights from `config.example.json`:

- `port` / `bind` / `open_browser` / `scan_on_start`
- `data_dir` — override storage location (or set `SENSEI_DATA_DIR`)
- `iface` / `cidr_override` — pin the network interface or scan range
- `scan.*` — intervals, worker counts, mDNS/SSDP timeouts, subnet size cap
- `limits.*` — event and latency-history retention
- `adapters.*` — enable/disable device control modules

Environment overrides: `SENSEI_PORT`, `SENSEI_BIND`, `SENSEI_DATA_DIR`, `SENSEI_NO_BROWSER`, `SENSEI_NO_SCAN`.

CLI flags win over the config file.

## Privacy and local data

Runtime data is **never** meant for git:

| Path | Contents |
|---|---|
| `data/state.json` | Devices, names, tags, pairing tokens, events |
| `data/oui.json` | Optional IEEE vendor database |
| `data/scans/` | Printer/scanner output |
| `config.json` | Your local overrides |

Fresh clones start empty: Sensei creates `data/state.json` on first run. Do not commit personal network inventories.

## What it does

| Area | Details |
|---|---|
| Discovery | Ping sweep, ARP/neighbor table, reverse DNS, mDNS/Bonjour (when available), UPnP/SSDP, light TCP port fingerprint (~35 ports), HTTP titles, SSH banners. |
| Identification | Device type, maker and model from evidence, with reasons shown. Override type, rename, tag and annotate. |
| Dashboard | Online count, security score, public IP and router uptime, gateway latency, quick controls, findings, activity. |
| Devices | Table or card view, filters, search, sorting, JSON export. |
| Map | Interactive radial map with pan and zoom. |
| Security | Risky open ports, router UPnP forwards, DNS checks, new/unidentified devices, host firewall and listening services. |
| Monitoring | Background re-scans and presence pings, optional browser notifications. |
| Reports | Shareable HTML report and full JSON export. |

## Device controls

| Device | Controls |
|---|---|
| Samsung Tizen TVs | Pair, remote, apps, URL, text, Wake-on-LAN |
| Sonos | Playback, volume, groups, play URL |
| AirPlay 1 (Apple TV 2/3) | Video/photo cast, transport |
| DLNA renderers | Cast URL, transport, volume |
| Roku | Remote keys and app launcher |
| Printers (IPP) / scanners (eSCL) | Status, ink, test page, scan |
| Router (UPnP IGD) | Public IP, uptime, port-forward removal |
| TP-Link Kasa plugs | On/off, status light, reboot |
| This computer | Host posture and listening services (Sensei never runs admin commands) |

Cloud-only devices (Blink, myQ, Nest, Echo) are identified and monitored but can't be controlled locally.

## Security model

- Listens on `127.0.0.1` only by default. Host and Origin headers are checked to block DNS rebinding and cross-site requests.
- Every API call needs a random per-launch token embedded in the page.
- Local files you choose to cast are served to the LAN on a separate port, at an unguessable URL, until you stop sharing or quit.
- Actions that change something ask for confirmation.
- Data lives under `data/` (or `SENSEI_DATA_DIR`).

## Keyboard

`⌘K` or `/` search · `r` rescan · `d` dashboard · `l` devices · `m` map · `s` security · `a` activity · `Esc` close

## Tests

```bash
python3 run_tests.py
```

Stdlib only (no pytest). CI runs this on Linux, macOS, and Windows for every PR to `main`.

## Contributing

**PRs are welcome — especially new device adapters.** If you own gear Sensei can only identify today (Hue, Shelly, Home Assistant, Denon, Synology, …), teaching it a local control protocol is the highest-impact contribution.

See **[CONTRIBUTING.md](CONTRIBUTING.md)** for how to add an adapter (`detect` / `info` / `action`), run tests, and open a pull request.

```text
https://github.com/sagarsahil/sensei/pulls
```

Please never commit `data/state.json` or other personal network data.

## License

Use and share freely for personal and educational use. Keep other people's network data private.
