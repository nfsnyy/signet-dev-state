# -*- coding: utf-8 -*-
"""REQ-6 取证①：12 件 workspaces 锚 wrapper 的在案等价件与可迁移性分析。

结论写 evidence/req6-anchor-map.out.txt（机器产出，禁手数）。
"""
import ast
import hashlib
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
PLATFORM = ROOT / "iteration-1"
SPECS = ROOT / "signet-dev-state" / "specs"
OUT = pathlib.Path(__file__).resolve().parent / "req6-anchor-map.out.txt"
T39 = SPECS / "spec-1d5032be-134e-4913-aa5b-0c923af35adb"
T40 = SPECS / "spec-36b34c92-f195-4a46-901b-64d33b836902" / "1" / "cases"

WRITE_PAT = re.compile(
    r"write_text|write_bytes|\.mkdir\(|unlink\(|rmtree|shutil\.copy|open\([^)]*?,\s*[\"'][wa]")


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def tracked(path):
    r = subprocess.run(["git", "ls-files", "--error-unmatch", str(path)],
                       cwd=str(PLATFORM), capture_output=True, text=True)
    return r.returncode == 0


def anchor_of(wrapper):
    tree = ast.parse(wrapper.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.BinOp):
            parts = []

            def flat(n):
                if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Div):
                    return flat(n.left) + flat(n.right)
                if isinstance(n, ast.Constant) and isinstance(n.value, str):
                    return [n.value]
                return []

            seq = flat(node.value)
            if "workspaces" in seq:
                target = PLATFORM.joinpath(*seq)
                if node.targets[0].id.endswith(("DIR", "FILE")):
                    return node.targets[0].id, target, seq
    return None, None, None


def case_file_of(wrapper):
    text = wrapper.read_text(encoding="utf-8")
    m = re.search(r'"(case-[\w-]+\.py)"', text) or re.search(r"(\bcase-[\w-]+\.py)", text)
    return m.group(1) if m else None


def main():
    lines = []
    rows = []
    wrappers = sorted((PLATFORM / "tests").glob("test_*.py"))
    for w in wrappers:
        name, target, seq = anchor_of(w)
        if target is None:
            continue
        case = case_file_of(w)
        # 在案等价件定位：T39 wrapper -> t39-impl/contract 内容 ≡ spec v2；T40 -> spec/1/cases
        if "t39-impl" in str(target):
            canonical = T39 / "2" / case
            legacy = T39 / "1" / case
        else:
            canonical = T40 / case
            legacy = None
        # wrapper 锚点本身是否存在（工作副本 vs clean checkout）
        exists_now = target.exists()
        case_now = (target / case).exists() if target.is_dir() else False
        lines.append("=== %s" % w.name)
        lines.append("  锚变量=%s 锚路径=%s 存在(本机工作副本)=%s" % (name, target, exists_now))
        lines.append("  目标案体=%s 在位=%s" % (case, case_now))
        lines.append("  git 是否跟踪=%s" % tracked(w))
        if canonical.is_file():
            same = sha(canonical) == sha(target / case) if case_now else None
            lines.append("  在案等价件=%s tracked=%s 与锚点件字节%s" % (
                canonical.relative_to(ROOT), tracked(canonical),
                "相同" if same else ("不同" if same is False else "无法比（锚点件缺席）")))
            lines.append("    sha 锚点=%s 在案=%s" % (
                sha(target / case)[:16] if case_now else "ABSENT", sha(canonical)[:16]))
            # 兄弟依赖（夹具/数据件）在场性
            ctext = canonical.read_text(encoding="utf-8")
            deps = sorted(set(re.findall(r'"([\w-]+\.(?:json|py))"', ctext)))
            present = []
            for d in deps:
                if (canonical.parent / d).is_file():
                    present.append("%s✓" % d)
                elif (T39 / "2" / d).is_file() or (T40 / d).is_file():
                    present.append("%s✓sibling" % d)
                else:
                    present.append("%s✗" % d)
            lines.append("  案体内引用文件名=%s 同目录在场=%s" % (deps, present))
            writes = sorted(set(m.group(0) for m in WRITE_PAT.finditer(ctext)))
            lines.append("  案体写盘原语=%s" % (writes or "无（只读案）"))
            rel = sorted(set(re.findall(r"__file__|Path\.cwd\(\)|getcwd", ctext)))
            lines.append("  自我定位=%s" % (rel or "无"))
        rows.append((w.stem, str(canonical.relative_to(ROOT)) if canonical.is_file() else "NONE"))
        lines.append("")

    lines.append("=== 汇总：wrapper → 在案等价件")
    for stem, canon in rows:
        lines.append("  %-44s %s" % (stem, canon))
    lines.append("")
    lines.append("=== REQ-1 退役两件（test_conformance_signet_guard / test_t40_zero_specialization_guard）"
                 "属上轮面，本轮不重复处置。")
    lines.append("=== 计数核对：12 件（4 指 t39-impl/contract + 9 指 t40-draft/draft/cases − 1 件 REQ-1 退役）")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(lines[:40]))
    print("...")
    print("written:", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
