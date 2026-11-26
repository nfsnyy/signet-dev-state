"""T24 公共夹具：私有 HOME、可弃置状态仓（挂 bare sink）、项目代码远端、冻结/实现
直通编排、真实服务启停、verify/close/ship HTTP 探针、JSON 结算。

起草纪律（对应验收卡 verify_notes）：
- 全部数据落私有临时目录：case 进程先把 USERPROFILE/HOME/HOMEDRIVE/HOMEPATH
  指到临时 HOME（服务端账号表/server-secret/注册表/凭据/镜像与其隔离），状态仓用
  临时绑定仓（origin 挂 bare sink），不触碰开发主状态仓与真实 HOME。
- 平台仓一律从环境变量 SIGNET_PLATFORM_REPO 定位（禁止硬编码绝对路径）。
- 项目代码远端为临时 bare 仓（file:// URL），agent 推送 = 夹具向任务分支推 commit。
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

PROJECT_ID = "project-t24-fixture"
BUILTIN_PID = "project-t24-builtin"
REQUIREMENT_ID = "remote-platform-usage"
OPERATOR_USER = "op-t24"
OPERATOR_PASSWORD = "op-t24-pass"
IMPLEMENTER = "agent-t24"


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
    return git(repo, "-c", "user.name=t24-fixture", "-c", "user.email=t24@fixture.local",
               "commit", "-m", message)


def sha256_bytes(data: bytes):
    return hashlib.sha256(data).hexdigest()


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


# ---------------------------------------------------------------------------
# 状态仓 / 项目 / 代码远端夹具
# ---------------------------------------------------------------------------

def make_bound_repo(root: Path, project_id=PROJECT_ID, name="t24-fixture", code_remote_url=None,
                    with_sink=True, dirname="bound-state", sinkname="sink.git"):
    """bare sink + bound clone + project.json（可携 code_repo 字段）+ 需求正文（confirmed，
    判据条目 REQ-6/REQ-7）+ hints.md + origin/push；返回绑定仓路径。

    with_sink=False（纯 in-proc 内置项目夹具：服务端直读绑定仓、无项目克隆取数）
    跳过 sink 与 origin，省每次编排后的 push 开销。仓内 .gitattributes 钉
    * text=auto eol=lf（与真实状态仓一致——缺它时 Windows 系统级 core.autocrlf=true
    会把新鲜克隆检出成 CRLF，verify_frozen_integrity 对 spec_pin 必红 c7）。"""
    bound = root / dirname
    if with_sink:
        sink = root / sinkname
        subprocess.run(["git", "init", "--bare", "--initial-branch=main", str(sink)],
                       check=True, capture_output=True)
    subprocess.run(["git", "init", "--initial-branch=main", str(bound)],
                   check=True, capture_output=True)
    (bound / ".gitattributes").write_text("* text=auto eol=lf\n", encoding="utf-8", newline="\n")
    project = {"project_id": project_id, "name": name, "owner": "owner-x"}
    if code_remote_url:
        project["code_repo"] = code_remote_url
    (bound / "project.json").write_text(
        json.dumps(project, ensure_ascii=False) + "\n", encoding="utf-8")
    requirement_dir = bound / "requirements" / REQUIREMENT_ID
    requirement_dir.mkdir(parents=True)
    (requirement_dir / "requirement.md").write_text(
        "---\nrequirement_id: remote-platform-usage\ntitle: T24 fixture\nstatus: confirmed\n---\n\n"
        "## 判据条目\n\n- REQ-6：夹具需求正文行\n- REQ-7：夹具需求正文行\n",
        encoding="utf-8")
    (bound / "hints.md").write_text("# t24 夹具 hints\n\n- 夹具经验行\n", encoding="utf-8")
    git(bound, "add", "-A")
    git_commit(bound, "init")
    if with_sink:
        git(bound, "remote", "add", "origin", str(root / sinkname))
        git(bound, "push", "-u", "origin", "main")
    return bound


def push_bound(bound):
    """夹具编排落账后同步 bare sink（服务端项目克隆经 sink 取数）；无 origin 即跳过。"""
    if git(bound, "remote", "get-url", "origin", check=False).returncode != 0:
        return
    git(bound, "push", "origin", "main", check=False)


def make_code_remote(root: Path, name="code"):
    """项目代码远端夹具：bare remote + seed 工作副本（main 初始提交已推送，含
    .gitattributes eol=lf——验收 worktree 新鲜检出不受系统 autocrlf 影响）。"""
    remote = root / f"{name}-remote.git"
    seed = root / f"{name}-seed"
    subprocess.run(["git", "init", "--bare", "--initial-branch=main", str(remote)],
                   check=True, capture_output=True)
    subprocess.run(["git", "clone", str(remote), str(seed)],
                   check=True, capture_output=True)
    git(seed, "symbolic-ref", "HEAD", "refs/heads/main")
    git(seed, "config", "user.name", "t24-fixture")
    git(seed, "config", "user.email", "t24@fixture.local")
    (seed / ".gitattributes").write_text("* text=auto eol=lf\n", encoding="utf-8", newline="\n")
    (seed / "base.txt").write_text("base\n", encoding="utf-8")
    git(seed, "add", "-A")
    git_commit(seed, "base")
    git(seed, "push", "origin", "main")
    return remote, seed


def push_task_branch(remote, seed, task_id, filename="feature.txt", content=None):
    """agent 推送实现 commit 夹具：从 main 切 task/<task_id> 分支推一个提交；返回 commit。"""
    branch = f"task/{task_id}"
    git(seed, "checkout", "-b", branch, "main")
    (seed / filename).write_text(content or f"{task_id} implementation\n", encoding="utf-8")
    git(seed, "add", filename)
    git_commit(seed, f"impl {task_id}")
    git(seed, "push", "origin", branch)
    commit = git(seed, "rev-parse", "HEAD").stdout.strip()
    git(seed, "checkout", "main")
    return commit


def register_project_record(aidev, project_id, sink, code_remote):
    """非内置项目注册表记录（state/code 远端均为 file:// URL）。"""
    from aidev import projects as project_store
    from aidev.jsonio import utc_now
    record = {
        "project_id": project_id,
        "name": "t24-fixture",
        "state_repo": Path(sink).as_uri(),
        "code_repo": Path(code_remote).as_uri(),
        "status": "active",
        "owner": "owner-x",
        "created_at": utc_now(),
        "builtin": False,
    }
    project_store.put_project(record)
    return record


