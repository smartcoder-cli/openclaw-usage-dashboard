# OpenClaw Usage Dashboard

A tiny, self‑contained dashboard that visualises OpenClaw token and cost usage.

## What it does
- Pulls usage data from your local OpenClaw gateway (`sessions.usage.timeseries`, `sessions.usage.logs`, `usage.cost`).
- Stores the data in **usage-data.json** (incrementally, so only new records are added).
- Serves an HTML page (`index.html`) with interactive Chart.js charts.
- A **Refresh** button triggers an incremental fetch without leaving the page.
- A small **stop** script (`stop.py`) cleanly shuts the web server down.

## Installation / prerequisites
- **Node.js** (>= 16) – provides the `openclaw` CLI used for RPC calls.
- **Python 3.11+** – runs the scripts.
- Both should be added to your `PATH`.

## Quick start (all platforms)
```bash
# Clone / copy the skill folder into your OpenClaw workspace
cd <your‑workspace>/skills/openclaw-usage-dashboard

# First run will create a default config file (config.json)
python server.py   # starts the server and opens the browser automatically
```

- Open the page at `http://127.0.0.1:8765/` (browser opens automatically).
- Click **🔄 Refresh Data** whenever you want the latest usage numbers.
- To stop the server:
```bash
python stop.py
```

## Configuration (config.json)
```json
{
  "port": 8765,
  "timeZone": "",   // leave empty → auto‑detect from OS
  "sessionKey": "main",
  "logLimit": 200,
  "minRefreshInterval": 60,
  "maxLogs": 500
}
```
Edit the file if you need a different port or want to change the refresh throttling.

## Security & de‑identification
- No OpenClaw authentication tokens are hard‑coded.
- The only path that is bundled is `usage-data.json`, which contains **your personal usage data**; it is **not** uploaded when you publish the skill.
- The script finds `openclaw.mjs` at runtime (via `node` resolution or common install locations), so the absolute path never appears in the source.

## Cross‑platform compatibility
- **Windows** – uses `netstat` to discover the server PID for shutdown.
- **macOS / Linux** – falls back to `lsof` (available on most Unix‑like systems) for the same purpose.
- All other code uses only the Python standard library and the `node` runtime, making it portable.

## License
MIT – you are free to fork, improve, and publish your own version.
