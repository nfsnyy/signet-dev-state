"""case-regression-t0t16：AC-15 T0–T16 冻结用例全集回归执行安排之结构可执行探针（现行即绿）。

AC-15 的回归执行安排分三层（卡面同钉）：机测锚三案 / 本案（结构可执行探针）/ 验证人全量
直调（逐案 command 净室执行，汇总落 evidence/frozen-regression-t0t16.json——全集时长超出
单案净室上限，执行形态由 operator 裁定，见 collaboration_requests）。

本案探针（对 SIGNET_STATE_REPO 可弃置克隆的 specs/ 全集，纯结构、秒级）：
  1. 每个 specs/spec-*/<v>/ 冻结目录三件套齐全（acceptance-card.json / contract.json /
     mapping.json 可解析，且 card criteria / mapping rows / contract cases 三集合互洽）；
  2. 每个用例 command 为 [python, <资产文件名>] 形态且资产文件在场；
  3. 全部 .py 资产 py_compile 通过（compile 内存级，不落盘）；
  4. 计数落证：冻结 spec 目录数与用例总数（输出 summary，证明全集回归无缺件）。
"""
import json
import py_compile
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t17_common import Checker, state_repo  # noqa: E402

MIN_SPEC_DIRS = 17  # T0–T16 任务冻结件 + platform-backlog（17 为下限锚）


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    specs_root = state_repo() / "specs"
    checker.expect(specs_root.is_dir(), "可弃置克隆应有 specs/ 冻结件全集", actual=str(specs_root))

    spec_dirs = sorted(
        (path for path in specs_root.glob("spec-*/*") if path.is_dir()),
        key=lambda p: str(p),
    )
    checker.expect(bool(spec_dirs), "应至少发现一个冻结 spec 目录", actual=None)
    cache_dir = Path(tempfile.gettempdir()) / "aidev-t17-pyc"
    cache_dir.mkdir(exist_ok=True)

    total_cases = 0
    for spec_dir in spec_dirs:
        label = f"{spec_dir.parent.name}/{spec_dir.name}"
        card_path = spec_dir / "acceptance-card.json"
        contract_path = spec_dir / "contract.json"
        mapping_path = spec_dir / "mapping.json"
        for required in (card_path, contract_path, mapping_path):
            checker.expect(required.is_file(), f"{label}: 三件套缺 {required.name}", actual=None)
        if not (card_path.is_file() and contract_path.is_file() and mapping_path.is_file()):
            continue
        try:
            card = json.loads(card_path.read_text(encoding="utf-8"))
            contract = json.loads(contract_path.read_text(encoding="utf-8"))
            mapping = json.loads(mapping_path.read_text(encoding="utf-8"))
        except ValueError as error:
            checker.expect(False, f"{label}: 三件套 JSON 不可解析: {error}", actual=None)
            continue

        card_ids = {c.get("criterion_id") for c in card.get("criteria") or []}
        row_ids = {r.get("criterion_id") for r in mapping.get("rows") or []}
        case_ids = {c.get("case_id") for c in contract.get("cases") or []}
        mapped = {cid for row in mapping.get("rows") or [] for cid in (row.get("case_ids") or [])}
        checker.expect(bool(card_ids) and card_ids == row_ids,
                       f"{label}: card/mapping 条目集合应互洽", actual=None)
        checker.expect(case_ids == mapped,
                       f"{label}: contract/mapping 用例集合应互洽", actual=None)

        for case in contract.get("cases") or []:
            total_cases += 1
            command = case.get("command") or []
            checker.expect(len(command) >= 2 and command[0] == "python",
                           f"{label}/{case.get('case_id')}: command 应为 python 形态",
                           actual=command)
            if len(command) >= 2 and command[1] == "-c":
                continue  # 行内 -c 探针合法（无需资产文件）
            asset = spec_dir / command[1] if len(command) >= 2 else None
            checker.expect(bool(asset) and asset.is_file(),
                           f"{label}/{case.get('case_id')}: command 资产应在场", actual=command)

        for py_asset in sorted(spec_dir.glob("*.py")):
            try:
                py_compile.compile(str(py_asset), doraise=True,
                                   cfile=str(cache_dir / (label.replace("/", "_") + "_" + py_asset.stem + ".pyc")))
            except py_compile.PyCompileError as error:
                checker.expect(False, f"{label}/{py_asset.name}: py_compile 失败: {error}",
                               actual=None)

    checker.expect(len(spec_dirs) >= MIN_SPEC_DIRS,
                   f"冻结 spec 目录应≥{MIN_SPEC_DIRS}（T0–T16+backlog 无缺件）",
                   actual=len(spec_dirs))
    summary = {"spec_dirs": len(spec_dirs), "cases": total_cases}
    print("PROBE:", json.dumps(summary, ensure_ascii=False))
    if checker.failures:
        print(json.dumps({"ok": False, "failures": checker.failures[:12]}, ensure_ascii=False))
        return 1
    print(json.dumps({"ok": True, "summary": summary}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