def make_platform_and_project(root: Path, aidev, code_remote):
    """非内置项目夹具拓扑：平台绑定仓（BUILTIN_PID=服务端 SIGNET_STATE_REPO 绑定）
    + 项目状态仓（PROJECT_ID，project-sink + project-state，任务落这里）+ 注册表
    记录。绑定仓 project_id 与项目 id 必须不同——相同会被 resolve_repo 当作内置
    项目直落绑定仓，项目克隆链路（code_context/净室 worktree）根本走不到。
    返回 (platform_bound, project_bound)。"""
    platform_bound = make_bound_repo(root, BUILTIN_PID, name="t24-platform")
    project_bound = make_bound_repo(root, PROJECT_ID, name="t24-fixture",
                                    code_remote_url=Path(code_remote).as_uri(),
                                    dirname="project-state", sinkname="project-sink.git")
    register_project_record(aidev, PROJECT_ID, root / "project-sink.git", code_remote)
    return platform_bound, project_bound


def ensure_builtin_record(aidev, bound):
    """内置项目登记（启动自检同函数）：返回注册表记录。"""
    from aidev import projects as project_store
    return project_store.ensure_builtin(bound)


# ---------------------------------------------------------------------------
# 冻结三件套夹具（过 c1-c7 门的最小三件套 + 动态用例文件）
# ---------------------------------------------------------------------------

FIXTURE_CASE_OK = """import json
print(json.dumps({"ok": True}))
"""

