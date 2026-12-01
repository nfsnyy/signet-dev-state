"""T32 公共夹具：平台仓定位、私有 HOME、绑定仓、账号/登录、任务推进、CLI 动词集、§2.4 stage 纪律。

起草纪律（对应验收卡 verify_notes / 三件套编写规范 §2.4）：
- 平台仓一律从 SIGNET_PLATFORM_REPO 定位（禁硬编码绝对路径）；
- 需要服务端数据目录隔离的案先把 USERPROFILE/HOME 指到临时 HOME（服务端数据
  目录随案即弃）；绑定仓 origin 挂 bare sink，编排真实写案级绑定仓；
- 终态 verdict：ok:true 必带 stage=assert；fixture 前置失败一律
  ok:false+stage=fixture；目标红=真实断言失败（ok:false+stage=assert）。
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

VERB_CACHE = {}

OPERATOR_USER = "op-t32"
OPERATOR_PASSWORD = "pw-t32-probe"
REQUIREMENT_ID = "remote-platform-usage"
AGENT_LABEL = "agent-t32"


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


def read_platform_text(relative):
    path = platform_root() / relative
    if not path.is_file():
        raise FileNotFoundError(f"平台仓文件不在场：{relative}")
    return path.read_text(encoding="utf-8")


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


def cli_run(argv, env_extra=None, timeout=60):
    """CLI 子进程（平台仓入口脚本）；返回 (rc, stdout, stderr)。"""
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    env.update(env_extra or {})
    result = subprocess.run(
        [sys.executable] + [str(platform_root() / argv[0])] + list(argv[1:]),
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=timeout, check=False, env=env)
    return result.returncode, result.stdout, result.stderr


def assert_tokens(text, present, absent, label, failures):
    """静态锚：present 逐条在场、absent 逐条缺席（bool 显式包裹，P1 教训）。"""
    for token in present:
        if not bool(token in text):
            failures.append(f"{label} 在场锚缺席：{token!r}")
    for token in absent:
        if bool(token in text):
            failures.append(f"{label} 缺席锚仍在：{token!r}")


def make_bound_repo(root: Path):
    """bare sink + 绑定克隆 + project.json + 需求正文 + hints.md + origin/push。"""
    sink = root / "sink.git"
    bound = root / "bound-state"
    subprocess.run(["git", "init", "--bare", "--initial-branch=main", str(sink)],
                   check=True, capture_output=True)
    subprocess.run(["git", "init", "--initial-branch=main", str(bound)],
                   check=True, capture_output=True)
    (bound / "project.json").write_text(
        json.dumps({"project_id": "project-t32-fixture", "name": "t32-fixture",
                    "owner": "owner-t32o"}) + "\n",
        encoding="utf-8")
    requirement_dir = bound / "requirements" / REQUIREMENT_ID
    requirement_dir.mkdir(parents=True)
    (requirement_dir / "requirement.md").write_text(
        "---\nrequirement_id: remote-platform-usage\ntitle: T32 fixture\nstatus: confirmed\n---\n\n"
        "## 判据条目\n\n- REQ-1：夹具需求正文行\n- REQ-8：夹具需求正文行\n",
        encoding="utf-8")
    (bound / "hints.md").write_text("# t32 夹具 hints\n\n- 夹具经验行\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(bound), "add", "-A"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(bound), "-c", "user.name=t32-fixture",
                    "-c", "user.email=t32@fixture.local", "commit", "-m", "init"],
                   check=True, capture_output=True)
    subprocess.run(["git", "-C", str(bound), "remote", "add", "origin", str(sink)],
                   check=True, capture_output=True)
    subprocess.run(["git", "-C", str(bound), "push", "-u", "origin", "main"],
                   check=True, capture_output=True)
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
    return (document.get("result") or {}).get("token")


def bearer(token):
    return {"Authorization": "Bearer " + token}


def make_task(bound: Path, aidev, title, state="Ready", lease=None):
    """经服务层 init_task 建任务并直写 state/lease；返回 task_id。"""
    from aidev.service import init_task
    outcome = init_task(
        str(bound), None, title, REQUIREMENT_ID, "owner-t32o", "owner-t32o",
        req_items=None, validate_req_items=False)
    task_id = outcome["task_id"]
    set_task_state(bound, task_id, state=state, lease=lease)
    return task_id


def set_task_state(bound: Path, task_id, state=None, lease="__keep__"):
    """直写任务 metadata（state/lease），夹具用；lease=None 清租约。"""
    from aidev.taskfile import read_task, write_task
    path = bound / "tasks" / task_id / "task.md"
    metadata, body = read_task(path)
    if state is not None:
        metadata["state"] = state
    if lease != "__keep__":
        metadata["lease"] = lease
    write_task(path, metadata, body)


def read_task_meta(bound: Path, task_id):
    from aidev.taskfile import read_task
    metadata, _body = read_task(bound / "tasks" / task_id / "task.md")
    return metadata


def write_task_meta(bound: Path, task_id, metadata):
    from aidev.taskfile import read_task, write_task
    _meta, body = read_task(bound / "tasks" / task_id / "task.md")
    write_task(bound / "tasks" / task_id / "task.md", metadata, body)


def land_workspace(bound: Path, task_id, workspace: Path):
    """把权威 task.md 投影落到客户端工作区（经典通道同机语义）。"""
    from aidev.taskfile import read_task, write_task
    metadata, body = read_task(bound / "tasks" / task_id / "task.md")
    (workspace / "outbox").mkdir(parents=True, exist_ok=True)
    write_task(workspace / "task.md", metadata, body)


def five_section_report():
    return {"implemented": "t32 fixture", "executed": [{"command": ["python", "--version"], "output": "3.11"}],
            "not_executed": [], "deviations": [], "collaboration_requests": []}
