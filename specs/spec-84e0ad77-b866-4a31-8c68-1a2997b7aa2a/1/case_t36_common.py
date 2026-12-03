"""T36 公共夹具（冻结资产）：in-proc 被测服务（无绑定/绑定两形态）、注册表项目
世界、纯令牌 sigt 链、HTTP/multipart 探针、CLI 子进程、§2.4 stage 纪律。

净室纪律（对应验收卡 verify_notes / 三件套编写规范 §2.4）：
- 平台仓一律从 SIGNET_PLATFORM_REPO 定位（禁硬编码绝对路径）；
- 终态 verdict：ok:true 必带 stage=assert；fixture 前置失败一律
  ok:false+stage=fixture；目标红=真实断言失败（ok:false+stage=assert）；
- 全部世界落临时目录 + 临时 HOME（HOME/USERPROFILE 双注，WorkflowTestCase 同型），
  不碰真实 HOME 与开发主状态仓；in-proc 服务 uvicorn port=0 临时端口（不占
  8000/8124+ 段），e2e 案才有 8124+ 段自起实例；
- git 远端夹具一律 bare + HEAD 指 main（hints 裸仓连锁坑）。
"""
import json
import os
import re
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, OSError, ValueError):
            pass

VERB_CACHE = {}

GIT_IDENTITY_ENV = {
    "GIT_AUTHOR_NAME": "t36-fixture",
    "GIT_AUTHOR_EMAIL": "t36-fixture@local.invalid",
    "GIT_COMMITTER_NAME": "t36-fixture",
    "GIT_COMMITTER_EMAIL": "t36-fixture@local.invalid",
}


# ---------------------------------------------------------------------------
# 平台仓定位与静态锚
# ---------------------------------------------------------------------------

def platform_root():
    return Path(os.environ["SIGNET_PLATFORM_REPO"])


def read_platform_text(relative):
    path = platform_root() / relative
    if not path.is_file():
        raise FileNotFoundError(f"平台仓文件不在场：{relative}")
    return path.read_text(encoding="utf-8")


def load_module(relative):
    """按平台仓相对模块路径 import（sys.path 注入平台仓根）。"""
    root = str(platform_root())
    if root not in sys.path:
        sys.path.insert(0, root)
    import importlib
    return importlib.import_module(relative)


def assert_tokens(text, present, absent, label, failures):
    """静态锚：present 逐条在场、absent 逐条缺席（bool 显式包裹，P1 教训）。"""
    for token in present:
        if not bool(token in text):
            failures.append(f"{label} 在场锚缺席：{token!r}")
    for token in absent:
        if bool(token in text):
            failures.append(f"{label} 缺席锚仍在：{token!r}")


def method_count(relative):
    text = read_platform_text(relative)
    return len(re.findall(r"^\s+def test_", text, flags=re.MULTILINE))


# ---------------------------------------------------------------------------
# verdict 纪律（§2.4）
# ---------------------------------------------------------------------------

def report(ok_value, failures, started, case, **extra):
    payload = {"ok": bool(ok_value and not failures), "failures": list(failures),
               "stage": "assert", **extra,
               "elapsed_seconds": round(time.monotonic() - started, 1),
               "case": case}
    print(json.dumps(payload, ensure_ascii=False))
    return 0 if payload["ok"] else 1


def fixture_fail(message, started, case):
    print(json.dumps({"ok": False, "failures": [message], "stage": "fixture",
                      "elapsed_seconds": round(time.monotonic() - started, 1),
                      "case": case}, ensure_ascii=False))
    return 1


class Checker:
    """布尔断言必须显式 bool() 包裹（编写规范 P1）；失败收集后统一结算——
    红态下每条断言路径仍被执行到（hints：直调冒烟纪律）。"""

    def __init__(self):
        self.failures = []

    def expect(self, condition, message, actual=None):
        if not bool(condition):
            entry = message + (f" | actual={actual!r}" if actual is not None else "")
            self.failures.append(entry)
            print("FAIL:", entry)


# ---------------------------------------------------------------------------
# HTTP 探针（urllib，零三方依赖）
# ---------------------------------------------------------------------------

