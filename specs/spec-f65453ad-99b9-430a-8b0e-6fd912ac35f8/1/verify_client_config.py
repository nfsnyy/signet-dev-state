import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

MARKER = "signet-fake-server"


class FakeHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = json.dumps({"marker": MARKER}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        return None


def run_cli(cli, env):
    return subprocess.run(
        [sys.executable, str(cli), "health"],
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=20,
        check=False,
    )


def main():
    repo = Path(os.environ["SIGNET_PLATFORM_REPO"])
    cli = repo / "aidev-agent.py"
    if not cli.is_file():
        print(json.dumps({"ok": False, "reason": "aidev-agent.py missing"}, ensure_ascii=True))
        return 1

    home = Path(tempfile.mkdtemp(prefix="signet-client-config-"))
    env = dict(os.environ)
    env["USERPROFILE"] = str(home)
    env.pop("SIGNET_BASE_URL", None)

    server = ThreadingHTTPServer(("127.0.0.1", 0), FakeHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    problems = []
    try:
        client_dir = home / ".signet"
        client_dir.mkdir(parents=True, exist_ok=True)

        env_url = dict(env)
        env_url["SIGNET_BASE_URL"] = f"http://127.0.0.1:{server.server_port}"
        result = run_cli(cli, env_url)
        if result.returncode != 0 or MARKER not in (result.stdout or ""):
            problems.append({
                "mode": "env_override",
                "issue": "SIGNET_BASE_URL override did not reach the CLI",
                "exit_code": result.returncode,
                "stdout_tail": (result.stdout or "")[-200:],
            })

        (client_dir / "client.json").write_text(
            json.dumps({"base_url": f"http://127.0.0.1:{server.server_port}"}), encoding="utf-8"
        )
        result = run_cli(cli, env)
        if result.returncode != 0 or MARKER not in (result.stdout or ""):
            problems.append({
                "mode": "client_json",
                "issue": "~/.signet/client.json base_url did not reach the CLI",
                "exit_code": result.returncode,
                "stdout_tail": (result.stdout or "")[-200:],
            })

        (client_dir / "client.json").unlink()
        result = run_cli(cli, env)
        combined = (result.stdout or "") + (result.stderr or "")
        if result.returncode == 0:
            problems.append({"mode": "unreachable", "issue": "CLI exited 0 against unreachable default service"})
        elif "启动" not in combined and "start" not in combined.lower():
            problems.append({
                "mode": "unreachable",
                "issue": "error output lacks startup hint",
                "output_tail": combined[-300:],
            })
    finally:
        server.shutdown()
        thread.join(timeout=5)
        shutil.rmtree(home, ignore_errors=True)

    if problems:
        print(json.dumps({"ok": False, "problems": problems}, ensure_ascii=True))
        return 1
    print(json.dumps({"ok": True, "modes": ["env_override", "client_json", "unreachable_hint"]}, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
