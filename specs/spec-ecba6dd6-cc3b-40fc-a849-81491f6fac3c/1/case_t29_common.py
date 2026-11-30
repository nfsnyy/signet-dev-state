"""T29 净室编排公共夹具（冻结资产）：真实服务端实例最小集。

净室纪律（REQ-8 随卡面固化）：
- 被测服务端实例：临时 HOME（server-secret/users.json 与其隔离）、绑定可弃置
  状态仓克隆（由 SIGNET_STATE_REPO 指向的编排基准仓取其 project.json/hints.md
  合成最小绑定仓，origin 重挂 bare 汇仓 +refspec、HEAD 指 main）、8124+ 端口段
  自建实例，不占用 8000。
- 平台仓一律从 SIGNET_PLATFORM_REPO 取值（禁硬编码绝对路径）。
- 终态 verdict 纪律（§2.4）：ok:true 必带 stage=assert；fixture 前置失败一律
  ok:false+stage=fixture；意外异常同归 fixture。
"""
import json
import os
import subprocess
import sys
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


def platform_repo():
    return Path(os.environ["SIGNET_PLATFORM_REPO"])


def orchestration_state_repo():
    return Path(os.environ["SIGNET_STATE_REPO"])


def fixture_fail(message, started):
    print(json.dumps({"ok": False, "failures": [message], "stage": "fixture",
                      "elapsed_seconds": round(time.monotonic() - started, 1)},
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
        git(self.binding, "-c", "user.name=t29-orch", "-c", "user.email=t29-orch@fixture.invalid",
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
