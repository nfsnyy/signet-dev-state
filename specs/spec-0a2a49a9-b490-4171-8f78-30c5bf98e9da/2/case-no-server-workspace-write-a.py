"""case-no-server-workspace-write-a：AC-07（前半）——freeze/refreeze/reject 零写 client 工作区。

三动词携带 workspace=<服务端不存在 ghost 路径> → 2xx 成功，ghost 未在服务端出现，
reject 响应无 workspace_refreshed 键。
（拆案理由：原四动词合集实测 57s 超 45s 纪律，按 freeze/refreeze/reject 与 adjudicate 拆两部，
探针全集不变。）
起草态：现行会向 ghost 写投影且响应含 workspace_refreshed → 红=目标。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t16_common import (Checker, api_freeze, api_init_task, api_refreeze, implemented_task,
                             login, mini_three, request, state_repo, unique)


def ghost(label):
    return str((state_repo().parent / f"t16-ghost-{label}").resolve())


def main():
    checker = Checker()
    bearer = login()

    task = api_init_task(bearer, unique("t16 nowrite freeze 夹具"))
    card, contract, mapping = mini_three()
    g1 = ghost(unique("freeze"))
    status, payload = api_freeze(bearer, task, card, contract, mapping, workspace=g1)
    checker.expect(status == 200 and payload.get("ok"), f"freeze 携带 ghost workspace 应成功，实际 {status}", payload)
    checker.expect(not Path(g1).exists(), f"服务端不得创建 {g1}", None)

    card2, contract2, mapping2 = mini_three(" v2")
    g2 = ghost(unique("refreeze"))
    status, payload = api_refreeze(bearer, task, card2, contract2, mapping2,
                                   reason="t16 nowrite probe", workspace=g2)
    checker.expect(status == 200 and payload.get("ok"), f"refreeze 携带 ghost workspace 应成功，实际 {status}", payload)
    checker.expect(not Path(g2).exists(), f"服务端不得创建 {g2}", None)

    task_i, _sigt = implemented_task(bearer, unique("t16 nowrite reject 夹具"))
    g3 = ghost(unique("reject"))
    status, payload = request("POST", f"/api/tasks/{task_i}/reject", bearer=bearer,
                              fields={"category": "implementation", "reason": "t16 nowrite probe",
                                      "actor": "t16-orch", "workspace": g3, "push": "false"})
    checker.expect(status == 200 and payload.get("ok"), f"reject 携带 ghost workspace 应成功，实际 {status}", payload)
    checker.expect(not Path(g3).exists(), f"服务端不得创建 {g3}", None)
    checker.expect("workspace_refreshed" not in (payload.get("result") or {}),
                   "reject 响应不得再含 workspace_refreshed", payload.get("result"))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
