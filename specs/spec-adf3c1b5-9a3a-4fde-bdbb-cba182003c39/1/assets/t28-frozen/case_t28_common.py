"""T28 公共夹具：in-proc 薄客户端探针（私有 HOME + 绑定仓 + TestClient）。

起草纪律（对应验收卡 verify_notes / 三件套编写规范 §2.4）：
- case 进程先把 USERPROFILE/HOME/HOMEDRIVE/HOMEPATH 指到临时 HOME（服务端
  账号表/server-secret 与其隔离），状态仓用临时绑定仓（origin 挂 bare sink），
  平台仓一律从 SIGNET_PLATFORM_REPO 定位（禁硬编码绝对路径）。
- 终态 verdict：ok:true 必带 stage=assert；fixture 前置失败一律
  ok:false+stage=fixture；目标红=真实断言失败（ok:false+stage=assert），
  与 fixture 失败区分。
"""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REQUIREMENT_ID = "remote-platform-usage"
OPERATOR_USER = "op-t28"
OPERATOR_PASSWORD = "op-t28-pass"
HUMAN_B_USER = "op-t28b"
HUMAN_B_PASSWORD = "op-t28b-pass"
ORCH_AGENT_USER = "agent-t28a"
ORCH_SPEC_USER = "spec-t28b"
EXECUTOR_USER = "spec-t28exec"
FOREIGN_PROJECT = "project-t28-foreign"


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
    return git(repo, "-c", "user.name=t28-fixture", "-c", "user.email=t28@fixture.local",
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
        json.dumps({"project_id": "project-t28-fixture", "name": "t28-fixture", "owner": "owner-x"}) + "\n",
        encoding="utf-8")
    requirement_dir = bound / "requirements" / REQUIREMENT_ID
    requirement_dir.mkdir(parents=True)
    (requirement_dir / "requirement.md").write_text(
        "---\nrequirement_id: remote-platform-usage\ntitle: T28 fixture\nstatus: confirmed\n---\n\n"
        "## 判据条目\n\n- REQ-10：夹具需求正文行\n",
        encoding="utf-8")
    (bound / "hints.md").write_text("# t28 夹具 hints\n\n- 夹具经验行\n", encoding="utf-8")
    git(bound, "add", "-A")
    git_commit(bound, "init")
    git(bound, "remote", "add", "origin", str(sink))
    git(bound, "push", "-u", "origin", "main")
    return bound


def make_account(alias, password):
    from aidev import authn
    authn.create_user(alias, password)
    return alias


def make_operator():
    return make_account(OPERATOR_USER, OPERATOR_PASSWORD)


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


def make_task(bound: Path, aidev, title, state="Ready", lease=None):
    """经服务层 init_task 建任务并直写 state/lease；返回 task_id。"""
    from aidev.service import init_task
    outcome = init_task(
        str(bound), None, title, REQUIREMENT_ID, "owner-x", "owner-x",
        req_items=None, validate_req_items=False)
    task_id = outcome["task_id"]
    set_task_state(bound, task_id, state=state, lease=lease)
    return task_id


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


def task_metadata(bound: Path, task_id):
    from aidev.domain import task_path
    from aidev.taskfile import read_task
    return read_task(task_path(bound, task_id))[0]


def events_line_count(bound: Path, aidev):
    from aidev.domain import event_path
    path = event_path(bound)
    if not path.is_file():
        return 0
    return len([line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()])


def git_head(bound: Path):
    result = git(bound, "rev-parse", "HEAD")
    return (result.stdout or "").strip()


def claim_task(client, headers, task_id, body=None):
    return client.post(f"/api/tasks/{task_id}/claims", headers=headers,
                       json={} if body is None else body)


def last_events(bound: Path, aidev, task_id, limit=5):
    from aidev.domain import event_path
    path = event_path(bound)
    if not path.is_file():
        return []
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return [event for event in rows if event.get("task_id") == task_id][-limit:]


def five_segment_report():
    return {
        "implemented": "fixture 实现",
        "executed": [{"command": ["python", "--version"], "output": "fixture 运行输出"}],
        "not_executed": [],
        "deviations": [],
        "collaboration_requests": [],
    }
