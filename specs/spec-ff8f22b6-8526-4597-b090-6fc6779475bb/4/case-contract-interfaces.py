"""AC-06/AC-07：本契约结构自验——内部重构任务 interfaces 显式为空、环境白名单、
一案一行与资产 hash 自洽（must，现行即绿；T20 自体版的 T21 定向版）。

与 T20 版的关系：保留 T20 版探针全集（interfaces/环境/dependency_files/一案一行/
资产 hash/T18 23 案全集核对），仅改动定向逻辑与钉名集合——优先匹配
contract_id == CONTRACT_ID 的本任务 contract，并新增 T20 原生回归案 id 全集核对
探针（T21 机测三集合的完整性自证）。
"""
import hashlib
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t21_common import report  # noqa: E402

HERE = Path(__file__).resolve().parent
CONTRACT_ID = "t21-core-modularization-contract"
MY_ASSETS = ("case-contract-interfaces.py", "case_t21_common.py")
T18_CASE_IDS = {
    "case-submit-report",
    "case-submit-shape-a", "case-submit-shape-b", "case-submit-shape-c",
    "case-submit-remote-objects", "case-submit-source-pin",
    "case-verify-worktree",
    "case-verify-pin-positive", "case-verify-pin-tamper",
    "case-code-credentials",
    "case-main-advanced-reject", "case-main-advanced-reverify",
    "case-merge-conflict",
    "case-close-ship", "case-close-retry", "case-close-recovery",
    "case-regression-builtin", "case-regression-t17", "case-regression-project-draft",
    "case-gates-regression", "case-gates-regression-b",
    "case-self-target-form", "case-contract-interfaces",
}
T20_CASE_IDS = {
    "case-structure-routes",
    "case-structure-imports",
    "case-structure-createapp",
    "case-baseline-count",
    "case-behavior-smoke",
}
T21_CASE_IDS = {
    "case-structure-projects",
    "case-structure-client",
    "case-structure-boundary",
    "case-cli-smoke",
    "case-diff-scope",
    "case-step-commits",
}


def frozen_spec_dir():
    """定位本案在验的最新冻结版本；同一 contract_id 多版本共存时不得回落旧版。"""
    try:
        digests = {name: hashlib.sha256((HERE / name).read_bytes()).hexdigest() for name in MY_ASSETS}
    except OSError:
        return HERE
    state_repo = os.environ.get("SIGNET_STATE_REPO")
    candidates = []
    if state_repo:
        for contract_path in sorted(Path(state_repo).glob("specs/*/*/contract.json")):
            try:
                document = json.loads(contract_path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            assets = document.get("assets") or {}
            if all(assets.get(name) == digest for name, digest in digests.items()):
                candidates.append((contract_path.parent, document))
    if not candidates:
        return HERE
    own = [item for item in candidates if item[1].get("contract_id") == CONTRACT_ID]
    selected = own or candidates
    return max(selected, key=lambda item: int(item[0].name))[0]


def main():
    started = time.monotonic()
    failures = []
    root = frozen_spec_dir()
    contract = json.loads((root / "contract.json").read_text(encoding="utf-8"))
    card = json.loads((root / "acceptance-card.json").read_text(encoding="utf-8"))
    mapping = json.loads((root / "mapping.json").read_text(encoding="utf-8"))

    # 内部重构任务：interface_class=false，interfaces 必须显式 null
    if not bool("interfaces" in contract and contract.get("interfaces") is None):
        failures.append("内部重构任务 interfaces 必须显式声明为 null")
    standard = {"PATH", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "USERPROFILE",
                "HOMEDRIVE", "HOMEPATH", "TEMP", "TMP"}
    allowed = set(contract["environment"].get("allowed_env") or [])
    if not bool(standard <= allowed):
        failures.append("allowed_env 缺标准九项")
    if not bool({"SIGNET_BASE_URL", "SIGNET_STATE_REPO", "SIGNET_PLATFORM_REPO", "PYTHONUTF8"} <= allowed):
        failures.append("allowed_env 缺 SIGNET 三件套或 PYTHONUTF8")
    if not bool("task-draft.md" in contract["environment"].get("dependency_files")):
        failures.append("task-draft.md 未纳入 dependency_files")
    if not bool(contract.get("operation_set") is None):
        failures.append("operation_set 必须为 null")
    if not bool(contract["environment"].get("setup_command") is None):
        failures.append("setup_command 必须为 null")

    case_ids = [case.get("case_id") for case in contract.get("cases") or []]
    mapped = [case_id for row in mapping.get("rows") or [] for case_id in row.get("case_ids") or []]
    criteria = [criterion.get("criterion_id") for criterion in card.get("criteria") or []]
    rows = mapping.get("rows") or []
    if not bool(len(mapped) == len(set(mapped)) and set(mapped) == set(case_ids)):
        failures.append("一案一行或 contract/mapping 用例集合不符")
    if not bool(len(rows) == len(criteria) and {row.get("criterion_id") for row in rows} == set(criteria)):
        failures.append("card/mapping criterion 覆盖不符")
    for row in rows:
        if not bool((row.get("manual") is True and row.get("case_ids") == []) or row.get("manual") is False):
            failures.append(f"人工行格式错误: {row}")

    pinned = contract.get("cases") or []
    pinned_ids = {case.get("case_id") for case in pinned}
    if not bool(len(pinned) == len(pinned_ids)):
        failures.append("contract cases 存在重复 case_id")
    missing_t18 = sorted(T18_CASE_IDS - pinned_ids)
    if not bool(not missing_t18):
        failures.append(f"T18 23 案未完整纳入: 缺 {missing_t18}")
    missing_t20 = sorted(T20_CASE_IDS - pinned_ids)
    if not bool(not missing_t20):
        failures.append(f"T20 原生回归案未完整纳入: 缺 {missing_t20}")
    missing_t21 = sorted(T21_CASE_IDS - pinned_ids)
    if not bool(not missing_t21):
        failures.append(f"T21 原生案未完整纳入: 缺 {missing_t21}")

    for relative, expected_hash in (contract.get("assets") or {}).items():
        path = root / relative
        if not path.is_file():
            failures.append(f"资产缺失: {relative}")
            continue
        actual_hash = hashlib.sha256(path.read_bytes()).hexdigest()
        if not bool(actual_hash == expected_hash):
            failures.append(f"资产 hash 不符: {relative}")

    return report(not failures, failures, started)


if __name__ == "__main__":
    sys.exit(main())
