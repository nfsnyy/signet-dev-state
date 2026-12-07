# -*- coding: utf-8 -*-
"""计数钉互斥取证（T40 AC-06 钉 47 vs T39 冻结案 ④ 钉 38）。

两块冻结面在**同一命令**上取不同钉值：
- T39 spec-1d5032be v2 冻结案 case-conformance-signet-guard.py ④（经平台仓
  跟踪的 tests/test_conformance_signet_guard.py wrapper 入快速层）：
  `python -m tests.run quick --collect-only` 断言 count == 38；
- T40 spec-36b34c92 v1 冻结卡 AC-06 / case-8：同命令断言 count == 47。

T40 按卡交付九案入快速层 ⇒ collect=47 ⇒ T39 案 ④ 必红；不改 T40 案数 ⇒ T40
AC-06 必红。二者无同时满足的实现（除非改动任一冻结件=须走 refreeze）。
本脚本只做机械取证：读两侧冻结文本提取钉值 + 实跑命令取当前计数。
"""
import json
import re
import subprocess
import sys
from pathlib import Path

IMPL = Path(__file__).resolve().parents[1] / "tmp-impl-wt"
STATE = Path(r"C:/myFolder/dsh/ai-registry/辅助开发平台/signet-dev-state")
T39_CASE = STATE / "specs/spec-1d5032be-134e-4913-aa5b-0c923af35adb/2/case-conformance-signet-guard.py"
T40_CASE = Path(r"C:/myFolder/dsh/ai-registry/辅助开发平台/workspaces/t40-impl/contract/cases/case-zero-specialization-guard.py")


def pins(path):
    text = path.read_text(encoding="utf-8")
    return {
        "file": str(path),
        "count_assertions": re.findall(r"count\s*!=\s*(\d+)", text),
        "quick_pin_const": re.findall(r"QUICK_PIN\s*=\s*(\d+)", text),
        "doc_pin_text": re.findall(r"collect\s*=?\s*(?:\d+\s*→\s*)?(\d+)", text)[:4],
    }


def main():
    out = {"t39_frozen_case": pins(T39_CASE), "t40_frozen_case": pins(T40_CASE)}
    for label, cwd in (("baseline@2eb4fd6", Path(r"C:/myFolder/dsh/ai-registry/辅助开发平台/workspaces/t40-impl/tmp-red-wt")),
                       ("impl+9cases", IMPL)):
        completed = subprocess.run([sys.executable, "-X", "utf8", "-m", "tests.run", "quick", "--collect-only"],
                                   cwd=str(cwd), capture_output=True, text=True,
                                   encoding="utf-8", errors="replace", timeout=240, check=False)
        tail = (completed.stdout or "").strip().splitlines()
        out[label] = {"collect_verdict": tail[-1] if tail else "",
                      "rc": completed.returncode}
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
