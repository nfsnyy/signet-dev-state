"""AC-08：本契约接口声明完整、纯 API/CLI 零新增表单、资产与一案一行结构自洽。"""
import hashlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def frozen_spec_dir():
    """定位本案在验的冻结三件套所在 spec 目录。

    runner 只把声明资产（fixtures/dependency_files）复制进净室临时目录，contract.json
    因资产清单自引用哈希不可入 assets 而不在其中；改经 SIGNET_STATE_REPO 发现
    specs/*/*/contract.json，并以本目录已复制资产（本案自身与 case_t18_common）
    的实哈希钉住唯一候选（v1/v2 并存时按实哈希判别当前版本）。直跑场景回退本目录。
    """
    try:
        me = hashlib.sha256((HERE / "case-contract-interfaces.py").read_bytes()).hexdigest()
        probe = hashlib.sha256((HERE / "case_t18_common.py").read_bytes()).hexdigest()
    except OSError:
        return HERE
    state_repo = os.environ.get("SIGNET_STATE_REPO")
    if state_repo:
        for contract_path in sorted(Path(state_repo).glob("specs/*/*/contract.json")):
            try:
                document = json.loads(contract_path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            assets = document.get("assets") or {}
            if assets.get("case-contract-interfaces.py") == me and assets.get("case_t18_common.py") == probe:
                return contract_path.parent
    return HERE


ROOT = frozen_spec_dir()


def main():
    failures = []
    contract = json.loads((ROOT / "contract.json").read_text(encoding="utf-8"))
    card = json.loads((ROOT / "acceptance-card.json").read_text(encoding="utf-8"))
    mapping = json.loads((ROOT / "mapping.json").read_text(encoding="utf-8"))
    interfaces = contract.get("interfaces") or {}
    endpoints = interfaces.get("endpoints") or []
    expected = {
        ("POST", "/api/tasks/{task_id}/submission"),
        ("POST", "/api/tasks/{task_id}/verify"),
        ("POST", "/api/tasks/{task_id}/close"),
        ("POST", "/api/tasks/{task_id}/ship"),
    }
    actual = {(item.get("method"), item.get("path")) for item in endpoints}
    if not bool(interfaces.get("version") == 1 and actual == expected and len(endpoints) == len(expected)):
        failures.append(f"interfaces endpoints 不完整: {sorted(actual)}")
    if not bool(interfaces.get("forms") == []):
        failures.append("纯 API/CLI 任务不得新增页面表单")
    event_types = {item.get("event_type") for item in interfaces.get("events") or []}
    if not bool({"task.submitted", "verification.initial", "task.shipped"} <= event_types):
        failures.append(f"事件声明不全: {sorted(event_types)}")
    for endpoint in endpoints:
        if not bool(set(endpoint.get("auth") or {}) == {"anonymous", "user_token", "sigt", "session_cookie"}):
            failures.append(f"{endpoint.get('id')}: 四凭据族不全")
        if not bool(set(endpoint.get("responses") or {}) == {"success", "rejection"}):
            failures.append(f"{endpoint.get('id')}: success/rejection 不全")
    standard = {"PATH", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "USERPROFILE", "HOMEDRIVE", "HOMEPATH", "TEMP", "TMP"}
    if not bool(standard <= set(contract["environment"].get("allowed_env") or [])):
        failures.append("allowed_env 缺标准九项")
    if not bool("task-draft.md" in contract["environment"].get("dependency_files")):
        failures.append("task-draft.md 未纳入 dependency_files")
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
    for relative, expected_hash in (contract.get("assets") or {}).items():
        path = ROOT / relative
        if not path.is_file():
            failures.append(f"资产缺失: {relative}")
            continue
        actual_hash = hashlib.sha256(path.read_bytes()).hexdigest()
        if not bool(actual_hash == expected_hash):
            failures.append(f"资产 hash 不符: {relative}")
    print(json.dumps({"ok": not failures, "failures": failures}, ensure_ascii=False))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