def _quote_url(url):
    parts = urllib.parse.urlsplit(url)
    path = urllib.parse.quote(parts.path, safe="/%")
    query = urllib.parse.quote(parts.query, safe="=&%")
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc, path, query, parts.fragment))


def http_json(method, url, payload=None, bearer=None, headers=None, timeout=60):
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


def http_multipart(url, fields=None, files=None, bearer=None, timeout=60):
    """multipart/form-data POST（submission/blocks 表单通道探针）。
    fields={名: 值}；files=[(字段名, 文件名, 字节)]。"""
    boundary = "t36boundary" + os.urandom(8).hex()
    body = bytearray()
    for name, value in (fields or {}).items():
        if value is None:
            continue
        body += f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{value}\r\n".encode("utf-8")
    for field, filename, content in (files or []):
        body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"{field}\"; "
                 f"filename=\"{filename}\"\r\nContent-Type: application/octet-stream\r\n\r\n").encode("utf-8")
        body += content + b"\r\n"
    body += f"--{boundary}--\r\n".encode("utf-8")
    headers = {"Content-Type": f"multipart/form-data; boundary={boundary}"}
    if bearer:
        headers["Authorization"] = "Bearer " + bearer
    request = urllib.request.Request(_quote_url(url), data=bytes(body), headers=headers, method="POST")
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


def error_code(payload):
    if isinstance(payload, dict):
        error = payload.get("error")
        if isinstance(error, dict):
            return error.get("code")
    return None


# ---------------------------------------------------------------------------
# git 夹具
# ---------------------------------------------------------------------------

def git(cwd, *arguments, check=True):
    result = subprocess.run(
        ["git", "-C", str(cwd), *arguments],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=120, check=False)
    if check and result.returncode != 0:
        raise RuntimeError(f"git {' '.join(arguments)} 失败（{cwd}）：{(result.stderr or result.stdout)[-300:]}")
    return result


def git_global(*arguments, check=True):
    result = subprocess.run(
        ["git", *arguments],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=120, check=False)
    if check and result.returncode != 0:
        raise RuntimeError(f"git {' '.join(arguments)} 失败：{(result.stderr or result.stdout)[-300:]}")
    return result


def make_bare(parent, name):
    """空 bare 远端（HEAD 指 main——hints：裸仓 HEAD 未指 main 的连锁坑）。"""
    remote = Path(parent) / name
    git_global("init", "--bare", "--initial-branch=main", str(remote))
    return remote


def file_url(path):
    return Path(path).resolve().as_uri()


def robust_rmtree(path):
    """Windows 只读 git 对象容忍的 rmtree（T35 同型）。"""
    def make_writable(function, target, _error):
        try:
            os.chmod(target, stat.S_IWRITE | stat.S_IREAD)
        except OSError:
            pass
        try:
            function(target)
        except OSError:
            pass

    shutil.rmtree(path, onerror=make_writable)


def allocate_port():
    """8124+ 端口段内取第一个空闲端口（e2e 案专用；in-proc 案走 port=0）。"""
    for candidate in range(8124, 9000):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind(("127.0.0.1", candidate))
                return candidate
            except OSError:
                continue
    raise RuntimeError("8124+ 端口段无空闲端口")


# ---------------------------------------------------------------------------
# in-proc 被测服务（uvicorn 线程，port=0 临时端口；不占 8000/8124+ 段）
# ---------------------------------------------------------------------------

class InprocService:
    """in-proc 被测服务实例：default_repo=None 即无绑定纯令牌形态（净室），
    default_repo=<路径> 即绑定部署形态。create_app 期间弹出 SIGNET_STATE_REPO/
    SIGNET_PLATFORM_REPO（helpers.start_service 同型——绑定只认显式参数）。"""

    def __init__(self, default_repo=None):
        import uvicorn
        app_module = load_module("aidev.web.app")
        saved = {}
        for name in ("SIGNET_STATE_REPO", "SIGNET_PLATFORM_REPO"):
            if name in os.environ:
                saved[name] = os.environ.pop(name)
        try:
            application = app_module.create_app(default_repo=default_repo)
        finally:
            os.environ.update(saved)
        config = uvicorn.Config(application, host="127.0.0.1", port=0, log_level="error")
        self.server = uvicorn.Server(config)
        self.thread = threading.Thread(target=self.server.run, daemon=True, name="t36-inproc-service")
        self.thread.start()
        deadline = time.monotonic() + 30
        while not self.server.started:
            if time.monotonic() > deadline:
                raise RuntimeError("in-proc 被测服务 30s 内未就绪")
            time.sleep(0.02)
        port = self.server.servers[0].sockets[0].getsockname()[1]
        self.base_url = f"http://127.0.0.1:{port}"

    def stop(self):
        self.server.should_exit = True
        self.thread.join(timeout=10)


