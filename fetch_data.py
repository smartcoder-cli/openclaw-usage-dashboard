"""OpenClaw Usage Dashboard - Data Fetcher
Standalone script to fetch/update usage data (incremental by default).
Usage: python fetch_data.py [--full]
"""
import json, os, sys, subprocess, re, time, threading, shutil

DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(DIR, "usage-data.json")
CONFIG_PATH = os.path.join(DIR, "config.json")

# --- Config ---
DEFAULT_CONFIG = {
    "port": 8765,
    "timeZone": "",        # empty = auto-detect from system
    "sessionKey": "main",
    "logLimit": 200,
    "minRefreshInterval": 60,
    "maxLogs": 500,
}

def load_config():
    """Load config.json, creating with defaults if missing."""
    if not os.path.exists(CONFIG_PATH):
        save_config(DEFAULT_CONFIG)
        return dict(DEFAULT_CONFIG)
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        # Fill in any missing keys from defaults
        for k, v in DEFAULT_CONFIG.items():
            cfg.setdefault(k, v)
        return cfg
    except (json.JSONDecodeError, IOError):
        return dict(DEFAULT_CONFIG)

def save_config(cfg):
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)

def get_timezone():
    """Get timezone string from config or auto-detect."""
    cfg = load_config()
    if cfg.get("timeZone"):
        return cfg["timeZone"]
    # Auto-detect from system
    import datetime
    local = datetime.datetime.now(datetime.timezone.utc).astimezone()
    return local.tzname() or "UTC"


def find_openclaw():
    """Find openclaw.mjs path dynamically. Cross-platform."""
    # 1. Check OPENCLAW_MJS env var
    env = os.environ.get("OPENCLAW_MJS")
    if env and os.path.isfile(env):
        return env

    # 2. Try `node -e "require.resolve('openclaw/openclaw.mjs')"` 
    try:
        r = subprocess.run(
            ["node", "-e", "console.log(require.resolve('openclaw/openclaw.mjs'))"],
            capture_output=True, text=True, timeout=5
        )
        if r.returncode == 0:
            path = r.stdout.strip()
            if os.path.isfile(path):
                return path
    except Exception:
        pass

    # 3. Common paths
    home = os.path.expanduser("~")
    candidates = []
    if sys.platform == "win32":
        appdata = os.environ.get("APPDATA", "")
        if appdata:
            candidates.append(os.path.join(appdata, "npm", "node_modules", "openclaw", "openclaw.mjs"))
    else:
        candidates.extend([
            os.path.join(home, ".nvm", "versions", "node", "default", "lib", "node_modules", "openclaw", "openclaw.mjs"),
            "/usr/local/lib/node_modules/openclaw/openclaw.mjs",
            "/usr/lib/node_modules/openclaw/openclaw.mjs",
        ])

    for path in candidates:
        if os.path.isfile(path):
            return path

    # 4. Fallback: just use "openclaw" from PATH (works if installed globally)
    # We'll use "node" + the CLI directly
    return None


def load_existing():
    if os.path.exists(DATA_PATH):
        try:
            with open(DATA_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            pass
    return {}


def save_data(data):
    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def rpc_call(method, params=None):
    """Call openclaw gateway RPC. Cross-platform."""
    mjs = find_openclaw()
    if mjs:
        cmd = ["node", mjs, "gateway", "call", method, "--json"]
    else:
        # Fallback: try openclaw CLI from PATH
        cmd = ["openclaw", "gateway", "call", method, "--json"]
    if params:
        cmd += ["--params", json.dumps(params)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=30, encoding="utf-8")
    if r.returncode == 0:
        raw = re.sub(r'\x1b\[[0-9;]*m', '', r.stdout.strip())
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            print(f"  ⚠ {method}: parse failed")
            return None
    print(f"  ⚠ {method}: exit {r.returncode}")
    return None


def merge_cost_daily(existing_daily, new_daily):
    existing_map = {d["date"]: d for d in existing_daily}
    for d in new_daily:
        existing_map[d["date"]] = d
    return sorted(existing_map.values(), key=lambda d: d["date"])


def merge_timeseries_points(existing_points, new_points):
    if not existing_points:
        return new_points
    last_ts = max(p["timestamp"] for p in existing_points)
    return existing_points + [p for p in new_points if p["timestamp"] > last_ts]


def merge_logs(existing_logs, new_logs, max_logs=500):
    if not existing_logs:
        return new_logs
    last_ts = max(l["timestamp"] for l in existing_logs)
    merged = existing_logs + [l for l in new_logs if l["timestamp"] > last_ts]
    return merged[-max_logs:]


def fetch_data(incremental=True):
    """Fetch data from gateway RPC. If incremental=True, merge with existing file."""
    cfg = load_config()
    tz = get_timezone()
    session_key = cfg.get("sessionKey", "main")
    log_limit = cfg.get("logLimit", 200)
    max_logs = cfg.get("maxLogs", 500)

    existing = load_existing() if incremental else {}
    mode = "incremental" if incremental else "full"
    print(f"Fetching data ({mode})...")

    # Parallel RPC calls
    results = [None, None, None]
    def _cost(): results[0] = rpc_call("usage.cost", {})
    def _ts(): results[1] = rpc_call("sessions.usage.timeseries", {"key": session_key, "timeZone": tz})
    def _logs(): results[2] = rpc_call("sessions.usage.logs", {"key": session_key, "limit": log_limit})

    threads = [
        threading.Thread(target=_cost),
        threading.Thread(target=_ts),
        threading.Thread(target=_logs),
    ]
    for t in threads: t.start()
    for t in threads: t.join(timeout=30)

    cost_new, ts_new, logs_new = results

    if cost_new:
        if "daily" in cost_new and "daily" in existing.get("cost", {}):
            cost_new["daily"] = merge_cost_daily(existing["cost"]["daily"], cost_new["daily"])
        if "days" in cost_new:
            cost_new["days"] = len(cost_new.get("daily", []))

    if ts_new and "points" in ts_new:
        if "points" in existing.get("timeseries", {}):
            ts_new["points"] = merge_timeseries_points(existing["timeseries"]["points"], ts_new["points"])

    if logs_new and "logs" in logs_new:
        if "logs" in existing.get("logs", {}):
            logs_new["logs"] = merge_logs(existing["logs"]["logs"], logs_new["logs"], max_logs)

    result = {
        "fetchedAt": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime()),
        "cost": cost_new or existing.get("cost", {}),
        "timeseries": ts_new or existing.get("timeseries", {}),
        "logs": logs_new or existing.get("logs", {}),
    }
    save_data(result)
    print(f"✅ Data saved to {DATA_PATH}")
    print(f"   Days: {len(result.get('cost',{}).get('daily',[]))}, "
          f"Points: {len(result.get('timeseries',{}).get('points',[]))}, "
          f"Logs: {len(result.get('logs',{}).get('logs',[]))}")
    return result


if __name__ == "__main__":
    full = "--full" in sys.argv
    fetch_data(incremental=not full)
