"""Start CheckBack locally and report success only after HTTP health and console checks pass."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from urllib.request import ProxyHandler, build_opener

BACKEND = Path(__file__).resolve().parents[1]


def check_ready(base: str, opener=None) -> tuple[bool, str]:
    # Only this local readiness check bypasses proxy routing. System/browser settings stay intact.
    opener = opener or build_opener(ProxyHandler({}))
    try:
        with opener.open(base + "/api/health", timeout=2) as response:
            if response.status != 200 or json.loads(response.read(8192)).get("ok") is not True:
                return False, "The backend is not healthy yet."
        with opener.open(base + "/console", timeout=2) as response:
            page = response.read(65536).decode("utf-8", errors="replace")
            if response.status != 200 or "text/html" not in response.headers.get("Content-Type", "") or "CheckBack" not in page:
                return False, "The console page is not ready."
        return True, "Backend and console responded successfully."
    except (OSError, ValueError, AttributeError) as error:
        return False, str(error)


def wait_ready(child, base: str, timeout: float = 45, check=check_ready) -> tuple[bool, str]:
    deadline = time.monotonic() + timeout
    reason = "No HTTP response received."
    while time.monotonic() < deadline:
        if child.poll() is not None:
            return False, "The server process exited before it became ready."
        ready, reason = check(base)
        if ready:
            return True, reason
        time.sleep(0.4)
    return False, "Startup timed out. " + reason


def stop_owned_process(child) -> None:
    if child is not None and child.poll() is None:
        child.terminate()
        try:
            child.wait(timeout=8)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait(timeout=3)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--host", choices=("127.0.0.1", "0.0.0.0"), default="127.0.0.1")
    parser.add_argument("--reload", action="store_true")
    args = parser.parse_args(argv)
    if not 1 <= args.port <= 65535:
        parser.error("port must be between 1 and 65535")
    if not (BACKEND.parent / "frontend" / "dist" / "index.html").is_file():
        print("Build the frontend first: run .\\start.ps1 from the project folder.", file=sys.stderr)
        return 1
    base = f"http://127.0.0.1:{args.port}"
    ready, _ = check_ready(base)
    if ready:
        print(f"CheckBack is already responding: {base}/console")
        return 0
    os.environ.setdefault("TELSTRA_MODE", "mock")
    os.environ["PORT"] = str(args.port)
    os.environ.setdefault("CHECKBACK_DB", str(Path(tempfile.gettempdir()) / f"checkback-{args.port}.db"))
    log_path = Path(tempfile.mkdtemp(prefix="checkback-start-")) / "server.log"
    command = [sys.executable, "-m", "uvicorn", "app.main:app", "--host", args.host, "--port", str(args.port)]
    if args.reload:
        command += ["--reload", "--reload-dir", str(BACKEND / "app")]
    child = None
    try:
        with log_path.open("w", encoding="utf-8") as output:
            child = subprocess.Popen(command, cwd=BACKEND, stdout=output, stderr=subprocess.STDOUT,
                                     creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            print("Starting CheckBack. Checking backend and console...", flush=True)
            ready, reason = wait_ready(child, base)
            if not ready:
                print(f"CheckBack did not become ready: {reason}", file=sys.stderr)
                stop_owned_process(child)
                print(f"Startup log: {log_path}", file=sys.stderr)
                print("\n".join(log_path.read_text(encoding="utf-8", errors="replace").splitlines()[-25:]), file=sys.stderr)
                return 1
            print(f"Ready: {base}/console", flush=True)
            print("Keep this window open. Press Ctrl+C to stop CheckBack.", flush=True)
            result = child.wait()
            if result:
                print(f"Server exited ({result}). Startup log: {log_path}", file=sys.stderr)
            return result
    except KeyboardInterrupt:
        print("\nStopping CheckBack.")
        return 0
    except OSError as error:
        print(f"Unable to start CheckBack: {error}\nLog: {log_path}", file=sys.stderr)
        return 1
    finally:
        stop_owned_process(child)


if __name__ == "__main__":
    raise SystemExit(main())
