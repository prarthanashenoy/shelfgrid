"""Run the whole stack without Docker.

Starts the three FastAPI services with uvicorn and serves the built frontend on
one port, proxying /api/* the same way nginx does in docker compose.

    python scripts/serve_local.py --port 8080
"""

from __future__ import annotations

import argparse
import os
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "frontend" / "dist"

SERVICES = {
    "catalog": ("services/catalog-service", 8001),
    "tracker": ("services/tracker-service", 8002),
    "insights": ("services/insights-service", 8003),
}


class ProxyHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, directory: str | None = None, **kwargs) -> None:
        super().__init__(*args, directory=directory, **kwargs)

    def do_GET(self) -> None:
        if self.path.startswith("/api/"):
            self._proxy("GET")
            return
        if not self.path.startswith("/mfe-") and self._is_asset_missing():
            self.path = "/index.html"
        super().do_GET()

    def do_POST(self) -> None:
        self._proxy("POST")

    def do_PATCH(self) -> None:
        self._proxy("PATCH")

    def do_DELETE(self) -> None:
        self._proxy("DELETE")

    def _is_asset_missing(self) -> bool:
        relative = self.path.split("?")[0].lstrip("/")
        if not relative or relative.endswith("/"):
            return False
        return not (DIST / relative).exists()

    def _target(self) -> str:
        for name, (_, port) in SERVICES.items():
            if self.path.startswith(f"/api/{name}"):
                return f"http://127.0.0.1:{port}{self.path}"
        return ""

    def _proxy(self, method: str) -> None:
        target = self._target()
        if not target:
            self.send_error(404, "unknown api route")
            return
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length else None
        request = urllib.request.Request(  # noqa: S310 - fixed localhost targets
            target, data=body, method=method, headers={"Content-Type": "application/json"}
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310
                payload = response.read()
                self.send_response(response.status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
        except urllib.error.HTTPError as exc:
            payload = exc.read()
            self.send_response(exc.code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        if os.environ.get("SHELFGRID_HTTP_LOG"):
            super().log_message(format, *args)


def start_services(database_url: str) -> list[subprocess.Popen[bytes]]:
    processes: list[subprocess.Popen[bytes]] = []
    for name, (relative, port) in SERVICES.items():
        env = {
            **os.environ,
            "DATABASE_URL": database_url,
            "SEED_BOOKS_PATH": str(ROOT / "data" / "seed_books.json"),
        }
        processes.append(
            subprocess.Popen(  # noqa: S603
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "app.main:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(port),
                    "--log-level",
                    "warning",
                ],
                cwd=ROOT / relative,
                env=env,
            )
        )
        print(f"started {name}-service on http://127.0.0.1:{port}")
    return processes


def main() -> None:
    parser = argparse.ArgumentParser(description="Serve ShelfGrid locally")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument(
        "--database-url",
        default=os.environ.get(
            "DATABASE_URL", "postgresql+psycopg://shelfgrid:shelfgrid@localhost:5432/shelfgrid"
        ),
    )
    args = parser.parse_args()

    if not (DIST / "index.html").exists():
        raise SystemExit("frontend/dist is missing; run 'npm run build' in frontend/ first")

    processes = start_services(args.database_url)
    server = ThreadingHTTPServer(
        ("127.0.0.1", args.port),
        lambda *a, **kw: ProxyHandler(*a, directory=str(DIST), **kw),
    )
    print(f"serving ShelfGrid on http://127.0.0.1:{args.port}")

    def shutdown(*_: object) -> None:
        for process in processes:
            process.terminate()
        server.shutdown()

    signal.signal(signal.SIGTERM, shutdown)
    signal.signal(signal.SIGINT, shutdown)
    try:
        server.serve_forever()
    finally:
        shutdown()
        time.sleep(0.2)


if __name__ == "__main__":
    main()
