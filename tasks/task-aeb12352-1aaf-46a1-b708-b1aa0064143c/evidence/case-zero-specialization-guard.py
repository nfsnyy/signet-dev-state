# -*- coding: utf-8 -*-
"""case-zero-specialization-guard：零特判结构守卫 + 计数钉（REQ-4③④，规格目标红）。

守卫口径以**修复后形态**定案（§15 #107：存量 _probe_body 白名单本身就是待清理面）
——对 aidev/conformance.py 做 AST 扫描，**docstring 豁免**（文档叙述业务路径是
#38① 成文义务，非执行逻辑）：

must-not（执行态字符串常量）：
① 以 "/" 开头的具体业务路径字面量，或含 "/api/" 子串；
② signet 资源名供给字面：users.json / conf-probe / hints.md（探测账号前缀、
   凭据存储名、探测文档名——三者应经探测资源供给通道注入，不住引擎源码）；
③ 比较运算 operand 不再出现以 / 开头的字面量（钉名路径白名单分支退役）；
④ 平台侧引用面零断裂：signet_client/ 与 tests/ 不得 import conformance 私有
   函数（_probe_body/_probe_account 等），local_verify 装载面与 configure_probes
   公开签名保持可用；
⑤ 计数钉：快速层 collect = 47（起草轮实测 38 + 本任务九案 wrapper 入
   tests/ quick 层随动：38+9=47，wrapper 范式=T39 test_conformance_* 子进程壳，
   案体在 workspaces/t40-draft/draft/cases/ 下按仓根相对定位）。

豁免（待裁决 D-2，不在本守卫 must-not 面内）："signet_session" cookie 名、
"sigt"/"Bearer" 运载前缀、占位值字面 "conformance-probe"——属探测协议运载面而非
业务路径特化；如需纳入口径由 operator 裁决后 refreeze 收紧。
"""
import ast
import json
import subprocess
import sys
from pathlib import Path

from t40_probe import PLATFORM, settle

TARGET = Path(PLATFORM) / "aidev" / "conformance.py"
QUICK_PIN = 47


def _docstring_ids(tree):
    """module/class/function 的 docstring 常量节点 id 集合（扫描豁免面）。"""
    ids = set()

    def check_body(body):
        if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) \
                and isinstance(body[0].value.value, str):
            ids.add(id(body[0].value))

    check_body(tree.body)
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            check_body(node.body)
    return ids


def code_literals(tree):
    skip = _docstring_ids(tree)
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) \
                and id(node) not in skip:
            yield node


def compare_string_operands(tree):
    skip = _docstring_ids(tree)
    for node in ast.walk(tree):
        if isinstance(node, ast.Compare):
            for operand in [node.left] + list(node.comparators):
                if isinstance(operand, ast.Constant) and isinstance(operand.value, str) \
                        and id(operand) not in skip:
                    yield operand


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []

    source = TARGET.read_text(encoding="utf-8")
    tree = ast.parse(source)

    # ---- ① 零业务路径字面量 ----
    path_literals = sorted({n.value for n in code_literals(tree)
                            if n.value.startswith("/") and len(n.value) > 1})
    if path_literals:
        failures.append(f"conformance.py 执行态含业务路径字面量: {path_literals[:8]}"
                        "（§15 #107 零特判违例；红态根因=存量 _probe_body 四路钉白名单）")
    api_substrings = sorted({n.value for n in code_literals(tree) if "/api/" in n.value})
    if api_substrings:
        failures.append(f"conformance.py 执行态字符串含 /api/ 子串: {api_substrings[:8]}")

    # ---- ② 零 signet 资源名供给字面 ----
    for token, label in (("users.json", "凭据存储名（REQ-3 作用域错位面）"),
                         ("conf-probe", "探测账号前缀供给"),
                         ("hints.md", "探测文档名供给（PROBE_DOC_NAME）")):
        hits = sorted({n.value for n in code_literals(tree) if token in n.value})
        if hits:
            failures.append(f"conformance.py 执行态残留 {label} 字面: {hits[:5]}"
                            "——应改经探测资源供给通道注入，引擎零 signet 先验")

    # ---- ③ 白名单分支退役 ----
    cmp_hits = sorted({n.value for n in compare_string_operands(tree)
                       if n.value.startswith("/") and len(n.value) > 1})
    if cmp_hits:
        failures.append(f"钉名路径白名单分支残留（比较字面 operand）: {cmp_hits[:8]}")

    # ---- ④ 平台侧引用面零断裂 ----
    grep = subprocess.run(
        ["git", "grep", "-n", "-E",
         r"conformance\s+import|from\s+\.conformance|_probe_body|_probe_account|_probe_doc_body",
         "--", "signet_client", "tests"],
        cwd=str(PLATFORM), capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=60, check=False)
    if grep.returncode not in (0, 1):
        failures.append(f"引用面扫描失败 rc={grep.returncode}: {(grep.stderr or '')[:150]}")
    illegal = [line for line in (grep.stdout or "").splitlines()
               if re_compile_private(line)]
    if illegal:
        failures.append(f"conformance 私有函数被外部引用（重构同步面）: {illegal[:6]}")

    # 公开装载面可用
    from aidev import conformance
    if not callable(getattr(conformance, "check_contract", None)):
        failures.append("check_contract 公开入口缺席")
    if not callable(getattr(conformance, "configure_probes", None)):
        failures.append("configure_probes 公开注入面缺席")

    # ---- ⑤ 计数钉 ----
    completed = subprocess.run(
        [sys.executable, "-X", "utf8", "-m", "tests.run", "quick", "--collect-only"],
        cwd=str(PLATFORM), capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=240, check=False)
    count = None
    for line in reversed((completed.stdout or "").strip().splitlines()):
        try:
            count = json.loads(line).get("count")
            break
        except (ValueError, AttributeError):
            continue
    if count != QUICK_PIN:
        failures.append(f"计数钉漂移：快速层 collect={count}，钉={QUICK_PIN}"
                        "（起草轮实测 38；本 worktree 九案 wrapper 已入 tests/ quick 层"
                        "——38+9=47，缺案或多案皆属随动破坏）")

    settle(failures)


def re_compile_private(line):
    return "_probe_body" in line or "_probe_account" in line or "_probe_doc_body" in line


if __name__ == "__main__":
    main()
