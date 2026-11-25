"""case-client-behavior：REQ-1 不兼容提示（AC-03）与 REQ-2 客户端无 server-secret（AC-05）——规格目标红。

真实被测服务（8124+ 随机端口，私有 HOME + 临时绑定仓）+ 客户端 zip 子进程。
case 进程 HOME（含服务端 secret 用于签夹具 sigt）与 CLI 干净 HOME（绝无
server-secret）严格分离。argv 分部（fixtures 共享 case_t22_common.py）：
  bootstrap（AC-03）：匿名下载 zip→解压→SIGNET_BASE_URL 指向被测服务即能用
    （health 探针 exit 0）；遍历 signet_client/ 包内全部 .py 文件，确认恰有一个
    钉名模块级 API_VERSION 整数常量——改写该常量为 999 后 login 必须非零退出
    （钉 exit 4）且输出明确提示「不兼容」与「更新」；
  no-secret（AC-05）：干净 HOME（无 server-secret）下——
    1. handoff-inspect 合法 sigt → exit 0，result 含 v/task/actor/repo 且
       verified 为 false、note 含「未验签」（客户端只做解析展示，真实性由服务端判定）；
    2. handoff-inspect 格式坏令牌 → 非零退出且报 sigt.invalid；
    3. login → exit 0；
    4. claim --handoff 合法 sigt → exit 0 且工作区落地（task.md/.signet-token）；
    5. claim --handoff 伪造 sigt → 非零退出且报 auth.required，零副作用
       （任务 task.md 字节与事件行数不变）。

现行基线（e87a4801）两分部均红：/api/client/download 401 无法取包；且现行客户端
验签依赖本机 server-secret（auth.secret_missing 先行退出）。
"""

import hashlib
import io
import json
import os
import re
import sys
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path

_ROOT = Path(tempfile.mkdtemp(prefix="t22-bhv-"))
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
    ServerSession, make_bound_repo, make_ready_task, load_aidev, report,
    run_cli, PROJECT_ID,
)

API_VERSION_RE = re.compile(r"^API_VERSION\s*=\s*\d+", re.MULTILINE)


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


def fixture():
    aidev = load_aidev()
    from aidev import authn
    authn.create_user("agent-t22-bhv", "t22-bhv-password")
    bound = make_bound_repo(_ROOT)
    task_id = make_ready_task(bound, aidev, "t22-bhv-task")
    sigt = authn.mint_sigt(task_id, "agent-t22-bhv", PROJECT_ID)
    forged = sigt[:-1] + ("0" if sigt[-1] != "0" else "1")
    return aidev, bound, task_id, sigt, forged


def find_api_version_constant(client_dir: Path):
    """遍历 signet_client/ 包内全部 .py，返回 (relative_path, match) 列表（应恰一条）。"""
    found = []
    package_dir = client_dir / "signet_client"
    candidates = sorted(package_dir.rglob("*.py")) if package_dir.is_dir() else []
    for path in candidates:
        text = path.read_text(encoding="utf-8")
        for match in API_VERSION_RE.finditer(text):
            found.append((path, match))
    return found


def part_bootstrap():
    started = time.monotonic()
    failures = []
    aidev, bound, task_id, sigt, forged = fixture()
    session = ServerSession(bound, _HOME_CASE)
    try:
        payload = download_zip(session.base_url, failures, "bootstrap")
        client_dir = None
        if payload is not None:
            client_dir = unzip_to(payload, _ROOT / "client-bootstrap")
            code, output = run_cli(client_dir, _HOME_CLI, session.base_url, ["aidev-agent.py", "health"])
            if not bool(code == 0):
                failures.append(f"解压后配置 SIGNET_BASE_URL 应即可使用（health exit 0），实际 exit {code}: {output[:300]}")
            package_dir = client_dir / "signet_client"
            if not bool(package_dir.is_dir()):
                failures.append("zip 解压后缺 signet_client/ 客户端包目录")
            else:
                found = find_api_version_constant(client_dir)
                if not bool(len(found) == 1):
                    failures.append(
                        f"signet_client/ 包内应恰有一个模块级 API_VERSION 整数常量，实际 {len(found)} 个"
                        + ("" if not found else f"（{[str(p.relative_to(client_dir)) for p, _ in found]}）"))
                else:
                    target, match = found[0]
                    text = target.read_text(encoding="utf-8")
                    tampered = text[:match.start()] + "API_VERSION = 999" + text[match.end():]
                    target.write_text(tampered, encoding="utf-8", newline="\n")
                    code, output = run_cli(
                        client_dir, _HOME_CLI, session.base_url,
                        ["aidev-agent.py", "login", "--user", "agent-t22-bhv", "--password", "t22-bhv-password"])
                    combined = output
                    if not bool(code != 0):
                        failures.append(f"协议版本不兼容时 login 应非零退出，实际 exit 0: {combined[:300]}")
                    else:
                        if not bool(code == 4):
                            failures.append(f"协议版本不兼容时 login 退出码应钉 4，实际 {code}")
                        if not bool("不兼容" in combined):
                            failures.append(f"不兼容提示输出应含「不兼容」，实际: {combined[:300]}")
                        if not bool("更新" in combined):
                            failures.append(f"不兼容提示输出应含「更新」，实际: {combined[:300]}")
    finally:
        session.close()
    return report(True, failures, started)


