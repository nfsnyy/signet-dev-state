"""T25 净室编排公共夹具（冻结资产）：真实服务端实例 + 双干净客户端。

净室纪律（REQ-9/REQ-8 随卡面固化）：
- 被测服务端实例：临时 HOME（server-secret/users.json 与其隔离）、绑定可弃置
  状态仓克隆（由 SIGNET_STATE_REPO 指向的编排基准仓本地克隆而来，origin 重挂
  bare 汇仓 +refspec、HEAD 指 main）、8124+ 端口段自建实例。
- 干净客户端：每客户端独立临时 HOME（USERPROFILE/HOME/HOMEDRIVE/HOMEPATH），
  文件系统里只有匿名下载的 CLI zip 解压件 + skill + 指南，无预置仓库、无
  server-secret；两客户端之间无共享文件系统。
- 平台仓一律从 SIGNET_PLATFORM_REPO 取值（禁硬编码绝对路径）。
- 终态 verdict 纪律（§2.4）：ok:true 必带 stage=assert；fixture 前置失败一律
  ok:false+stage=fixture；意外异常同归 fixture。
"""
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, OSError, ValueError):
            pass


def platform_repo():
    return Path(os.environ["SIGNET_PLATFORM_REPO"])


def orchestration_state_repo():
    return Path(os.environ["SIGNET_STATE_REPO"])


def report(ok_value, failures, started, **extra):
    payload = {"ok": bool(ok_value and not failures), "failures": list(failures), **extra,
               "elapsed_seconds": round(time.monotonic() - started, 1),
               "stage": "assert" if not failures else "assert"}
    print(json.dumps(payload, ensure_ascii=False))
    return 0 if payload["ok"] else 1


def fixture_fail(message, started):
    print(json.dumps({"ok": False, "failures": [message], "stage": "fixture"},
                     ensure_ascii=False))
    return 1


class Checker:
    """布尔断言必须显式 bool() 包裹（编写规范 P1）；失败收集后统一结算。"""

    def __init__(self):
        self.failures = []

    def expect(self, condition, message, actual=None):
        if not bool(condition):
            entry = message + (f" | actual={actual!r}" if actual is not None else "")
            self.failures.append(entry)
            print("FAIL:", entry)

    def emit(self, started, case):
        if self.failures:
            print(json.dumps({"ok": False, "failures": self.failures, "stage": "assert",
                              "elapsed_seconds": round(time.monotonic() - started, 1),
                              "case": case}, ensure_ascii=False))
            return 1
        print(json.dumps({"ok": True, "stage": "assert",
                          "elapsed_seconds": round(time.monotonic() - started, 1),
                          "case": case}, ensure_ascii=False))
        return 0


def _quote_url(url):
    parts = urllib.parse.urlsplit(url)
    path = urllib.parse.quote(parts.path, safe="/%")
    query = urllib.parse.quote(parts.query, safe="=&%")
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc, path, query, parts.fragment))


def http_json(method, url, payload=None, bearer=None, headers=None, timeout=120):
    request_headers = dict(headers or {})
    data = None
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request_headers["Content-Type"] = "application/json"
    if bearer:
        request_headers["Authorization"] = "Bearer " + bearer
    request = urllib.request.Request(_quote_url(url), data=data,
                                     headers=request_headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, json.loads(response.read().decode("utf-8", errors="replace"))
    except urllib.error.HTTPError as error:
        raw = error.read().decode("utf-8", errors="replace")
        try:
            return error.code, json.loads(raw)
        except ValueError:
            return error.code, {"raw": raw[:300]}
    except urllib.error.URLError as error:
        return -1, {"unreachable": str(error.reason)}


def http_bytes(url, timeout=60, bearer=None):
    headers = {}
    if bearer:
        headers["Authorization"] = "Bearer " + bearer
    request = urllib.request.Request(_quote_url(url), headers=headers, method="GET")
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.status, response.read()


def allocate_port():
    """8124+ 端口段内取第一个空闲端口（净室纪律：不占 8000）。"""
    import socket
    for candidate in range(8124, 9000):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind(("127.0.0.1", candidate))
                return candidate
            except OSError:
                continue
    raise RuntimeError("8124+ 端口段无空闲端口")


def git(cwd, *args, check=True):
    result = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True,
                            text=True, encoding="utf-8", errors="replace", timeout=120)
    if check and result.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} 失败: {(result.stderr or result.stdout)[-300:]}")
    return result


def git_global(*args, check=True):
    result = subprocess.run(["git", *args], capture_output=True, text=True,
                            encoding="utf-8", errors="replace", timeout=120)
    if check and result.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} 失败: {(result.stderr or result.stdout)[-300:]}")
    return result


