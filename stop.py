"""Stop the OpenClaw Usage Dashboard server.
Works on Windows, macOS and Linux.
"""
import os, sys, signal, subprocess, platform

DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, DIR)
from fetch_data import load_config

cfg = load_config()
PORT = cfg.get("port", 8765)

def find_pids_windows():
    cmd = f"netstat -ano | findstr :{PORT}"
    r = subprocess.run(cmd, capture_output=True, text=True, shell=True)
    pids = set()
    for line in r.stdout.strip().splitlines():
        parts = line.strip().split()
        if len(parts) >= 5 and "LISTENING" in line:
            try:
                pids.add(int(parts[-1]))
            except ValueError:
                pass
    return pids

def find_pids_unix():
    # lsof -i :PORT
    cmd = ["lsof", f"-i:{PORT}"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    pids = set()
    for line in r.stdout.strip().splitlines()[1:]:  # skip header
        parts = line.split()
        if len(parts) >= 2:
            try:
                pids.add(int(parts[1]))
            except ValueError:
                pass
    return pids

if __name__ == "__main__":
    system = platform.system().lower()
    if system.startswith('win'):
        pids = find_pids_windows()
    else:
        pids = find_pids_unix()

    if not pids:
        print(f"No process listening on port {PORT}.")
        sys.exit(0)

    for pid in pids:
        try:
            os.kill(pid, signal.SIGTERM)
            print(f"Killed PID {pid}")
        except Exception as e:
            print(f"Failed to kill {pid}: {e}")
    print(f"✅ Dashboard server stopped (port {PORT}).")
