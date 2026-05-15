"""OpenClaw Usage Dashboard - Web Server
Starts local HTTP server for the dashboard. Auto‑opens browser.
POST /refresh triggers incremental data fetch.
"""
import json, os, sys, time, threading, webbrowser
from http.server import HTTPServer, SimpleHTTPRequestHandler

DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(DIR, "usage-data.json")

# Import fetch function from sibling script
sys.path.insert(0, DIR)
from fetch_data import fetch_data, load_config

cfg = load_config()
PORT = cfg.get("port", 8765)
MIN_REFRESH_INTERVAL = cfg.get("minRefreshInterval", 60)  # seconds
_last_fetch_time = 0

class DashboardHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/refresh":
            self._handle_refresh()
            return
        super().do_GET()

    def do_POST(self):
        if self.path == "/refresh":
            self._handle_refresh()
            return
        self.send_error(405)

    def _handle_refresh(self):
        global _last_fetch_time
        now = time.time()
        if (now - _last_fetch_time) < MIN_REFRESH_INTERVAL:
            body = json.dumps({"ok": True, "fetchedAt": "skipped", "reason": "too recent"}).encode()
        else:
            try:
                data = fetch_data(incremental=True)
                _last_fetch_time = time.time()
                body = json.dumps({"ok": True, "fetchedAt": data["fetchedAt"]}).encode()
            except Exception as e:
                body = json.dumps({"ok": False, "error": str(e)}).encode()
        try:
            self.send_response(200 if b'"ok": true' in body else 500)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            self.wfile.flush()
        except BrokenPipeError:
            pass  # client disconnected early, that's fine

    def log_message(self, format, *args):
        msg = args[0] if args else ""
        if "/refresh" in str(msg):
            print(f"  {msg}")

if __name__ == "__main__":
    print(f"Starting dashboard at http://127.0.0.1:{PORT}/")
    print("Press Ctrl+C to stop.")

    def open_browser():
        time.sleep(1)
        webbrowser.open(f"http://127.0.0.1:{PORT}/index.html")
    threading.Thread(target=open_browser, daemon=True).start()

    os.chdir(DIR)
    server = HTTPServer(("127.0.0.1", PORT), DashboardHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
        server.server_close()
