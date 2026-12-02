"""T33 公共夹具：平台仓定位、私有 HOME、绑定仓/裸仓、账号/登录、项目注册与活动
项目切换、任务推进、CLI 动词集、§2.4 stage 纪律。

起草纪律（对应验收卡 verify_notes / 三件套编写规范 §2.4）：
- 平台仓一律从 SIGNET_PLATFORM_REPO 定位（禁硬编码绝对路径）；
- 需要服务端数据目录隔离的案先把 USERPROFILE/HOME 指到临时 HOME（服务端数据
  目录 ~/.signet 随案即弃——注册表 projects.json 与 clones/ 均落此处）；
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

OPERATOR_USER = "op-t33"
OPERATOR_PASSWORD = "pw-t33-probe"
REQUIREMENT_ID = "iteration-3-platform"
AGENT_LABEL = "agent-t33"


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


def git(args, cwd=None):
    result = subprocess.run(
        ["git"] + [str(item) for item in args],
        cwd=str(cwd) if cwd else None,
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=120, check=False)
    if result.returncode != 0:
        raise RuntimeError(f"git {args} 退出 {result.returncode}：{(result.stderr or result.stdout or '')[-300:]}")
    return result.stdout


def make_bare_repo(path):
    """裸仓（initial-branch=main，避免 HEAD 未指 main 连锁坑）。"""
    path = Path(path)
    git(["init", "--bare", "--initial-branch=main", str(path)])
    return path


def make_bound_repo(root: Path):
    """bare sink + 绑定克隆 + project.json + 需求正文 + hints.md + origin/push。"""
    sink = make_bare_repo(root / "sink.git")
    bound = root / "bound-state"
    git(["init", "--initial-branch=main", str(bound)])
    (bound / "project.json").write_text(
        json.dumps({"project_id": "project-t33-fixture", "name": "t33-fixture",
                    "owner": "owner-t33o"}) + "\n",
        encoding="utf-8")
    requirement_dir = bound / "requirements" / REQUIREMENT_ID
    requirement_dir.mkdir(parents=True)
    (requirement_dir / "requirement.md").write_text(
        "---\nrequirement_id: iteration-3-platform\ntitle: T33 fixture\nstatus: confirmed\n---\n\n"
        "## 判据条目\n\n- REQ-1：夹具需求正文行\n",
        encoding="utf-8")
    (bound / "hints.md").write_text("# t33 夹具 hints\n\n- 夹具经验行\n", encoding="utf-8")
    git(["-C", str(bound), "add", "-A"])
    git(["-C", str(bound), "-c", "user.name=t33-fixture",
         "-c", "user.email=t33@fixture.local", "commit", "-m", "init"])
    git(["-C", str(bound), "remote", "add", "origin", str(sink)])
    git(["-C", str(bound), "push", "-u", "origin", "main"])
    return bound


def make_legacy_repo(root: Path, name="legacy-state"):
    """老部署兼容夹具：本地 git 状态仓（project.json + 需求正文，无 origin）。"""
    repo = root / name
    git(["init", "--initial-branch=main", str(repo)])
    (repo / "project.json").write_text(
        json.dumps({"project_id": f"project-t33-{name}", "name": name,
                    "owner": "owner-t33o"}) + "\n",
        encoding="utf-8")
    requirement_dir = repo / "requirements" / REQUIREMENT_ID
    requirement_dir.mkdir(parents=True)
    (requirement_dir / "requirement.md").write_text(
        "---\nrequirement_id: iteration-3-platform\ntitle: T33 legacy fixture\nstatus: confirmed\n---\n\n"
        "## 判据条目\n\n- REQ-1：夹具需求正文行\n",
        encoding="utf-8")
    git(["-C", str(repo), "add", "-A"])
    git(["-C", str(repo), "-c", "user.name=t33-fixture",
         "-c", "user.email=t33@fixture.local", "commit", "-m", "init"])
    return repo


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


def register_project(client, headers, root: Path, name):
    """经 POST /api/projects 注册项目（state/code 裸仓 file URI），返回 project_id。"""
    state = make_bare_repo(root / f"{name}-state.git")
    code = make_bare_repo(root / f"{name}-code.git")
    response = client.post("/api/projects", json={
        "name": name,
        "state_repo": state.resolve().as_uri(),
        "code_repo": code.resolve().as_uri(),
    }, headers=headers)
    if not bool(response.status_code == 200 and response.json().get("ok") is True):
        raise RuntimeError(f"项目注册失败：{response.status_code} {response.text[:300]}")
    return response.json()["result"]["project"]["project_id"]


def switch_active(client, token, project_id):
    """经页面路由 POST /projects/{pid}/switch 切换活动项目（cookie 会话），返回响应。"""
    from aidev import authn
    client.cookies.set(authn.SESSION_COOKIE, token)
    try:
        return client.post(f"/projects/{project_id}/switch", follow_redirects=False)
    finally:
        client.cookies.clear()


def make_task(bound: Path, aidev, title, state="Ready", lease=None):
    """经服务层 init_task 建任务并直写 state/lease；返回 task_id。"""
    from aidev.service import init_task
    outcome = init_task(
        str(bound), None, title, REQUIREMENT_ID, "owner-t33o", "owner-t33o",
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
    return {"implemented": "t33 fixture", "executed": [{"command": ["python", "--version"], "output": "3.11"}],
            "not_executed": [], "deviations": [], "collaboration_requests": []}


# ---------------------------------------------------------------------------
# v2 增补（#81/#82/#83/#84 delta）：清除活动项目、页面会话读写、本地路径注册、
# git fetch 记录器、origin 断连/恢复、平台仓静态扫描。
# ---------------------------------------------------------------------------


def clear_active(client, token):
    """经页面路由 POST /projects/clear 清除活动项目（cookie 会话），返回响应。"""
    from aidev import authn
    client.cookies.set(authn.SESSION_COOKIE, token)
    try:
        return client.post("/projects/clear", follow_redirects=False)
    finally:
        client.cookies.clear()


def page_get(client, token, path):
    """cookie 会话 GET 页面（跟随重定向），返回响应。"""
    from aidev import authn
    client.cookies.set(authn.SESSION_COOKIE, token)
    try:
        return client.get(path)
    finally:
        client.cookies.clear()


def page_post(client, token, path):
    """cookie 会话 POST 页面路由（不跟随重定向），返回响应。"""
    from aidev import authn
    client.cookies.set(authn.SESSION_COOKIE, token)
    try:
        return client.post(path, follow_redirects=False)
    finally:
        client.cookies.clear()


def register_project_local(client, headers, root: Path, name):
    """本地路径形态注册（#84 前置：注册表单放开本地路径）——state/code 仓均传
    裸文件系统路径（非 file:// URI）。返回 (project_id 或 None, response)。"""
    state = make_bare_repo(root / f"{name}-state.git")
    code = make_bare_repo(root / f"{name}-code.git")
    response = client.post("/api/projects", json={
        "name": name,
        "state_repo": str(state),
        "code_repo": str(code),
    }, headers=headers)
    pid = None
    try:
        if response.status_code == 200 and response.json().get("ok") is True:
            pid = response.json()["result"]["project"]["project_id"]
    except ValueError:
        pid = None
    return pid, response


