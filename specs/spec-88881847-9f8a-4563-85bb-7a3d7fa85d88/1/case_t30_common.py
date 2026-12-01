"""T30 公共夹具：in-proc 世界搭建（私有 HOME + 绑定仓 + 冻结任务 + 事件直造）。

起草纪律（对应验收卡 verify_notes / 三件套编写规范 §2.4）：
- case 进程先把 USERPROFILE/HOME/HOMEDRIVE/HOMEPATH 指到临时 HOME（服务端
  账号表/server-secret 与其隔离），状态仓用临时绑定仓（origin 挂 bare sink），
  平台仓一律从 SIGNET_PLATFORM_REPO 定位（禁硬编码绝对路径）。
- 终态 verdict：ok:true 必带 stage=assert；fixture 前置失败一律
  ok:false+stage=fixture；目标红=真实断言失败（ok:false+stage=assert），
  与 fixture 失败区分。
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REQUIREMENT_ID = "remote-platform-usage"
OWNER = "owner-t30o"
EXECUTOR = "executor-t30e"
REVIEWER = "reviewer-t30r"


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


def git(repo, *args, check=True):
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True,
        encoding="utf-8", errors="replace", check=check)


def git_commit(repo, message):
    return git(repo, "-c", "user.name=t30-fixture", "-c", "user.email=t30@fixture.local",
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
        json.dumps({"project_id": "project-t30-fixture", "name": "t30-fixture", "owner": OWNER}) + "\n",
        encoding="utf-8")
    requirement_dir = bound / "requirements" / REQUIREMENT_ID
    requirement_dir.mkdir(parents=True)
    (requirement_dir / "requirement.md").write_text(
        "---\nrequirement_id: remote-platform-usage\ntitle: T30 fixture\nstatus: confirmed\n---\n\n"
        "## 判据条目\n\n- REQ-10：夹具需求正文行\n",
        encoding="utf-8")
    (bound / "hints.md").write_text("# t30 夹具 hints\n\n- 夹具经验行\n", encoding="utf-8")
    git(bound, "add", "-A")
    git_commit(bound, "init")
    git(bound, "remote", "add", "origin", str(sink))
    git(bound, "push", "-u", "origin", "main")
    return bound


def make_account(alias, password):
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


def bearer(token):
    return {"Authorization": "Bearer " + token}


def sigt_headers(token):
    return {"Authorization": "sigt " + token}


def write_three_piece(directory: Path, criterion_id="AC-01"):
    """最小可冻结三件套（单 AC 单案），返回 (card, contract, mapping) 路径。"""
    directory.mkdir(parents=True, exist_ok=True)
    probe_name = "fixture-probe.py"
    probe = ("import json\nprint(json.dumps({\"ok\": True, \"stage\": \"assert\"}))\n")
    (directory / probe_name).write_text(probe, encoding="utf-8", newline="\n")
    card = {
        "card_id": "t30-fixture-card",
        "title": "t30 fixture card",
        "verify_notes": "fixture 字面环境：净室三件套。",
        "criteria": [
            {"criterion_id": criterion_id, "strength": "must", "reqs": ["REQ-10"],
             "text": f"fixture {criterion_id}"},
        ],
    }
    contract = {
        "contract_id": "t30-fixture-contract",
        "contract_type": "target",
        "operation_set": None,
        "interfaces": None,
        "environment": {
            "runner": "python",
            "allowed_env": ["PATH", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR",
                            "USERPROFILE", "HOMEDRIVE", "HOMEPATH", "TEMP", "TMP",
                            "PYTHONUTF8"],
            "dependency_files": [],
            "endpoints": {},
        },
        "assets": {probe_name: hashlib.sha256((directory / probe_name).read_bytes()).hexdigest()},
        "cases": [{
            "case_id": "fixture-probe",
            "title": "fixture probe",
            "command": ["python", probe_name],
            "fixtures": [probe_name],
            "expect": {"exit_code": 0, "stdout_contains": "\"ok\": true"},
        }],
    }
    mapping = {"mapping_id": "t30-fixture-mapping",
               "rows": [{"criterion_id": criterion_id, "manual": False,
                         "case_ids": ["fixture-probe"]}]}
    card_path = directory / "acceptance-card.json"
    contract_path = directory / "contract.json"
    mapping_path = directory / "mapping.json"
    card_path.write_text(json.dumps(card, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    contract_path.write_text(json.dumps(contract, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    mapping_path.write_text(json.dumps(mapping, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return card_path, contract_path, mapping_path


def make_frozen_task(bound: Path, aidev, root: Path, label):
    """init_task → freeze_task（真实冻结，spec_pin 入账）；返回 task_id。"""
    from aidev.service import init_task
    from aidev.specs import freeze_task
    outcome = init_task(
        str(bound), None, f"t30-fixture-{label}", REQUIREMENT_ID, OWNER, OWNER,
        req_items=None, validate_req_items=False)
    task_id = outcome["task_id"]
    three_piece = write_three_piece(root / f"three-piece-{label}")
    freeze_task(str(bound), task_id, None, str(three_piece[0]), str(three_piece[1]),
                str(three_piece[2]), None, OWNER, OWNER, push=False)
    return task_id


def task_metadata(bound: Path, task_id):
    from aidev.domain import task_path
    from aidev.taskfile import read_task
    return read_task(task_path(bound, task_id))[0]


def set_task_state(bound: Path, task_id, state=None, lease="__keep__"):
    """直写任务 metadata（state/lease），夹具用；lease=None 清租约。"""
    from aidev.domain import task_path
    from aidev.taskfile import read_task, write_task
    path = task_path(bound, task_id)
    metadata, body = read_task(path)
    if state is not None:
        metadata["state"] = state
    if lease != "__keep__":
        metadata["lease"] = lease
    write_task(path, metadata, body)
    git(bound, "add", "-A")
    if (git(bound, "status", "--porcelain").stdout or "").strip():
        git_commit(bound, f"Fixture {task_id}")
    return metadata


def append_event(bound: Path, aidev, event):
    """夹具直造事件并落提交（用于 obo 缺失等基线无法经动词达成的形貌）。"""
    from aidev.domain import event_path
    from aidev.gitrepo import commit_paths
    from aidev.jsonio import append_jsonl
    from aidev.service import stamp_events
    events_file = event_path(bound)
    append_jsonl(events_file, stamp_events(str(bound), [event]))
    commit_paths(str(bound), [events_file.relative_to(bound)], "Fixture event")


def last_events(bound: Path, task_id, limit=10):
    from aidev.domain import event_path
    path = event_path(bound)
    if not path.is_file():
        return []
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return [event for event in rows if event.get("task_id") == task_id][-limit:]


def implementer_via_service(bound: Path, task_id):
    """现行实现者判定（aidev.lifecycle.latest_claim_implementer 直读）。"""
    from aidev.lifecycle import latest_claim_implementer
    return latest_claim_implementer(str(bound), task_id)


def results_document(metadata, verifier, criterion_id="AC-01"):
    return {
        "verifier": verifier,
        "spec_pin": metadata["spec_pin"],
        "results": [{"criterion_id": criterion_id, "passed": True,
                     "evidence": [{"path": "verification.log", "sha256": "x" * 64}]}],
    }


def write_results_file(root: Path, label, document):
    path = root / f"results-{label}.json"
    path.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8", newline="\n")
    return path


def post_verify(client, task_id, token, verifier, confirmed_by, results_doc,
                evidence_files=None):
    """verify HTTP 探针（multipart：results 文档 + evidence 字节）。"""
    data = {"verifier": verifier, "confirmed_by": confirmed_by, "execute": "false", "push": "false"}
    files = [("results", ("results.json", json.dumps(results_doc).encode("utf-8"),
                          "application/json"))]
    for filename, blob in (evidence_files or []):
        files.append(("evidence", (filename, blob, "application/octet-stream")))
    response = client.post(f"/api/tasks/{task_id}/verify", data=data, files=files,
                           headers=bearer(token))
    try:
        return response.status_code, response.json()
    except ValueError:
        return response.status_code, None


def claim_task(client, headers, task_id, body=None):
    return client.post(f"/api/tasks/{task_id}/claims", headers=headers,
                       json={} if body is None else body)


def submit_five_segment():
    return {
        "implemented": "t30 fixture implementation",
        "executed": [{"command": ["python", "--version"], "output": "Python 3.11 fixture"}],
        "not_executed": [],
        "deviations": [],
        "collaboration_requests": [],
    }
