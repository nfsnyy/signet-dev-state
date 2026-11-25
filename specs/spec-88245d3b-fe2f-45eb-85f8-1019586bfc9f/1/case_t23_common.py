"""T23 公共夹具：私有 HOME、可弃置状态仓（挂 bare sink）、真实服务启停、JSON 结算。

起草纪律（对应验收卡 verify_notes）：
- 全部数据落私有临时目录：case 进程先把 USERPROFILE/HOME/HOMEDRIVE/HOMEPATH
  指到临时 HOME（服务端账号表/server-secret/service-audit 与其隔离），状态仓用
  临时绑定仓（origin 挂 bare sink），不触碰开发主状态仓与真实 HOME。
- 平台仓一律从环境变量 SIGNET_PLATFORM_REPO 定位（禁止硬编码绝对路径）。
- run_cli 以干净子进程环境执行客户端（PYTHONUTF8=1），与 case 进程隔离。
"""

import base64
import hashlib
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

PROJECT_ID = "project-t23-fixture"
REQUIREMENT_ID = "remote-platform-usage"
OPERATOR_USER = "op-t23"
OPERATOR_PASSWORD = "op-t23-pass"


def platform_root():
    return Path(os.environ["SIGNET_PLATFORM_REPO"])


def load_aidev():
    root = str(platform_root())
    if root not in sys.path:
        sys.path.insert(0, root)
    import aidev
    return aidev


def report(ok_value, failures, started):
    payload = {"ok": bool(ok_value and not failures), "failures": failures,
               "elapsed_seconds": round(time.monotonic() - started, 1)}
    print(json.dumps(payload, ensure_ascii=False))
    return 0 if payload["ok"] else 1


def git(repo, *args, check=True):
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True,
        encoding="utf-8", errors="replace", check=check)


def git_commit(repo, message):
    return git(repo, "-c", "user.name=t23-fixture", "-c", "user.email=t23@fixture.local",
               "commit", "-m", message)


def make_bound_repo(root: Path):
    """bare sink + bound clone + project.json + 需求正文 + hints.md/design 白名单文档
    + origin/push；返回绑定仓路径。"""
    sink = root / "sink.git"
    bound = root / "bound-state"
    subprocess.run(["git", "init", "--bare", "--initial-branch=main", str(sink)],
                   check=True, capture_output=True)
    subprocess.run(["git", "init", "--initial-branch=main", str(bound)],
                   check=True, capture_output=True)
    (bound / "project.json").write_text(
        json.dumps({"project_id": PROJECT_ID, "name": "t23-fixture", "owner": "owner-x"}) + "\n",
        encoding="utf-8")
    requirement_dir = bound / "requirements" / REQUIREMENT_ID
    requirement_dir.mkdir(parents=True)
    (requirement_dir / "requirement.md").write_text(
        "---\nrequirement_id: remote-platform-usage\ntitle: T23 fixture\nstatus: confirmed\n---\n\n"
        "## 判据条目\n\n- REQ-4：夹具需求正文行\n- REQ-5：夹具需求正文行\n",
        encoding="utf-8")
    (bound / "hints.md").write_text("# t23 夹具 hints\n\n- 夹具经验行\n", encoding="utf-8")
    design_dir = bound / "design"
    design_dir.mkdir()
    (design_dir / "迭代0-夹具.md").write_text("# 夹具设计稿\n\n初版。\n", encoding="utf-8")
    git(bound, "add", "-A")
    git_commit(bound, "init")
    git(bound, "remote", "add", "origin", str(sink))
    git(bound, "push", "-u", "origin", "main")
    return bound


def make_ready_task(bound: Path, aidev, title="t23-fixture-task"):
    """经服务层 init_task 建 Draft 任务，再把状态直接置 Ready（夹具标准化手段）。"""
    from aidev.taskfile import read_task, write_task
    from aidev.domain import task_path
    from aidev.service import init_task
    outcome = init_task(
        str(bound), None, title, REQUIREMENT_ID, "owner-x", "owner-x",
        req_items=None, validate_req_items=False)
    task_id = outcome["task_id"]
    path = task_path(bound, task_id)
    metadata, body = read_task(path)
    metadata["state"] = "Ready"
    write_task(path, metadata, body)
    git(bound, "add", "-A")
    git_commit(bound, f"Fixture {task_id} Ready")
    return task_id


def make_operator(alias=OPERATOR_USER, password=OPERATOR_PASSWORD):
    """在 case 进程私有 HOME 落 operator 账号（authn 实时读 users.json）。"""
    from aidev import authn
    authn.create_user(alias, password)
    return alias


def login_token(client, user, password):
    """TestClient 登录拿 Bearer 令牌；失败返回 None（由调用方记 failure）。"""
    response = client.post("/api/login", json={"user": user, "password": password})
    if response.status_code != 200:
        return None
    document = response.json()
    if not (isinstance(document, dict) and document.get("ok")):
        return None
    return (document.get("result") or {}).get("token")


