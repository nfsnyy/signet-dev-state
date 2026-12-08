# -*- coding: utf-8 -*-
"""case-retirement-integrity：REQ-1 退役完整性 + 冻结面零触碰（规格目标红）。

退役形态（本案钉死，取二选一之「移出 quick 层」）：两 wrapper 移入
`tests/_retired_t41/`——**该目录不放 __init__.py**，unittest.discover 不收集无
__init__ 的子目录（起草轮实证），既退出快速层，又保留文件与退役注记的可追溯性
（删除会丢掉注记载体，违背「必须留可追溯退役注记」）。

quick 全绿口径（本案断言面，按**红因归属**而非件数判定——§2.5 自指纪律）：
基线实测 quick=47 = 36 绿 + 11 非绿（T39 钉漂移红 1 + T40 锚缺席红 9 + #106 壳敏感错 1）。
本案处置面 = REQ-1 两钉 wrapper + #106 壳口径声明；其余红属**既有布局缺陷类**：
wrapper 锚路径指 `iteration-1/workspaces/…`，而该根被 `.git/info/exclude:7` 排除、
未被跟踪（`git ls-tree HEAD workspaces` 为空）→ clean checkout / 临时 worktree
一律取不到（本地绿仅因工作副本恰好留有该目录）。该类件数随宿主目录状态漂移，
故本案不写死名单，改为**从平台仓源码推导红因集合**（unresolvable_anchor_modules）：
整层红集中凡不在推导集内的模块即判"真回归"。归属与处置范围由裁决项 D-1 交 operator。

探针：
① 两 wrapper 已不在 quick 真实收集面（按收集 id 集合判定，非文件存在性）；
② 归档件在位、无 __init__.py、退役注记含 §15 #109 与规定语义双锚、无现役双份；
③ 两案体在 specs/ 冻结目录零触碰（逐件 sha256 对 frozen-baseline.json 恒等）；
④ 整层跑：退役对象不得红 + #106 壳口径须兑现 + 其余红必须全部落在推导出的
   既有锚缺席类内（出现无归因红 = 既有案零回归被破坏）；
⑤ #106 采 Git Bash 壳口径声明（规范文本落锚，卡面「择一钉死」兑现）。
"""
import ast
import json
import re
import sys
import tempfile
from pathlib import Path

from t41_probe import (clean_checkout, clean_env, discover_case_ids, fail, load_source,
                       platform_repo, run_python, settle, sha256_file, state_repo,
                       workspaces_anchor_modules)

RETIRED_DIR = "tests/_retired_t41"
TARGETS = ("test_conformance_signet_guard", "test_t40_zero_specialization_guard")
NOTE_TOKENS = ("#109", "案体钉值过期", "防漏交职能由自证锚承接")
FROZEN_CASES = [
    "specs/spec-1d5032be-134e-4913-aa5b-0c923af35adb/1/case-conformance-signet-guard.py",
    "specs/spec-1d5032be-134e-4913-aa5b-0c923af35adb/2/case-conformance-signet-guard.py",
    "specs/spec-36b34c92-f195-4a46-901b-64d33b836902/1/cases/case-zero-specialization-guard.py",
]
SHELL_MODULE = "test_git_credential_hygiene"
BASELINE = Path(__file__).resolve().parent / "frozen-baseline.json"


def anchor_relative_paths(tree):
    """从 AST 的 `/` 拼接链里取出 workspaces/… 形态的仓内相对路径片段。

    wrapper 的锚路径有两种写法：`PLATFORM / "workspaces" / "x" / "y"`（分段常量，
    T39/T40 现役形态）与 `"workspaces/x/y"` 单串字面。纯正则只能抓后者，故按
    表达式展平取常量序（避免把 `Path(__file__).parent` 之类的非字面段误当路径）。
    """
    relatives = []

    def flatten(node):
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            return flatten(node.left) + flatten(node.right)
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return [node.value]
        return []

    for node in ast.walk(tree):
        if not (isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div)):
            continue
        parts = flatten(node)
        if "workspaces" not in parts:
            continue
        tail = parts[parts.index("workspaces") + 1:]
        tail = [item for item in tail if not re.search(r"[:\\]", item)]
        if tail:
            relatives.append("/".join(["workspaces"] + tail))
    return sorted(set(relatives))


def unresolvable_anchor_modules(platform):
    """推导既有布局缺陷类：tests/test_*.py 里 workspaces/… 形态锚路径在本执行面
    不存在 → 该案之红属"锚缺席"类（既有缺陷，非本案引入的回归）。

    件数随宿主目录状态漂移，故按红因推导而非写死名单（§2.5 同纪律）。
    """
    modules = []
    for path in sorted((platform / "tests").glob("test_*.py")):
        tree = ast.parse(load_source(path))
        relatives = anchor_relative_paths(tree)
        if not relatives:
            continue
        if not all((platform / relative).exists() for relative in relatives):
            modules.append(path.stem)
    return sorted(modules)