class CleanServer:
    """被测服务端实例（临时 HOME + 绑定可弃置克隆 + 8124+ 端口）。"""

    def __init__(self, root: Path):
        self.root = root
        self.home = root / "server-home"
        self.home.mkdir(parents=True)
        self.binding = root / "binding-state"
        self.sink = root / "binding-sink.git"
        self.port = allocate_port()
        self.base_url = f"http://127.0.0.1:{self.port}"
        self.process = None
        self.log_file = root / "server.log"

    def prepare_binding(self):
        """编排基准仓（SIGNET_STATE_REPO）取其 project.json/hints.md 内容，合成
        最小绑定仓（净室语义：不依赖机器现存状态仓历史），origin 挂 bare 汇仓。"""
        source = orchestration_state_repo()
        if not (source / "project.json").is_file():
            raise RuntimeError(f"编排基准仓缺 project.json: {source}")
        git_global("init", "--bare", "--initial-branch=main", str(self.sink))
        git_global("init", "--initial-branch=main", str(self.binding))
        for name in ("project.json", "hints.md"):
            candidate = source / name
            if candidate.is_file():
                (self.binding / name).write_bytes(candidate.read_bytes())
        (self.binding / "events").mkdir(exist_ok=True)
        git(self.binding, "add", "-A")
        git(self.binding, "-c", "user.name=t25-orch", "-c", "user.email=t25-orch@fixture.invalid",
            "commit", "-m", "binding baseline")
        git(self.binding, "remote", "add", "origin", str(self.sink))
        git(self.binding, "push", "-u", "origin", "main")
        git(self.binding, "symbolic-ref", "HEAD", "refs/heads/main")

    def env(self):
        environment = dict(os.environ)
        environment["USERPROFILE"] = str(self.home)
        environment["HOME"] = str(self.home)
        environment["HOMEDRIVE"] = str(self.home)[:2]
        environment["HOMEPATH"] = str(self.home)[2:]
        environment["SIGNET_PLATFORM_REPO"] = str(platform_repo())
        environment["SIGNET_STATE_REPO"] = str(self.binding)
        environment["PYTHONUTF8"] = "1"
        environment.pop("SIGNET_BASE_URL", None)
        return environment

    def start(self):
        self.log_handle = open(self.log_file, "w", encoding="utf-8", errors="replace")
        self.process = subprocess.Popen(
            [sys.executable, "-m", "aidev.web.server", "--port", str(self.port),
             "--repo", str(self.binding)],
            cwd=str(platform_repo()), env=self.env(),
            stdout=self.log_handle, stderr=subprocess.STDOUT)
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            if self.process.poll() is not None:
                raise RuntimeError(f"服务端进程早退（exit={self.process.returncode}）")
            status, _ = http_json("GET", self.base_url + "/api/health", timeout=5)
            if status == 200:
                return
            time.sleep(0.3)
        raise RuntimeError("服务端健康探针超时")

    def stop(self):
        if self.process and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=10)
        handle = getattr(self, "log_handle", None)
        if handle:
            handle.close()

    def admin(self, *args):
        """带外运维：服务端数据目录账号管理（aidev-admin，不经 HTTP）。"""
        environment = dict(os.environ)
        environment["USERPROFILE"] = str(self.home)
        environment["HOME"] = str(self.home)
        environment["PYTHONUTF8"] = "1"
        result = subprocess.run(
            [sys.executable, str(platform_repo() / "aidev-admin.py"), *args],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            env=environment, timeout=60)
        if result.returncode != 0:
            raise RuntimeError(f"admin {' '.join(args)} 失败: {result.stdout} {result.stderr}")
        return json.loads(result.stdout.strip().splitlines()[-1])


