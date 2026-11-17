"""selfcheck_three_piece：T17 起草三件套自检（提交前直调冒烟的一部分）。

自检项：
  1. 三件套 JSON 可解析；card/mapping/contract 三者 id 集合互洽（一案一行、每 AC 恰覆盖一次、
     manual 行不挂案、safety-veto 行 manual=false）；
  2. contract 资产清单哈希与文件实容一致（c3.asset_hash_mismatch 预演）；
  3. 用例 fixtures 文件存在且含 command 首参；expect 两键齐全；
  4. 平台 freeze 门链 in-proc 全量预演（aidev.specs.validate_three_piece +
     validate_interfaces_presence + validate_traceability，临时 git 仓 +
     requirements/multi-project-support/requirement.md 夹具 + interface_class=true）——
     红在此暴露，不流入 freeze。
平台仓经 SIGNET_PLATFORM_REPO env 定位，零硬编码。
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

CONTRACT_DIR = Path(__file__).resolve().parent.parent / "contract"
REQUIREMENT_SOURCE = Path(os.environ["SIGNET_PLATFORM_REPO"]).parent / "signet-dev-state" / "requirements" / "multi-project-support" / "requirement.md"


def load(name):
    return json.loads((CONTRACT_DIR / name).read_text(encoding="utf-8"))


def failures_structural(card, contract, mapping):
    failures = []
    card_ids = [c["criterion_id"] for c in card["criteria"]]
    row_ids = [r["criterion_id"] for r in mapping["rows"]]
    if sorted(card_ids) != sorted(row_ids):
        failures.append(f"card/mapping 条目集合不一致: card={sorted(card_ids)} rows={sorted(row_ids)}")
    if len(set(row_ids)) != len(row_ids):
        failures.append("mapping 存在重复条目行")
    case_ids = [c["case_id"] for c in contract["cases"]]
    mapped = [cid for row in mapping["rows"] for cid in row["case_ids"]]
    if sorted(case_ids) != sorted(mapped):
        failures.append(f"contract/mapping 用例集合不一致: cases={sorted(case_ids)} mapped={sorted(mapped)}")
    if len(set(mapped)) != len(mapped):
        failures.append("存在跨行用例（一案不可跨行）")
    for row in mapping["rows"]:
        if row["manual"] and row["case_ids"]:
            failures.append(f"{row['criterion_id']}: manual 行挂了用例")
        if not row["manual"] and not row["case_ids"]:
            failures.append(f"{row['criterion_id']}: 机测行无用例")
    strengths = {c["criterion_id"]: c["strength"] for c in card["criteria"]}
    for row in mapping["rows"]:
        if strengths.get(row["criterion_id"]) == "safety-veto" and row["manual"] is not False:
            failures.append(f"{row['criterion_id']}: safety-veto 行必须 manual=false（机测+人工复跑）")
    for case in contract["cases"]:
        expect = case.get("expect") or {}
        if "exit_code" not in expect or "stdout_contains" not in expect:
            failures.append(f"{case['case_id']}: expect 缺 exit_code/stdout_contains")
        command_file = case["command"][1]
        fixtures = case.get("fixtures") or []
        if command_file not in fixtures:
            failures.append(f"{case['case_id']}: fixtures 未含 command 文件 {command_file}")
        for fixture in fixtures:
            if not (CONTRACT_DIR / fixture).is_file():
                failures.append(f"{case['case_id']}: fixture 缺失 {fixture}")
    for dep in contract["environment"].get("dependency_files") or []:
        if not (CONTRACT_DIR / dep).is_file():
            failures.append(f"dependency_files 缺失 {dep}")
    for required in ("SIGNET_BASE_URL", "SIGNET_STATE_REPO", "SIGNET_PLATFORM_REPO"):
        if required not in contract["environment"]["allowed_env"]:
            failures.append(f"allowed_env 缺 {required}")
    for name, digest in (contract.get("assets") or {}).items():
        path = CONTRACT_DIR / name
        if not path.is_file():
            failures.append(f"资产缺失 {name}")
            continue
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != digest:
            failures.append(f"{name}: 清单哈希不符（漏改清单即 c3.asset_hash_mismatch）")
    return failures


def rehearsal_freeze_gates(card, contract, mapping):
    """平台 freeze 门链 in-proc 全量预演（c1-c7 + interfaces 门 + c6 追溯）。"""
    failures = []
    platform = os.environ["SIGNET_PLATFORM_REPO"]
    sys.path.insert(0, platform)
    import importlib
    specs = importlib.import_module("aidev.specs")
    with tempfile.TemporaryDirectory(prefix="aidev-t17-selfcheck-") as tmp:
        repo = Path(tmp) / "repo"
        repo.mkdir()
        subprocess.run(["git", "init", str(repo)], capture_output=True, check=True)
        req_dir = repo / "requirements" / "multi-project-support"
        req_dir.mkdir(parents=True)
        req_dir.joinpath("requirement.md").write_text(
            REQUIREMENT_SOURCE.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
        card_file = Path(tmp) / "acceptance-card.json"
        contract_file = Path(tmp) / "contract.json"
        mapping_file = Path(tmp) / "mapping.json"
        card_file.write_text(json.dumps(card, ensure_ascii=False, indent=1), encoding="utf-8")
        contract_file.write_text(json.dumps(contract, ensure_ascii=False, indent=1), encoding="utf-8")
        mapping_file.write_text(json.dumps(mapping, ensure_ascii=False, indent=1), encoding="utf-8")
        # dependency_files 与资产按契约同目录解析（c3 预演忠实复刻 freeze 布局）
        (Path(tmp) / "task-draft.md").write_bytes(
            (CONTRACT_DIR / "task-draft.md").read_bytes())
        metadata = {"interface_class": True, "requirement": "multi-project-support"}
        try:
            specs.validate_three_piece(card, contract, mapping, None, str(contract_file))
        except Exception as error:  # noqa: BLE001
            failures.append(f"validate_three_piece 拒绝: {getattr(error, 'code', '?')} {error}")
            return failures
        try:
            specs.validate_interfaces_presence(metadata, contract)
        except Exception as error:  # noqa: BLE001
            failures.append(f"validate_interfaces_presence 拒绝: {getattr(error, 'code', '?')} {error}")
        try:
            specs.validate_traceability(str(repo), metadata, card)
        except Exception as error:  # noqa: BLE001
            failures.append(f"validate_traceability 拒绝: {getattr(error, 'code', '?')} {error}")
    return failures


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    card = load("acceptance-card.json")
    contract = load("contract.json")
    mapping = load("mapping.json")
    failures = failures_structural(card, contract, mapping)
    failures += rehearsal_freeze_gates(card, contract, mapping)
    summary = {
        "criteria": len(card["criteria"]),
        "cases": len(contract["cases"]),
        "endpoints": len((contract.get("interfaces") or {}).get("endpoints") or []),
        "forms": len((contract.get("interfaces") or {}).get("forms") or []),
        "events": len((contract.get("interfaces") or {}).get("events") or []),
        "assets": len(contract.get("assets") or {}),
    }
    if failures:
        print(json.dumps({"ok": False, "failures": failures, "summary": summary}, ensure_ascii=False))
        return 1
    print(json.dumps({"ok": True, "summary": summary}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
