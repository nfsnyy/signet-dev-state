"""case_t17_common：T17 multi-project-support 冻结用例公共夹具（目标形态）。

平台仓定位一律从 SIGNET_PLATFORM_REPO 环境变量取值（净室注入），本文件零硬编码绝对路径。
被测面：SIGNET_BASE_URL 指向的被测服务（服务端执行机器用例，取服务端进程环境）。
编排面：SIGNET_STATE_REPO 指向可弃置状态仓克隆（平台自身/内置项目，用例可直接 git 读写）。
项目远端：用例自建 file:// bare 汇仓（临时目录即弃）作为注册项目的状态仓/代码仓远端；
经 git 直接读写这些远端制造外部写入/冲突/断言场景。
编排账号：t17-orch（t17* 前缀，验收人事先建立，口令本夹具内置——T16 t16_common 同范式）。
"""
import hashlib
import json
import os
import random
import string
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

ORCH_USER = "t17-orch"
ORCH_PASSWORD = "t17-orch-pass-123"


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


def platform_root():
    value = os.environ.get("SIGNET_PLATFORM_REPO")
    if not value:
        raise RuntimeError("SIGNET_PLATFORM_REPO is required")
    return Path(value)


def encode_multipart(fields, files):
    """fields: {name: str}; files: [(name, filename, bytes)]——与 signet_client.encode_multipart 同构。"""
    boundary = "----t17Boundary" + "".join(random.choice(string.hexdigits.lower()) for _ in range(8))
    body = bytearray()
    for name, value in fields.items():
        body.extend(
            f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode("utf-8")
        )
    for name, filename, content in files:
        body.extend(
            f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"; filename="{filename}"\r\n'
            f"Content-Type: application/octet-stream\r\n\r\n".encode("utf-8")
        )
        body.extend(content)
        body.extend(b"\r\n")
    body.extend(f"--{boundary}--\r\n".encode("utf-8"))
    return bytes(body), f"multipart/form-data; boundary={boundary}"


def request(method, path, bearer=None, sigt=None, cookie=None, fields=None, files=None, timeout=30):
    """HTTP 探针：fields 为 dict 走 JSON（files 存在则走 multipart）。返回 (status, payload_dict)。"""
    headers = {}
    data = None
    if files is not None:
        data, content_type = encode_multipart(fields or {}, files)
        headers["Content-Type"] = content_type
    elif fields is not None:
        data = json.dumps(fields, ensure_ascii=False).encode("utf-8")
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
            return resp.status, _payload(raw)
    except urllib.error.HTTPError as error:
        return error.code, _payload(error.read().decode("utf-8", errors="replace"))
    except urllib.error.URLError as error:
        return -1, {"unreachable": str(error.reason)}


def _payload(raw):
    try:
        return json.loads(raw)
    except (ValueError, TypeError):
        return {"unparsed": (raw or "")[:200]}


def login(user=ORCH_USER, password=ORCH_PASSWORD):
    status, payload = request("POST", "/api/login", fields={"user": user, "password": password})
    assert status == 200 and payload.get("ok"), f"编排账号登录失败: status={status} payload={payload}"
    return payload["result"]["token"]