class CleanClient:
    """干净客户端：独立 HOME，仅含匿名下载的 CLI zip 解压件。"""

    def __init__(self, root: Path, name: str, base_url: str):
        self.name = name
        self.root = root / name
        self.root.mkdir(parents=True)
        self.home = self.root / "home"
        self.home.mkdir()
        self.base_url = base_url.rstrip("/")
        self.client_dir = self.root / "client"

    def download_cli(self, fetch_text=True):
        status, payload = http_json("GET", self.base_url + "/api/client/version")
        if status != 200:
            raise RuntimeError(f"客户端版本面匿名下载失败: {status}")
        version = payload["result"]
        _, blob = http_bytes(self.base_url + "/api/client/download", timeout=90)
        import hashlib
        if hashlib.sha256(blob).hexdigest() != version["sha256"]:
            raise RuntimeError("客户端包 sha256 与版本面不符")
        self.client_dir.mkdir()
        with zipfile.ZipFile(__import__("io").BytesIO(blob)) as archive:
            archive.extractall(self.client_dir)
        manifest = json.loads((self.client_dir / "manifest.json").read_text(encoding="utf-8"))
        if manifest["api_version"] != version["api_version"]:
            raise RuntimeError("manifest 与版本面 api_version 不符")
        self.version = version
        if fetch_text:
            _, skill = http_bytes(self.base_url + "/api/skill")
            (self.client_dir / "skill-downloaded.md").write_bytes(skill)
            _, guide = http_bytes(self.base_url + "/guide")
            (self.client_dir / "guide-downloaded.html").write_bytes(guide)
        return version, manifest

    def env(self):
        environment = dict(os.environ)
        environment["USERPROFILE"] = str(self.home)
        environment["HOME"] = str(self.home)
        environment["HOMEDRIVE"] = str(self.home)[:2]
        environment["HOMEPATH"] = str(self.home)[2:]
        environment["SIGNET_BASE_URL"] = self.base_url
        environment["PYTHONUTF8"] = "1"
        environment.pop("SIGNET_STATE_REPO", None)
        return environment

    def cli(self, role, *args, timeout=150):
        result = subprocess.run(
            [sys.executable, str(self.client_dir / f"aidev-{role}.py"), *args],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            env=self.env(), timeout=timeout, cwd=str(self.client_dir))
        return result.returncode, ((result.stdout or "") + (result.stderr or "")).strip()


class BarePair:
    """普通新项目的 state/code bare 汇仓（file:// 形态，免密）。"""

    def __init__(self, root: Path, name: str):
        self.state = root / f"{name}-state.git"
        self.code = root / f"{name}-code.git"
        for path in (self.state, self.code):
            git_global("init", "--bare", "--initial-branch=main", str(path))

    def urls(self):
        return self.state.resolve().as_uri(), self.code.resolve().as_uri()


def jout(output):
    try:
        return json.loads(output.strip().splitlines()[-1])
    except Exception:
        return {"_unparsed": output[:300]}


def login_bearer(base_url, user, password):
    status, payload = http_json("POST", base_url + "/api/login",
                                {"user": user, "password": password})
    if status != 200 or not payload.get("ok"):
        raise RuntimeError(f"登录失败 {user}: {payload}")
    return payload["result"]["token"]


def write_minimal_triple(workspace: Path, owner: str):
    """最小可冻结三件套（1 AC / 1 案），返回 task-draft sha 等。"""
    import hashlib
    workspace.mkdir(parents=True, exist_ok=True)
    (workspace / "task-draft.md").write_text("# 演示任务草稿\n\n净室编排占位判据。\n", encoding="utf-8")
    (workspace / "case-demo.py").write_text(
        "import json, os, time\n"
        "started = time.monotonic()\n"
        "failures = []\n"
        "worktree = os.environ.get('SIGNET_CODE_WORKTREE')\n"
        "if worktree and not __import__('pathlib').Path(worktree, 'hello.txt').is_file():\n"
        "    failures.append('hello.txt 不在验收 worktree')\n"
        "print(json.dumps({'ok': not failures, 'failures': failures, "
        "'elapsed_seconds': round(time.monotonic() - started, 1), 'stage': 'assert'}))\n",
        encoding="utf-8")
    card = {"card_id": "t25j-demo-card", "title": "净室旅程演示任务验收卡",
            "verify_notes": "演示（净室编排内嵌冻结）。",
            "criteria": [{"criterion_id": "AC-01", "strength": "must", "reqs": ["REQ-1"],
                          "text": "hello.txt 在验收 worktree 在场。"}]}
    contract = {"contract_id": "t25j-demo-contract", "contract_type": "target",
                "operation_set": None, "interfaces": None,
                "environment": {"runner": "python",
                                "allowed_env": ["SIGNET_CODE_WORKTREE", "PATH", "SYSTEMROOT",
                                                "SYSTEMDRIVE", "WINDIR", "USERPROFILE",
                                                "HOMEDRIVE", "HOMEPATH", "TEMP", "TMP",
                                                "PYTHONUTF8"],
                                "dependency_files": ["task-draft.md"], "setup_command": None},
                "assets": {}, "cases": [{"case_id": "case-demo", "title": "hello.txt 在场",
                                         "command": ["python", "case-demo.py"],
                                         "fixtures": ["case-demo.py"],
                                         "expect": {"exit_code": 0, "stdout_contains": "\"ok\": true"}}]}
    for name in ("task-draft.md", "case-demo.py"):
        contract["assets"][name] = hashlib.sha256((workspace / name).read_bytes()).hexdigest()
    (workspace / "acceptance-card.json").write_text(json.dumps(card, ensure_ascii=False), encoding="utf-8")
    (workspace / "contract.json").write_text(json.dumps(contract, ensure_ascii=False), encoding="utf-8")
    (workspace / "mapping.json").write_text(json.dumps({"mapping_id": "t25j-demo-mapping", "rows": [
        {"criterion_id": "AC-01", "manual": False, "reqs": ["REQ-1"], "case_ids": ["case-demo"]}]},
        ensure_ascii=False), encoding="utf-8")


