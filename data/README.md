# Local data (not committed)

Sensei writes runtime state here on first launch:

| Path | Purpose |
|---|---|
| `state.json` | Devices, events, UI settings, pairing tokens |
| `oui.json` | Optional IEEE vendor database (Settings → Update) |
| `scans/` | Printer/scanner output |

Copy `config.example.json` to `config.json` in the project root to override defaults. That file is gitignored.
