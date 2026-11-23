"""AC-08：本契约接口声明完整、纯 API/CLI 零新增表单、资产与一案一行结构自洽。"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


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
