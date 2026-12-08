# -*- coding: utf-8 -*-
"""case-paradigm-self-anchor：自证锚范式有效性——假仓两态对照（REQ-3①，规格目标红）。

命题（§15 #109 换轨依据的可机检形态）：同一扰动集下两把仪器对照——
  仪器 A「绝对全局等值钉」：断言 quick 层 collect 总数 == 基线值；
  仪器 B「自证锚」：断言**本规格自身**的（案 id 集合 + 案体 sha256 集合 + 派生案数）
  == contract/mapping 声明值。

四类扰动与期望真值表（本案逐条断言）：
  ① 他规格加案     → A 红（误伤）  ｜ B 绿（免伤）
  ② 他规格删案     → A 红（误伤）  ｜ B 绿（免伤）
  ③ 本规格漏交一案 → A 红          ｜ B 红（防漏交达成）
  ④ 本规格偷换案体 → A **绿**（漏检——旧量纲的真实盲区）｜ B 红（防偷换达成）

扰动在临时假仓**真实执行**（复制平台 tests/run.py + 造 family 文件 + 真跑
`python -m tests.run quick --collect-only` 与真收集面），非模拟推导。

红态根因（起草轮基线）：doc/三件套编写规范.md 尚无 §2.5 自证锚范式与「禁用反模式」
条目 → 范式文本锚红；四态对照仪器结论现行即绿（守护 B 形态本身成立，A 的盲区由④实证）。
"""
import ast
import json
import shutil
import sys
import tempfile
from pathlib import Path

from t41_probe import (fail, load_source, platform_repo, run_python, settle,
                       sha256_file)

FAMILY_PREFIX = "test_own_a"
CASE_TIMEOUT_SECONDS = 180


def case_source(marker):
    return ("# -*- coding: utf-8 -*-\nimport unittest\n\n\n"
            "class OwnCase(unittest.TestCase):\n    layer = 'quick'\n\n"
            "    def test_%s(self):\n        self.assertTrue(True)\n" % marker)


def foreign_source(cls, marker):
    return ("# -*- coding: utf-8 -*-\nimport unittest\n\n\n"
            "class %sCase(unittest.TestCase):\n    layer = 'quick'\n\n"
            "    def test_%s(self):\n        self.assertTrue(True)\n" % (cls, marker))


def write(path, text):
    path.write_text(text, encoding="utf-8", newline="\n")


def build_fake_repo(platform, root):
    tests = root / "tests"
    tests.mkdir(parents=True, exist_ok=True)
    write(tests / "__init__.py", "")
    shutil.copyfile(platform / "tests" / "run.py", tests / "run.py")
    write(tests / ("%s1.py" % FAMILY_PREFIX), case_source("one"))
    write(tests / ("%s2.py" % FAMILY_PREFIX), case_source("two"))
    write(tests / "test_foreign_b1.py", foreign_source("Foreign", "alpha"))
    return tests


def collect(root):
    """返回 (quick collect 数, 本族案 id 有序表, 本族文件 sha256 有序表)。"""
    result = run_python(["-m", "tests.run", "quick", "--collect-only"], root,
                        timeout=CASE_TIMEOUT_SECONDS)
    count = None
    for line in reversed((result.stdout or "").strip().splitlines()):
        try:
            payload = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(payload, dict) and "count" in payload:
            count = payload["count"]
            if payload.get("ok") is not True:
                return None, [], []
            break
    ids, hashes = [], []
    for path in sorted((root / "tests").glob("%s*.py" % FAMILY_PREFIX)):
        hashes.append(sha256_file(path))
        tree = ast.parse(load_source(path))
        for node in tree.body:
            if not isinstance(node, ast.ClassDef):
                continue
            for item in node.body:
                if isinstance(item, ast.FunctionDef) and item.name.startswith("test"):
                    ids.append("tests.%s.%s.%s" % (path.stem, node.name, item.name))
    return count, sorted(ids), sorted(hashes)


def instrument_global(baseline_count, current_count):
    """仪器 A：绝对全局等值钉（绿 == 总数与基线相等）。"""
    return current_count == baseline_count


