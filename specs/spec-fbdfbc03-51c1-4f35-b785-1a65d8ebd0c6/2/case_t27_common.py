"""T27 公共夹具：in-proc 薄客户端探针（私有 HOME + 绑定仓 + TestClient）与 T18 复活 runner。

起草纪律（对应验收卡 verify_notes）：
- in-proc 探针：case 进程先把 USERPROFILE/HOME/HOMEDRIVE/HOMEPATH 指到临时 HOME
  （服务端账号表 server-secret 与其隔离），状态仓用临时绑定仓（origin 挂 bare sink），
  平台仓一律从 SIGNET_PLATFORM_REPO 定位（禁止硬编码绝对路径）。
- 复活 runner：打活体服务（SIGNET_BASE_URL），不 re-home；编排账号 t18-orch 由验收人
  事先建立（与 T18 验收同口径，验收后 disable）；每案隔离 USERPROFILE 临时目录；
  逐案解析末行 JSON verdict——ok:true 带 stage 标记（fixture 等）一律假绿剔除，
  ok:true 无 stage 归一 assert；runner 终态 ok:true 必带 stage=assert，
  fixture 前置失败呈 ok:false+stage=fixture（本案 §2.4 锚）。
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

REQUIREMENT_ID = "remote-platform-usage"
OPERATOR_USER = "op-t27"
OPERATOR_PASSWORD = "op-t27-pass"

T18_ORCH_USER = "t18-orch"
T18_ORCH_PASSWORD = "t18-orch-pass-123"
T18_SPEC_DIR = Path("specs") / "spec-d2f55adc-278e-47b7-8af7-6a2528941f4e" / "2"

# 复活清单（静态 16 案；起草轮逐案勘察：夹具经 Flow.create_task 取
# package.metadata.spec_pin，取不到即 emit(stage="fixture") 空跑）。
# case_id → (脚本文件名, argv 附加)。
REVIVAL_CASE_SCRIPT = {
    "case-submit-report": ("case-submit-report.py", []),
    "case-submit-shape-a": ("case-submit-shape.py", ["a"]),
    "case-submit-shape-b": ("case-submit-shape.py", ["b"]),
    "case-submit-shape-c": ("case-submit-shape.py", ["c"]),
    "case-submit-remote-objects": ("case-submit-remote.py", ["objects"]),
    "case-submit-source-pin": ("case-submit-remote.py", ["pin"]),
    "case-verify-worktree": ("case-verify-worktree.py", []),
    "case-verify-pin-positive": ("case-verify-pin.py", ["positive"]),
    "case-verify-pin-tamper": ("case-verify-pin.py", ["tamper"]),
    "case-code-credentials": ("case-code-credentials.py", []),
    "case-main-advanced-reject": ("case-main-advanced-reject.py", []),
    "case-main-advanced-reverify": ("case-main-advanced-reverify.py", []),
    "case-merge-conflict": ("case-merge-conflict.py", []),
    "case-close-ship": ("case-close-ship.py", []),
    "case-close-retry": ("case-close-retry.py", []),
    "case-close-recovery": ("case-close-recovery.py", []),
}
REVIVAL_PARTS = {
    "submit": ["case-submit-report", "case-submit-shape-a", "case-submit-shape-b"],
    "submit-remote": ["case-submit-shape-c", "case-submit-remote-objects", "case-submit-source-pin"],
    "verify": ["case-verify-worktree", "case-verify-pin-positive", "case-verify-pin-tamper"],
    "advanced": ["case-code-credentials", "case-main-advanced-reject", "case-main-advanced-reverify"],
    "close": ["case-merge-conflict", "case-close-ship", "case-close-retry", "case-close-recovery"],
}


def rehome_private_home(prefix):
    """case 进程私有 HOME（服务端数据目录隔离）；须在 load_aidev 之前调用。"""
    home = Path(tempfile.mkdtemp(prefix=prefix))
    os.environ["USERPROFILE"] = str(home)
    os.environ["HOME"] = str(home)
    os.environ["HOMEDRIVE"] = "C:"
    os.environ["HOMEPATH"] = str(home)
    return home


def platform_root():
    return Path(os.environ["SIGNET_PLATFORM_REPO"])


def load_aidev():
    root = str(platform_root())
    if root not in sys.path:
        sys.path.insert(0, root)
    import aidev
    return aidev


def report(ok_value, failures, started, **extra):
    payload = {"ok": bool(ok_value and not failures), "failures": list(failures), **extra,
               "elapsed_seconds": round(time.monotonic() - started, 1)}
    print(json.dumps(payload, ensure_ascii=False))
    return 0 if payload["ok"] else 1


def git(repo, *args, check=True):
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True,
        encoding="utf-8", errors="replace", check=check)


def git_commit(repo, message):
    return git(repo, "-c", "user.name=t27-fixture", "-c", "user.email=t27@fixture.local",
               "commit", "-m", message)


def make_bound_repo(root: Path):
    """bare sink + 绑定克隆 + project.json + 需求正文 + hints.md + origin/push。"""
    sink = root / "sink.git"
    bound = root / "bound-state"
    subprocess.run(["git", "init", "--bare", "--initial-branch=main", str(sink)],
                   check=True, capture_output=True)
    subprocess.run(["git", "init", "--initial-branch=main", str(bound)],
                   check=True, capture_output=True)
    (bound / "project.json").write_text(
        json.dumps({"project_id": "project-t27-fixture", "name": "t27-fixture", "owner": "owner-x"}) + "\n",
        encoding="utf-8")
    requirement_dir = bound / "requirements" / REQUIREMENT_ID
    requirement_dir.mkdir(parents=True)
    (requirement_dir / "requirement.md").write_text(
        "---\nrequirement_id: remote-platform-usage\ntitle: T27 fixture\nstatus: confirmed\n---\n\n"
        "## 判据条目\n\n- REQ-3：夹具需求正文行\n- REQ-6：夹具需求正文行\n- REQ-7：夹具需求正文行\n",
        encoding="utf-8")
    (bound / "hints.md").write_text("# t27 夹具 hints\n\n- 夹具经验行\n", encoding="utf-8")
    git(bound, "add", "-A")
    git_commit(bound, "init")
    git(bound, "remote", "add", "origin", str(sink))
    git(bound, "push", "-u", "origin", "main")
    return bound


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
    result = document.get("result") or {}
    return result.get("token")


def _canonical_bytes(document):
    return (json.dumps(document, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")


def make_pinned_task(bound: Path, aidev, title, code_class=None, state="Ready"):
    """经服务层 init_task 建任务 + 写入钉扎三件套 + 置 state；返回 (task_id, spec_pin)。"""
    from aidev.domain import task_path
    from aidev.taskfile import read_task, write_task
    from aidev.service import init_task
    outcome = init_task(
        str(bound), None, title, REQUIREMENT_ID, "owner-x", "owner-x",
        req_items=None, validate_req_items=False)
    task_id = outcome["task_id"]
    spec_id = "spec-t27fixture-" + task_id.rsplit("-", 1)[-1][:8]
    card = {"card_id": "t27-fixture-card", "title": "fixture", "verify_notes": "fixture",
            "criteria": [{"criterion_id": "AC-F1", "strength": "must", "reqs": [], "text": "fixture"}]}
    contract = {"contract_id": "t27-fixture-contract", "contract_type": "target", "operation_set": None,
                "interfaces": None,
                "environment": {"runner": "python", "allowed_env": ["PATH"], "dependency_files": [],
                                "endpoints": {}, "setup_command": None},
                "assets": {},
                "cases": [{"case_id": "case-fixture", "title": "fixture",
                           "command": ["python", "--version"], "fixtures": [],
                           "expect": {"exit_code": 0}}]}
    mapping = {"mapping_id": "t27-fixture-mapping",
               "rows": [{"criterion_id": "AC-F1", "manual": False, "reqs": [],
                         "case_ids": ["case-fixture"]}]}
    documents = {"acceptance-card.json": card, "contract.json": contract, "mapping.json": mapping}
    spec_dir = bound / "specs" / spec_id / "1"
    spec_dir.mkdir(parents=True)
    hashes = {}
    for filename, document in documents.items():
        raw = _canonical_bytes(document)
        (spec_dir / filename).write_bytes(raw)
        hashes[filename] = hashlib.sha256(raw).hexdigest()
    spec_pin = {
        "spec_id": spec_id,
        "acceptance_card": {"version": "1", "sha256": hashes["acceptance-card.json"]},
        "contract": {"version": "1", "sha256": hashes["contract.json"]},
        "mapping": {"version": "1", "sha256": hashes["mapping.json"]},
    }
    path = task_path(bound, task_id)
    metadata, body = read_task(path)
    metadata["spec_id"] = spec_id
    metadata["spec_pin"] = spec_pin
    if code_class is not None:
        metadata["code_class"] = bool(code_class)
    metadata["state"] = state
    write_task(path, metadata, body)
    git(bound, "add", "-A")
    git_commit(bound, f"Fixture {task_id} {state}")
    return task_id, spec_pin


def verify_results_document(verifier, spec_pin):
    return {"verifier": verifier, "spec_pin": spec_pin,
            "results": [{"criterion_id": "AC-F1", "passed": True,
                         "evidence": [{"path": "fixture.log", "sha256": "0" * 64}]}]}


def five_segment_report():
    return {
        "implemented": "fixture 实现",
        "executed": [{"command": ["python", "--version"], "output": "fixture 运行输出"}],
        "not_executed": [],
        "deviations": [],
        "collaboration_requests": [],
    }


# ---------------------------------------------------------------------------
# T18 复活 runner（打活体服务；编排账号由验收人事先建立，与 T18 验收同口径）
# ---------------------------------------------------------------------------

def _base_url():
    return os.environ["SIGNET_BASE_URL"].rstrip("/")


def _http_json(method, path, payload=None, timeout=30):
    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(_base_url() + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=timeout) as response:
            return response.status, json.loads(response.read().decode("utf-8", errors="replace"))
    except urllib.error.HTTPError as error:
        raw = error.read().decode("utf-8", errors="replace")
        try:
            return error.code, json.loads(raw)
        except ValueError:
            return error.code, {"unparsed": raw[:300]}
    except (urllib.error.URLError, ValueError, OSError) as error:
        return -1, {"unreachable": str(error)[:300]}


def orch_account_ready():
    """编排账号 t18-orch 登录探针（预置责任=验收人，见 verify_notes）。"""
    status, body = _http_json("POST", "/api/login",
                              {"user": T18_ORCH_USER, "password": T18_ORCH_PASSWORD})
    return bool(status == 200 and isinstance(body, dict) and body.get("ok") is True)


def ensure_t18_assets(shared_dir: Path):
    """从状态仓克隆原样复制 T18 v2 冻结 Python 资产（字节不改），返回脚本清单。"""
    source = Path(os.environ["SIGNET_STATE_REPO"]) / T18_SPEC_DIR
    copied = []
    for script in sorted(source.glob("*.py")):
        target = shared_dir / script.name
        target.write_bytes(script.read_bytes())
        copied.append(script.name)
    needed = {script for script, _ in REVIVAL_CASE_SCRIPT.values()}
    missing = sorted(needed - set(copied))
    return copied, missing


def _parse_verdict(stdout):
    """末行非空 JSON 即终态 verdict；不可解析返回 None。"""
    for line in reversed(stdout.splitlines()):
        stripped = line.strip()
        if not stripped:
            continue
        try:
            document = json.loads(stripped)
        except ValueError:
            return None
        return document if isinstance(document, dict) else None
    return None


def _classify(case_id, rc, verdict, stderr_tail):
    """stage 归一：ok:true 无 stage → assert；ok:true 带 stage（非 assert）→ fake_green；
    ok:false → stage=fixture（夹具前置）或 assert（真实断言失败）。"""
    entry = {"case": case_id, "rc": rc}
    if verdict is None:
        entry.update(status="fixture_bail", reason="终态 verdict 缺失/不可解析",
                     stderr=stderr_tail)
        return "fixture_bail", entry
    ok = verdict.get("ok")
    stage = verdict.get("stage")
    if ok is True and stage in (None, "assert"):
        entry.update(status="assert_pass", verdict_ok=True, verdict_stage="assert")
        return "pass", entry
    if ok is True:
        entry.update(status="fake_green", reason=f"ok:true 带 stage={stage!r}，假绿剔除",
                     verdict=verdict)
        return "fake_green", entry
    normalized_stage = stage if stage in ("fixture", "assert") else (
        "fixture" if stage else "assert")
    entry.update(status=f"{normalized_stage}_fail", verdict=verdict)
    return "fail", entry


def run_revived_case(shared_dir: Path, case_id):
    """单案：隔离 USERPROFILE 子进程执行 + 末行 verdict 解析。返回 (outcome, entry)。"""
    script, extra = REVIVAL_CASE_SCRIPT[case_id]
    home = Path(tempfile.mkdtemp(prefix="t27-case-home-"))
    env = dict(os.environ)
    env["USERPROFILE"] = str(home)
    env["HOME"] = str(home)
    env["HOMEDRIVE"] = "C:"
    env["HOMEPATH"] = str(home)
    env["PYTHONUTF8"] = "1"
    try:
        result = subprocess.run(
            [sys.executable, script, *extra], cwd=str(shared_dir), env=env,
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=int(os.environ.get("SIGNET_CASE_TIMEOUT", "180")))
        verdict = _parse_verdict(result.stdout)
        return _classify(case_id, result.returncode, verdict, (result.stderr or "")[-300:])
    except subprocess.TimeoutExpired as error:
        return "fail", {"case": case_id, "rc": -1, "status": "fixture_fail",
                        "reason": f"子进程超时：{error}"}
    finally:
        import shutil
        shutil.rmtree(home, ignore_errors=True)


def run_revival_part(part):
    """复活五部通用入口：assets 直取 + 账号探针 + 逐案重跑 + 终态归一呈报。"""
    started = time.monotonic()
    failures = []
    shared_dir = Path.cwd()
    copied, missing = ensure_t18_assets(shared_dir)
    if missing:
        return report(False, [f"T18 v2 冻结资产缺失：{missing}（状态仓克隆不完整）"],
                      started, stage="fixture", part=part, copied_assets=copied)
    if not orch_account_ready():
        return report(False, ["编排账号 t18-orch 未预置或口令不符（验收前置，验收人建立）"],
                      started, stage="fixture", part=part)
    revived = []
    worst = "assert"
    for case_id in REVIVAL_PARTS[part]:
        outcome, entry = run_revived_case(shared_dir, case_id)
        revived.append({"case": case_id, "status": entry["status"]})
        # 中间行不得出现 "ok": true 字样（expect 按 stdout_contains 对账末行）。
        print(json.dumps({"case": entry["case"], "rc": entry["rc"], "status": entry["status"]},
                         ensure_ascii=False))
        if outcome == "pass":
            continue
        if outcome == "fake_green":
            worst = "fixture"
            failures.append(f"{case_id}：{entry['reason']}")
        elif outcome == "fixture_bail":
            worst = "fixture"
            failures.append(f"{case_id}：夹具前置失败（{entry.get('reason', '')}；"
                            f"stage=fixture 型假绿不入账）")
        else:
            stage = entry.get("status", "assert_fail")
            if stage == "fixture_fail":
                worst = "fixture"
            detail = json.dumps(entry.get("verdict", entry), ensure_ascii=False)[:400]
            failures.append(f"{case_id}：{entry['status']} {detail}")
    ok = not failures
    return report(ok, failures, started,
                  **{"stage": "assert" if ok else worst,
                     "part": part, "revived_cases": [item["case"] for item in revived]})
