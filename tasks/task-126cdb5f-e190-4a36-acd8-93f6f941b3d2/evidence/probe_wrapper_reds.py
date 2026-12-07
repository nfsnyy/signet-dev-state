# -*- coding: utf-8 -*-
"""T41 入场取证：两处碍事老钉 wrapper 的红因复现 + 卡面"环境实测事实"校正。

发现（与派活卡第 46-52 行对照）：
- T39 wrapper 的 CONTRACT_DIR 实际**存在**（iteration-1/workspaces/t39-impl/contract），
  卡面称"当前该目录已不存在"与实况不符——其红是**纯钉漂移**（47≠38），不含"锚缺席"因。
- T40 wrapper 的 CASES_DIR 确实缺席（它算的是 iteration-1/workspaces/t40-draft/...，
  案体真实落在外层 辅助开发平台/workspaces/t40-draft/draft/cases/）——其红是**纯锚缺席**。
即 hints「平台仓有两个 workspaces 根」条在两个 wrapper 上分别以不同形态复发。

只读取证：不改任何 tests/、specs/、draft 文件；子进程只读跑冻结案。
"""
import json
import os
import pathlib
import subprocess
import sys

ITER = pathlib.Path("C:/myFolder/dsh/ai-registry/辅助开发平台/iteration-1").resolve()
OUTER = pathlib.Path("C:/myFolder/dsh/ai-registry/辅助开发平台").resolve()
OUT = OUTER / "workspaces" / "t41-draft" / "evidence" / "wrapper-reds.out.txt"
lines = []


def log(text):
    lines.append(text)
    print(text)


env = dict(os.environ)
env["SIGNET_PLATFORM_REPO"] = str(ITER)
env["PYTHONUTF8"] = "1"

log("== 0. 快速层基线 ==")
p = subprocess.run([sys.executable, "-X", "utf8", "-m", "tests.run", "quick", "--collect-only"],
                   cwd=str(ITER), env=env, capture_output=True, text=True,
                   encoding="utf-8", errors="replace", timeout=300)
tail = [l for l in (p.stdout or "").splitlines() if l.strip()]
log("collect-only rc=%s last=%s" % (p.returncode, tail[-1] if tail else ""))

log("")
log("== 1. T39 冻结案本体（探针④钉=38），案目录实况 ==")
c39 = ITER / "workspaces" / "t39-impl" / "contract"
case39 = c39 / "case-conformance-signet-guard.py"
log("CONTRACT_DIR exists: %s | case exists: %s" % (c39.is_dir(), case39.is_file()))
p = subprocess.run([sys.executable, "-X", "utf8", case39.name], cwd=str(c39), env=env,
                   capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
log("rc=%s" % p.returncode)
verdict = None
for l in (p.stdout or "").splitlines():
    try:
        parsed = json.loads(l)
    except json.JSONDecodeError:
        continue
    if isinstance(parsed, dict):
        verdict = parsed
if verdict:
    log("ok=%s stage=%s" % (verdict.get("ok"), verdict.get("stage")))
    for f in verdict.get("failures") or []:
        log("failure: %s" % f)
else:
    log("stdout tail: %s" % (p.stdout or "")[-400:])
    log("stderr tail: %s" % (p.stderr or "")[-400:])

log("")
log("== 2. T40 wrapper（案体钉=47）锚路径实况 ==")
inner = ITER / "workspaces" / "t40-draft" / "draft" / "cases"
outer = OUTER / "workspaces" / "t40-draft" / "draft" / "cases"
log("wrapper 计算的 CASES_DIR : %s -> exists=%s" % (inner, inner.is_dir()))
log("案体真实位置             : %s -> exists=%s" % (outer, outer.is_dir()))
case40 = outer / "case-zero-specialization-guard.py"
log("案体文件存在: %s" % case40.is_file())
p = subprocess.run([sys.executable, "-X", "utf8", "-m", "unittest",
                    "tests.test_t40_zero_specialization_guard"],
                   cwd=str(ITER), env=env, capture_output=True, text=True,
                   encoding="utf-8", errors="replace", timeout=300)
log("unittest rc=%s" % p.returncode)
err = (p.stderr or "") + (p.stdout or "")
for l in err.splitlines():
    if "机测锚缺席" in l or "AssertionError" in l or l.startswith(("Ran", "FAILED", "OK")):
        log("  %s" % l[:220])

log("")
log("== 3. 结论 ==")
log("T39 wrapper 红因 = 纯计数钉漂移（现值 47 vs 钉 38），锚在位（卡面称目录不存在有误）；")
log("T40 wrapper 红因 = 纯机测锚缺席（两个 workspaces 根口径错），与钉值无关。")
log("两案体均不需修复、也不属本案修复责任（卡面已声明），REQ-1 退役后此两红随 wrapper 消失。")

OUT.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print("\nreport written:", OUT)