# 本地执行探针用例：断言 SIGNET_CODE_WORKTREE 在场且 HEAD 等于被测 commit，
# 并向该 worktree 写执行痕迹标记（服务端净室执行时标记落服务端验收 worktree，
# 本机执行时落 CLI 侧临时 worktree——两态可区分）。
FIXTURE_CASE_ENV_TEMPLATE = """import json
import os
import subprocess
import sys

worktree = os.environ.get("SIGNET_CODE_WORKTREE") or ""
expected = "{commit}"
failures = []
if not worktree.strip():
    failures.append("SIGNET_CODE_WORKTREE 未注入")
else:
    head = subprocess.run(["git", "-C", worktree, "rev-parse", "HEAD"],
                          capture_output=True, text=True).stdout.strip()
    if head != expected:
        failures.append("worktree HEAD " + head + " != 被测 commit " + expected)
    else:
        with open(os.path.join(worktree, "local-exec-marker.txt"), "w") as handle:
            handle.write("executed\\n")
print(json.dumps({{"ok": not failures, "failures": failures,
                   "worktree_head_match": not failures, "commit": expected}}))
sys.exit(0 if not failures else 1)
"""


def write_three_piece(directory: Path, cases, criteria, mapping_rows=None, interfaces=None):
    """生成最小冻结三件套 + 用例文件（与 contract 同目录），返回 (card, contract, mapping) 路径。

    cases: [(case_id, filename, content)]；criteria: [(criterion_id, strength, reqs)]。
    """
    directory.mkdir(parents=True, exist_ok=True)
    case_entries = []
    assets = {}
    for case_id, filename, content in cases:
        path = directory / filename
        path.write_text(content, encoding="utf-8", newline="\n")
        assets[filename] = sha256_bytes(path.read_bytes())
        case_entries.append({
            "case_id": case_id,
            "title": f"fixture {case_id}",
            "command": ["python", filename],
            "fixtures": [filename],
            "expect": {"exit_code": 0, "stdout_contains": "\"ok\": true"},
        })
    card = {
        "card_id": "t24-fixture-card",
        "title": "t24 fixture card",
        "verify_notes": "fixture 字面环境：净室三件套。",
        "criteria": [
            {"criterion_id": cid, "strength": strength, "reqs": reqs, "text": f"fixture {cid}"}
            for cid, strength, reqs in criteria
        ],
    }
    contract = {
        "contract_id": "t24-fixture-contract",
        "contract_type": "target",
        "operation_set": None,
        "environment": {
            "runner": "python",
            "allowed_env": ["SIGNET_CODE_WORKTREE", "PATH", "SYSTEMROOT", "SYSTEMDRIVE",
                            "WINDIR", "USERPROFILE", "HOMEDRIVE", "HOMEPATH", "TEMP", "TMP",
                            "PYTHONUTF8"],
            "dependency_files": [],
            "endpoints": {},
        },
        "interfaces": interfaces,
        "assets": assets,
        "cases": case_entries,
    }
    rows = mapping_rows
    if rows is None:
        rows = [{"criterion_id": cid, "manual": False,
                 "case_ids": [entry["case_id"] for entry in case_entries]}
                for cid, _strength, _reqs in criteria]
    mapping = {"mapping_id": "t24-fixture-mapping", "rows": rows}
    card_path = directory / "acceptance-card.json"
    contract_path = directory / "contract.json"
    mapping_path = directory / "mapping.json"
    card_path.write_text(json.dumps(card, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    contract_path.write_text(json.dumps(contract, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    mapping_path.write_text(json.dumps(mapping, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return card_path, contract_path, mapping_path


def make_frozen_task(bound, aidev, three_piece, title="t24-fixture-task", code_class=None):
    """init_task → （可选）补写 code_class frontmatter → freeze_task；返回 task_id。"""
    from aidev.domain import task_path
    from aidev.service import init_task
    from aidev.specs import freeze_task
    from aidev.taskfile import read_task, write_task
    outcome = init_task(
        str(bound), None, title, REQUIREMENT_ID, "owner-x", "owner-x",
        req_items=None, validate_req_items=False)
    task_id = outcome["task_id"]
    if code_class is not None:
        path = task_path(bound, task_id)
        metadata, body = read_task(path)
        metadata["code_class"] = bool(code_class)
        write_task(path, metadata, body)
        git(bound, "add", "-A")
        git_commit(bound, f"Fixture {task_id} code_class={code_class}")
    card_path, contract_path, mapping_path = three_piece
    freeze_task(str(bound), task_id, None, str(card_path), str(contract_path),
                str(mapping_path), None, "owner-x", "owner-x", push=False)
    push_bound(bound)
    return task_id


def five_section_report(code=None):
    report_doc = {
        "implemented": "t24 fixture implementation",
        "executed": [{"command": ["python", "--version"], "output": "Python 3.11 fixture"}],
        "not_executed": [],
        "deviations": [],
        "collaboration_requests": [],
    }
    if code is not None:
        report_doc["code"] = dict(code)
    return report_doc


def make_implemented_task(bound, aidev, task_id, actor=IMPLEMENTER, code=None):
    """claim_authoritative + submit_authoritative 直通 Implemented；返回 submit 结果。

    code 非 None 时报告携第六段 code（非内置项目现行即接受；内置项目基线严格五段
    拒收——调用方按探针需要捕获）。"""
    from aidev.service import claim_authoritative, submit_authoritative
    claim_authoritative(str(bound), task_id, actor)
    with tempfile.TemporaryDirectory(prefix="t24-report-") as temporary:
        report_path = Path(temporary) / "report.json"
        report_path.write_text(json.dumps(five_section_report(code), ensure_ascii=False),
                               encoding="utf-8")
        outcome = submit_authoritative(str(bound), task_id, actor, str(report_path),
                                       [str(report_path)], on_behalf_of=actor)
    push_bound(bound)
    return outcome


def force_code_pin(bound, aidev, task_id, code, actor=IMPLEMENTER):
    """红态降级直造：内置任务 submit 携 code 被严格五段拒收时，直写 code_submission
    钉 + 补 task.submitted 事件（payload.report.code），使 verify/close 探针在基线
    也能执行到（拒绝对账基准缺失之外的后续断言路径）。"""
    from aidev.domain import event_path, make_event, task_path
    from aidev.gitrepo import commit_paths
    from aidev.jsonio import append_jsonl
    from aidev.service import stamp_events
    from aidev.taskfile import read_task, write_task
    path = task_path(bound, task_id)
    metadata, body = read_task(path)
    metadata["code_submission"] = dict(code)
    write_task(path, metadata, body)
    event = make_event("task.submitted", task_id, actor, actor, "In Progress", "Implemented",
                       payload={"report": {"code": dict(code)}, "evidence": []})
    events_file = event_path(bound)
    append_jsonl(events_file, stamp_events(str(bound), [event]))
    commit_paths(str(bound), [path.relative_to(bound), events_file.relative_to(bound)],
                 f"Fixture code pin {task_id}")
    push_bound(bound)


def submit_code_or_pin(bound, aidev, task_id, code, actor=IMPLEMENTER):
    """代码任务直通 Implemented：优先真 submit 携 code；基线拒收（内置严格五段）
    时降级五段 submit + force_code_pin 直造对账基准（红态下降级让 verify/close
    探针照样执行到）。返回 True=真 submit 接受。"""
    from aidev.domain import task_path
    from aidev.errors import PlatformError
    from aidev.service import claim_authoritative, submit_authoritative
    from aidev.taskfile import read_task
    metadata, _ = read_task(task_path(bound, task_id))
    if metadata.get("state") != "In Progress":
        claim_authoritative(str(bound), task_id, actor)
    with tempfile.TemporaryDirectory(prefix="t24-report-") as tmp:
        report_path = Path(tmp) / "report.json"
        report_path.write_text(json.dumps(five_section_report(code=code), ensure_ascii=False),
                               encoding="utf-8")
        try:
            submit_authoritative(str(bound), task_id, actor, str(report_path),
                                 [str(report_path)], on_behalf_of=actor)
            push_bound(bound)
            return True
        except PlatformError:
            pass
        report_path.write_text(json.dumps(five_section_report(), ensure_ascii=False),
                               encoding="utf-8")
        submit_authoritative(str(bound), task_id, actor, str(report_path),
                             [str(report_path)], on_behalf_of=actor)
    force_code_pin(bound, aidev, task_id, code, actor=actor)
    return False


FIXTURE_EVIDENCE_BYTES = b"case-fixture evidence log\n"


def verify_upload(client, bound, task_id, token, code=None, verifier=OPERATOR_USER,
                  confirmed_by="op-t24-b", repo=None):
    """上传式 verify 探针：results（携 code attest 段）+ evidence 字节。"""
    from aidev.domain import task_path
    from aidev.taskfile import read_task
    metadata, _ = read_task(task_path(bound, task_id))
    evidence = [{"filename": "case-fixture.log", "sha256": sha256_bytes(FIXTURE_EVIDENCE_BYTES)}]
    document = results_document(metadata, verifier, evidence, code=code)
    return post_verify(client, task_id, token, verifier, confirmed_by, results_doc=document,
                       evidence_files=[("case-fixture.log", FIXTURE_EVIDENCE_BYTES)], repo=repo)


def read_events(bound):
    from aidev.domain import event_path
    from aidev.jsonio import read_jsonl
    return read_jsonl(event_path(bound))


def event_types(bound, task_id=None):
    return [event.get("event_type") for event in read_events(bound)
            if task_id is None or event.get("task_id") == task_id]


def head_of(bound):
    return git(bound, "rev-parse", "HEAD").stdout.strip()


def reset_bound(bound, head):
    """探针间状态复位：git reset --hard 到探前 HEAD（task.md/events.jsonl/落账证据
    皆为跟踪文件，一并复原），一枚 Implemented 任务可服务多个「应拒」探针——
    红态下拒绝不生效（200 落账）时复位再走下一探针，省重复冻结编排（时长纪律）。"""
    git(bound, "reset", "--hard", head)


# ---------------------------------------------------------------------------
# 账号 / HTTP 探针
# ---------------------------------------------------------------------------

def make_operator(alias=OPERATOR_USER, password=OPERATOR_PASSWORD):
    from aidev import authn
    authn.create_user(alias, password)
    return alias


def login_token(client, user, password):
    response = client.post("/api/login", json={"user": user, "password": password})
    if response.status_code != 200:
        return None
    document = response.json()
    if not (isinstance(document, dict) and document.get("ok")):
        return None
    return (document.get("result") or {}).get("token")


def bearer(token):
    return {"Authorization": "Bearer " + token}


def post_verify(client, task_id, token, verifier, confirmed_by, results_doc=None,
                evidence_files=None, execute=False, manual_results_doc=None, repo=None):
    """verify HTTP 探针：results/manual_results 文档 + evidence 字节列表
    [(filename, bytes)] 走 multipart；无文件时走 JSON（空 files 会被 httpx 降级为
    表单编码、execute 标志丢失）；返回 (status, document|None)。"""
    data = {"verifier": verifier, "confirmed_by": confirmed_by,
            "execute": "true" if execute else "false", "push": "false"}
    if repo:
        data["repo"] = repo
    files = []
    if results_doc is not None:
        files.append(("results", ("results.json", json.dumps(results_doc).encode("utf-8"),
                                  "application/json")))
    if manual_results_doc is not None:
        files.append(("manual_results", ("manual-results.json",
                                         json.dumps(manual_results_doc).encode("utf-8"),
                                         "application/json")))
    for filename, blob in (evidence_files or []):
        files.append(("evidence", (filename, blob, "application/octet-stream")))
    if files:
        response = client.post(f"/api/tasks/{task_id}/verify", data=data, files=files,
                               headers=bearer(token))
    else:
        response = client.post(f"/api/tasks/{task_id}/verify", json=data, headers=bearer(token))
    try:
        return response.status_code, response.json()
    except ValueError:
        return response.status_code, None


def results_document(metadata, verifier, evidence_items, passed=True, code=None,
                     criterion_id="AC-01"):
    document = {
        "verifier": verifier,
        "spec_pin": metadata["spec_pin"],
        "results": [{"criterion_id": criterion_id, "passed": bool(passed),
                     "evidence": evidence_items}],
    }
    if code is not None:
        document["code"] = dict(code)
    return document


def error_code(document):
    if not isinstance(document, dict):
        return None
    return ((document.get("error") or {}).get("code"))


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


def run_cli(client_dir: Path, home: Path, base_url: str, arguments, timeout=45, extra_env=None):
    """以干净 HOME 运行客户端包内 CLI；返回 (exit_code, stdout+stderr 文本)。"""
    env = dict(os.environ)
    env["USERPROFILE"] = str(home)
    env["HOME"] = str(home)
    env["HOMEDRIVE"] = "C:"
    env["HOMEPATH"] = str(home)
    env["SIGNET_BASE_URL"] = base_url
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env.pop("SIGNET_STATE_REPO", None)
    for key, value in (extra_env or {}).items():
        if value is None:
            env.pop(key, None)
        else:
            env[key] = value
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