def login_cookie(user=ORCH_USER, password=ORCH_PASSWORD):
    """页面会话 cookie：POST /api/login 在 JSON 响应上同样 set-cookie（HttpOnly 会话）。"""
    body = json.dumps({"user": user, "password": password}).encode("utf-8")
    req = urllib.request.Request(
        base_url() + "/api/login", data=body, method="POST",
        headers={"Content-Type": "application/json"},
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(req, timeout=30) as resp:
        cookie = resp.headers.get("Set-Cookie") or ""
    return cookie.split(";")[0]


def get_page(path, cookie=None):
    """GET HTML 页面，返回 (status, html_text)。"""
    headers = {}
    if cookie:
        headers["Cookie"] = cookie
    req = urllib.request.Request(base_url() + path, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode("utf-8", errors="replace")


def sha256_bytes(content):
    return hashlib.sha256(content).hexdigest()


def git(repo, *arguments, check=True):
    result = subprocess.run(
        ["git", "-C", str(repo), *arguments],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
    )
    if check and result.returncode != 0:
        raise RuntimeError(f"git {' '.join(arguments)} 失败: {(result.stderr or result.stdout)[-300:]}")
    return result


def git_global(*arguments, check=True):
    result = subprocess.run(
        ["git", *arguments],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
    )
    if check and result.returncode != 0:
        raise RuntimeError(f"git {' '.join(arguments)} 失败: {(result.stderr or result.stdout)[-300:]}")
    return result


class BareRepos:
    """用例级临时 bare 汇仓工厂：state/code 远端各一，file:// URL 形态，用完即弃。"""

    def __init__(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="aidev-t17-bare-")
        self.root = Path(self._tmp.name)

    def make_bare(self, name):
        path = self.root / name
        git_global("init", "--bare", "--initial-branch=main", str(path))
        return path

    @staticmethod
    def url(path):
        return Path(path).resolve().as_uri()

    def cleanup(self):
        self._tmp.cleanup()


def clone_remote(bare_path, name, root):
    """克隆 bare 远端到临时工作目录（供外部直接读写/断言），返回工作副本路径。

    空远端克隆后无出生分支——统一把 HEAD 指到 main，保证外部提交直接落 main
    （与骨架 push 的目标分支一致）。
    """
    target = Path(root) / name
    git_global("clone", str(bare_path), str(target))
    git(target, "symbolic-ref", "HEAD", "refs/heads/main")
    git(target, "config", "user.name", "t17-probe")
    git(target, "config", "user.email", "t17-probe@example.invalid")
    return target


def require_pid(checker, pid, case_label):
    """注册未实现（起草态）时后续探针无落点——记录一条准确红并整案结算，不级联崩溃。"""
    if pid:
        return True
    checker.expect(False, f"{case_label}: 注册端点未实现（起草红），依赖项目的后续探针跳过",
                   actual={"project_id": pid})
    return False


def read_events(repo=None):
    path = (repo or state_repo()) / "events" / "events.jsonl"
    if not path.is_file():
        return []
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def events_of_type(event_type, repo=None):
    return [event for event in read_events(repo) if event.get("event_type") == event_type]


def project_id():
    path = state_repo() / "project.json"
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8")).get("project_id")


def api_register(bearer, name, state_repo_url, code_repo_url, expect_ok=True, credentials=None):
    """POST /api/projects。返回 (status, payload)。credentials: {repo: {method, secret?}} 可选。"""
    fields = {
        "name": name, "state_repo": state_repo_url, "code_repo": code_repo_url,
    }
    if credentials is not None:
        fields["credentials"] = credentials
    return request("POST", "/api/projects", bearer=bearer, fields=fields)


def api_project_list(bearer):
    return request("GET", "/api/projects", bearer=bearer)


def api_project_detail(bearer, pid):
    return request("GET", f"/api/projects/{pid}", bearer=bearer)


def api_project_configure(bearer, pid, **fields):
    return request("POST", f"/api/projects/{pid}/configure", bearer=bearer, fields=fields)


def api_project_disable(bearer, pid):
    return request("POST", f"/api/projects/{pid}/disable", bearer=bearer, fields={})


def api_project_enable(bearer, pid):
    return request("POST", f"/api/projects/{pid}/enable", bearer=bearer, fields={})


def api_project_credentials(bearer, pid):
    return request("GET", f"/api/projects/{pid}/credentials", bearer=bearer)


def api_issue_pat(bearer, label, project_id_value, scope=None, expires_in="24h"):
    return request("POST", "/api/pats", bearer=bearer, fields={
        "label": label, "project_id": project_id_value,
        "scope": scope or ["requirement:create"], "expires_in": expires_in,
    })


def api_configure_git_cred(bearer, pid, repo, method, secret=None):
    """configure 携 credentials upsert（state/code 各一；秘密只写不回显）。"""
    credential = {"method": method}
    if secret is not None:
        credential["secret"] = secret
    return request("POST", f"/api/projects/{pid}/configure", bearer=bearer,
                   fields={"credentials": {repo: credential}})


def api_remove_git_cred(bearer, pid, repo):
    """删除平台侧凭据记录（≠ 吊销 Git 托管平台 PAT），EP-13。"""
    return request("POST", f"/api/projects/{pid}/credentials/remove", bearer=bearer,
                   fields={"repo": repo})


def api_revoke_pat(bearer, pat_id):
    return request("POST", f"/api/pats/{pat_id}/revoke", bearer=bearer, fields={})


def api_init_task(bearer, title, requirement="t17-fixture", repo=None):
    fields = {"title": title, "requirement": requirement}
    if repo is not None:
        fields["repo"] = repo
    return request("POST", "/api/tasks", bearer=bearer, fields=fields)


def api_task_list(bearer, repo=None):
    path = "/api/tasks" + (f"?repo={repo}" if repo else "")
    return request("GET", path, bearer=bearer)


def api_task_detail(bearer, task_id, repo=None):
    path = f"/api/tasks/{task_id}" + (f"?repo={repo}" if repo else "")
    return request("GET", path, bearer=bearer)


def api_task_status_sigt(sigt, task_id):
    return request("GET", f"/api/tasks/{task_id}/status", sigt=sigt)


def api_claim(bearer, task_id, on_behalf_of=ORCH_USER):
    return request("POST", f"/api/tasks/{task_id}/claims", bearer=bearer,
                   fields={"on_behalf_of": on_behalf_of})


def report_doc():
    return {
        "implemented": "t17 fixture submit",
        "executed": [{"command": ["fixture"], "output": "ran"}],
        "not_executed": [],
        "deviations": [],
        "collaboration_requests": [],
    }


def api_submit_sigt(sigt, task_id):
    report = json.dumps(report_doc(), ensure_ascii=False).encode("utf-8")
    return request("POST", f"/api/tasks/{task_id}/submission", sigt=sigt,
                   fields={"actor": ORCH_USER, "on_behalf_of": ORCH_USER},
                   files=[("report", "report.json", report),
                          ("evidence", "evidence.txt", b"t17 fixture evidence\n")])


class Checker:
    """布尔断言必须显式 bool() 包裹（编写规范 P1）；失败收集后统一 JSON 结算。"""

    def __init__(self):
        self.failures = []

    def expect(self, condition, message, actual=None):
        if not bool(condition):
            entry = message + (f" | actual={actual!r}" if actual is not None else "")
            self.failures.append(entry)
            print("FAIL:", entry)

    def emit(self):
        if self.failures:
            print(json.dumps({"ok": False, "failures": self.failures}, ensure_ascii=False))
            return 1
        print(json.dumps({"ok": True}, ensure_ascii=False))
        return 0