class GitFetchRecorder:
    """git fetch 调用记录器（in-proc 包装 aidev.projects.clones.run_git）：
    #81 读路径零网络的机器锚——读窗口内不得出现 fetch；写/显式同步窗口必须出现。
    用法：with GitFetchRecorder() as rec: mark = rec.mark(); ...请求...; rec.fetches(mark)。"""

    def __init__(self):
        import aidev.projects.clones as clones_module
        self._module = clones_module
        self._real = clones_module.run_git
        self.calls = []

    def __enter__(self):
        real = self._real
        calls = self.calls

        def recording(cwd, args, **kwargs):
            calls.append([str(item) for item in args])
            return real(cwd, args, **kwargs)

        self._module.run_git = recording
        return self

    def __exit__(self, *exc):
        self._module.run_git = self._real
        return False

    def mark(self):
        return len(self.calls)

    def fetches(self, since=0):
        return [call for call in self.calls[since:] if "fetch" in call]


def break_origin(clone):
    """把克隆 origin 指向不存在的本地路径（fetch 必败且快速失败，无网络等待），
    返回原 origin URL 供 restore_origin 恢复。"""
    clone = Path(clone)
    original = git(["-C", str(clone), "remote", "get-url", "origin"]).strip()
    git(["-C", str(clone), "remote", "set-url", "origin", str(clone) + "-nonexistent"])
    return original


def restore_origin(clone, url):
    git(["-C", str(Path(clone)), "remote", "set-url", "origin", url])


def commit_to_bare(origin, root: Path, name, filename="sync-probe.txt"):
    """向 origin（file:// URI 或本地路径均可）推一笔新提交（克隆→写文件→
    commit→push），制造"远端领先"，供显式同步动作的拉取断言。返回新提交 sha。"""
    work = Path(root) / f"{name}-work"
    git(["clone", str(origin), str(work)])
    (work / filename).write_text(f"{name} {time.time()}\n", encoding="utf-8")
    git(["-C", str(work), "add", "-A"])
    git(["-C", str(work), "-c", "user.name=t33-fixture",
         "-c", "user.email=t33@fixture.local", "commit", "-m", f"probe {name}"])
    git(["-C", str(work), "push", "origin", "main"])
    return git(["-C", str(work), "rev-parse", "HEAD"]).strip()


def scan_builtin_hits():
    """平台仓 builtin 字面扫描（AC-10 清零锚）：遍历 aidev/ 与 signet_client/
    全部 .py（排除 __pycache__），返回 {相对路径: 命中行数}（仅含命中文件）。"""
    hits = {}
    for package in ("aidev", "signet_client"):
        base = platform_root() / package
        for path in sorted(base.rglob("*.py")):
            if "__pycache__" in path.parts:
                continue
            count = 0
            try:
                for line in path.read_text(encoding="utf-8").splitlines():
                    if "builtin" in line:
                        count += 1
            except OSError:
                continue
            if count:
                hits[str(path.relative_to(platform_root())).replace("\\", "/")] = count
    return hits
