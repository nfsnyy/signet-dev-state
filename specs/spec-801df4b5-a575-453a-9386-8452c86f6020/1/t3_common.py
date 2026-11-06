import json
import os
import random
import re
import string
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

PASSWORD = "t3-pass-123"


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


def request(method, path, bearer=None, cookie=None, body=None, timeout=20):
    headers = {}
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if bearer:
        headers["Authorization"] = "Bearer " + bearer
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


def _payload(raw):
    if not raw:
        return None
    try:
        return json.loads(raw)
    except Exception:
        return {"raw": raw[:300]}


def run_cli(script, args, env_extra=None, timeout=40):
    env = dict(os.environ)
    if env_extra:
        env.update(env_extra)
    return subprocess.run(
        [sys.executable, str(repo_root() / script), *args],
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


def fresh_home():
    import tempfile
    return Path(tempfile.mkdtemp(prefix="signet-t3-"))


def requirement_file(requirement_id):
    return state_repo() / "requirements" / requirement_id / "requirement.md"


def parse_yaml_frontmatter(text):
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("requirement.md must start with a frontmatter block")
    try:
        end = next(index for index in range(1, len(lines)) if lines[index].strip() == "---")
    except StopIteration:
        raise ValueError("frontmatter block is not closed")
    fields = {}
    for line in lines[1:end]:
        if not line.strip():
            continue
        key, _, value = line.partition(":")
        fields[key.strip()] = value.strip()
    body = "\n".join(lines[end + 1:])
    return fields, body


def task_metadata(task_dir):
    text = (task_dir / "task.md").read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    try:
        end = next(index for index in range(1, len(lines)) if lines[index].strip() == "---")
    except StopIteration:
        return {}
    return json.loads("\n".join(lines[1:end]))


def all_tasks():
    tasks_dir = state_repo() / "tasks"
    if not tasks_dir.is_dir():
        return {}
    result = {}
    for entry in sorted(tasks_dir.iterdir()):
        if entry.is_dir() and (entry / "task.md").is_file():
            result[entry.name] = task_metadata(entry)
    return result


def tasks_by_requirement(requirement_id):
    matched = {}
    for task_id, metadata in all_tasks().items():
        if metadata.get("requirement") == requirement_id:
            matched[task_id] = metadata
    return matched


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