# ---------------------------------------------------------------------------
# 世界夹具：临时 HOME + 注册表项目世界（无绑定）/ 绑定仓世界
# ---------------------------------------------------------------------------

class WorldBase:
    """临时 HOME（HOME/USERPROFILE 双注）+ git 提交身份；子类建服务形态。"""

    def __init__(self):
        self._temporary = tempfile.mkdtemp(prefix="t36-world-")
        self.root = Path(self._temporary)
        self.home = self.root / "home"
        self.home.mkdir()
        self._saved_env = {}
        for name, value in (("HOME", str(self.home)), ("USERPROFILE", str(self.home)),
                            *GIT_IDENTITY_ENV.items()):
            self._saved_env[name] = os.environ.get(name)
            os.environ[name] = value
        self.service = None

    def close(self):
        if self.service is not None:
            self.service.stop()
        for name, value in self._saved_env.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
        robust_rmtree(self._temporary)

    def create_user(self, alias, password):
        authn = load_module("aidev.authn")
        authn.create_user(alias, password, audit_actor="t36-fixture", audit_source="fixture")

    def login(self, alias, password):
        status, payload = http_json("POST", self.service.base_url + "/api/login",
                                    {"user": alias, "password": password})
        if status != 200 or not payload.get("ok"):
            raise RuntimeError(f"登录失败 {alias}: {status} {payload}")
        return payload["result"]["token"]

    def write_client_json(self, home, token):
        """CLI 子进程凭据（helpers.run_json 同型：client.json 直写免 login）。"""
        directory = Path(home) / ".signet"
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "client.json").write_text(
            json.dumps({"base_url": self.service.base_url, "token": token}) + "\n",
            encoding="utf-8")

    def api(self, method, path, payload=None, bearer=None, timeout=60):
        return http_json(method, self.service.base_url + path, payload, bearer=bearer, timeout=timeout)

    def events(self, task_id, bearer, repo=None):
        query = f"?repo={repo}" if repo else ""
        status, payload = self.api("GET", f"/api/tasks/{task_id}/events{query}", bearer=bearer)
        if status != 200:
            raise RuntimeError(f"事件读取失败 {task_id}: {status} {payload}")
        return payload["result"]["events"]


class RegistryWorld(WorldBase):
    """无绑定纯令牌形态世界：unbound in-proc 服务 + 注册表项目（file:// bare
    远端）+ owner 交互会话。写端点探针场景=「无绑定默认仓、无会话活动项目」。"""

    def __init__(self, owner="owner-t36", password="t36-pass-owner"):
        super().__init__()
        self.owner = owner
        self.password = password
        self.service = InprocService(default_repo=None)
        self.create_user(owner, password)
        self.token = self.login(owner, password)
        self.state_bare = make_bare(self.root, "state.git")
        self.code_bare = make_bare(self.root, "code.git")
        projects = load_module("aidev.projects")
        self.record = self._register(projects)
        self.project_id = self.record["project_id"]
        self.clone = Path(self.record.get("clone_dir") or "") if self.record.get("clone_dir") else None

    def _register(self, projects, name="t36-world", attempts=4):
        import errno
        last = None
        for _attempt in range(attempts):
            try:
                return projects.register_project(
                    name=name,
                    state_repo=file_url(self.state_bare),
                    code_repo=file_url(self.code_bare),
                    credentials=None,
                    actor=self.owner,
                    platform_repo=str(platform_root()),
                    bound_repository=None,
                    bound_project_id=None,
                )
            except OSError as error:
                if error.errno not in (errno.EACCES, errno.EPERM) and getattr(error, "winerror", None) != 5:
                    raise
                last = error
                time.sleep(0.5)
        raise last

    def project_clone(self):
        projects = load_module("aidev.projects")
        return Path(projects.ensure_clone(self.record))

    def new_task(self, title, repo=None):
        body = {"title": title, "requirement": "req-t36", "owner": self.owner,
                "actor": self.owner, "repo": repo if repo is not None else self.project_id}
        status, payload = self.api("POST", "/api/tasks", body, bearer=self.token)
        if status != 200 or not payload.get("ok"):
            raise RuntimeError(f"init-task 失败: {status} {payload}")
        return payload["result"]["task_id"]

    def authoritative_claim(self, task_id, executor, repo=None):
        body = {"on_behalf_of": executor, "repo": repo if repo is not None else self.project_id}
        status, payload = self.api("POST", f"/api/tasks/{task_id}/claims", body, bearer=self.token)
        if status != 200 or not payload.get("ok"):
            raise RuntimeError(f"权威 claim 失败: {status} {payload}")
        return payload["result"]


