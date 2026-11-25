"""T18 公共夹具：真实 API + 临时状态/代码远端 + agent 独立 worktree。

v2 治理（默认 60s 可执行性与共享基线顺序隔离，平台代码零改动）：
- 基线级持久缓存：seed-ledger 与 agent-clone 随 baseline 生成创建，逐案
  pull/reset 复用，消除每案全量克隆；缓存即基线目录内容物，新基线自然失效。
- 读面缓存：status/events 在 Flow 内缓存，仅 2xx 写动词失效（拒绝码探针的
  零副作用断言语义不变，夹具不再逐探针轮询）。
- 内容隔离：make_branch 默认内容内嵌 task_id，共享远端上任何案（含重放）
  的任务提交都与 main 当前内容相异，顺序碰撞在夹具层根除。
- 身份下沉：一次性克隆用 ephemeral ``-c user.name/email`` 提交，免配置 spawn。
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

ORCH_USER = "t18-orch"
ORCH_PASSWORD = "t18-orch-pass-123"

GIT_IDENTITY = ("t18-probe", "t18-probe@example.invalid")


def unique(prefix):
    return prefix + "-" + "".join(random.choice(string.ascii_lowercase + string.digits) for _ in range(6))


def base_url():
    return os.environ["SIGNET_BASE_URL"].rstrip("/")


def platform_root():
    return Path(os.environ["SIGNET_PLATFORM_REPO"])


def state_repo():
    return Path(os.environ["SIGNET_STATE_REPO"])


def encode_multipart(fields, files):
    boundary = "----t18Boundary" + os.urandom(8).hex()
    body = bytearray()
    for name, value in fields.items():
        body.extend(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode("utf-8"))
    for name, filename, content in files:
        body.extend(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"; filename="{filename}"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode("utf-8"))
        body.extend(content)
        body.extend(b"\r\n")
    body.extend(f"--{boundary}--\r\n".encode("utf-8"))
    return bytes(body), f"multipart/form-data; boundary={boundary}"


def request(method, path, bearer=None, sigt=None, fields=None, files=None, timeout=45):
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
    req = urllib.request.Request(base_url() + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=timeout) as response:
            raw = response.read().decode("utf-8", errors="replace")
            return response.status, payload(raw)
    except urllib.error.HTTPError as error:
        return error.code, payload(error.read().decode("utf-8", errors="replace"))
    except urllib.error.URLError as error:
        return -1, {"unreachable": str(error.reason)}


def payload(raw):
    try:
        return json.loads(raw)
    except (ValueError, TypeError):
        return {"unparsed": (raw or "")[:300]}


def login():
    status, body = request("POST", "/api/login", fields={"user": ORCH_USER, "password": ORCH_PASSWORD})
    if not bool(status == 200 and body.get("ok") is True):
        raise RuntimeError(f"编排账号登录失败: {status} {body}")
    return body["result"]["token"]


def git(repo, *arguments, check=True, env=None):
    result = subprocess.run(["git", "-C", str(repo), *arguments], capture_output=True, text=True,
                            encoding="utf-8", errors="replace", timeout=45, env=env)
    if check and result.returncode != 0:
        raise RuntimeError(f"git {' '.join(arguments)}: {(result.stderr or result.stdout)[-400:]}")
    return result


def git_global(*arguments, check=True):
    result = subprocess.run(["git", *arguments], capture_output=True, text=True,
                            encoding="utf-8", errors="replace", timeout=45)
    if check and result.returncode != 0:
        raise RuntimeError(f"git {' '.join(arguments)}: {(result.stderr or result.stdout)[-400:]}")
    return result


def bare(path):
    git_global("init", "--bare", "--initial-branch=main", str(path))
    return path


def clone(source, target, identity=False):
    git_global("clone", str(source), str(target))
    git(target, "symbolic-ref", "HEAD", "refs/heads/main")
    if identity:
        git(target, "config", "user.name", GIT_IDENTITY[0])
        git(target, "config", "user.email", GIT_IDENTITY[1])
    return target


def commit_file(work, relative, content, message):
    path = Path(work) / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")
    git(work, "add", "--", relative)
    git(work, "-c", f"user.name={GIT_IDENTITY[0]}", "-c", f"user.email={GIT_IDENTITY[1]}",
        "commit", "-m", message)
    return git(work, "rev-parse", "HEAD").stdout.strip()


def report_doc(code="keep"):
    document = {
        "implemented": "t18 fixture implementation",
        "executed": [{"command": ["fixture"], "output": "ran"}],
        "not_executed": [],
        "deviations": [],
        "collaboration_requests": [],
    }
    if code != "omit":
        document["code"] = code
    return document


class Checker:
    def __init__(self):
        self.failures = []

    def expect(self, condition, message, actual=None):
        if not bool(condition):
            entry = message + (f" | actual={actual!r}" if actual is not None else "")
            self.failures.append(entry)
            print("FAIL:", entry)

    def reject(self, status, body, code, label, http=400):
        self.expect(status == http and body.get("ok") is False and (body.get("error") or {}).get("code") == code,
                    f"{label}: 应 {http} {code}", {"status": status, "body": body})

    def emit(self, **details):
        if self.failures:
            print(json.dumps({"ok": False, "failures": self.failures, **details}, ensure_ascii=False))
            return 1
        print(json.dumps({"ok": True, **details}, ensure_ascii=False))
        return 0


class Flow:
    """runner 内共享注册基线；seed-ledger/agent-clone 按基线缓存复用；每案独立任务、分支、agent worktree 和验收副本。

    v2：seed-ledger/agent-clone 为基线目录内持久缓存（新基线自动失效）；
    status/events 读面缓存仅被 2xx 写动词失效。"""
    def __init__(self, checker, label="flow"):
        self.checker = checker
        self.label = label
        self.tmp = tempfile.TemporaryDirectory(prefix="aidev-t18-" + label + "-")
        self.root = Path(self.tmp.name)
        self.state = None
        self.code_remote = None
        self.bearer = login()
        self.pid = None
        self.task_id = None
        self.sigt = None
        self.branch = None
        self.commit = None
        self.agent = None
        self.seed_ledger = None
        self.worktree = None
        self.spec_pin = None
        self._read_cache = {}

    def _get(self, path):
        if path not in self._read_cache:
            self._read_cache[path] = request("GET", path, bearer=self.bearer)
        return self._read_cache[path]

    def _post(self, path, **kwargs):
        result = request("POST", path, **kwargs)
        if 200 <= result[0] < 300:
            self._read_cache.clear()
        return result

    def invalidate(self):
        self._read_cache.clear()

    def setup_project(self):
        shared = Path(__file__).resolve().parent / "_t18-shared"
        shared.mkdir(exist_ok=True)
        config = shared / "baseline.json"
        baseline = None
        if config.is_file():
            try:
                candidate = json.loads(config.read_text(encoding="utf-8"))
                if Path(candidate["state"]).is_dir() and Path(candidate["code"]).is_dir():
                    status, body = request("GET", f"/api/projects/{candidate['pid']}", bearer=self.bearer)
                    if status == 200:
                        baseline = candidate
            except (OSError, ValueError, KeyError):
                baseline = None
        first = baseline is None
        if first:
            baseline_root = Path(tempfile.mkdtemp(prefix="baseline-", dir=shared))
            self.state = bare(baseline_root / "state.git")
            self.code_remote = bare(baseline_root / "code.git")
            status, body = request("POST", "/api/projects", bearer=self.bearer, fields={
                "name": unique("t18-" + self.label), "state_repo": self.state.resolve().as_uri(),
                "code_repo": self.code_remote.resolve().as_uri(),
            })
            self.pid = ((body.get("result") or {}).get("project") or {}).get("project_id")
            self.checker.expect(status == 200 and bool(self.pid), f"{self.label}: 项目注册前提",
                                {"status": status, "body": body})
            if not self.pid:
                return False
            config.write_text(json.dumps({"pid": self.pid, "state": str(self.state),
                                          "code": str(self.code_remote)}), encoding="utf-8")
            # 基线级持久缓存：随基线生成创建，逐案复用，新基线整目录失效。
            self.seed_ledger = clone(self.state, baseline_root / "seed-ledger")
            git(self.seed_ledger, "config", "core.autocrlf", "false")
            self.agent = clone(self.code_remote, baseline_root / "agent-clone")
            commit_file(self.agent, "app.txt", "base\n", "base")
            git(self.agent, "push", "origin", "main")
        else:
            self.pid = baseline["pid"]
            self.state = Path(baseline["state"])
            self.code_remote = Path(baseline["code"])
            baseline_root = self.state.parent
            self.seed_ledger = baseline_root / "seed-ledger"
            self.agent = baseline_root / "agent-clone"
            refreshed = git(self.seed_ledger, "pull", "--ff-only", check=False)
            if refreshed.returncode != 0:
                git(self.seed_ledger, "fetch", "origin")
                git(self.seed_ledger, "reset", "--hard", "origin/main")
            refreshed_agent = git(self.agent, "pull", "--ff-only", check=False)
            if refreshed_agent.returncode != 0:
                git(self.agent, "fetch", "origin")
                git(self.agent, "reset", "--hard", "origin/main")
        self._prepare_ready_task()
        return True

    def _prepare_ready_task(self):
        ledger = self.seed_ledger
        self.task_id = unique("task-t18fixture")
        spec_id = unique("spec-t18fixture")
        card = {"card_id": "fixture-card", "title": "fixture", "verify_notes": "fixture",
                "criteria": [{"criterion_id": "AC-F1", "strength": "must", "reqs": [], "text": "fixture"}]}
        contract = {"contract_id": "fixture-contract", "contract_type": "target", "operation_set": None,
                    "environment": {"runner": "python", "allowed_env": ["PATH"], "dependency_files": [],
                                    "endpoints": {}, "setup_command": None},
                    "interfaces": None, "assets": {},
                    "cases": [{"case_id": "case-fixture", "title": "fixture", "command": ["python", "--version"],
                               "fixtures": [], "expect": {"exit_code": 0}}]}
        mapping = {"mapping_id": "fixture-mapping", "rows": [{"criterion_id": "AC-F1", "manual": False,
                                                                    "case_ids": ["case-fixture"]}]}
        documents = {"acceptance-card.json": card, "contract.json": contract, "mapping.json": mapping}
        hashes = {}
        spec = ledger / "specs" / spec_id / "1"
        spec.mkdir(parents=True)
        for filename, document in documents.items():
            raw = (json.dumps(document, ensure_ascii=False, sort_keys=True) + "\n").replace("\n", "\r\n").encode("utf-8")
            (spec / filename).write_bytes(raw)
            hashes[filename] = hashlib.sha256(raw).hexdigest()
        self.spec_pin = {
            "spec_id": spec_id,
            "acceptance_card": {"version": "1", "sha256": hashes["acceptance-card.json"]},
            "contract": {"version": "1", "sha256": hashes["contract.json"]},
            "mapping": {"version": "1", "sha256": hashes["mapping.json"]},
        }
        metadata = {"task_id": self.task_id, "title": "T18 fixture", "requirement": "fixture",
                    "owner": ORCH_USER, "state": "Ready", "spec_id": spec_id, "spec_pin": self.spec_pin,
                    "lease": None, "req_items": [], "created_at": "2026-01-01T00:00:00.000Z",
                    "updated_at": "2026-01-01T00:00:00.000Z"}
        task_dir = ledger / "tasks" / self.task_id
        task_dir.mkdir(parents=True)
        header = json.dumps(metadata, ensure_ascii=False, sort_keys=True, indent=2)
        (task_dir / "task.md").write_text("---\n" + header + "\n---\n# T18 fixture\n", encoding="utf-8")
        (ledger / "events").mkdir(exist_ok=True)
        (ledger / "events" / "events.jsonl").write_text("", encoding="utf-8")
        git(ledger, "add", "-A")
        git(ledger, "-c", f"user.name={GIT_IDENTITY[0]}", "-c", f"user.email={GIT_IDENTITY[1]}",
            "commit", "-m", "seed ready fixture")
        git(ledger, "push", "-u", "origin", "main")

    def create_task(self):
        status, body = self._post(f"/api/tasks/{self.task_id}/claims", bearer=self.bearer,
                                  fields={"repo": self.pid, "on_behalf_of": ORCH_USER})
        self.sigt = (body.get("result") or {}).get("handoff_token")
        self.checker.expect(status == 200 and bool(self.sigt), "fixture claim 前提",
                            {"status": status, "body": body})
        if not self.sigt:
            return False
        # spec_pin 直接取 claims 响应的任务包元数据，免一次 status 轮询。
        package = (body.get("result") or {}).get("package") or {}
        task = package.get("metadata") or {}
        self.spec_pin = task.get("spec_pin")
        return bool(self.sigt and self.spec_pin)

    def make_branch(self, content=None):
        # v2 内容隔离：默认内容内嵌 task_id，共享远端上顺序/重放均不产生相同提交。
        if content is None:
            content = f"implementation {self.task_id}\n"
        self.branch = "task/" + self.task_id
        self.worktree = self.root / "agent-worktree"
        git(self.agent, "worktree", "add", "-b", self.branch, str(self.worktree), "main")
        self.commit = commit_file(self.worktree, "app.txt", content, "implement " + self.task_id)
        git(self.worktree, "push", "-u", "origin", self.branch)
        return self.commit

    def code(self, code_repo_id="self", branch="self", commit_hash="self"):
        return {
            "code_repo_id": self.pid if code_repo_id == "self" else code_repo_id,
            "branch": self.branch if branch == "self" else branch,
            "commit_hash": self.commit if commit_hash == "self" else commit_hash,
        }

    def submit(self, code="keep", document=None):
        report = report_doc(self.code() if code == "keep" else code) if document is None else document
        content = json.dumps(report, ensure_ascii=False).encode("utf-8")
        return self._post(f"/api/tasks/{self.task_id}/submission", sigt=self.sigt,
                          fields={"actor": ORCH_USER, "on_behalf_of": ORCH_USER},
                          files=[("report", "report.json", content), ("evidence", "evidence.txt", b"t18 evidence\n")])

    def status(self):
        return self._get(f"/api/tasks/{self.task_id}/status?repo={self.pid}")

    def events(self):
        return self._get(f"/api/tasks/{self.task_id}/events?repo={self.pid}")

    def verify(self, reverify=False):
        results = {"verifier": "t18-verifier", "spec_pin": self.spec_pin,
                   "results": [{"criterion_id": "AC-F1", "passed": True,
                                "evidence": [{"path": "fixture.log", "sha256": "0" * 64}]}]}
        raw = json.dumps(results).encode("utf-8")
        fields = {"repo": self.pid, "verifier": "t18-verifier", "confirmed_by": "t18-owner",
                  "execute": "false", "push": "false"}
        if reverify:
            fields["reverify"] = "true"
        return self._post(f"/api/tasks/{self.task_id}/verify", bearer=self.bearer,
                          fields=fields, files=[("results", "results.json", raw)])

    def close(self):
        return self._post(f"/api/tasks/{self.task_id}/close", bearer=self.bearer,
                          fields={"repo": self.pid, "decision": "accept", "ship": True, "push": False})

    def remote_main(self):
        return git(self.code_remote, "rev-parse", "refs/heads/main").stdout.strip()

    def cleanup(self):
        if self.agent and self.worktree and self.worktree.exists():
            git(self.agent, "worktree", "remove", "--force", str(self.worktree), check=False)
        self.tmp.cleanup()


def submitted_events(flow):
    status, body = flow.events()
    events = (body.get("result") or {}).get("events") or []
    return [event for event in events if event.get("event_type") == "task.submitted"]


def verification_events(flow):
    status, body = flow.events()
    events = (body.get("result") or {}).get("events") or []
    return [event for event in events if str(event.get("event_type") or "").startswith("verification.")]


def shipped_events(flow):
    status, body = flow.events()
    events = (body.get("result") or {}).get("events") or []
    return [event for event in events if event.get("event_type") == "task.shipped"]