def part_no_secret():
    started = time.monotonic()
    failures = []
    aidev, bound, task_id, sigt, forged = fixture()
    session = ServerSession(bound, _HOME_CASE)
    try:
        payload = download_zip(session.base_url, failures, "no-secret")
        if payload is None:
            return report(True, failures, started)
        client_dir = unzip_to(payload, _ROOT / "client-no-secret")

        code, output = run_cli(client_dir, _HOME_CLI, session.base_url, ["aidev-agent.py", "handoff-inspect", sigt])
        if not bool(code == 0):
            failures.append(f"干净 HOME（无 server-secret）handoff-inspect 合法 sigt 应 exit 0，实际 exit {code}: {output[:300]}")
        else:
            try:
                document = json.loads(output.strip().splitlines()[0])
            except (ValueError, IndexError):
                failures.append(f"handoff-inspect 输出不是 JSON: {output[:300]}")
                document = None
            if isinstance(document, dict):
                result = document.get("result")
                if not bool(document.get("ok") is True and isinstance(result, dict)):
                    failures.append(f"handoff-inspect 输出形态不符: {output[:300]}")
                else:
                    if not bool(result.get("task") == task_id):
                        failures.append(f"handoff-inspect result.task 应 {task_id}，实际 {result.get('task')!r}")
                    if not bool(result.get("verified") is False):
                        failures.append(f"handoff-inspect 客户端不得声称已验签（verified 应为 false），实际 {result.get('verified')!r}")
                    if not bool("未验签" in str(result.get("note", ""))):
                        failures.append(f"handoff-inspect 应明确标注「未验签」，实际 note={result.get('note')!r}")

        code, output = run_cli(client_dir, _HOME_CLI, session.base_url, ["aidev-agent.py", "handoff-inspect", "sigt-garbage-zz"])
        if not bool(code != 0 and "sigt.invalid" in output):
            failures.append(f"格式坏令牌 handoff-inspect 应非零并报 sigt.invalid，实际 exit {code}: {output[:300]}")

        code, output = run_cli(client_dir, _HOME_CLI, session.base_url,
                               ["aidev-agent.py", "login", "--user", "agent-t22-bhv", "--password", "t22-bhv-password"])
        if not bool(code == 0):
            failures.append(f"干净 HOME login 应 exit 0，实际 exit {code}: {output[:300]}")

        workspace = _ROOT / "ws-claim"
        code, output = run_cli(client_dir, _HOME_CLI, session.base_url,
                               ["aidev-agent.py", "claim", "--handoff", sigt, "--workspace", str(workspace),
                                "--on-behalf-of", "agent-t22-bhv"])
        if not bool(code == 0):
            failures.append(f"干净 HOME claim --handoff 合法 sigt 应 exit 0（服务端验签裁决），实际 exit {code}: {output[:300]}")
        else:
            if not bool((workspace / "task.md").is_file()):
                failures.append("claim 后工作区缺 task.md（任务包未落地）")
            if not bool((workspace / ".signet-token").is_file()):
                failures.append("claim 后工作区缺 .signet-token")

        from aidev.domain import event_path, task_path
        events_file = event_path(bound)
        events_before = events_file.read_text(encoding="utf-8").splitlines() if events_file.is_file() else []
        task_md_before = task_path(bound, task_id).read_bytes()
        code, output = run_cli(client_dir, _HOME_CLI, session.base_url,
                               ["aidev-agent.py", "claim", "--handoff", forged, "--workspace", str(_ROOT / "ws-forged"),
                                "--on-behalf-of", "agent-t22-bhv"])
        if not bool(code != 0 and "auth.required" in output):
            failures.append(f"伪造 sigt claim 应非零并报服务端 auth.required，实际 exit {code}: {output[:300]}")
        events_now = events_file.read_text(encoding="utf-8").splitlines() if events_file.is_file() else []
        if not bool(len(events_now) == len(events_before)):
            failures.append(f"伪造 sigt 被拒后事件数变化（{len(events_before)}→{len(events_now)}），非零副作用")
        if not bool(task_path(bound, task_id).read_bytes() == task_md_before):
            failures.append("伪造 sigt 被拒后任务 task.md 被改动，非零副作用")
    finally:
        session.close()
    return report(True, failures, started)


def main():
    part = sys.argv[1] if len(sys.argv) > 1 else "all"
    if part not in ("all", "bootstrap", "no-secret"):
        print(json.dumps({"ok": False, "failures": [f"未知分部: {part}"]}, ensure_ascii=False))
        return 1
    if part in ("all", "bootstrap"):
        outcome_b = part_bootstrap()
    else:
        outcome_b = 0
    if part in ("all", "no-secret"):
        outcome_n = part_no_secret()
    else:
        outcome_n = 0
    return 0 if (outcome_b == 0 and outcome_n == 0) else 1


if __name__ == "__main__":
    sys.exit(main())
