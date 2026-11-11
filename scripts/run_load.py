"""Own the server lifecycle and collect local load artifacts and resource samples."""
import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import tempfile
import time
from importlib.metadata import version
from pathlib import Path

import psutil
import requests

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=["smoke", "load", "stress", "spike", "soak", "breakpoint"], default="smoke", nargs="?")
    parser.add_argument("--port", type=int, default=5017)
    args = parser.parse_args()
    report = ROOT / "reports" / args.profile
    report.mkdir(parents=True, exist_ok=True)
    files = sorted([*(ROOT / "app").rglob("*.py"), *(ROOT / "app").rglob("*.js"), *(ROOT / "app").rglob("*.html"), *(ROOT / "load").glob("*.py"), *(ROOT / "load").glob("*.sh"), ROOT / "requirements.lock"])
    manifest = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    (report / "source-manifest.json").write_text(json.dumps(manifest, indent=2))
    env = dict(os.environ, LEARNOVA_TEST_API="1", BIND=f"127.0.0.1:{args.port}", PATH=str(Path(sys.executable).parent) + os.pathsep + os.environ["PATH"])
    samples = []
    with tempfile.TemporaryDirectory(prefix="learnova-load-") as temp, (report / "server.log").open("w") as log:
        env["LEARNOVA_DB"] = str(Path(temp) / "load.sqlite")
        server = subprocess.Popen(["bash", "load/run_server.sh"], cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
        try:
            for attempt in range(100):
                if server.poll() is not None:
                    raise RuntimeError("server exited; see server.log")
                try:
                    if requests.get(f"http://127.0.0.1:{args.port}/health", timeout=0.5).status_code == 200:
                        break
                except requests.RequestException:
                    pass
                time.sleep(0.1)
            else:
                raise RuntimeError("server readiness timed out")
            with (report / "locust.log").open("w") as load_log:
                load = subprocess.Popen(["bash", "load/run_load.sh", args.profile, f"http://127.0.0.1:{args.port}"], cwd=ROOT, env=env, stdout=load_log, stderr=subprocess.STDOUT)
                while load.poll() is None:
                    sample = {"at_unix": time.time()}
                    try:
                        processes = [psutil.Process(server.pid), *psutil.Process(server.pid).children(recursive=True), psutil.Process(load.pid)]
                        sample["rss_bytes"] = {str(p.pid): p.memory_info().rss for p in processes}
                        sample["cpu_seconds"] = {str(p.pid): sum(p.cpu_times()[:2]) for p in processes}
                    except (psutil.Error, PermissionError) as error:
                        sample["telemetry_unavailable"] = type(error).__name__
                    samples.append(sample)
                    time.sleep(1)
                code = load.returncode
        finally:
            server.terminate()
            try:
                server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()
            (report / "resources.json").write_text(json.dumps(samples, indent=2))
            (report / "environment.json").write_text(json.dumps({"python": platform.python_version(), "os": platform.system(), "machine": platform.machine(),
                "cpu_count": os.cpu_count(), "versions": {p: version(p) for p in ("Flask", "locust", "gunicorn", "requests")},
                "generator_and_server_same_host": True, "server": "gunicorn 1 worker / 16 threads, SQLite", "profile": args.profile}, indent=2))
    print(f"{args.profile}: exit {code}; artifacts in reports/{args.profile}")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