def freeze_task(client: CleanClient, workspace: Path, task_id: str, project_id: str,
                h1: str, h2: str, push=True):
    args = ["freeze", "--repo", project_id, "--task-id", task_id,
            "--workspace", str(workspace),
            "--acceptance-card", str(workspace / "acceptance-card.json"),
            "--contract", str(workspace / "contract.json"),
            "--mapping", str(workspace / "mapping.json"),
            "--h1-actor", h1, "--h2-actor", h2]
    if push:
        args.append("--push")
    return client.cli("operator", *args)


def dispatch_sigt(base_url, token, task_id, executor):
    """权威 claim 派活（operator 本人会话，obo=执行者），返回 sigt 字符串。"""
    status, payload = http_json("POST", base_url + f"/api/tasks/{task_id}/claims",
                                {"on_behalf_of": executor}, bearer=token)
    if status != 200 or not payload.get("ok"):
        raise RuntimeError(f"权威 claim 失败: {status} {payload}")
    return payload["result"]["handoff_token"]


def project_clone(server: CleanServer, project_id: str) -> Path:
    """注册项目的服务端克隆（服务端数据目录下按 project_id 隔离）。"""
    return server.home / ".signet" / "clones" / project_id


def event_rows(server: CleanServer, project_id: str, task_id: str):
    path = project_clone(server, project_id) / "events" / "events.jsonl"
    if not path.is_file():
        return []
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return [row for row in rows if row.get("task_id") == task_id]


def setup_world(scratch: Path, owner, owner_pass, need_project=True, executor_client=False):
    """净室基础世界：服务端 + 带外 owner + operator 干净客户端 + （可选）注册项目。"""
    server = CleanServer(scratch / "server")
    server.prepare_binding()
    server.start()
    server.admin("create-user", "--user", owner, "--password", owner_pass)
    client = CleanClient(scratch, "op", server.base_url)
    client.download_cli(fetch_text=False)
    code, out = client.cli("operator", "login", "--user", owner, "--password", owner_pass)
    if code != 0:
        raise RuntimeError(f"operator 登录失败: {out[:200]}")
    token = jout(out)["result"]["token"]
    project_id = None
    repos = None
    if need_project:
        repos = BarePair(scratch, "proj")
        attempt = 0
        while True:
            attempt += 1
            try:
                status, payload = http_json("POST", server.base_url + "/api/projects",
                                            {"name": "t25-world", "state_repo": repos.urls()[0],
                                             "code_repo": repos.urls()[1]}, bearer=token, timeout=150)
                break
            except Exception:
                if attempt >= 2:
                    raise
        if status != 200 or not payload.get("ok"):
            raise RuntimeError(f"项目注册失败: {status} {payload}")
        project_id = payload["result"]["project"]["project_id"]
    executor = None
    if executor_client:
        executor = CleanClient(scratch, "exec", server.base_url)
        executor.download_cli(fetch_text=False)
    return server, client, token, project_id, repos, executor


def chain_through_freeze(scratch: Path, client, token, project_id, owner,
                         h2: str | None = None):
    """链式前缀：建任务 + 三件套 + 冻结（跳需求 ceremony——旅程需求面由 AC-03 专案覆盖）。"""
    workspace = scratch / "ws-op"
    workspace.mkdir()
    code, out = client.cli("operator", "init-task", "--repo", project_id, "--workspace", str(workspace),
                           "--title", "净室旅程任务", "--requirement", "req-e2e",
                           "--owner", owner, "--actor", owner)
    if code != 0:
        raise RuntimeError(f"init-task 失败: {out[:200]}")
    task_id = jout(out)["result"]["task_id"]
    write_minimal_triple(workspace, owner)
    code, out = freeze_task(client, workspace, task_id, project_id, owner, h2 or owner)
    if code != 0:
        raise RuntimeError(f"freeze 失败: {out[:200]}")
    return workspace, task_id
