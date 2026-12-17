import json, os, sqlite3, subprocess, sys, threading, time
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "data" / "pitchoracle.sqlite3"
STATIC_DIR = ROOT / "static"
SYNC_LOCK = threading.Lock()

def run_sync():
    if not SYNC_LOCK.acquire(blocking=False):
        return False
    try:
        subprocess.run([sys.executable, str(ROOT / "scripts" / "ingest_global_data.py")], check=False)
        return True
    finally:
        SYNC_LOCK.release()

def auto_scheduler():
    while True:
        time.sleep(12 * 3600)
        run_sync()

class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(STATIC_DIR), **kwargs)
    def send_json(self, obj, status=200):
        raw = json.dumps(obj).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)
    def do_GET(self):
        p = urlparse(self.path).path
        if p == "/health":
            return self.send_json({"ok": True})
        if p == "/api/fixtures":
            if not DB_PATH.exists():
                run_sync()
            conn = sqlite3.connect(DB_PATH)
            conn.execute("CREATE TABLE IF NOT EXISTS snapshots (id INTEGER PRIMARY KEY, updated_at TEXT, payload TEXT)")
            row = conn.execute("SELECT updated_at, payload FROM snapshots LIMIT 1").fetchone()
            conn.close()
            return self.send_json({"updated_at": row[0] if row else None, "fixtures": json.loads(row[1]) if row else []})
        return super().do_GET()
    def do_POST(self):
        if urlparse(self.path).path == "/api/sync":
            ok = run_sync()
            return self.send_json({"status": "ok" if ok else "busy"})
        return self.send_json({"error": "not found"}, 404)

if __name__ == "__main__":
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not DB_PATH.exists():
        run_sync()
    threading.Thread(target=auto_scheduler, daemon=True).start()
    port = int(os.environ.get("PORT", "8789"))
    print(f"PitchOracle cloud-ready on 0.0.0.0:{port}")
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()