def parse_red_blocks(text):
    """把 unittest 末段切成 {module: 失败正文}（按红因分类用，不靠件数）。

    形如 `FAIL: <method> (<module>.<Class>.<method>)` / `ERROR: <method> (...)`，
    正文取到下一个 FAIL/ERROR 头或分隔线为止。
    """
    blocks = {}
    pattern = re.compile(
        r"^(?:FAIL|ERROR): \S+ \((?P<id>[^)]+)\)\n(?P<body>.*?)"
        r"(?=^(?:FAIL|ERROR): |={15,}$|^-{15,}$)",
        re.MULTILINE | re.DOTALL)
    for match in pattern.finditer(text):
        module = match.group("id").split(".")[0]
        blocks.setdefault(module, "")
        blocks[module] += match.group("body") or ""
    return blocks


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    platform = platform_repo()
    ledger = state_repo()
    ids = discover_case_ids(platform, "quick")

    # ① 退出 quick 收集面
    for stem in TARGETS:
        if any(case_id.startswith("%s." % stem) for case_id in ids):
            fail("① %s 仍在 quick 收集面（未退役或退役未出收集面）" % stem)

    # ② 归档件与退役注记
    retired = platform / RETIRED_DIR
    if not retired.is_dir():
        fail("② 退役归档目录缺席：%s" % RETIRED_DIR)
    else:
        if (retired / "__init__.py").exists():
            fail("② 归档目录含 __init__.py → 重新入 discover 收集面，退役无效")
        for stem in TARGETS:
            path = retired / ("%s.py" % stem)
            if not path.is_file():
                fail("② 退役归档件缺席：%s" % path.relative_to(platform))
                continue
            text = load_source(path)
            for token in NOTE_TOKENS:
                if token not in text:
                    fail("② %s 退役注记缺语义锚「%s」" % (stem, token))
            if (platform / "tests" / ("%s.py" % stem)).exists():
                fail("② %s 仍在 tests/ 顶层（归档件与现役件不得双份并存）" % stem)

    # ③ 冻结案体零触碰（逐件哈希对基线快照）
    if not BASELINE.is_file():
        settle(["③ 基线快照缺席 %s（fixture）" % BASELINE.name], stage="fixture")
    snapshot = json.loads(BASELINE.read_text(encoding="utf-8"))
    for relative in FROZEN_CASES:
        source = ledger / relative
        if not source.is_file():
            fail("③ 冻结案体缺席：%s" % relative)
            continue
        parts = relative.split("/")
        key = "%s/%s" % (parts[1], "/".join(parts[2:]))
        declared = (snapshot.get("frozen_specs") or {}).get(key)
        if declared is None:
            fail("③ 基线快照未收录 %s（盘点缺口）" % relative)
        elif declared != sha256_file(source):
            fail("③ 冻结案体被改动 %s 基线=%s… 现值=%s…"
                 % (relative, declared[:12], sha256_file(source)[:12]))

    # ④ 整层跑（**干净检出 = HEAD 临时 clone，REQ-6 硬验收门面**）：单次整层
    # 执行同担两判据（返场卡超时纪律：全场只许一个整层探针，禁双跑同一现场）：
    #   REQ-1 面：退役对象不得红 + #106 壳口径兑现 + 无归因红=0（既有案零回归）；
    #   REQ-6 面：干净检出下 workspaces/ 天然缺席，凡仍锚该根的模块必红——本案改为
    #     直接判「AST 含 workspaces 锚段 = 空集」（形态集合判据，与红因归属同纪律，
    #     不写死件数/名单；红=0 是其推论，门实录见 evidence/req6-gate-*.out.txt）。
    anchor_form_live = set(workspaces_anchor_modules(platform))
    with tempfile.TemporaryDirectory(prefix="t41-clean-") as scratch:
        checkout = clean_checkout(platform, Path(scratch) / "head")
        anchor_form_head = set(workspaces_anchor_modules(checkout))
        result = run_python(["-m", "tests.run", "quick"], checkout,
                            env=clean_env(checkout, {"SIGNET_STATE_REPO": str(ledger)}),
                            timeout=1200)
    text = (result.stderr or "") + "\n" + (result.stdout or "")
    blocks = parse_red_blocks(text)
    red_modules = sorted(blocks)
    if not red_modules and "FAILED" not in text and "Ran " not in text:
        settle(["④ quick 整层执行无输出（rc=%s）" % result.returncode], stage="fixture")
    for stem in TARGETS:
        if stem in red_modules:
            fail("④ 退役对象仍红（应已退出收集面）：%s" % stem)
    if SHELL_MODULE in red_modules:
        fail("④ #106 字面环境未兑现：夹具已注入 Git usr/bin 而 askpass 案仍红"
             "（绿态基线实测 7/7、118.5s）")
    unattributed = [m for m in red_modules if m not in anchor_form_head
                    and m != SHELL_MODULE and m not in TARGETS]
    if unattributed:
        detail = []
        for module in unattributed[:6]:
            body = (blocks[module] or "").strip().splitlines()
            detail.append("%s: %s" % (module, (body[-1] if body else "-")[:110]))
        fail("④ 出现无法归因于 workspaces 锚形态类的回归红（既有案零回归被破坏）：%s" % detail)
    if anchor_form_live or anchor_form_head:
        fail("④ REQ-6 未清零：AST 含 workspaces 锚段的模块 工作副本=%s / HEAD=%s"
             "（判定按形态集合空集，禁写死名单）"
             % (sorted(anchor_form_live), sorted(anchor_form_head)))
    print("OBSERVATION 干净检出整层红=%d 模块 / workspaces 锚形态模块：工作副本=%d "
          "HEAD=%d（件数仅观察不作判定；判定=形态集合为空 + 红因归属）"
          % (len(red_modules), len(anchor_form_live), len(anchor_form_head)),
          file=sys.stderr)

    # ⑤ #106 壳口径声明落锚（规范文本）
    spec_text = load_source(platform / "doc" / "三件套编写规范.md")
    if "Git Bash" not in spec_text:
        fail("⑤ 规范缺 Git Bash 壳口径声明（§15 #106：卡面择一钉死项）")

    settle()


if __name__ == "__main__":
    main()