class BoundWorld(WorldBase):
    """绑定部署形态世界：绑定仓（含 project.json 的账本仓）+ in-proc 服务
    default_repo=绑定仓。N1 探针与 docs 省略回退语义的场景载体。"""

    BOUND_PID = "project-t36bound01"

    def __init__(self, owner="owner-t36b", password="t36-pass-bound", seed_files=None):
        super().__init__()
        self.owner = owner
        self.password = password
        self.ledger = self.root / "bound-ledger"
        self.ledger.mkdir()
        git(self.ledger, "init", "--initial-branch=main", ".")
        git(self.ledger, "config", "user.name", "t36-fixture")
        git(self.ledger, "config", "user.email", "t36-fixture@local.invalid")
        (self.ledger / "project.json").write_text(json.dumps({
            "project_id": self.BOUND_PID, "name": "t36-bound", "owner": owner,
        }, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        (self.ledger / "events").mkdir()
        (self.ledger / "hints.md").write_text("# t36 绑定仓 hints\n\n如何反哺：测试夹具。\n",
                                              encoding="utf-8", newline="\n")
        for relative, content in (seed_files or {}).items():
            target = self.ledger / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8", newline="\n")
        git(self.ledger, "add", "-A")
        git(self.ledger, "commit", "-m", "bound ledger seed")
        self.service = InprocService(default_repo=str(self.ledger))
        self.create_user(owner, password)
        self.token = self.login(owner, password)

    def new_task(self, title):
        body = {"title": title, "requirement": "req-t36", "owner": self.owner, "actor": self.owner}
        status, payload = self.api("POST", "/api/tasks", body, bearer=self.token)
        if status != 200 or not payload.get("ok"):
            raise RuntimeError(f"绑定仓 init-task 失败: {status} {payload}")
        return payload["result"]["task_id"]


# ---------------------------------------------------------------------------
# CLI 子进程（平台仓入口脚本；env 显式构造，隔离真实 HOME）
# ---------------------------------------------------------------------------

def cli_verbs(role):
    """双 CLI --help 动词集提取（与 tests/test_skill.py 同口径）。"""
    if role in VERB_CACHE:
        return VERB_CACHE[role]
    script = platform_root() / f"aidev-{role}.py"
    result = subprocess.run(
        [sys.executable, str(script), "--help"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=30, check=False)
    if result.returncode != 0:
        raise RuntimeError(f"{script.name} --help 退出 {result.returncode}：{(result.stderr or '')[-200:]}")
    groups = re.findall(r"\{([^{}]+)\}", result.stdout)
    if not groups:
        raise RuntimeError(f"{script.name} --help 输出无子命令组")
    group = max(groups, key=lambda item: len(item.split(",")))
    VERB_CACHE[role] = {item.strip() for item in group.split(",") if item.strip()}
    return VERB_CACHE[role]


def cli_run(argv, timeout=60):
    """CLI 子进程（平台仓入口脚本，无网络面探针用）；返回 (rc, stdout, stderr)。"""
    result = subprocess.run(
        [sys.executable, str(platform_root() / argv[0])] + list(map(str, argv[1:])),
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=timeout, check=False)
    return result.returncode, result.stdout or "", result.stderr or ""


def run_cli(role, args, home, base_url, timeout=90):
    """CLI 子进程：HOME/USERPROFILE=给定隔离目录，SIGNET_BASE_URL=被测服务自引用；
    SIGNET_STATE_REPO/SIGNET_PLATFORM_REPO 不带入（CLI 面零服务端变量）。
    返回 (returncode, stdout, stderr)。"""
    env = {name: value for name, value in os.environ.items()
           if name not in ("SIGNET_STATE_REPO", "SIGNET_PLATFORM_REPO", "SIGNET_BASE_URL")}
    env.update({
        "HOME": str(home), "USERPROFILE": str(home),
        "SIGNET_BASE_URL": base_url, "PYTHONUTF8": "1",
    })
    result = subprocess.run(
        [sys.executable, str(platform_root() / f"aidev-{role}.py"), *map(str, args)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=timeout, check=False, env=env, cwd=str(platform_root()))
    return result.returncode, result.stdout or "", result.stderr or ""


def jout(output):
    try:
        return json.loads(output.strip().splitlines()[-1])
    except Exception:
        return {"_unparsed": output[:300]}


# ---------------------------------------------------------------------------
# 报告/证据夹具
# ---------------------------------------------------------------------------

REPORT_FIXTURE = {
    "implemented": "t36 夹具实现说明",
    "executed": [{"command": ["python", "--version"], "output": "Python 3"}],
    "not_executed": [],
    "deviations": [],
    "collaboration_requests": [],
}


def write_report(path):
    Path(path).write_text(json.dumps(REPORT_FIXTURE, ensure_ascii=False) + "\n", encoding="utf-8")
    return Path(path)


def write_minimal_triple(workspace, owner):
    """最小可冻结三件套（1 AC / 1 案，T25 同型）——e2e 案 freeze 链用。"""
    import hashlib
    workspace = Path(workspace)
    workspace.mkdir(parents=True, exist_ok=True)
    (workspace / "task-draft.md").write_text("# t36 e2e 任务草稿\n\n净室编排占位判据。\n", encoding="utf-8")
    (workspace / "case-demo.py").write_text(
        "import json, time\n"
        "started = time.monotonic()\n"
        "print(json.dumps({'ok': True, 'failures': [], "
        "'elapsed_seconds': round(time.monotonic() - started, 1), 'stage': 'assert'}))\n",
        encoding="utf-8")
    card = {"card_id": "t36-e2e-card", "title": "t36 e2e 演示任务验收卡",
            "verify_notes": "演示（净室编排内嵌冻结）。",
            "criteria": [{"criterion_id": "AC-01", "strength": "must", "reqs": ["REQ-11"],
                          "text": "占位判据在场。"}]}
    contract = {"contract_id": "t36-e2e-contract", "contract_type": "target",
                "operation_set": None, "interfaces": None,
                "environment": {"runner": "python",
                                "allowed_env": ["SIGNET_CODE_WORKTREE", "PATH", "SYSTEMROOT",
                                                "SYSTEMDRIVE", "WINDIR", "USERPROFILE",
                                                "HOMEDRIVE", "HOMEPATH", "TEMP", "TMP",
                                                "PYTHONUTF8"],
                                "dependency_files": ["task-draft.md"], "setup_command": None},
                "assets": {}, "cases": [{"case_id": "case-demo", "title": "占位",
                                         "command": ["python", "case-demo.py"],
                                         "fixtures": ["case-demo.py"],
                                         "expect": {"exit_code": 0, "stdout_contains": "\"ok\": true"}}]}
    for name in ("task-draft.md", "case-demo.py"):
        contract["assets"][name] = hashlib.sha256((workspace / name).read_bytes()).hexdigest()
    (workspace / "acceptance-card.json").write_text(json.dumps(card, ensure_ascii=False), encoding="utf-8")
    (workspace / "contract.json").write_text(json.dumps(contract, ensure_ascii=False), encoding="utf-8")
    (workspace / "mapping.json").write_text(json.dumps({"mapping_id": "t36-e2e-mapping", "rows": [
        {"criterion_id": "AC-01", "manual": False, "reqs": ["REQ-11"], "case_ids": ["case-demo"]}]},
        ensure_ascii=False), encoding="utf-8")
