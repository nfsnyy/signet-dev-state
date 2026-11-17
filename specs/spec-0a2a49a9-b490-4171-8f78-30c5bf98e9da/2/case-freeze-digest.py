"""case-freeze-digest：AC-05——内容摘要随件校验（拒绝形态全集）。

错摘要（card/资产）→ c3.content_hash_mismatch 整次拒绝零副作用（无 spec 目录、无 freeze 事件、
任务仍 Draft）；旧 asset_manifest 纯字符串形态 → c3.invalid_fixture；对象条目缺键同码。
起草态：现行服务端忽略摘要字段/要求字符串清单 → 全部红（目标形态即红）。
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t16_common import (Checker, api_freeze, api_init_task, login, mini_three,
                             read_events, request, sha256_bytes, state_repo, unique)

BAD_DIGEST = "1" * 64


def spec_id_of(task_id):
    task_md = state_repo() / "tasks" / task_id / "task.md"
    metadata = json.loads(task_md.read_text(encoding="utf-8").split("---\n", 2)[1])
    pin = metadata.get("spec_pin")
    return pin["spec_id"] if pin else None


def expect_zero_side_effect(checker, label, task_id, events_before):
    sid = spec_id_of(task_id)
    checker.expect(sid is None or not (state_repo() / "specs" / sid / "1").exists(),
                   f"{label}: 拒后不应写规格目录", sid)
    status, payload = request("GET", f"/api/tasks/{task_id}")
    checker.expect(payload.get("result", {}).get("state") == "Draft", f"{label}: 任务应保持 Draft",
                   payload.get("result", {}).get("state"))
    frozen = [e for e in read_events()[events_before:]
              if e.get("event_type") in ("specification.frozen", "specification.content_confirmed")]
    checker.expect(not frozen, f"{label}: 拒后不应落冻结/签署事件", len(frozen))


def main():
    checker = Checker()
    bearer = login()
    asset_name = "case-t16-digest-asset.py"
    asset_bytes = b"print('digest')\n"

    # 变体一：card 摘要不符
    task = api_init_task(bearer, unique("t16 digest card 夹具"))
    card, contract, mapping = mini_three()
    events_before = len(read_events())
    status, payload = api_freeze(bearer, task, card, contract, mapping,
                                 digest_overrides={"card_sha256": BAD_DIGEST})
    checker.expect(status == 400, f"card 错摘要应 400，实际 {status}", payload)
    code = (payload or {}).get("error", {}).get("code") if isinstance(payload, dict) else None
    checker.expect(code == "c3.content_hash_mismatch", f"应 c3.content_hash_mismatch，实际 {code!r}", payload)
    expect_zero_side_effect(checker, "card 错摘要", task, events_before)

    # 变体二：资产摘要不符（三件套摘要正确）
    task2 = api_init_task(bearer, unique("t16 digest asset 夹具"))
    card2, contract2, mapping2 = mini_three()
    contract2["assets"] = {asset_name: BAD_DIGEST}
    contract2["cases"] = [{"case_id": "case-t16-digest-asset", "title": "夹具",
                           "command": ["python", asset_name], "fixtures": [asset_name],
                           "expect": {"exit_code": 0, "stdout_contains": "\"ok\": true"}}]
    mapping2["rows"] = [{"criterion_id": "AC-F1", "manual": False, "reqs": ["REQ-1"],
                         "case_ids": ["case-t16-digest-asset"]}]
    events_before = len(read_events())
    status, payload = api_freeze(bearer, task2, card2, contract2, mapping2,
                                 extra_assets={asset_name: asset_bytes})
    checker.expect(status == 400, f"资产错摘要应 400，实际 {status}", payload)
    code = (payload or {}).get("error", {}).get("code") if isinstance(payload, dict) else None
    checker.expect(code == "c3.content_hash_mismatch", f"资产错摘要应 c3.content_hash_mismatch，实际 {code!r}", payload)
    expect_zero_side_effect(checker, "资产错摘要", task2, events_before)

    # 变体三：旧纯字符串 asset_manifest
    task3 = api_init_task(bearer, unique("t16 digest legacy-manifest 夹具"))
    card3, contract3, mapping3 = mini_three()
    contract3["assets"] = {asset_name: sha256_bytes(asset_bytes)}
    contract3["cases"] = [{"case_id": "case-t16-digest-asset", "title": "夹具",
                           "command": ["python", asset_name], "fixtures": [asset_name],
                           "expect": {"exit_code": 0, "stdout_contains": "\"ok\": true"}}]
    mapping3["rows"] = [{"criterion_id": "AC-F1", "manual": False, "reqs": ["REQ-1"],
                         "case_ids": ["case-t16-digest-asset"]}]
    events_before = len(read_events())
    status, payload = api_freeze(bearer, task3, card3, contract3, mapping3,
                                 extra_assets={asset_name: asset_bytes},
                                 manifest_override=json.dumps([asset_name], ensure_ascii=False))
    checker.expect(status == 400, f"旧字符串清单应 400，实际 {status}", payload)
    code = (payload or {}).get("error", {}).get("code") if isinstance(payload, dict) else None
    checker.expect(code == "c3.invalid_fixture", f"旧清单应 c3.invalid_fixture，实际 {code!r}", payload)
    expect_zero_side_effect(checker, "旧字符串清单", task3, events_before)

    # 变体四：对象条目缺 sha256 键
    task4 = api_init_task(bearer, unique("t16 digest keyless 夹具"))
    card4, contract4, mapping4 = mini_three()
    events_before = len(read_events())
    status, payload = api_freeze(bearer, task4, card4, contract4, mapping4,
                                 extra_assets={asset_name: asset_bytes},
                                 manifest_override=json.dumps([{"path": asset_name}], ensure_ascii=False))
    checker.expect(status == 400, f"缺键清单应 400，实际 {status}", payload)
    code = (payload or {}).get("error", {}).get("code") if isinstance(payload, dict) else None
    checker.expect(code == "c3.invalid_fixture", f"缺键清单应 c3.invalid_fixture，实际 {code!r}", payload)
    expect_zero_side_effect(checker, "缺键清单", task4, events_before)
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
