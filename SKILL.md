---
name: openclaw-usage-dashboard
description: Local dashboard for visualizing OpenClaw token/cost usage. Supports incremental refresh, daily/weekly/hourly/weekday stats, interactive Chart.js charts. Just run the script to open the dashboard in your browser.
homepage: https://github.com/yourname/openclaw-usage-dashboard
metadata: {"clawdbot":{"emoji":"📊","requires":{"bins":["node","python"]}}}
---

# OpenClaw Usage Dashboard

A lightweight, self‑contained dashboard that visualises OpenClaw token and cost usage.

## Features
- **Incremental data fetch** – only pulls new days / points / logs.
- **Local HTTP server** – `server.py` serves `index.html` with Chart.js charts.
- **Refresh button** – POST `/refresh` triggers a lightweight data update.
- **Stop script** – `stop.py` kills the server with a single command.
- **Cross‑platform** – works on Windows, macOS and Linux (uses `node`/`python` from PATH).

## Quick start (Windows / macOS / Linux)
```bash
# 1️⃣ Install prerequisites (Node.js and Python 3 are required)
# 2️⃣ Run the dashboard (will auto‑open the browser)
python server.py
# 3️⃣ When you need fresh data, click the "🔄 Refresh Data" button in the UI.
# 4️⃣ Stop the server
python stop.py
```

## Configuration
All configurable options live in `config.json` (created on first run). Available keys:
```json
{
  "port": 8765,
  "timeZone": "",          // empty = auto‑detect from system
  "sessionKey": "main",
  "logLimit": 200,
  "minRefreshInterval": 60,
  "maxLogs": 500
}
```
- **timeZone** – If left empty the script automatically detects the system timezone.
- **sessionKey** – OpenClaw session identifier (default `main`).
- **logLimit** – Number of log entries to pull on each refresh.
- **minRefreshInterval** – Minimum seconds between two refreshes (prevents excessive API calls).

## Security / De‑identification
- No hard‑coded OpenClaw tokens or personal paths are shipped.
- The script dynamically discovers the location of `openclaw.mjs` via `node` resolution or common install locations.
- All user‑specific data (`usage-data.json`) is stored locally and **not** published with the skill.

## Cross‑platform notes
- **Windows** – `stop.py` uses `netstat` to locate the listening PID and sends `SIGTERM`.
- **macOS / Linux** – `stop.py` falls back to `lsof -i :$PORT` to find the PID before sending `SIGTERM`.
- The code only relies on the standard library and the `node` runtime, so no platform‑specific packages are required.

## License
MIT – feel free to fork / improve.
