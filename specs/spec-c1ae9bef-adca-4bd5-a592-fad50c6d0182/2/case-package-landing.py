"""case-package-landing：REQ-3 任务包补齐自动落盘（AC-08）与跨 session 持久复用（AC-09）——规格目标红。

真实被测服务（8124+ 随机端口，私有 HOME + 临时绑定仓）+ 客户端 zip 子进程；
case 进程 HOME 与 CLI 干净 HOME（无 server-secret）严格分离。argv 分部：
  materials（AC-08）：claim --handoff 后工作区必须自动落盘——
    requirement.md（需求正文，含夹具判据条目行）；materials/norms/<文件名>
    覆盖任务包材料清单中全部 /api/norms/ 规范且逐字节 sha256 等于清单声明
    （清单条目须携 sha256 字段）；inbox/<message_id>.json 落盘任务包协作消息；
    进程内负控：monkeypatch signet_client.perform 返回被篡改字节，
    land_handoff_workspace 必须抛 ClientInputError(code=material.hash_mismatch)
    且不留半成品文件（材料下载复用客户端统一请求出口 perform）；
  reuse（AC-09）：同一工作区重 claim（租约续期）exit 0，本地新增文件
    （local-notes.txt 哨兵）不被清除，requirement.md 字节不变——跨 session
    持久化与增量复用；首 claim 自身在基线即红（客户端依赖 server-secret）。

现行基线（e87a4801）：两分部均红——客户端本地验签依赖 server-secret
（auth.secret_missing），需求正文/规范/协作消息不落盘，材料清单无 sha256。
"""

import hashlib
import io
import json
import os
import sys
import tempfile
import time
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

_ROOT = Path(tempfile.mkdtemp(prefix="t22-land-"))
_HOME_CASE = _ROOT / "home-case"
_HOME_CLI = _ROOT / "home-cli"
for directory in (_HOME_CASE, _HOME_CLI):
    directory.mkdir(parents=True)
os.environ["USERPROFILE"] = str(_HOME_CASE)
os.environ["HOME"] = str(_HOME_CASE)
os.environ["HOMEDRIVE"] = "C:"
os.environ["HOMEPATH"] = str(_HOME_CASE)

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t22_common import (  # noqa: E402
    ServerSession, http_json, make_bound_repo, make_ready_task, seed_collab_message,
    load_aidev, report, run_cli, PROJECT_ID, REQUIREMENT_ID,
)


def download_zip(base_url, failures, label):
    try:
        with urllib.request.urlopen(base_url + "/api/client/download", timeout=15) as response:
            payload = response.read()
    except urllib.error.HTTPError as error:
        failures.append(f"{label}：GET /api/client/download 应 200，实际 HTTP {error.code}（端点缺失或未公开）")
        return None
    except Exception as error:  # noqa: BLE001
        failures.append(f"{label}：下载客户端包失败 {type(error).__name__}: {error}")
        return None
    if not zipfile.is_zipfile(io.BytesIO(payload)):
        failures.append(f"{label}：下载体不是合法 zip")
        return None
    return payload


def unzip_to(payload, target: Path):
    target.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        archive.extractall(str(target))
    return target


def fixture(tag):
    aidev = load_aidev()
    from aidev import authn
    authn.create_user(f"agent-t22-land-{tag}", f"t22-land-{tag}-password")
    repo_root = _ROOT / f"repo-{tag}"
    repo_root.mkdir(parents=True, exist_ok=True)
    bound = make_bound_repo(repo_root)
    task_a = make_ready_task(bound, aidev, f"t22-land-task-a-{tag}")
    task_b = make_ready_task(bound, aidev, f"t22-land-task-b-{tag}")
    from aidev.domain import task_path
    staging = _ROOT / f"staging-{tag}"
    staging.mkdir(parents=True)
    (staging / "task.md").write_bytes(task_path(bound, task_b).read_bytes())
    (staging / "outbox-collab").mkdir()
    message_id = seed_collab_message(bound, aidev, task_b, task_a, staging)
    sigt = authn.mint_sigt(task_a, f"agent-t22-land-{tag}", PROJECT_ID)
    return aidev, bound, task_a, sigt, message_id, f"agent-t22-land-{tag}", f"t22-land-{tag}-password"


