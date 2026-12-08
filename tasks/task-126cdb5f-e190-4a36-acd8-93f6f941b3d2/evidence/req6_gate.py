# -*- coding: utf-8 -*-
"""REQ-6 硬验收门探针（卡面 §2.1-3 口径）：`git worktree add --detach <tmp> HEAD`
= 干净检出（workspaces/ 天然缺席，被 .git/info/exclude 排除、不在 HEAD 树内），
仅设 SIGNET_PLATFORM_REPO=worktree / SIGNET_STATE_REPO=状态仓工作副本，跑
`python -m tests.run quick`，按红因分类给出「锚缺席类红」计数。

用法：python -X utf8 req6_gate.py <tag> [form]
  tag  = 证据标签（baseline / forma / formb）
  form = 空 | A | B —— A/B 时在 worktree 内应用 draft/fix_form_{a,b}.py 的迁移
说明：
- 红因分类用**静态 AST**（tests/test_*.py 是否含 workspaces 锚段），不写死件数；
- worktree 建在 工作区/tmp-gate/（工作区内，平台仓工作副本零改动），用完 remove+prune。
"""
import ast
import os
import pathlib
import re
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
PLATFORM = ROOT / "iteration-1"
STATE = ROOT / "signet-dev-state"
WS = pathlib.Path(__file__).resolve().parents[1]
EV = WS / "evidence"
GATE_ROOT = WS / "tmp-gate"
SHELL = "test_git_credential_hygiene"


def git_bash_bin():
    c = [pathlib.Path.home() / "AppData" / "Local" / "Programs" / "Git" / "usr" / "bin"]
    for n in ("LOCALAPPDATA", "PROGRAMFILES"):
        raw = os.environ.get(n, "").strip()
        if raw:
            c.append(pathlib.Path(raw) / "Programs" / "Git" / "usr" / "bin")
    return next((p for p in c if (p / "sh.exe").is_file()), None)


def clean_env(platform):
    env = {k: os.environ[k] for k in
           ("PATH", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "USERPROFILE",
            "HOMEDRIVE", "HOMEPATH", "TEMP", "TMP") if k in os.environ}
    env["SIGNET_PLATFORM_REPO"] = str(platform)
    env["SIGNET_STATE_REPO"] = str(STATE)
    env["PYTHONUTF8"] = "1"
    b = git_bash_bin()
    if b and str(b) not in env.get("PATH", ""):
        env["PATH"] = str(b) + os.pathsep + env["PATH"]
    return env


def flat_parts(node):
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        return flat_parts(node.left) + flat_parts(node.right)
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return [node.value]
    return []


def static_anchor_modules(platform):
    """纯静态：tests/ 下含 workspaces 锚路径段的 test_*.py（不看目录在不在、不跑测试）。"""
    mods = []
    for p in sorted((platform / "tests").glob("test_*.py")):
        try:
            tree = ast.parse(p.read_text(encoding="utf-8"))
        except (SyntaxError, UnicodeDecodeError):
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
                if "workspaces" in flat_parts(node):
                    mods.append(p.stem)
                    break
    return sorted(set(mods))


def parse_red_modules(text):
    return {m.group(1).split(".")[0]
            for m in re.finditer(r"^(?:FAIL|ERROR): \S+ \(([\w.]+)\.", text, re.MULTILINE)}


def run(argv, cwd=None, env=None, timeout=1800):
    return subprocess.run(argv, cwd=str(cwd or PLATFORM), env=env or os.environ.copy(),
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout)


def main():
    tag = sys.argv[1]
    form = sys.argv[2].upper() if len(sys.argv) > 2 else ""
    wt = GATE_ROOT / ("t41-%s" % tag)
    lines = ["REQ-6 clean-checkout gate [%s] form=%s  %s"
             % (tag, form or "-", pathlib.Path(__file__).name)]
    if wt.exists():
        run(["git", "worktree", "remove", "--force", str(wt)])
        shutil.rmtree(wt, ignore_errors=True)
    GATE_ROOT.mkdir(parents=True, exist_ok=True)
    r = run(["git", "worktree", "add", "--detach", str(wt), "HEAD"])
    lines.append("worktree add rc=%s %s" % (r.returncode, (r.stdout + r.stderr).strip()[:200]))
    if not (wt / "tests").is_dir():
        lines.append("FATAL: worktree 无效")
        (EV / ("req6-gate-%s.out.txt" % tag)).write_text("\n".join(lines) + "\n",
                                                         encoding="utf-8", newline="\n")
        return 2
    # 干净检出核对
    head_ws = run(["git", "ls-tree", "HEAD", "workspaces"], cwd=wt)
    lines.append("HEAD 树内 workspaces 条目=%r（空=未跟踪，干净检出天然缺席）"
                 % head_ws.stdout.strip()[:60])
    lines.append("worktree 内 workspaces/ 目录存在=%s" % (wt / "workspaces").exists())
    lines.append("worktree HEAD=%s" % run(["git", "rev-parse", "--short", "HEAD"],
                                          cwd=wt).stdout.strip())

    if form in ("A", "B"):
        # 形态态门 = REQ-1 退役 + REQ-6 迁移叠加面（实现轮真实交付形态）
        sys.path.insert(0, str(WS / "draft"))
        import apply_reference_edits as _r
        import contextlib
        import io
        buf = io.StringIO()
        argv_bak = sys.argv
        sys.argv = ["apply_reference_edits.py", str(wt)]
        with contextlib.redirect_stdout(buf):
            _r.main()
        sys.argv = argv_bak
        lines.append("R1~R4 参考修订 applied（retire 2 + text 3）")
        mod = __import__("fix_form_%s" % form.lower())
        applied = mod.apply(wt, STATE) if form == "B" else mod.apply(wt)
        lines.append("form %s 迁移应用=%d 件" % (form, len(applied)))

    static = static_anchor_modules(wt)
    lines.append("静态 workspaces 锚模块数=%d %s" % (len(static), static))

    proc = run([sys.executable, "-X", "utf8", "-m", "tests.run", "quick"], cwd=wt,
               env=clean_env(wt))
    text = (proc.stderr or "") + "\n" + (proc.stdout or "")
    red = parse_red_modules(text)
    tail = text.strip().splitlines()[-1] if text.strip() else "-"
    anchor_red = sorted(m for m in red if m in static)
    shell_red = SHELL in red
    unattributed = sorted(m for m in red if m not in static and m != SHELL)
    lines.append("quick rc=%s 末行=%s" % (proc.returncode, tail))
    lines.append("红模块总数=%d | 锚缺席类=%d | 壳敏感(#106)=%s | 无归因=%d"
                 % (len(red), len(anchor_red), shell_red, len(unattributed)))
    lines.append("  锚缺席类红: %s" % anchor_red)
    lines.append("  无归因红（REQ-6 达标判据=此集为空）: %s" % unattributed)
    lines.append("  全红集: %s" % sorted(red))
    lines.append("GATE 锚缺席类红=%d 无归因红=%d → %s"
                 % (len(anchor_red), len(unattributed),
                    "PASS" if not anchor_red and not unattributed else "FAIL"))
    out = EV / ("req6-gate-%s.out.txt" % tag)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(lines))
    print("written:", out)
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(WS / "draft"))
    raise SystemExit(main())
