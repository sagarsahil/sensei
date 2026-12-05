# Contributing to Sensei

Thanks for wanting to help. **Pull requests are welcome** — especially new **device adapters**. Sensei is most useful when people who own a protocol (Hue, Home Assistant, Shelly, Denon, Yamaha, Philips TV, Synology, …) teach it how to talk to that gear.

## What we want most

1. **New adapters** under `core/adapters/` (highest impact)
2. Better device **classification** hints in `core/classify.py`
3. Platform fixes in `core/platform/` (Linux / Windows / macOS)
4. UI polish in `web/` that stays lightweight
5. Docs and examples

If you’re unsure whether an idea fits, open an issue first — or just send a small PR.

## Ground rules

- **Keep it stdlib-only.** No new third-party Python packages unless there is a very strong reason (discuss in the PR).
- **Never commit local data.** `data/state.json`, pairing tokens, scans, and `config.json` are gitignored for a reason. Don’t paste personal network dumps into issues/PRs.
- **Don’t weaken security defaults.** Stay bound to localhost unless the user opts in; keep the session token checks.
- **Match existing style.** Small modules, clear errors, no drive-by refactors in the same PR as a feature.

## Adding a device adapter (recommended)

Adapters are how Sensei controls a device after discovery. Look at a simple one first: [`core/adapters/roku.py`](core/adapters/roku.py).

### 1. Create the module

Add `core/adapters/yourdevice.py` that exports:

| Symbol | Purpose |
|---|---|
| `KEY` | Short id, e.g. `"shelly"` (used in config and the UI) |
| `LABEL` | Human label, e.g. `"Shelly"` |
| `detect(dev, app)` | Return `True` if this adapter applies to `dev` |
| `info(dev, app)` | Return a JSON-serializable dict for the Controls UI |
| `action(dev, app, act, params)` | Run a named action; return a small result dict |

`dev` is the device record (ip, ports, services, upnp, classification, …).  
`app` is the running app (store, media share, config, …).

**Detection tips:** prefer stable signals — open ports, mDNS service types (`dev["services"]`), UPnP device types, HTTP banners, or vendor/model from classification. Avoid false positives on unrelated gear.

**Actions:** raise `ValueError("…")` for bad input; let unexpected network errors bubble (the API layer turns them into error toasts). Destructive actions (power off, reboot, delete) should be obvious in naming so the UI can confirm.

### 2. Register it

In [`core/adapters/__init__.py`](core/adapters/__init__.py):

- import your module
- append it to `ALL`

In [`config.example.json`](config.example.json) and `DEFAULTS["adapters"]` in [`core/config.py`](core/config.py), add:

```json
"yourdevice": true
```

### 3. Wire the UI (if it needs custom controls)

If `info()` / `action()` need more than a generic dump, add a renderer in [`web/app.js`](web/app.js):

- `ADAPTERS.yourdevice = { label: "…", icon: "…" }`
- `CTL.yourdevice = (info) => \`…\`` buttons that call `data-act="ctl"` with your `data-key` / `data-action` / `data-params`

Reuse patterns from Roku, Kasa, or Sonos. Keep markup consistent with existing controls.

### 4. Optional: identification

If discovery often mislabels the device, add a high-confidence rule in [`core/classify.py`](core/classify.py) (ports, service types, hostname patterns, UPnP manufacturer/model).

### 5. Test locally

```bash
# macOS
/usr/bin/python3 sensei.py --no-browser

# Linux / Windows
python3 sensei.py --no-browser
```

Open `http://127.0.0.1:8765`, scan, open your device, exercise Controls. Confirm the adapter can be disabled via `config.json` → `adapters.yourdevice: false`.

## Tests (required before merge)

Sensei uses the **Python standard library** `unittest` suite — no pytest install needed.

```bash
python3 run_tests.py
# or
python3 -m unittest discover -s tests -v
```

GitHub Actions runs the same suite on **Linux, macOS, and Windows** for every PR to `main`. Please run tests locally before opening a PR; CI must be green to merge.

When you add an adapter, extend tests if you introduce shared helpers or classification rules. At minimum, registry tests will already assert your module exports `KEY` / `LABEL` / `detect` / `info` / `action` and is listed in `config.example.json`.

## Pull request checklist

- [ ] `python3 run_tests.py` passes
- [ ] Adapter (or change) works against a real device when possible
- [ ] Registered in `ALL` + `config.example.json` / config defaults
- [ ] No secrets, `state.json`, or home-network dumps
- [ ] Stdlib only
- [ ] Short PR description: device type, protocol, how to detect, actions supported
- [ ] Note any limitations (cloud-only APIs, auth, OS quirks)

## PR title tips

- `Add Shelly adapter (HTTP RPC on/off + status)`
- `Classify Denon receivers via _http._tcp + port 8080`
- `Fix Windows ARP parsing for incomplete entries`

## Code of conduct (short)

Be respectful. Assume good intent. Focus on the code and the devices. Harassment or spam PRs will be closed.

## License / credit

By contributing, you agree your changes can be distributed with Sensei under the same terms as the rest of the project. Call out any third-party protocol docs you relied on in the PR.
