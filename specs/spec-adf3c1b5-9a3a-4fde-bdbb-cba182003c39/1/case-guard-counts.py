"""AC-06（must-not 守护）：计数钉与 CLI 动词面零回退（新钉值）。

#64 双角色合并注册 + #76 增 requirement-closeout 后，护栏计数钉升级：
①双 CLI --help 动词集与钉值逐名一致（operator 23/agent 12——operator 新钉=
  22 现行 + requirement-closeout；agent 12 不变）；
②sigt-reissue 双 CLI 硬拒 --actor（argparse exit 2，REQ-10 身份派生语义不回退）；
③drift 护栏计数钉：tests/test_skill.py=10、tests/test_operator_skill.py=13
  （T26 先例：新断言并入既有方法，新增测试方法即破钉）；
④快速层 collect-only 计数钉=34。

基线红=①（operator 现 22 ≠ 23 新钉，设计使然：#76 落地即转绿）；②③④现行即绿。
"""
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t32_common import (  # noqa: E402
    cli_run, cli_verbs, fixture_fail, platform_root, read_platform_text, report,
)

OPERATOR_PIN = {"login", "init-repository", "init-task", "freeze", "refreeze", "verify",
                "reject", "close", "void", "adjudicate", "sync", "veto", "inbox",
                "user-create", "user-disable", "user-reset-password", "user-list",
                "sigt-reissue", "doc-get", "doc-put", "health", "log", "requirement-closeout"}
AGENT_PIN = {"login", "handoff-inspect", "claim", "submit", "block", "enhancement", "status",
             "collab-send", "collab-answer", "sigt-reissue", "health", "log"}


def _method_count(relative):
    text = read_platform_text(relative)
    return len(re.findall(r"^\s+def test_", text, flags=re.MULTILINE))


def main():
    started = time.monotonic()
    case = "case-guard-counts"
    failures = []
    root = Path(tempfile.mkdtemp(prefix="t32-guard-"))
    del root

    try:
        operator_verbs = cli_verbs("operator")
        agent_verbs = cli_verbs("agent")
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"夹具 CLI --help 提取失败：{error!r}", started, case)

    if not bool(operator_verbs == OPERATOR_PIN):
        failures.append(f"operator 动词集与 23 新钉不符：{sorted(operator_verbs)}")
    if not bool(agent_verbs == AGENT_PIN):
        failures.append(f"agent 动词集与 12 钉不符：{sorted(agent_verbs)}")

    for role in ("aidev-operator.py", "aidev-agent.py"):
        rc, _out, err = cli_run([role, "sigt-reissue", "--task-id", "task-x", "--actor", "mallory"])
        if not bool(rc == 2 and "unrecognized arguments" in err):
            failures.append(f"{role} sigt-reissue 应硬拒 --actor（exit 2），实际 rc={rc}")

    try:
        if not bool(_method_count("tests/test_skill.py") == 10):
            failures.append(f"tests/test_skill.py 方法计数非 10：{_method_count('tests/test_skill.py')}")
        if not bool(_method_count("tests/test_operator_skill.py") == 13):
            failures.append(f"tests/test_operator_skill.py 方法计数非 13：{_method_count('tests/test_operator_skill.py')}")
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"夹具读取 tests 失败：{error!r}", started, case)

    try:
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
        return fixture_fail(f"夹具快速层 collect 失败：{error!r}", started, case)

    return report(not failures, failures, started, case=case)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:  # noqa: BLE001
        print(json.dumps({"ok": False, "failures": [f"意外异常：{error!r}"], "stage": "fixture"},
                         ensure_ascii=False))
        sys.exit(1)
