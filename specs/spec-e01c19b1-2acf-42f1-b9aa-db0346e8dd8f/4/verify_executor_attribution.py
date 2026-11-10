import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t6_common import (
    Checker, claim_task, create_user, cli_login, freeze_task, fresh_home,
    init_task, run_cli, state_repo, submit_task, task_events, unique,
    verify_and_close, PASSWORD,
)

OPERATOR_PASSWORD = "nfsnyy-verify-temp-9"


def last_event(events, event_type):
    for event in reversed(events):
        if event.get("event_type") == event_type:
            return event
    return None


def agent_cli(args, home, workspace=None, timeout=60):
    env_extra = {"USERPROFILE": str(home)}
    if workspace:
        env_extra["SIGNET_WORKSPACE"] = str(workspace)
    return run_cli("aidev-agent.py", args, env_extra=env_extra, timeout=timeout)


def main():
    checker = Checker()
    executor = unique("t6exec")
    create_user(executor)

    # ① 签发人（nfsnyy）签发委托令牌
    op_home = fresh_home()
    op_token = cli_login("nfsnyy", op_home, password=OPERATOR_PASSWORD)
    task_id = init_task(op_token, unique("t6attr"))
    freeze_task(op_token, task_id)
    sigt = claim_task(task_id, op_token)

    # ② 执行者以本人身份登录 agent CLI，claim --handoff 接管
    agent_home = fresh_home()
    result = agent_cli(["login", "--user", executor, "--password", PASSWORD], agent_home)
    checker.expect(result.returncode == 0, "executor agent login", (result.stdout or result.stderr or "")[-200:])
    import tempfile
    workspace = Path(tempfile.mkdtemp(prefix="signet-t6-attr-"))
    result = agent_cli(["claim", "--handoff", sigt, "--workspace", str(workspace)], agent_home, timeout=90)
    checker.expect(result.returncode == 0, "claim --handoff by executor", (result.stdout or result.stderr or "")[-250:])

    # ③ 归因断言：claim 事件 actor=签发人、on_behalf_of=执行者
    events = task_events(op_token, task_id)
    claimed = last_event(events, "task.claimed")
    checker.expect(claimed is not None, "claim event exists")
    if claimed:
        checker.expect(claimed.get("actor") == "nfsnyy", "claim actor stays token issuer (accountability)", claimed.get("actor"))
        checker.expect(claimed.get("on_behalf_of") == executor, "claim on_behalf_of records executor", claimed.get("on_behalf_of"))

    # ④ 执行者 submit（.signet-token 自动附带）
    report_file = workspace / "report.json"
    report_file.write_text(json.dumps({
        "implemented": "attr fixture", "ran": "fixture", "skipped": "n/a",
        "deviations": [], "collaboration_requests": [],
    }, ensure_ascii=True), encoding="utf-8")
    evidence_file = workspace / "evidence-attr.txt"
    evidence_file.write_text("executor attribution evidence\n", encoding="utf-8")
    result = agent_cli([
        "submit", "--workspace", str(workspace),
        "--report", str(report_file), "--evidence", str(evidence_file),
    ], agent_home, timeout=90)
    checker.expect(result.returncode == 0, "executor submit via auto-attached token", (result.stdout or result.stderr or "")[-250:])
    submitted = last_event(task_events(op_token, task_id), "task.submitted")
    if submitted:
        checker.expect(submitted.get("on_behalf_of") == executor, "submit on_behalf_of records executor", submitted.get("on_behalf_of"))

    # ⑤ 签发人验收自己的委托任务：不得再被 self_review 误伤
    try:
        verify_and_close(op_token, task_id)
    except RuntimeError as error:
        checker.expect(False, "delegator verify must not hit self_review", str(error)[-200:])

    # ⑥ 反例：执行者充当 confirmer 仍须被拒（self_review 语义不松）
    task2 = init_task(op_token, unique("t6attr2"))
    freeze_task(op_token, task2)
    sigt2 = claim_task(task2, op_token)
    result = agent_cli(["claim", "--handoff", sigt2, "--workspace", str(workspace)], agent_home, timeout=90)
    checker.expect(result.returncode == 0, "second claim by executor", (result.stdout or result.stderr or "")[-200:])
    submit_task(task2, sigt2)
    from t6_common import run_cli as _rc
    bad = run_cli("aidev-operator.py", [
        "verify", "--repo", str(state_repo()), "--task-id", task2,
        "--execute", "--verifier", "verifier-t1", "--confirmed-by", executor, "--push",
    ], timeout=90)
    checker.expect(bad.returncode != 0 and "self_review" in (bad.stdout or "") + (bad.stderr or ""),
                   "executor as confirmer must be rejected with self_review",
                   (bad.stdout or bad.stderr or "")[-200:])

    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