def login_and_claim(client_dir, base_url, user, password, sigt, workspace, failures, label):
    code, output = run_cli(client_dir, _HOME_CLI, base_url,
                           ["aidev-agent.py", "login", "--user", user, "--password", password])
    if not bool(code == 0):
        failures.append(f"{label}：login 应 exit 0，实际 exit {code}: {output[:300]}")
        return False
    code, output = run_cli(client_dir, _HOME_CLI, base_url,
                           ["aidev-agent.py", "claim", "--handoff", sigt, "--workspace", str(workspace),
                            "--on-behalf-of", user])
    if not bool(code == 0):
        failures.append(f"{label}：claim --handoff 应 exit 0，实际 exit {code}: {output[:300]}")
        return False
    return True


def part_materials():
    started = time.monotonic()
    failures = []
    aidev, bound, task_a, sigt, message_id, user, password = fixture("mat")
    session = ServerSession(bound, _HOME_CASE)
    try:
        payload = download_zip(session.base_url, failures, "materials")
        if payload is None:
            return report(True, failures, started)
        client_dir = unzip_to(payload, _ROOT / "client-mat")
        workspace = _ROOT / "ws-mat"
        if not login_and_claim(client_dir, session.base_url, user, password, sigt, workspace, failures, "materials"):
            return report(True, failures, started)

        requirement = workspace / "requirement.md"
        if not bool(requirement.is_file()):
            failures.append("claim 后工作区缺 requirement.md（需求正文未自动落盘）")
        elif not bool("REQ-1：夹具需求正文行" in requirement.read_text(encoding="utf-8")):
            failures.append("requirement.md 内容非需求正文（缺夹具判据条目行）")

        status, package = http_json(session.base_url, "GET", f"/api/tasks/{task_a}/package",
                                    headers={"Authorization": "sigt " + sigt})
        if not bool(status == 200 and isinstance(package, dict) and package.get("ok") is True):
            failures.append(f"任务包读面应 200 ok（核对待验清单），实际 HTTP {status}: {str(package)[:200]}")
            return report(True, failures, started)
        materials = (package.get("result") or {}).get("materials") or []
        norm_entries = [item for item in materials
                        if isinstance(item, dict) and str(item.get("via", "")).startswith("/api/norms/")]
        if not bool(norm_entries):
            failures.append("任务包材料清单缺 /api/norms/ 规范条目")
        for item in norm_entries:
            declared = item.get("sha256")
            if not bool(isinstance(declared, str) and declared):
                failures.append(f"规范材料条目缺 sha256 字段: {item!r}")
                continue
            filename = urllib.parse.unquote(str(item["via"]).rstrip("/").rsplit("/", 1)[-1])
            landed = workspace / "materials" / "norms" / filename
            if not bool(landed.is_file()):
                failures.append(f"规范未自动落盘: materials/norms/{filename}")
            else:
                actual = hashlib.sha256(landed.read_bytes()).hexdigest()
                if not bool(actual == declared):
                    failures.append(f"规范哈希不符 materials/norms/{filename}: 清单 {declared[:12]}… 实际 {actual[:12]}…")

        inbox_file = workspace / "inbox" / f"{message_id}.json"
        if not bool(inbox_file.is_file()):
            failures.append(f"任务包协作消息未落盘: inbox/{message_id}.json")
        else:
            try:
                message = json.loads(inbox_file.read_text(encoding="utf-8"))
            except ValueError:
                failures.append(f"inbox/{message_id}.json 不是合法 JSON")
                message = None
            if isinstance(message, dict) and not bool(message.get("to_task") == task_a):
                failures.append(f"inbox 消息 to_task 应 {task_a}，实际 {message.get('to_task')!r}")

        # 进程内负控：篡改规范字节 → 客户端必须拒绝并报 material.hash_mismatch
        os.environ["SIGNET_BASE_URL"] = "http://127.0.0.1:9"
        import signet_client
        good = hashlib.sha256(b"authentic norm bytes").hexdigest()
        package_doc = {
            "metadata": {"task_id": task_a},
            "task_md": "# t22\n",
            "workspace_files": {},
            "assets": [],
            "materials": [{"name": "三件套编写规范", "via": "/api/norms/" + urllib.parse.quote("三件套编写规范.md"),
                           "sha256": good}],
            "inbox": [],
        }

        def tampered_perform(method, url, fields=None, files=None, role=None, token=None, sigt=None, raw=False):
            return (200, b"tampered bytes") if raw else (200, {"ok": True})

        original = signet_client.perform
        signet_client.perform = tampered_perform
        try:
            try:
                signet_client.land_handoff_workspace(str(_ROOT / "ws-negative"), sigt, package_doc)
            except signet_client.ClientInputError as error:
                if not bool(getattr(error, "code", None) == "material.hash_mismatch"):
                    failures.append(f"材料哈希不符应报 material.hash_mismatch，实际 {getattr(error, 'code', None)!r}")
                if (_ROOT / "ws-negative" / "materials" / "norms").is_dir() and \
                        list((_ROOT / "ws-negative" / "materials" / "norms").iterdir()):
                    failures.append("哈希拒绝后留下半成品规范文件")
            except Exception as error:  # noqa: BLE001
                failures.append(f"材料哈希不符应抛 ClientInputError，实际 {type(error).__name__}: {error}")
            else:
                failures.append("材料哈希被篡改时客户端未拒绝（material.hash_mismatch 未触发）")
        finally:
            signet_client.perform = original
    finally:
        session.close()
    return report(True, failures, started)


