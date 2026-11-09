import hashlib
import json
import os
import random
import string
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

PASSWORD = "t6-pass-123"


def unique(prefix):
    suffix = "".join(random.choice(string.ascii_lowercase + string.digits) for _ in range(6))
    return f"{prefix}-{suffix}"


def base_url():
    value = os.environ.get("SIGNET_BASE_URL")
    if not value:
        raise RuntimeError("SIGNET_BASE_URL is required")
    return value.rstrip("/")


def state_repo():
    value = os.environ.get("SIGNET_STATE_REPO")
    if not value:
        raise RuntimeError("SIGNET_STATE_REPO is required")
    return Path(value)


def repo_root():
    return Path(os.environ["SIGNET_PLATFORM_REPO"])


def request(method, path, bearer=None, sigt=None, cookie=None, body=None, timeout=20):
    headers = {}
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if bearer:
        headers["Authorization"] = "Bearer " + bearer
    if sigt:
        headers["Authorization"] = "sigt " + sigt
    if cookie:
        headers["Cookie"] = cookie
    req = urllib.request.Request(base_url() + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return resp.status, dict(resp.headers), _payload(raw)
    except urllib.error.HTTPError as error:
        return error.code, dict(error.headers), _payload(error.read().decode("utf-8", errors="replace"))
    except urllib.error.URLError as error:
        return -1, {}, {"unreachable": str(error.reason)}


def _payload(text):
    if not text:
        return None
    try:
        return json.loads(text)
    except Exception:
        return {"raw": text[:300]}


def multipart_post(path, auth_header, fields, files, timeout=40):
    boundary = "----signetT6Boundary9c1d"
    body = b""
    for name, value in fields.items():
        body += f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode("utf-8")
    for name, file_path in files.items():
        content = Path(file_path).read_bytes()
        head = (f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"; filename="{Path(file_path).name}"\r\n'
                f'Content-Type: application/octet-stream\r\n\r\n')
        body += head.encode("utf-8") + content + b"\r\n"
    body += f"--{boundary}--\r\n".encode("utf-8")
    req = urllib.request.Request(base_url() + path, data=body, method="POST", headers={
        "Content-Type": f"multipart/form-data; boundary={boundary}",
        "Authorization": auth_header,
    })
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, dict(resp.headers), _payload(resp.read().decode("utf-8", errors="replace"))
    except urllib.error.HTTPError as error:
        return error.code, dict(error.headers), _payload(error.read().decode("utf-8", errors="replace"))
    except urllib.error.URLError as error:
        return -1, {}, {"unreachable": str(error.reason)}


def run_cli(script, args, env_extra=None, timeout=40, cwd=None):
    env = dict(os.environ)
    if env_extra:
        env.update(env_extra)
    return subprocess.run(
        [sys.executable, str(repo_root() / script), *args],
        cwd=cwd or repo_root(),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
    )


def create_user(alias, password=PASSWORD):
    result = run_cli("aidev-admin.py", ["create-user", "--user", alias, "--password", password])
    if result.returncode != 0:
        raise RuntimeError("create-user failed: " + (result.stderr or result.stdout or "")[-300:])


def cli_login(alias, home, password=PASSWORD):
    result = run_cli("aidev-operator.py", ["login", "--user", alias, "--password", password],
                     env_extra={"USERPROFILE": str(home)})
    if result.returncode != 0:
        raise RuntimeError(f"operator login failed for {alias}: " + (result.stderr or result.stdout or "")[-300:])
    document = json.loads((Path(home) / ".signet" / "client.json").read_text(encoding="utf-8"))
    token = document.get("token")
    if not token:
        raise RuntimeError("client.json has no token after login")
    return token


def init_task(token, slug, requirement="t6-fixture"):
    status, _, data = request("POST", "/api/tasks", bearer=token, body={
        "workspace": "ws-" + slug,
        "title": "t6 fixture " + slug,
        "requirement": requirement,
        "owner": "nfsnyy",
    })
    if status != 200 or not (data or {}).get("ok"):
        raise RuntimeError(f"init-task failed: {status} {data}")
    return data["result"]["task_id"]


def freeze_task(token, task_id):
    here = Path(__file__).resolve().parent
    status, _, data = multipart_post(
        f"/api/tasks/{task_id}/freeze", "Bearer " + token,
        fields={"h1_actor": "nfsnyy", "h2_actor": "nfsnyy"},
        files={
            "acceptance_card": here / "mini-card.json",
            "contract": here / "mini-contract.json",
            "mapping": here / "mini-mapping.json",
        },
    )
    if status != 200 or not (data or {}).get("ok"):
        raise RuntimeError(f"freeze failed for {task_id}: {status} {data}")


def claim_task(task_id, token):
    status, _, data = request("POST", f"/api/tasks/{task_id}/claims", bearer=token, body={})
    if status != 200 or not (data or {}).get("ok"):
        raise RuntimeError(f"claim failed for {task_id}: {status} {data}")
    handoff = (data.get("result") or {}).get("handoff_token")
    if not handoff:
        raise RuntimeError("claim response missing handoff_token")
    return handoff


def submit_task(task_id, sigt, report_text="t6 fixture report"):
    import tempfile
    report = Path(tempfile.mkdtemp(prefix="signet-t6-rpt-")) / "report.json"
    report.write_text(json.dumps({
        "implemented": report_text, "ran": "fixture", "skipped": "n/a",
        "deviations": [], "collaboration_requests": [],
    }, ensure_ascii=True), encoding="utf-8")
    status, _, data = multipart_post(
        f"/api/tasks/{task_id}/submission", "sigt " + sigt,
        fields={},
        files={"report": report},
    )
    if status != 200 or not (data or {}).get("ok"):
        raise RuntimeError(f"submit failed for {task_id}: {status} {data}")


def verify_and_close(token, task_id, ship=False):
    result = run_cli("aidev-operator.py", [
        "verify", "--repo", str(state_repo()), "--task-id", task_id,
        "--execute", "--verifier", "verifier-t6", "--confirmed-by", "nfsnyy", "--push",
    ], timeout=90)
    if result.returncode != 0:
        raise RuntimeError("verify failed: " + (result.stdout or result.stderr or "")[-300:])
    args = ["close", "--repo", str(state_repo()), "--task-id", task_id,
            "--decision", "accept", "--actor", "nfsnyy", "--reason", "t6 fixture close", "--push"]
    if ship:
        args.append("--ship")
    result = run_cli("aidev-operator.py", args, timeout=60)
    if result.returncode != 0:
        raise RuntimeError("close failed: " + (result.stdout or result.stderr or "")[-300:])


def done_task(token, slug):
    task_id = init_task(token, slug)
    freeze_task(token, task_id)
    sigt = claim_task(task_id, token)
    submit_task(task_id, sigt)
    verify_and_close(token, task_id)
    return task_id


def task_events(token, task_id):
    status, _, data = request("GET", f"/api/tasks/{task_id}/events", bearer=token)
    if status != 200 or not (data or {}).get("ok"):
        raise RuntimeError(f"events failed for {task_id}: {status}")
    result = data.get("result") or {}
    return result.get("events") or []


def workspace_fingerprint(repo_path):
    listing = subprocess.run(
        ["git", "ls-files"], cwd=repo_path, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=30, check=False,
    )
    if listing.returncode != 0:
        raise RuntimeError("git ls-files failed: " + (listing.stderr or "")[-200:])
    files = {}
    for line in sorted((listing.stdout or "").splitlines()):
        if line.strip():
            full = Path(repo_path) / line.strip()
            if full.is_file():
                files[line.strip()] = hashlib.sha256(full.read_bytes()).hexdigest()
    canonical = json.dumps({"files": files}, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def latest_verify_fingerprint(events):
    for event in reversed(events):
        if str(event.get("event_type", "")).startswith("verification."):
            payload = event.get("payload") or {}
            fingerprint = payload.get("workspace_fingerprint")
            if fingerprint:
                return fingerprint
    return None


def fresh_home():
    import tempfile
    return Path(tempfile.mkdtemp(prefix="signet-t6-"))


class Checker:
    def __init__(self):
        self.problems = []

    def expect(self, condition, label, detail=None):
        if not condition:
            self.problems.append(label + (f" (got {detail})" if detail is not None else ""))

    def emit(self, **extra):
        ok = not self.problems
        print(json.dumps({"ok": ok, **(extra if ok else {"problems": self.problems})}, ensure_ascii=True))
        return 0 if ok else 1