def instrument_self_anchor(declared_ids, declared_hashes, actual_ids, actual_hashes):
    """仪器 B：自证锚（案集合 + 案体哈希集合 + 派生案数三件齐对）。"""
    if set(actual_ids) != set(declared_ids):
        return False
    if set(actual_hashes) != set(declared_hashes):
        return False
    if len(actual_ids) != len(declared_ids):
        return False
    return True


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    platform = platform_repo()
    root = Path(tempfile.mkdtemp(prefix="t41-selfanchor-"))
    try:
        build_fake_repo(platform, root)
        baseline_count, declared_ids, declared_hashes = collect(root)
        if baseline_count is None:
            settle(["假仓 quick collect 建立失败（fixture）"], stage="fixture")
        if baseline_count != 3:
            fail("假仓基线 collect=%s 期望 3（本族 2 + 他族 1）——扰动分母失真" % baseline_count)
        if len(declared_ids) != 2 or len(declared_hashes) != 2:
            fail("自证锚声明集异常 ids=%d hashes=%d 期望 2/2" % (len(declared_ids),
                                                                len(declared_hashes)))

        probes = []

        # ① 他规格加案
        write(root / "tests" / "test_foreign_b2.py", foreign_source("Foreign2", "beta"))
        count, ids, hashes = collect(root)
        probes.append(("他规加案", instrument_global(baseline_count, count),
                       instrument_self_anchor(declared_ids, declared_hashes, ids, hashes)))
        (root / "tests" / "test_foreign_b2.py").unlink()

        # ② 他规格删案
        (root / "tests" / "test_foreign_b1.py").unlink()
        count, ids, hashes = collect(root)
        probes.append(("他规删案", instrument_global(baseline_count, count),
                       instrument_self_anchor(declared_ids, declared_hashes, ids, hashes)))
        write(root / "tests" / "test_foreign_b1.py", foreign_source("Foreign", "alpha"))

        # ③ 本规格漏交一案
        (root / "tests" / ("%s2.py" % FAMILY_PREFIX)).unlink()
        count, ids, hashes = collect(root)
        probes.append(("本规漏交", instrument_global(baseline_count, count),
                       instrument_self_anchor(declared_ids, declared_hashes, ids, hashes)))
        write(root / "tests" / ("%s2.py" % FAMILY_PREFIX), case_source("two"))

        # ④ 本规格偷换案体（案数/案名全不变，仅字节变）——旧量纲的漏检面
        victim = root / "tests" / ("%s1.py" % FAMILY_PREFIX)
        write(victim, case_source("one").replace(
            "self.assertTrue(True)", "self.assertTrue(True)  # tampered"))
        count, ids, hashes = collect(root)
        probes.append(("本规偷换", instrument_global(baseline_count, count),
                       instrument_self_anchor(declared_ids, declared_hashes, ids, hashes)))
        tampered_count = count

        expected = {"他规加案": (False, True), "他规删案": (False, True),
                    "本规漏交": (False, False), "本规偷换": (True, False)}
        for name, a_green, b_green in probes:
            want_a, want_b = expected[name]
            if bool(a_green) is not want_a:
                fail("扰动「%s」仪器 A（绝对全局钉）绿=%s 期望绿=%s" % (name, a_green, want_a))
            if bool(b_green) is not want_b:
                fail("扰动「%s」仪器 B（自证锚）绿=%s 期望绿=%s" % (name, b_green, want_b))
        if tampered_count != baseline_count:
            fail("④ 偷换态 collect 应恒等于基线 %s 而得 %s——仪器 A 漏检前提被破坏"
                 % (baseline_count, tampered_count))

        # 文本互洽锚：规范声明的量纲必须与本案仪器 B 形态一致（新范式，起草轮基线红）
        spec_text = load_source(platform / "doc" / "三件套编写规范.md")
        if "案数 + 案体 sha256 集合" not in spec_text:
            fail("规范未声明自证锚量纲「案数 + 案体 sha256 集合」——与仪器 B 形态不互洽"
                 "（REQ-2① 待成文）")
        if "禁用反模式" not in spec_text:
            fail("规范未把绝对全局计数钉列为「禁用反模式」——仪器 A 的禁用依据缺席"
                 "（REQ-2② 待成文）")

        settle()
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    main()
