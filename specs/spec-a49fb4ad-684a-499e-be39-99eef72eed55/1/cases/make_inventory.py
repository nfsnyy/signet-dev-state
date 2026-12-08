# -*- coding: utf-8 -*-
"""生成 T41 语义变更失效面盘点（REQ-2 规范语义变更 → 卡面纪律硬要求，只读取证）。

盘点口径（hints「计数钉失效面盘点必须全扫历史冻结案体内嵌钉」条的机械化）：
扫描面 = specs/ 全部冻结案体 + specs/ 全部卡面文本 + tests/ 现役 + 双 skill + 规范 +
hints + dispatch-card 模板，凡「对全仓聚合数作等值断言」的形态逐件登记，
每条给出：所在面 / 证据（行号+字面）/ 是否被新范式证伪 / 处置 / 承载验收锚。

幂等重写：python -X utf8 make_inventory.py → cases/invalidation-inventory.json
"""
import json
import re
from pathlib import Path

CASES_DIR = Path(__file__).resolve().parent
DRAFT = CASES_DIR.parent
OUTER = DRAFT.parents[2]   # 辅助开发平台/
ITER = OUTER / "iteration-1"
STATE = OUTER / "signet-dev-state"
OUT = CASES_DIR / "invalidation-inventory.json"

# 绝对全局计数钉的四种形态（新范式禁用面）
PATTERNS = (
    ("quick-pin-eq", re.compile(r"(collect|QUICK_PIN)[^#\n]{0,24}(==|!=|=)\s*(2[0-9]|3[0-9]|4[0-9]|5[0-9])\b")),
    ("pin-prose", re.compile(r"(钉|pin)\s*[=＝→]\s*(2[0-9]|3[0-9]|4[0-9]|5[0-9])\b", re.IGNORECASE)),
    ("count-pin-mention", re.compile(r"计数钉")),
    ("card-pin-text", re.compile(r"(快速层|quick)\s*(collect)?\s*[=＝]\s*(2[0-9]|3[0-9]|4[0-9]|5[0-9])\b")),
    ("count-compare", re.compile(r"count\s*(==|!=)\s*\d+")),
)
FACES = (
    ("specs-frozen-cases", STATE / "specs", ("case-*.py",)),
    ("specs-cards", STATE / "specs", ("acceptance-card.json", "task-draft.md", "mapping.json")),
    ("platform-tests", ITER / "tests", ("*.py",)),
    ("norms", ITER / "doc", ("三件套编写规范.md", "operator手册.md")),
    ("skills", ITER / "skills", ("SKILL.md", "*.md")),
    ("hints", STATE, ("hints.md",)),
    ("dispatch-template", ITER / "skills" / "aidev-operator" / "references", ("*.md",)),
)
# 已被本案三件套显式处置的项（REQ-1 退役两件套 + REQ-4 hints 两条）
HANDLED = {
    "platform-tests::tests/test_conformance_signet_guard.py": "REQ-1：移入 tests/_retired_t41/（退役注记）",
    "platform-tests::tests/test_t40_zero_specialization_guard.py": "REQ-1：移入 tests/_retired_t41/（退役注记）",
}


def scan_face(face, root, globs):
    items = []
    if not root.is_dir():
        return items
    for pattern in globs:
        for path in sorted(root.rglob(pattern)):
            if not path.is_file() or "__pycache__" in path.parts:
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            hits = []
            for lineno, line in enumerate(text.splitlines(), 1):
                for kind, pattern_re in PATTERNS:
                    if pattern_re.search(line):
                        hits.append({"line": lineno, "kind": kind,
                                     "text": line.strip()[:200]})
                        break
            if hits:
                items.append({
                    "face": face,
                    "path": path.relative_to(OUTER).as_posix(),
                    "hits": hits[:12],
                    "hit_count": len(hits),
                })
    return items