def bearer(token):
    return {"Authorization": "Bearer " + token}


def make_git_worktree(root: Path, name: str):
    """任意项目本地 clone 夹具（非平台仓）：bare remote + 工作副本（含初始提交与
    一个未跟踪文件，供 ship add/commit/push 探针消费）；返回 (work, remote)。"""
    remote = root / f"{name}-remote.git"
    work = root / name
    subprocess.run(["git", "init", "--bare", "--initial-branch=main", str(remote)],
                   check=True, capture_output=True)
    subprocess.run(["git", "clone", str(remote), str(work)],
                   check=True, capture_output=True)
    git(work, "symbolic-ref", "HEAD", "refs/heads/main")
    git(work, "config", "user.name", "t23-fixture")
    git(work, "config", "user.email", "t23@fixture.local")
    (work / "tracked.txt").write_text("base\n", encoding="utf-8")
    git(work, "add", "tracked.txt")
    git_commit(work, "base")
    git(work, "push", "origin", "main")
    (work / "new-file.txt").write_text(f"{name} ship collects this\n", encoding="utf-8")
    return work, remote


def decode_sigt_payload(token):
    """纯格式解析 sigt 负载（夹具断言用，不验签）。"""
    if not isinstance(token, str) or not token.startswith("sigt-"):
        return None
    rest = token[len("sigt-"):]
    if "-" not in rest:
        return None
    segment = rest.rsplit("-", 1)[0]
    try:
        padded = segment + "=" * (-len(segment) % 4)
        return json.loads(base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return None


def sha256_bytes(data: bytes):
    return hashlib.sha256(data).hexdigest()


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class ServerSession:
    """真实被测服务进程：私有 HOME + 绑定状态仓 + 8124+ 随机端口，退出即关。"""

    def __init__(self, bound: Path, home: Path):
        self.bound = bound
        self.home = home
        self.port = free_port()
        self.log_path = home / "server.log"
        env = dict(os.environ)
        env["USERPROFILE"] = str(home)
        env["HOME"] = str(home)
        env["HOMEDRIVE"] = "C:"
        env["HOMEPATH"] = str(home)
        env["SIGNET_STATE_REPO"] = str(bound)
        env["SIGNET_PLATFORM_REPO"] = str(platform_root())
        env["PYTHONUTF8"] = "1"
        self.base_url = f"http://127.0.0.1:{self.port}"
        with open(self.log_path, "wb") as log:
            self.process = subprocess.Popen(
                [sys.executable, "-m", "aidev.web.server", "--port", str(self.port)],
                cwd=str(platform_root()), env=env, stdout=log, stderr=subprocess.STDOUT)
        self._wait_health()

    def _wait_health(self):
        deadline = time.monotonic() + 40
        while time.monotonic() < deadline:
            if self.process.poll() is not None:
                tail = self.log_path.read_text(encoding="utf-8", errors="replace")[-800:]
                raise RuntimeError(f"被测服务进程提前退出（code={self.process.returncode}）：{tail}")
            try:
                with urllib.request.urlopen(self.base_url + "/api/health", timeout=2) as response:
                    if response.status == 200:
                        return
            except Exception:
                time.sleep(0.3)
        tail = self.log_path.read_text(encoding="utf-8", errors="replace")[-800:]
        raise RuntimeError(f"被测服务健康等待超时：{tail}")

    def close(self):
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=8)


def run_cli(client_dir: Path, home: Path, base_url: str, arguments, timeout=45):
    """以干净 HOME 运行客户端包内 CLI；返回 (exit_code, stdout+stderr 文本)。"""
    env = dict(os.environ)
    env["USERPROFILE"] = str(home)
    env["HOME"] = str(home)
    env["HOMEDRIVE"] = "C:"
    env["HOMEPATH"] = str(home)
    env["SIGNET_BASE_URL"] = base_url
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    completed = subprocess.run(
        [sys.executable, *arguments], cwd=str(client_dir), env=env,
        capture_output=True, timeout=timeout)
    text = (completed.stdout or b"").decode("utf-8", "replace") + "\n" + (completed.stderr or b"").decode("utf-8", "replace")
    return completed.returncode, text


def http_json(base_url: str, method: str, path: str, headers=None, body=None, timeout=15):
    """直接 HTTP 探针（urllib），返回 (status, dict|None)。"""
    request = urllib.request.Request(
        base_url + path, method=method,
        data=json.dumps(body).encode("utf-8") if body is not None else None,
        headers={"Content-Type": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        raw = error.read().decode("utf-8", "replace")
        try:
            return error.code, json.loads(raw)
        except ValueError:
            return error.code, None


def http_raw(base_url: str, path: str, timeout=20):
    """直接 HTTP 探针取原始字节（客户端 zip 下载用），返回 (status, bytes)。"""
    request = urllib.request.Request(base_url + path, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()
