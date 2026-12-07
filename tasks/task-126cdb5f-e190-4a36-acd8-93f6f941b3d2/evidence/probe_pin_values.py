"""T41 起草取证：冻结案体 sha256 钉值 + Git Bash 壳口径复验 + quick 绿案耗时基线。

只读取证。输出供 draft 三件套钉值与 verify_notes 字面环境口径使用。
"""
import hashlib
import os
import pathlib
import subprocess
import sys
import time

OUTER = pathlib.Path("C:/myFolder/dsh/ai-registry/辅助开发平台").resolve()
ITER = OUTER / "iteration-1"
STATE = OUTER / "signet-dev-state"
OUT = OUTER / "workspaces" / "t41-draft" / "evidence" / "pin-values-and-shell-basis.out.txt"
lines = []


def log(text):
    lines.append(text)
    print(text, flush=True)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


log("== 1. 冻结案体 sha256（REQ-1 must-not 触碰面钉值） ==")
targets = [
    STATE / "specs/spec-1d5032be-134e-4913-aa5b-0c923af35adb/1/case-conformance-signet-guard.py",
    STATE / "specs/spec-1d5032be-134e-4913-aa5b-0c923af35adb/2/case-conformance-signet-guard.py",
    STATE / "specs/spec-36b34c92-f195-4a46-901b-64d33b836902/1/cases/case-zero-specialization-guard.py",
]
for t in targets:
    log("%s\n    %s  (%d bytes)" % (t.relative_to(OUTER), sha(t) if t.is_file() else "ABSENT",
                                    t.stat().st_size if t.is_file() else -1))

log("")
log("== 2. Git Bash 壳口径复验（§15 #106 处置依据） ==")
gitbin = pathlib.Path(os.environ["LOCALAPPDATA"]) / "Programs" / "Git" / "usr" / "bin"
log("Git usr/bin exists: %s | sh.exe: %s" % (gitbin.is_dir(), (gitbin / "sh.exe").is_file()))
env = dict(os.environ)
env["PATH"] = str(gitbin) + os.pathsep + env["PATH"]
env["PYTHONUTF8"] = "1"
t0 = time.time()
r = subprocess.run([sys.executable, "-X", "utf8", "-m", "unittest", "-v",
                    "tests.test_git_credential_hygiene"],
                   cwd=str(ITER), env=env, capture_output=True, text=True,
                   encoding="utf-8", errors="replace", timeout=600)
log("PATH 注入 Git usr/bin 后单模块复跑 rc=%s 耗时=%.1fs" % (r.returncode, time.time() - t0))
log("tail: %s" % (r.stderr or "").strip().splitlines()[-3:] if r.stderr else "")

log("")
log("== 3. 案体是否依赖平台仓未跟踪件（run2 worktree 取证） ==")
body = (OUTER / "workspaces/t40-draft/draft/cases/case-client-package-031.py").read_text(encoding="utf-8")
for token in ("generate_client_zip", "signet-client-v1.0.0.zip", "RELEASE_NOTES_0.3.1",
              "AIDEV_ENGINE_MEMBERS", "import zipfile"):
    log("  case-client-package-031 引用 %-28s : %s" % (token, token in body))
log("平台仓未跟踪件: generate_client_zip.py=%s signet-client-v1.0.0.zip=%s"
    % ((ITER / "generate_client_zip.py").exists(), (ITER / "signet-client-v1.0.0.zip").exists()))

log("")
log("== 4. 文本落点行号复核（REQ-2 三处 + REQ-4 hints） ==")
p = ITER / "doc" / "三件套编写规范.md"
t = p.read_text(encoding="utf-8").splitlines()
log("规范 总行数=%d | §2.4 首行=%d | §2.4 末行=%d | ## 3 首行=%d"
    % (len(t), 1 + next(i for i, l in enumerate(t) if l.startswith("### 2.4")),
       1 + next(i for i, l in enumerate(t) if l.startswith("## 3.")) - 2,
       1 + next(i for i, l in enumerate(t) if l.startswith("## 3."))))
op = (ITER / "skills/aidev-operator/SKILL.md").read_text(encoding="utf-8").splitlines()
log("operator SKILL 总行数=%d | §7 首行=%d | 第11项行=%d | §8 首行=%d"
    % (len(op), 1 + next(i for i, l in enumerate(op) if l.startswith("## 7.")),
       1 + next(i for i, l in enumerate(op) if l.strip().startswith("11. ")),
       1 + next(i for i, l in enumerate(op) if l.startswith("## 8."))))
ag = (ITER / "skills/aidev-agent/SKILL.md").read_text(encoding="utf-8").splitlines()
log("agent SKILL 总行数=%d | §6.2 首行=%d | §6.3 首行=%d"
    % (len(ag), 1 + next(i for i, l in enumerate(ag) if l.startswith("### 6.2")),
       1 + next(i for i, l in enumerate(ag) if l.startswith("### 6.3"))))
h = STATE / "hints.md"
ht = h.read_text(encoding="utf-8").splitlines()
log("hints.md 总行数=%d" % len(ht))
for i, l in enumerate(ht):
    if "复核「计数钉」" in l or "计数钉失效面盘点必须全扫" in l:
        log("  计数纪律相关 :%d: %s" % (i + 1, l.strip()[:120]))

OUT.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print("\nreport:", OUT)
