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

PASSWORD = "t5-pass-123"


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


def request(method, path, bearer=None, sigt=None, cookie=None, body=None, timeout=20, raw=False):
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
            content = resp.read()
            if raw:
                return resp.status, dict(resp.headers), content
            return resp.status, dict(resp.headers), _payload(content.decode("utf-8", errors="replace"))
    except urllib.error.HTTPError as error:
        content = error.read()
        if raw:
            return error.code, dict(error.headers), content
        return error.code, dict(error.headers), _payload(content.decode("utf-8", errors="replace"))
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
    boundary = "----signetT5Boundary2b8c"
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


def login_cookie(alias, password=PASSWORD):
    status, headers, _ = request("POST", "/api/login", body={"user": alias, "password": password})
    if status != 200:
        raise RuntimeError(f"login failed for {alias}: {status}")
    for key, value in (headers or {}).items():
        if key.lower() == "set-cookie":
            return value.split(";")[0].strip()
    raise RuntimeError("login did not set a cookie")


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


def ready_task(token, slug, requirement="t5-fixture"):
    task_id = init_task(token, slug, requirement)
    freeze_task(token, task_id)
    sigt = claim_task(task_id, token)
    return task_id, sigt


def init_task(token, slug, requirement="t5-fixture"):
    status, _, data = request("POST", "/api/tasks", bearer=token, body={
        "workspace": "ws-" + slug,
        "title": "t5 fixture " + slug,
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


def claim_with_sigt(task_id, sigt):
    status, _, data = request("POST", f"/api/tasks/{task_id}/claims", sigt=sigt, body={})
    return status, data


def task_events(token, task_id):
    status, _, data = request("GET", f"/api/tasks/{task_id}/events", bearer=token)
    if status != 200 or not (data or {}).get("ok"):
        raise RuntimeError(f"events failed for {task_id}: {status}")
    result = data.get("result") or {}
    return result.get("events") or []


def fresh_home():
    import tempfile
    return Path(tempfile.mkdtemp(prefix="signet-t5-"))


def sha256_bytes(content):
    return hashlib.sha256(content).hexdigest()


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
