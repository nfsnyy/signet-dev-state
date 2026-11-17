"""case-frozen-integrity：AC-03——冻结件完整性运行期校验（#34 并入项）。

两个夹具分别走双通道：Ready 任务（编排 claim）与 Implemented 任务（verify --execute）。
篡改各自冻结规格一字节 → 拒绝，错误码恰为 c7.spec_tampered，并落 specification.tamper_detected
（payload 恰含 expected/actual/file/spec_id/version 五键）；git 还原后 claim 恢复 200（无误报）。
恢复逻辑放 finally，避免污染共享克隆。起草态：现行无该校验，双通道照常通过（红=目标）。
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t16_common import (Checker, api_freeze, api_init_task, implemented_task, login,
                             mini_three, read_events, request, state_repo, unique)


def spec_dir_for(task_id):
    task_md = state_repo() / "tasks" / task_id / "task.md"
    metadata = json.loads(task_md.read_text(encoding="utf-8").split("---\n", 2)[1])
    pin = metadata["spec_pin"]
    return state_repo() / "specs" / pin["spec_id"] / pin["acceptance_card"]["version"], pin


def tamper_and_probe(checker, task_id, pin, channel):
    bearer = login()
    victim = spec_dir_for(task_id)[0] / "mapping.json"
    original = victim.read_bytes()
    try:
        # 直改字节即可（服务端按磁盘读冻结件，无需提交；恢复同理）
        victim.write_bytes(original + b" ")
        if channel == "claim":
            status, payload = request("POST", f"/api/tasks/{task_id}/claims", bearer=bearer, fields={})
        else:
            status, payload = request("POST", f"/api/tasks/{task_id}/verify", bearer=login(),
                                      fields={"verifier": "t16-verifier", "confirmed_by": "t16-confirmer",
                                              "execute": "true", "push": "false"})
        checker.expect(status == 400, f"[{channel}] 篡改件应 400，实际 {status}", payload)
        code = (payload or {}).get("error", {}).get("code") if isinstance(payload, dict) else None
        checker.expect(code == "c7.spec_tampered", f"[{channel}] 应 c7.spec_tampered，实际 {code!r}", payload)
        events = [e for e in read_events()
                  if e.get("event_type") == "specification.tamper_detected"
                  and (e.get("payload") or {}).get("spec_id") == pin["spec_id"]]
        checker.expect(bool(events), f"[{channel}] 应落 specification.tamper_detected 事件", None)
        if events:
            keys = sorted((events[-1].get("payload") or {}).keys())
            checker.expect(keys == ["actual", "expected", "file", "spec_id", "version"],
                           f"[{channel}] payload 应恰五键，实际 {keys}", keys)
    finally:
        victim.write_bytes(original)


def main():
    checker = Checker()
    bearer = login()

    task_claim = api_init_task(bearer, unique("t16 integrity claim 夹具"))
    card, contract, mapping = mini_three()
    status, payload = api_freeze(bearer, task_claim, card, contract, mapping)
    checker.expect(status == 200 and payload.get("ok"), f"夹具冻结失败: {payload}")
    _dir, pin_claim = spec_dir_for(task_claim)

    task_verify, _sigt = implemented_task(bearer, unique("t16 integrity verify 夹具"))
    _dir2, pin_verify = spec_dir_for(task_verify)

    tamper_and_probe(checker, task_claim, pin_claim, "claim")
    tamper_and_probe(checker, task_verify, pin_verify, "verify")

    # 无误报：还原后同一 Ready 任务可正常编排 claim
    status, payload = request("POST", f"/api/tasks/{task_claim}/claims", bearer=bearer, fields={})
    checker.expect(status == 200 and payload.get("ok"), f"还原后 claim 应恢复 200，实际 {status}", payload)
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
