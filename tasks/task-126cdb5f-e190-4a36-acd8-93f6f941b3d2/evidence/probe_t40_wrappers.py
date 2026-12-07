"""T41 起草取证：8 个未点名 T40 wrapper 的案体在两处路径下的字节一致性与可跑性。

回答三个问题（决定 REQ-1「退役后 quick 全绿」是否可达、以及"修锚"与"退役"哪个是正确处置）：
1) 外层 workspace 案体 vs specs/ 冻结件是否逐字节相同（→ 修锚指向哪一侧都等价）。
2) 从案体真实目录跑，8 案能否转绿、耗时多少（→ 若绿，缺陷只是 wrapper 的 CASES_DIR 写错根）。
3) 案体内是否含绝对全局计数钉（→ 除 zero-specialization 外是否还有别的钉）。

只读取证，不改任何文件。
"""
import hashlib
import json
import os
import pathlib
import subprocess
import sys

PLATFORM = pathlib.Path("C:/myFolder/dsh/ai-registry/辅助开发平台/iteration-1").resolve()
OUTER = pathlib.Path("C:/myFolder/dsh/ai-registry/辅助开发平台").resolve()
WS_CASES = OUTER / "workspaces" / "t40-draft" / "draft" / "cases"
FROZEN = OUTER / "signet-dev-state" / "specs" / "spec-36b34c92-f195-4a46-901b-64d33b836902" / "1" / "cases"
OUT = OUTER / "workspaces" / "t41-draft" / "evidence" / "t40-wrappers-repair.out.txt"

WRAPPERS = {
    "test_t40_probe_path_generality.py": "case-probe-path-generality.py",
    "test_t40_probe_body_by_declaration.py": "case-probe-body-by-declaration.py",
    "test_t40_probe_account_scope.py": "case-probe-account-scope.py",
    "test_t40_probe_declaration_c2.py": "case-probe-declaration-c2.py",
    "test_t40_external_project_effect_baseline.py": "case-external-project-effect-baseline.py",
    "test_t40_signet_legacy_parity.py": "case-signet-legacy-parity.py",
    "test_t40_signet_orchestration_parity.py": "case-signet-orchestration-parity.py",
    "test_t40_client_package_031.py": "case-client-package-031.py",
    "test_t40_zero_specialization_guard.py": "case-zero-specialization-guard.py",
}
lines = []


def log(text):
    lines.append(text)
    print(text)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


log("== 1. 案体字节一致性（外层 workspace vs specs/ 冻结件） ==")
log("%-42s %-14s %-14s %s" % ("case", "workspace", "frozen", "identical"))
for case in sorted(WRAPPERS.values()):
    w, f = WS_CASES / case, FROZEN / case
    hw = sha(w)[:12] if w.is_file() else "ABSENT"
    hf = sha(f)[:12] if f.is_file() else "ABSENT"
    log("%-42s %-14s %-14s %s" % (case, hw, hf, (hw == hf and hw != "ABSENT")))

log("")
log("== 2. 案体内绝对全局计数钉普查 ==")
import re
pat = re.compile(r"QUICK_PIN\s*=\s*(\d+)|collect[=＝]\s*(\d+)|count\s*!=\s*(\d+)")
for case in sorted(WRAPPERS.values()):
    p = WS_CASES / case
    if not p.is_file():
        log("%-42s ABSENT" % case)
        continue
    hits = sorted({g for g in pat.findall(p.read_text(encoding="utf-8")) for g in g if g})
    log("%-42s %s" % (case, ("PINS " + ",".join(hits)) if hits else "no count pin"))

log("")
log("== 3. 从案体真实目录实跑（修锚后的等效结果） ==")
env = dict(os.environ)
env["SIGNET_PLATFORM_REPO"] = str(PLATFORM)
env["PYTHONUTF8"] = "1"
tally = {"green": 0, "red": 0, "error": 0}
for case in sorted(WRAPPERS.values()):
    p = WS_CASES / case
    if not p.is_file():
        tally["error"] += 1
        log("%-42s BODY ABSENT" % case)
        continue
    r = subprocess.run([sys.executable, "-X", "utf8", case], cwd=str(WS_CASES), env=env,
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=600)
    verdict = None
    for ln in (r.stdout or "").splitlines():
        try:
            d = json.loads(ln)
        except json.JSONDecodeError:
            continue
        if isinstance(d, dict):
            verdict = d
    if verdict is None:
        tally["error"] += 1
        log("%-42s rc=%s no-verdict stderr=%s" % (case, r.returncode, (r.stderr or "")[-160:]))
        continue
    ok = bool(verdict.get("ok"))
    tally["green" if ok else "red"] += 1
    note = ""
    if not ok:
        fails = verdict.get("failures") or []
        note = " | stage=%s | %s" % (verdict.get("stage"), str(fails[:2])[:220])
    log("%-42s rc=%s ok=%s stage=%s%s" % (case, r.returncode, ok, verdict.get("stage"), note))

log("")
log("TALLY: green=%d red=%d error=%d (9 案)" % (tally["green"], tally["red"], tally["error"]))
log("判定口径（§2.4）：ok:true 且 stage=assert（或无 stage）才算绿；stage=fixture 一律按未执行论。")

OUT.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print("\nreport:", OUT)