def part_reuse():
    started = time.monotonic()
    failures = []
    aidev, bound, task_a, sigt, message_id, user, password = fixture("reuse")
    session = ServerSession(bound, _HOME_CASE)
    try:
        payload = download_zip(session.base_url, failures, "reuse")
        if payload is None:
            return report(True, failures, started)
        client_dir = unzip_to(payload, _ROOT / "client-reuse")
        workspace = _ROOT / "ws-reuse"
        if not login_and_claim(client_dir, session.base_url, user, password, sigt, workspace, failures, "reuse"):
            return report(True, failures, started)

        sentinel = workspace / "local-notes.txt"
        sentinel.write_text("session-local content，must survive re-claim\n", encoding="utf-8")
        requirement_before = (workspace / "requirement.md").read_bytes() if (workspace / "requirement.md").is_file() else None

        code, output = run_cli(client_dir, _HOME_CLI, session.base_url,
                               ["aidev-agent.py", "claim", "--handoff", sigt, "--workspace", str(workspace),
                                "--on-behalf-of", user])
        if not bool(code == 0):
            failures.append(f"同一工作区重 claim（续期）应 exit 0，实际 exit {code}: {output[:300]}")
        else:
            if not bool(sentinel.is_file()):
                failures.append("重 claim 清除了工作区本地文件（local-notes.txt 丢失），跨 session 持久化被破坏")
            if requirement_before is None:
                failures.append("首 claim 后缺 requirement.md（需求正文未自动落盘）")
            elif not bool((workspace / "requirement.md").read_bytes() == requirement_before):
                failures.append("重 claim 改写了 requirement.md 字节，增量复用被破坏")
    finally:
        session.close()
    return report(True, failures, started)


def main():
    part = sys.argv[1] if len(sys.argv) > 1 else "all"
    if part not in ("all", "materials", "reuse"):
        print(json.dumps({"ok": False, "failures": [f"未知分部: {part}"]}, ensure_ascii=False))
        return 1
    outcomes = []
    if part in ("all", "materials"):
        outcomes.append(part_materials())
    if part in ("all", "reuse"):
        outcomes.append(part_reuse())
    return 0 if all(code == 0 for code in outcomes) else 1


if __name__ == "__main__":
    sys.exit(main())
