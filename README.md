# Sensei

A local network manager for macOS: discovers every device on your network, identifies it, watches it, flags security problems, and lets you control the devices that speak a local protocol.

No third-party dependencies. Python 3 standard library + a small web UI.

> **Platform:** macOS is supported today. Linux and Windows are planned (step 2).

## Run

```bash
./start.command
```

or

```bash
./start.sh
```

or

```bash
/usr/bin/python3 sensei.py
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
| Discovery | Ping sweep, ARP table, reverse DNS, Bonjour/mDNS service browsing, UPnP/SSDP device descriptions, light TCP port fingerprint (~35 ports), HTTP titles, SSH banners. Runs in ~15 s on a /24. |
| Identification | Device type, maker and model from all the evidence above, with the reasons shown. Override type, rename, tag and annotate any device. |
| Dashboard | Online count, security score, public IP and router uptime, gateway latency, quick controls, device types, top findings, recent activity, slowest responders. |
| Devices | Table or card view, type and status filters, search, sorting, JSON export. |
| Map | Interactive radial map: router at the centre, extenders, devices grouped by type, new-device pulses, finding markers. Pan and zoom. |
| Device drawer | Overview (identity, evidence, tags, notes), Controls, Ports, Services (Bonjour TXT records, UPnP), Activity (latency chart, presence strip, events), Tools (ping, traceroute, deep port scan, HTTP check, Wake-on-LAN). |
| Security | Risky open ports (databases, Telnet, RDP, ADB…), router UPnP port forwards (with one-click removal), DNS checks, new and unidentified devices, this Mac's firewall, stealth mode, FileVault, SIP, Gatekeeper and exposed services. Score and grade. |
| Monitoring | Background re-scans and presence pings, new-device / offline / back-online events, optional browser notifications. |
| Reports | Shareable HTML report and full JSON export. |

## Device controls

| Device | Controls |
|---|---|
| Samsung Tizen TVs | Pair, full remote (D-pad, volume, channels, media keys, HDMI inputs, power), list and launch apps, open a URL in the TV browser, type text, Wake-on-LAN. |
| Sonos | Now playing with artwork, play/pause/next/previous, volume, mute, join and leave groups, play an audio URL. |
| AirPlay 1 (Apple TV 2/3) | Play a video URL, play a local video file, show a photo, pause/resume/stop/seek. |
| DLNA renderers (TVs etc.) | Cast a media URL, transport, volume. |
| Roku | Remote keys and app launcher. |
| Printers (IPP) / scanners (eSCL) | Status, ink levels, test page, scan to PDF or JPEG. |
| Router (UPnP IGD) | Public IP, uptime, port forwards with removal. |
| TP-Link Kasa plugs | On/off, status light, reboot. |
| This Mac | Security posture and listening services, with the Terminal commands to fix issues (Sensei never runs admin commands). |

Cloud-only devices (Blink, myQ, Nest, Echo) are identified and monitored but can't be controlled locally.

## Security model

- Listens on `127.0.0.1` only by default. Host and Origin headers are checked to block DNS rebinding and cross-site requests.
- Every API call needs a random per-launch token embedded in the page.
- Local files you choose to cast are served to the LAN on a separate port, at an unguessable URL, until you stop sharing or quit.
- Actions that change something (power, removing port forwards, printing, scanning, rebooting) ask for confirmation.
- Data lives under `data/` (or `SENSEI_DATA_DIR`).

## Keyboard

`⌘K` or `/` search · `r` rescan · `d` dashboard · `l` devices · `m` map · `s` security · `a` activity · `Esc` close

## License

Use and share freely for personal and educational use. Keep other people's network data private.
