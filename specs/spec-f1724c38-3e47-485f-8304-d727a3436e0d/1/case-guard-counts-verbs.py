"""AC-05（must-not）：护栏计数钉与 CLI 动词面零回退（守护案）。

探针：
1. 双 CLI --help 动词集与钉值逐名一致（operator 22 / agent 12）——文档批不得
   触碰 CLI 动词面（#64 拆出后尤须守护）。
2. sigt-reissue 双 CLI 硬拒 --actor（argparse exit 2，REQ-10 身份派生语义不回退）。
3. drift 护栏计数钉：tests/test_skill.py=10、tests/test_operator_skill.py=13
   （T26 先例：新断言并入既有方法，新增测试方法即破钉）。
4. 快速层计数钉：python -m tests.run quick --collect-only → count=34。
基线即绿；任何一项漂移即红。
"""
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t31_common import (  # noqa: E402
    cli_verbs, fixture_fail, platform_root, report,
)

CASE = "case-guard-counts-verbs"

OPERATOR_VERBS = {
    "login", "init-repository", "init-task", "freeze", "refreeze", "verify",
    "reject", "close", "void", "adjudicate", "sync", "veto", "inbox",
    "user-create", "user-disable", "user-reset-password", "user-list",
    "sigt-reissue", "doc-get", "doc-put", "health", "log",
}
AGENT_VERBS = {
    "login", "handoff-inspect", "claim", "submit", "block", "enhancement",
    "status", "collab-send", "collab-answer", "sigt-reissue", "health", "log",
}
TEST_METHOD_PINS = {"tests/test_skill.py": 10, "tests/test_operator_skill.py": 13}
QUICK_LAYER_PIN = 34


def main():
    started = time.monotonic()
    failures = []
    root = platform_root()

    # 探针 1：动词集钉值
    try:
        for role, pinned in (("operator", OPERATOR_VERBS), ("agent", AGENT_VERBS)):
            actual = cli_verbs(role)
            if not bool(actual == pinned):
                failures.append(
                    f"{role} 动词集漂移：多出 {sorted(actual - pinned)}、缺 {sorted(pinned - actual)}")
    except Exception as error:
        return fixture_fail(f"探针 1 动词集提取失败：{error!r}", started, CASE)
    print("PROBE1 cli verb sets pinned OK", flush=True)

    # 探针 2：sigt-reissue 硬拒 --actor
    for role in ("operator", "agent"):
        script = root / f"aidev-{role}.py"
        result = subprocess.run(
            [sys.executable, str(script), "sigt-reissue", "--task-id", "task-x",
             "--actor", "agent-x"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=30, check=False)
        if not bool(result.returncode == 2):
            failures.append(
                f"{role} sigt-reissue --actor 应 argparse 拒（exit 2），实际 {result.returncode}")
    print("PROBE2 sigt-reissue --actor rejected OK", flush=True)

    # 探针 3：drift 护栏方法计数钉
    for relative, pinned in TEST_METHOD_PINS.items():
        path = root / relative
        if not path.is_file():
            failures.append(f"护栏文件不在场：{relative}")
            continue
        count = len(re.findall(r"def test_", path.read_text(encoding="utf-8")))
        if not bool(count == pinned):
            failures.append(f"{relative} test 方法计数应 {pinned}，实际 {count}（新断言须并入既有方法）")
    print("PROBE3 drift-guard method count pins OK", flush=True)

    # 探针 4：快速层计数钉
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    result = subprocess.run(
        [sys.executable, "-m", "tests.run", "quick", "--collect-only"],
        cwd=str(root), capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=120, check=False, env=env)
    tail = (result.stdout or "").strip().splitlines()
    count = None
    for line in reversed(tail):
        try:
            document = json.loads(line)
        except ValueError:
            continue
        count = document.get("count")
        break
    if not bool(count == QUICK_LAYER_PIN):
        failures.append(f"快速层计数应 {QUICK_LAYER_PIN}，实际 {count}（collect 输出尾行无 JSON 或计数漂移）")
    print("PROBE4 quick layer count pin OK", flush=True)

    return report(not failures, failures, started, CASE)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        print(json.dumps({"ok": False, "failures": [f"意外异常：{error!r}"],
                          "stage": "fixture", "case": CASE}, ensure_ascii=False))
        sys.exit(1)
