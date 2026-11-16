"""case-no-server-workspace-write-b：AC-07（后半）——adjudicate 零写 client 工作区。

Blocked 任务 adjudicate 携带 workspace=<服务端不存在 ghost 路径> → 2xx 成功，ghost 未出现，
响应无 workspace_refreshed 键。
前置链（Blocked 态制造）：经典提案通道——本地工作区写 claim/block 提案，经平台 synchronize
应用（in-proc 直调，平台代码经 SIGNET_PLATFORM_REPO env 定位）→ Blocked；sigt block 只落事件
不改态，故不走。
（拆案理由：见 case-no-server-workspace-write-a 头部。）
起草态：现行 refresh_workspace 会创建 ghost 且响应含 workspace_refreshed → 红=目标。
"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t16_common import (Checker, api_freeze, api_init_task, login, mini_three,
                             platform_root, request, state_repo, unique)

sys.path.insert(0, str(platform_root()))
from aidev.domain import proposal_base  # noqa: E402
from aidev.service import synchronize  # noqa: E402
from aidev.taskfile import read_task  # noqa: E402


def write_proposal(outbox, task_id, operation, actor, parameters):
    metadata, _body = read_task(state_repo() / "tasks" / task_id / "task.md")
    proposal = {
        "proposal_id": unique("proposal"),
        "task_id": task_id,
        "operation": operation,
        "actor": actor,
        "on_behalf_of": actor,
        "created_at": "2026-11-16T00:00:00.000Z",
        "base": proposal_base(metadata),
        "parameters": parameters,
        "workspace": None,
        "local_validation": {"result": "passed", "checked_at": "2026-11-16T00:00:00.000Z"},
    }
    path = outbox / f"{proposal['proposal_id']}.json"
    path.write_text(json.dumps(proposal, ensure_ascii=False), encoding="utf-8", newline="\n")
    return proposal["proposal_id"]


def main():
    checker = Checker()
    bearer = login()
    task_j = api_init_task(bearer, unique("t16 nowrite adjudicate 夹具"))
    card, contract, mapping = mini_three()
    status, payload = api_freeze(bearer, task_j, card, contract, mapping)
    checker.expect(status == 200 and payload.get("ok"), f"夹具冻结失败: {payload}")

    with tempfile.TemporaryDirectory(prefix="aidev-t16-adjudicate-") as temp:
        ws = Path(temp) / "ws"
        (ws / "outbox").mkdir(parents=True)
        write_proposal(ws / "outbox", task_j, "claim", "t16-orch", {})
        result = synchronize(str(state_repo()), [str(ws)], "t16-orch")
        checker.expect(bool(result.get("commit")), "claim 提案应经 sync 应用", result.get("results"))
        write_proposal(ws / "outbox", task_j, "block", "t16-orch", {
            "reason": "t16 nowrite fixture block",
            "evidence": [{"path": "fixture-evidence.txt", "sha256": "0" * 64, "size": 1}],
        })
        result = synchronize(str(state_repo()), [str(ws)], "t16-orch")
        checker.expect(bool(result.get("commit")), "block 提案应经 sync 应用", result.get("results"))
    status, payload = request("GET", f"/api/tasks/{task_j}")
    checker.expect(payload.get("result", {}).get("state") == "Blocked", "前置链应造出 Blocked 态",
                   payload.get("result", {}).get("state"))

    g4 = str((state_repo().parent / f"t16-ghost-{unique('adjudicate')}").resolve())
    status, payload = request("POST", f"/api/tasks/{task_j}/adjudication", bearer=bearer,
                              fields={"category": "implementation", "reason": "t16 nowrite probe",
                                      "actor": "t16-orch", "workspace": g4, "push": "false"})
    checker.expect(status == 200 and payload.get("ok"), f"adjudicate 携带 ghost workspace 应成功，实际 {status}", payload)
    checker.expect(not Path(g4).exists(), f"服务端不得创建 {g4}", None)
    checker.expect("workspace_refreshed" not in (payload.get("result") or {}),
                   "adjudicate 响应不得再含 workspace_refreshed", payload.get("result"))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
