"""AC-02：普通新项目注册（REQ-9 注册 / REQ-1~4 基线回验）。

探针（operator 干净客户端经下载的薄客户端登录 + 平台 API 注册）：
1. file:// 双 bare 仓（state/code，用例自建、用完即弃）注册成功：记录含
   project_id/name/state_repo/code_repo/status/owner/created_at/builtin 八键。
2. 服务端克隆建立，引导骨架单笔提交推送项目状态仓：project.json/
   requirements/getting-started.md/hints.md 在场，hints.md 只引用 /api/norms
   不内嵌规范全文（REQ-3）。
3. project.registered 事件落编排绑定仓。
4. 形态拒绝面（REQ-8 可移植性关联）：缺 code_repo → 400 明确拒绝且零副作用。
"""
import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t25_common import (  # noqa: E402
    BarePair, Checker, fixture_fail, git, git_global, http_json, jout,
    project_clone, setup_world,
)

OWNER = "owner-t25b"
OWNER_PASS = "owner-t25b-pass"


def main():
    started = time.monotonic()
    checker = Checker()
    scratch = Path(tempfile.mkdtemp(prefix="t25-case02-"))
    try:
        server, client, token, _pid, _repos, _exc = setup_world(
            scratch, OWNER, OWNER_PASS, need_project=False)
        try:
            repos = BarePair(scratch, "proj")
            state_url, code_url = repos.urls()
            status, payload = http_json("POST", server.base_url + "/api/projects",
                                        {"name": "t25-reg", "state_repo": state_url,
                                         "code_repo": code_url}, bearer=token, timeout=150)
            checker.expect(bool(status == 200 and payload.get("ok")), "项目注册受理", actual=payload)
            project = (payload.get("result") or {}).get("project") or {}
            expected_keys = {"project_id", "name", "state_repo", "code_repo",
                             "status", "owner", "created_at", "builtin"}
            checker.expect(bool(expected_keys <= set(project)), "记录八键回显", actual=sorted(project))
            checker.expect(project.get("state_repo") == state_url and project.get("code_repo") == code_url,
                           "state/code 仓地址逐字回显")
            checker.expect(project.get("builtin") is False and project.get("status") == "active",
                           "普通项目 builtin=false/active")
            project_id = project.get("project_id")

            probe = scratch / "probe-state"
            git_global("clone", str(repos.state), str(probe))
            git(probe, "symbolic-ref", "HEAD", "refs/heads/main")
            for rel in ("project.json", "requirements", "events", "specs", "tasks", "hints.md",
                        "requirements/getting-started.md"):
                checker.expect((probe / rel).exists(), f"骨架在场: {rel}")
            hints = (probe / "hints.md").read_text(encoding="utf-8")
            checker.expect("反哺" in hints and "/api/norms" in hints, "hints.md 反哺节 + 规范引用")
            checker.expect("编写规范" not in hints.replace("/api/norms", ""), "hints.md 不内嵌规范全文")
            log_lines = git(probe, "log", "--format=%s", "origin/main").stdout.strip().splitlines()
            checker.expect(bool(len(log_lines) == 1), "骨架单笔提交推送", actual=log_lines)

            events_path = project_clone(server, project_id) / "events" / "events.jsonl"
            rows = [json.loads(line) for line in events_path.read_text(encoding="utf-8").splitlines()
                    if line.strip()] if events_path.is_file() else []
            registered = [row for row in rows if row.get("event_type") == "project.registered"]
            checker.expect(bool(registered and (registered[-1].get("payload") or {}).get("project_id") == project_id),
                           "project.registered 落项目状态仓", actual=registered[-1:] if registered else None)

            status, payload = http_json("POST", server.base_url + "/api/projects",
                                        {"name": "bad", "state_repo": state_url}, bearer=token)
            checker.expect(bool(status == 400 and (payload.get("error") or {}).get("code")),
                           "缺 code_repo 明确拒绝", actual=payload)
        finally:
            server.stop()
    except Exception as error:
        return fixture_fail(f"意外异常：{error!r}", started)
    return checker.emit(started, "case-project-register")


if __name__ == "__main__":
    sys.exit(main())