def scan_anchor_sites():
    """REQ-6 面：workspaces 字面提及站点（tests/ 用 AST 精判锚段，文本面用正则）。"""
    items = []
    for path in sorted((ITER / "tests").glob("test_*.py")):
        text = path.read_text(encoding="utf-8", errors="replace")
        hits = [{"line": n, "kind": "workspaces-anchor",
                 "text": line.strip()[:160]}
                for n, line in enumerate(text.splitlines(), 1)
                if '"workspaces"' in line]
        if hits:
            items.append({"face": "workspaces-anchor-sites",
                          "path": path.relative_to(OUTER).as_posix(),
                          "hits": hits, "hit_count": len(hits),
                          "stale_after": "REQ-6 迁移后本 wrapper 不再锚出生层（描述成历史）"})
    for face, root, globs in (
            ("workspaces-anchor-sites::hints", STATE, ("hints.md",)),
            ("workspaces-anchor-sites::docs", ITER / "doc", ("*.md",)),
            ("workspaces-anchor-sites::skills", ITER / "skills", ("*.md",)),
            ("workspaces-anchor-sites::template",
             ITER / "skills" / "aidev-operator" / "references", ("*.md",))):
        if not root.is_dir():
            continue
        for f in sorted(root.rglob("*")):
            if not f.is_file() or f.suffix != ".md":
                continue
            try:
                text = f.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            hits = [{"line": n, "kind": "workspaces-mention",
                     "text": line.strip()[:160]}
                    for n, line in enumerate(text.splitlines(), 1)
                    if "workspaces" in line]
            if hits:
                items.append({"face": face, "path": f.relative_to(OUTER).as_posix(),
                              "hits": hits[:12], "hit_count": len(hits)})
    return items


def main():
    faces = {}
    for face, root, globs in FACES:
        faces[face] = scan_face(face, root, globs)
    faces["workspaces-anchor-sites"] = scan_anchor_sites()
    total = sum(len(v) for v in faces.values())
    document = {
        "schema": 1,
        "note": "T41 语义变更失效面盘点（REQ-2 新范式证伪面 + REQ-6 workspaces 锚站点面；机器扫描可复现，"
                "由 case-frozen-face-zero-touch 逐件对账）",
        "faces": faces,
        "totals": {"files": total,
                   "lines": sum(item["hit_count"] for v in faces.values() for item in v)},
        "disposition": {
            "in_scope_retire": sorted(HANDLED),
            "retire_actions": HANDLED,
            "migrate_actions": {
                "modules": ["tests/test_conformance_external_sut.py", "tests/test_conformance_override.py", "tests/test_surface_schema_c2.py", "tests/test_t40_client_package_031.py", "tests/test_t40_external_project_effect_baseline.py", "tests/test_t40_probe_account_scope.py", "tests/test_t40_probe_body_by_declaration.py", "tests/test_t40_probe_declaration_c2.py", "tests/test_t40_probe_path_generality.py", "tests/test_t40_signet_legacy_parity.py", "tests/test_t40_signet_orchestration_parity.py"],
                "action": "REQ-6：workspaces 出生层锚 → 在案源（形态 A/B 待裁，"
                          "参考实现 draft/fix_form_a.py / fix_form_b.py；判据按 AST "
                          "形态集合，本清单仅取证叙述非等值断言）",
                "retired_overlap": ["tests/test_conformance_signet_guard.py",
                                     "tests/test_t40_zero_specialization_guard.py",
                                     "REQ-1 已退役 2 件不重复列举（静态锚共 13 件）"]},
            "dormant_pins": "specs/ 历史冻结件内嵌钉随各自 verify 一次性跑过后休眠——"
                            "owner 裁定不回填（需求边界 §24③ 惯例），本案零触碰冻结目录",
            "norm_side": "规范 §2.5 + operator §7.12 + agent 条款 = 新合同强制，历史件不回填",
        },
    }
    OUT.write_text(json.dumps(document, ensure_ascii=False, sort_keys=True, indent=1) + "\n",
                   encoding="utf-8", newline="\n")
    print("written:", OUT)
    for face, items in faces.items():
        print("  %-22s files=%d lines=%d" % (face, len(items),
                                             sum(i["hit_count"] for i in items)))


if __name__ == "__main__":
    main()
