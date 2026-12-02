"""AC-03（must-not 守护，基线与修后均须绿）：Windows 标准集与净室纪律零回退。

守护面：
① Windows 标准 9 项内容零回退——operator SKILL 文本 9 名逐名在场；tests 锚的
   Windows 集定义（STANDARD_ENV_WINDOWS 或旧名 STANDARD_ENV）集合恰为 9 项
   （import 被测模块 getattr 双名回落——基线旧名/修后新名均钉同一集合）；
② clean_environment 字面 honoring 语义不破（净室纪律，不得改自动并集）：
   in-proc 断言——allowed_env 中缺席变量被跳过（不报错不虚构）、os.environ 中
   未声明变量不得混入（不并集）；源码锚 `if name in os.environ` 在场；
③ 计数钉零回退：tests/test_skill.py=10、tests/test_operator_skill.py=13 方法
   计数（T26 先例：新断言并入既有方法，新增方法即破钉）；快速层 collect=34；
④ CLI 动词面零回退：operator 23/agent 12 逐名一致；sigt-reissue 双 CLI 硬拒
   --actor（exit 2，REQ-10 身份派生语义）。
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t34_common import (  # noqa: E402
    STANDARD_ENV_WINDOWS, assert_tokens, cli_run, cli_verbs, fixture_fail,
    load_module, method_count, platform_root, read_platform_text, report,
)

OPERATOR_PIN = {"login", "init-repository", "init-task", "freeze", "refreeze", "verify",
                "reject", "close", "void", "adjudicate", "sync", "veto", "inbox",
                "user-create", "user-disable", "user-reset-password", "user-list",
                "sigt-reissue", "doc-get", "doc-put", "health", "log", "requirement-closeout"}
AGENT_PIN = {"login", "handoff-inspect", "claim", "submit", "block", "enhancement", "status",
             "collab-send", "collab-answer", "sigt-reissue", "health", "log"}


def main():
    started = time.monotonic()
    case = "case-windows-set-guard"
    failures = []

    # ① Windows 标准 9 项零回退（SKILL 文本 + tests 锚定义集合）。
    try:
        operator_skill = read_platform_text("skills/aidev-operator/SKILL.md")
        assert_tokens(operator_skill, STANDARD_ENV_WINDOWS, [],
                      "operator SKILL Windows 9 项守护", failures)
        operator_test = load_module("tests.test_operator_skill")
        defined = getattr(operator_test, "STANDARD_ENV_WINDOWS", None)
        if defined is None:
            defined = getattr(operator_test, "STANDARD_ENV", None)
        if not bool(isinstance(defined, list) and set(defined) == set(STANDARD_ENV_WINDOWS)
                    and len(defined) == len(STANDARD_ENV_WINDOWS)):
            failures.append(f"tests 锚 Windows 集定义非 9 项钉值：{defined!r}")
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"夹具读取/导入失败：{error!r}", started, case)

    # ② clean_environment 字面 honoring（不自动并集、缺席跳过）+ 源码锚。
    try:
        lv = load_module("signet_client.local_verify")
        with mock.patch.dict(os.environ, {"T34_GUARD_PRESENT": "yes"}, clear=True):
            result = lv.clean_environment({"allowed_env": ["T34_GUARD_PRESENT", "T34_GUARD_MISSING"]})
        if not bool(result == {"T34_GUARD_PRESENT": "yes"}):
            failures.append(f"clean_environment 字面语义破（缺席跳过/不并集）：{result!r}")
        source = read_platform_text("signet_client/local_verify.py")
        assert_tokens(source, ["if name in os.environ"], [],
                      "clean_environment 源码锚", failures)
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"夹具 clean_environment 探针失败：{error!r}", started, case)

    # ③ 计数钉：tests 方法计数 + 快速层 collect。
    try:
        if not bool(method_count("tests/test_skill.py") == 10):
            failures.append(f"tests/test_skill.py 方法计数非 10：{method_count('tests/test_skill.py')}")
        if not bool(method_count("tests/test_operator_skill.py") == 13):
            failures.append(f"tests/test_operator_skill.py 方法计数非 13：{method_count('tests/test_operator_skill.py')}")
        result = subprocess.run(
            [sys.executable, "-m", "tests.run", "quick", "--collect-only"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=120, check=False, cwd=str(platform_root()))
        last_line = ""
        for line in (result.stdout or "").splitlines():
            if line.strip():
                last_line = line.strip()
        document = json.loads(last_line)
        if not bool(result.returncode == 0 and document.get("ok") is True and document.get("count") == 34):
            failures.append(f"快速层 collect 钉非 34：rc={result.returncode} {last_line}")
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"夹具计数钉探针失败：{error!r}", started, case)

    # ④ CLI 动词面 + sigt-reissue 硬拒 --actor。
    try:
        operator_verbs = cli_verbs("operator")
        agent_verbs = cli_verbs("agent")
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"夹具 CLI --help 提取失败：{error!r}", started, case)
    if not bool(operator_verbs == OPERATOR_PIN):
        failures.append(f"operator 动词集与 23 钉不符：{sorted(operator_verbs)}")
    if not bool(agent_verbs == AGENT_PIN):
        failures.append(f"agent 动词集与 12 钉不符：{sorted(agent_verbs)}")
    for role in ("aidev-operator.py", "aidev-agent.py"):
        rc, _out, err = cli_run([role, "sigt-reissue", "--task-id", "task-x", "--actor", "mallory"])
        if not bool(rc == 2 and "unrecognized arguments" in err):
            failures.append(f"{role} sigt-reissue 应硬拒 --actor（exit 2），实际 rc={rc}")

    return report(not failures, failures, started, case=case)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:  # noqa: BLE001
        print(json.dumps({"ok": False, "failures": [f"意外异常：{error!r}"], "stage": "fixture"},
                         ensure_ascii=False))
        sys.exit(1)
