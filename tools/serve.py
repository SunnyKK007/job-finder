"""Local static server that tells the browser not to cache, so a rebuilt page always shows its latest version.
It also lets the dashboard start a fresh job run:
  GET  /api/status   -> {"running", "started", "updated", "line", "now"}
  POST /api/refresh  -> starts run_daily.sh unless a run is already going
python3 tools/serve.py PORT DIRECTORY"""
import functools
import http.server
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCK = ROOT / "output" / ".run.lock"  # made and removed by run_daily.sh, so the 8:00 launchd run shows up too


def status():
    started = (LOCK / "started").read_text().strip() if (LOCK / "started").is_file() else None
    try:
        updated = json.loads((ROOT / "output" / "jobs.json").read_text())["updated"]
    except (OSError, ValueError, KeyError):
        updated = None
    try:
        line = (ROOT / "output" / "run.log").read_text(errors="replace").strip().splitlines()[-1][:160]
    except (OSError, IndexError):
        line = ""
    return {"running": LOCK.is_dir(), "started": started, "updated": updated, "line": line, "now": int(time.time())}


class NoCache(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store, must-revalidate")
        super().end_headers()

    def send_json(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/api/status":
            return self.send_json(200, status())
        if self.path == "/" and (Path(self.directory) / "dashboard.html").is_file():  # open the page, not a file list
            self.send_response(302)
            self.send_header("Location", "/dashboard.html")
            return self.end_headers()
        super().do_GET()

    def do_POST(self):
        if self.path != "/api/refresh":
            return self.send_json(404, {"error": "not found"})
        # Only this server's own page may start a run: the custom header forces a CORS preflight that
        # this server never answers, and the Origin check blocks any other site that tries anyway.
        origin = self.headers.get("Origin", "")
        if self.headers.get("X-Job-Finder") != "1" or origin not in ("", f"http://{self.headers.get('Host', '')}"):
            return self.send_json(403, {"error": "forbidden"})
        if not LOCK.is_dir():
            subprocess.Popen(["/bin/zsh", str(ROOT / "run_daily.sh")], cwd=ROOT, start_new_session=True,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            for _ in range(30):  # wait for the script to take the lock so the first status poll sees it
                if LOCK.is_dir():
                    break
                time.sleep(0.1)
        self.send_json(202, status())


if __name__ == "__main__":
    port, root = int(sys.argv[1]), sys.argv[2]
    http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(NoCache, directory=root)).serve_forever()
