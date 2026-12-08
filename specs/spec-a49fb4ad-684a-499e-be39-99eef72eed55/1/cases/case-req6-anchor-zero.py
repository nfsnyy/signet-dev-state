# -*- coding: utf-8 -*-
"""case-req6-anchor-zero：REQ-6 清零面静态判定（AC-08，safety-veto）。

本案与 case-retirement-integrity 的分工（返场卡超时纪律：**整层执行探针全场只许一个**）：
- case-retirement-integrity ④ = 唯一的整层执行探针，跑在**干净检出**（HEAD 临时 clone，
  workspaces/ 天然缺席；检出面须含 .git）上，同担 REQ-1 退役完整性与 REQ-6 锚缺席红=0；
  本案静态面用 git archive 解 HEAD 内容即可（只扫 AST 不跑测试，无 .git 无碍）。
- 本案 = 纯静态、零整层执行（秒级）：钉「结果层不得锚定出生层」这一**形态判据**，
  并对形态 A/B 的在案源可达性做无需跑测试即可核的等价性取证。

判据（全部按 AST 推导集合，禁写死件数/名单——§2.5 同纪律）：
① tests/ 现役面（排除 `_` 前缀归档目录）中，AST 含 `… / "workspaces" / …` 锚段的模块 = 空集；
② 该形态判据在 **HEAD 树内容**上同样成立（工作副本改了但没提交 = 未交付）；
③ 锚缺席类的 git 侧定义复核：HEAD 树内 `workspaces/` 条目为空（若为 0 件而 HEAD 树内
   竟有 workspaces 条目，说明是"把草稿塞进 git"绕开了缺陷，属另一种污染）；
④ 迁移后 wrapper 必须在案可定位：凡 tests/ 里引用 `frozen_cases.case_dir(...)`（形态 A）
   或 `cases_t41`（形态 B）者，其指向的在案件须真实存在（形态无关的可达性核对）；
⑤ 禁新全局计数钉：tests/ 现役面新增件（本轮迁移产物）零绝对全局计数钉形态。
"""
import ast
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from t41_probe import fail, git, load_source, platform_repo, settle, state_repo

ARCHIVE_PREFIXES = ("_",)  # tests/_retired_t41/ 之类归档目录不入收集面，也不入清零面
STATE_ANCHOR = re.compile(r"frozen_cases\.case_dir\(\s*[\"']([^\"']+)[\"']\s*(?:,\s*[\"']([^\"']+)[\"'])?")
INTREE_ANCHOR = re.compile(r'Path\(__file__\)\.parent / "(cases_[\w-]+)"')
ABSOLUTE_PIN_PATTERNS = (
    re.compile(r"QUICK_PIN\s*=\s*\s*\d+"),
    re.compile(r"\bcount\s*(?:==|!=)\s*\d+"),
    re.compile(r"collect(?:-only)?[^\"\n]{0,12}(?:==|!=)\s*\d+"),
)


def flat_parts(node):
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        return flat_parts(node.left) + flat_parts(node.right)
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return [node.value]
    return []


def anchored_modules(directory):
    """静态形态判据：目录下现役 test*.py 中 AST 含 workspaces 锚段者。"""
    hits = []
    tests = directory / "tests"
    if not tests.is_dir():
        return None
    for path in sorted(tests.glob("test_*.py")):
        if any(part.startswith(ARCHIVE_PREFIXES) for part in path.parts[:-1]):
            continue
        try:
            tree = ast.parse(load_source(path))
        except (SyntaxError, UnicodeDecodeError) as error:
            fail("① AST 解析失败 %s: %s" % (path.name, error))
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
                if "workspaces" in flat_parts(node):
                    hits.append(path.stem)
                    break
    return sorted(set(hits))


