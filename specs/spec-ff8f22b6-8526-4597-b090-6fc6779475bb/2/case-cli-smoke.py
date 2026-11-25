"""case-cli-smoke：AC-03 CLI 行为兼容冒烟——动词面/退出码/JSON 透传形态
（must，现行即绿；客户端模块化前后必须以同一钉名结果全绿）。

隔离纪律：子进程 USERPROFILE/HOME 指向私有临时目录——login 探针不触碰真实
client.json，handoff-inspect/status 探针不读取真实令牌；错误口令探针不产生
任何写面副作用。

探针全集（子进程直跑三个入口脚本，全部钉名断言）：
  动词面    1. aidev-agent.py --help 退出 0，动词集合恰为钉名 11 个
            2. aidev-operator.py --help 退出 0，动词集合恰为钉名 16 个
            3. aidev-admin.py --help 退出 0，动词集合恰为钉名 4 个
  连通面    4. agent health 打 SIGNET_BASE_URL 退出 0，JSON {"ok": true}
            5. agent health 打死端口退出 3（service unreachable 人话提示）
  本地错误面 6. agent handoff-inspect 垃圾令牌退出 2、sigt.invalid——SIGNET_BASE_URL
               指死端口仍同码（纯本地验签不联网）
            7. agent status 空工作区退出 2、task.not_found（客户端输入错误面）
  服务错误面 8. agent login 错误口令退出 4、auth.invalid_credentials（HTTP_EXIT_CODES
               未覆盖状态码回落 4 的钉名行为）
  解析面    9. agent 未知动词退出 2（argparse 解析拒绝）
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t21_common import (  # noqa: E402
    ADMIN_VERBS, AGENT_VERBS, OPERATOR_VERBS, platform_root, report,
)

GROUP_RE = re.compile(r"\{([^{}]+)\}")


def run_cli(script, arguments, env, timeout=30):
    return subprocess.run(
        [sys.executable, str(script), *arguments],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=timeout, env=env, check=False,
    )


def verbs_of(stdout):
    groups = GROUP_RE.findall(stdout or "")
    if not groups:
        return set()
    group = max(groups, key=lambda item: len(item.split(",")))
    return {item.strip() for item in group.split(",") if item.strip()}


def last_json(stdout):
    for line in reversed((stdout or "").splitlines()):
        line = line.strip()
        if line.startswith("{"):
            try:
                return json.loads(line)
            except ValueError:
                continue
    return None


def main():
    started = time.monotonic()
    failures = []
    root = platform_root()
    agent = root / "aidev-agent.py"
    operator = root / "aidev-operator.py"
    admin = root / "aidev-admin.py"

    private_home = tempfile.mkdtemp(prefix="t21-cli-home-")
    base_env = dict(os.environ)
    base_env["USERPROFILE"] = private_home
    base_env["HOME"] = private_home
    base_env["PYTHONUTF8"] = "1"

    # 1-3. 动词面
    for label, script, expected in (
        ("agent", agent, AGENT_VERBS),
        ("operator", operator, OPERATOR_VERBS),
        ("admin", admin, ADMIN_VERBS),
    ):
        result = run_cli(script, ["--help"], base_env)
        if not bool(result.returncode == 0):
            failures.append(f"{label} --help 退出 {result.returncode}: {(result.stderr or '')[-200:]}")
            continue
        actual = verbs_of(result.stdout)
        if not bool(actual == expected):
            failures.append(
                f"{label} 动词面漂移: 多 {sorted(actual - expected)} 缺 {sorted(expected - actual)}")

    # 4. 连通面（活服务）
    live = run_cli(agent, ["health"], base_env)
    payload = last_json(live.stdout)
    if not bool(live.returncode == 0 and isinstance(payload, dict) and payload.get("ok") is True):
        failures.append(f"health 活服务探针失败: exit={live.returncode} out={(live.stdout or '')[-200:]}")

    # 5. 连通面（死端口 → 退出 3）
    dead_env = dict(base_env)
    dead_env["SIGNET_BASE_URL"] = "http://127.0.0.1:9"
    dead = run_cli(agent, ["health"], dead_env)
    if not bool(dead.returncode == 3):
        failures.append(f"health 死端口应退出 3，实际 {dead.returncode}: {(dead.stderr or '')[-200:]}")

    # 6. 本地错误面：handoff-inspect 垃圾令牌（死端口下仍同码 = 纯本地）
    inspected = run_cli(agent, ["handoff-inspect", "garbage-token"], dead_env)
    payload = last_json(inspected.stdout)
    code = ((payload or {}).get("error") or {}).get("code")
    if not bool(inspected.returncode == 2 and code == "sigt.invalid"):
        failures.append(
            f"handoff-inspect 垃圾令牌应退出 2 sigt.invalid，实际 exit={inspected.returncode} code={code}")

    # 7. 客户端输入错误面：status 空工作区
    empty_ws = tempfile.mkdtemp(prefix="t21-cli-empty-ws-")
    status = run_cli(agent, ["status", "--workspace", empty_ws], base_env)
    payload = last_json(status.stdout)
    code = ((payload or {}).get("error") or {}).get("code")
    if not bool(status.returncode == 2 and code == "task.not_found"):
        failures.append(
            f"status 空工作区应退出 2 task.not_found，实际 exit={status.returncode} code={code}")

    # 8. 服务错误面：login 错误口令（HTTP 401 → 退出 4 回落）
    login = run_cli(agent, ["login", "--user", "t21-cli-smoke-nobody", "--password", "wrong-password"], base_env)
    payload = last_json(login.stdout)
    code = ((payload or {}).get("error") or {}).get("code")
    if not bool(login.returncode == 4 and code == "auth.invalid_credentials"):
        failures.append(
            f"login 错误口令应退出 4 auth.invalid_credentials，实际 exit={login.returncode} code={code}")

    # 9. 解析面：未知动词
    unknown = run_cli(agent, ["frobnicate"], base_env)
    if not bool(unknown.returncode == 2):
        failures.append(f"未知动词应退出 2，实际 {unknown.returncode}")

    return report(not failures, failures, started)


if __name__ == "__main__":
    sys.exit(main())