def head_tree(platform, scratch):
    """HEAD 内容解包（干净检出同源机制：git archive，不写平台仓 .git）。"""
    target = Path(scratch) / "head"
    proc = subprocess.run(["git", "archive", "--format=tar", "HEAD"], cwd=str(platform),
                          capture_output=True, timeout=300)
    if proc.returncode != 0:
        return None, (proc.stderr or b"").decode("utf-8", "replace")[:200]
    import io
    import tarfile
    target.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(proc.stdout)) as bundle:
        try:
            bundle.extractall(str(target), filter="data")
        except TypeError:  # Python 3.11：无 filter 参数（HEAD 为本仓受信内容）
            bundle.extractall(str(target))
    return target, ""


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    platform = platform_repo()
    ledger = state_repo()

    # ① 工作副本面：清零
    live = anchored_modules(platform)
    if live is None:
        settle(["① tests/ 目录缺席（fixture）：%s" % platform], stage="fixture")
    if live:
        fail("① 工作副本 tests/ 仍有 workspaces 锚段模块（REQ-6 未清零）：%s" % live)

    with tempfile.TemporaryDirectory(prefix="t41-req6-") as scratch:
        head, error = head_tree(platform, scratch)
        if head is None:
            settle(["② git archive HEAD 失败，无法核对在案面：%s" % error], stage="fixture")

        # ② 在案面（HEAD）：同一判据必须成立——改了没提交=未交付
        inm = anchored_modules(head)
        if inm:
            fail("② HEAD 树 tests/ 仍有 workspaces 锚段模块（未入案/未提交）：%s" % inm)

        # ③ git 侧定义：HEAD 树内不得有 workspaces 条目（否则=把出生层塞进 git 绕闸）。
        # ls-tree 必须在真仓跑（解包面无 .git），解包内容再直接扫一遍双证。
        entries = git("ls-tree", "-r", "--name-only", "HEAD", "--", "workspaces",
                      cwd=platform)[1]
        tracked_head = [p for p in (head / "workspaces").rglob("*") if p.is_file()] \
            if (head / "workspaces").exists() else []
        if entries or tracked_head:
            fail("③ HEAD 树内出现 workspaces/ 条目（迁移不得靠把草稿塞进 git 达成）：%s"
                 % (sorted(str(p.relative_to(head)) for p in tracked_head)[:6] or entries[:200]))

        # ④ 迁移产物的在案可达性（形态无关）
        checks = 0
        for path in sorted((head / "tests").glob("test_*.py")):
            text = load_source(path)
            for spec_id, filename in STATE_ANCHOR.findall(text):
                checks += 1
                root = ledger / "specs" / spec_id
                if not root.is_dir():
                    fail("④ %s 引用的在案 spec 目录缺席：%s" % (path.name, spec_id))
                    continue
                versions = sorted((p for p in root.iterdir()
                                   if p.is_dir() and p.name.isdigit()),
                                  key=lambda p: int(p.name), reverse=True)
                found = any((v / "cases" / filename).is_file() if filename
                            else (v / "cases").is_dir() for v in versions) \
                    or any((v / filename).is_file() if filename else v.is_dir()
                           for v in versions)
                if filename and not found:
                    fail("④ %s 定位不到案体 %s（spec=%s 版本=%s）"
                         % (path.name, filename, spec_id, [v.name for v in versions]))
            for dirname in set(INTREE_ANCHOR.findall(text)):
                checks += 1
                d = head / "tests" / dirname
                if not d.is_dir():
                    fail("④ %s 指向 tests/%s 但该目录不在 HEAD 树（副本未提交）"
                         % (path.name, dirname))
                else:
                    manifest = d / "COPY_SOURCE.json"
                    if manifest.is_file():
                        import json
                        files = json.loads(manifest.read_text(encoding="utf-8"))["files"]
                        for rel, entry in files.items():
                            if not (head / "tests" / rel).is_file():
                                fail("④ 同源台账声明的副本缺席：%s" % rel)
                            else:
                                digest = __import__("hashlib").sha256(
                                    (head / "tests" / rel).read_bytes()).hexdigest()
                                if digest != entry["sha256"]:
                                    fail("④ 副本与台账漂移：%s" % rel)
        if not checks and not (live or inm):
            # 既无 workspaces 锚、又无在案源锚 = 清零是靠删案/改名绕开达成的，非迁移
            fail("④ tests/ 面既无 workspaces 锚也无在案源锚（形态 A/B 皆未落地，"
                 "清零疑为删案绕闸）")

        # ⑤ 新增件零绝对全局计数钉（只扫本轮迁移产物，不罚历史件）
        offenders = []
        for path in sorted((head / "tests").glob("*.py")):
            if "frozen_cases" not in path.name and "cases_t41" not in path.name:
                continue
            body = re.sub(r'"""(?:.|\n)*?"""', "", load_source(path))
            for pattern in ABSOLUTE_PIN_PATTERNS:
                for match in pattern.finditer(body):
                    offenders.append("%s: %s" % (path.name, match.group(0)))
        if offenders:
            fail("⑤ 迁移新增件出现绝对全局计数钉（§2.5 禁用反模式）：%s" % offenders[:6])

    settle()


if __name__ == "__main__":
    main()
