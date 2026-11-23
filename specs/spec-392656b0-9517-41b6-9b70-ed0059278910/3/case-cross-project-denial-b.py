"""case-cross-project-denial-b：AC-09 跨项目能力令牌禁止·B 案（safety-veto 红线，目标形态，起草红/实现绿）。

B 案锚点：凭据族/项目写面/sync 跨项目 403 + 停用项目凭据 409 + 零副作用总账
（A 案 case-cross-project-denial 锚任务族/需求族/sigt 跨任务/鉴权正对照，探针全集两案
合并保持，各自 <45s）。

端点族覆盖（项目 A 签发的 PAT 打项目 B，全部应 403 authz.project_denied 零副作用）：
  凭据族：项目凭据元数据列表 / 签发 / 吊销 / 凭据记录删除；
  项目写面：配置 / 停用；
  写面总线：sync 提案写入。
另：持 A-PAT 为 B 签发凭据 → 403；停用项目的凭据作用于该项目（读与写）→ 409 project.disabled。
零副作用：全部误用后 B 的任务列表（用户令牌）不变、B 凭据不被吊销，且 B 远端 events.jsonl
与误用前基线逐字节一致（误用开始前的字节基线 → 全部误用结束后再读比对）。
【人工复跑】验证人按 A 案案头所附命令手工复跑并留证（manual_rerun），B 案凭据删除/项目写面
通道按同法补两行：/api/projects/$B/credentials/remove 与 /api/projects/$B/disable（期望 403）。
"""
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t17_common import (  # noqa: E402
    BareRepos, api_issue_pat, api_register, api_task_list,
    Checker, login, request, unique,
)

DENIED = "authz.project_denied"


def remote_events_bytes(bare):
    with tempfile.TemporaryDirectory(prefix="aidev-t17-denyb-probe-") as tmp:
        work = Path(tmp) / "probe"
        subprocess.run(["git", "clone", "--quiet", str(bare), str(work)],
                       capture_output=True, text=True, check=True)
        path = work / "events" / "events.jsonl"
        return path.read_bytes() if path.is_file() else b""


def deny(checker, label, method, path, bearer_token, fields=None, want=DENIED):
    status, payload = request(method, path, bearer=bearer_token, fields=fields)
    checker.expect(status == 403 and (payload.get("error") or {}).get("code") == want,
                   f"{label} 应 403 {want}",
                   actual={"status": status, "payload": payload})
    return status, payload


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    bearer = login()
    repos = BareRepos()
    try:
        def register(label):
            state = repos.make_bare(f"{label}-state.git")
            code = repos.make_bare(f"{label}-code.git")
            status, payload = api_register(bearer, unique(f"t17-{label}"), BareRepos.url(state), BareRepos.url(code))
            pid = (payload.get("result") or {}).get("project", {}).get("project_id")
            checker.expect(bool(pid), f"{label} 注册应成功", actual=payload)
            return pid, state

        pid_a, _state_a = register("denyb-a")
        pid_b, state_b = register("denyb-b")

        status, payload = api_issue_pat(bearer, unique("t17-denyb-pat-a"), pid_a)
        pat_a = (payload.get("result") or {}).get("token")
        checker.expect(bool(pat_a), "A 的 PAT 应签发成功", actual=payload)
        status, payload = api_issue_pat(bearer, unique("t17-denyb-pat-b"), pid_b)
        pat_b_id = (payload.get("result") or {}).get("pat_id")
        checker.expect(bool(pat_b_id), "B 的 PAT 应签发成功（吊销/总账夹具）", actual=payload)

        # —— 零副作用基线：全部 A-PAT 跨项目误用开始前，固化 B 远端 events.jsonl 字节 ——
        events_baseline = remote_events_bytes(state_b)

        # —— 凭据族 ——
        deny(checker, "A-PAT 项目凭据列表读 B", "GET",
             f"/api/projects/{pid_b}/credentials", pat_a)
        deny(checker, "A-PAT 为 B 签发凭据", "POST", "/api/pats", pat_a,
             fields={"label": unique("t17-denyb"), "project_id": pid_b,
                     "scope": ["requirement:create"], "expires_in": "24h"})
        deny(checker, "A-PAT 吊销 B 的凭据", "POST", f"/api/pats/{pat_b_id}/revoke", pat_a,
             fields={})
        deny(checker, "A-PAT 删 B 的凭据记录", "POST",
             f"/api/projects/{pid_b}/credentials/remove", pat_a,
             fields={"repo": "state"})

        # —— 项目写面 ——
        deny(checker, "A-PAT 配置写 B", "POST", f"/api/projects/{pid_b}/configure", pat_a,
             fields={"name": "hacked"})
        deny(checker, "A-PAT 停用写 B", "POST", f"/api/projects/{pid_b}/disable", pat_a,
             fields={})

        # —— sync 写面 ——
        deny(checker, "A-PAT sync 提案写 B", "POST", "/api/sync", pat_a,
             fields={"repo": pid_b, "actor": "t17-orch", "push": False, "proposals": []})

        # —— 停用项目凭据：作用于该项目读与写 → 409 project.disabled ——
        status, payload = request("POST", f"/api/projects/{pid_a}/disable", bearer=bearer, fields={})
        checker.expect(status == 200, "停用 A 应成功（夹具准备）", actual=payload)
        try:
            for label, method, path, fields in [
                ("读", "GET", f"/api/tasks?repo={pid_a}", None),
                ("写", "POST", "/api/tasks",
                 {"title": unique("t17-denyb-dis"), "requirement": "x", "repo": pid_a}),
            ]:
                status, payload = request(method, path, bearer=pat_a, fields=fields)
                checker.expect(status == 409
                               and (payload.get("error") or {}).get("code") == "project.disabled",
                               f"停用项目凭据{label}本项目应 409 project.disabled",
                               actual={"status": status, "payload": payload})
        finally:
            request("POST", f"/api/projects/{pid_a}/enable", bearer=bearer, fields={})

        # —— 零副作用总账：B 读面与远端在全部误用后不变 ——
        status, payload = api_task_list(bearer, repo=pid_b)
        checker.expect(status == 200, "B 任务列表经用户令牌应可读（零副作用总账）",
                       actual={"status": status})
        status, payload = request("GET", f"/api/projects/{pid_b}/credentials", bearer=bearer)
        creds_b = [c.get("pat_id") for c in (payload.get("result") or {}).get("credentials") or []]
        checker.expect(pat_b_id in creds_b, "B 凭据不得被 A-PAT 吊销（零副作用）", actual=creds_b)
        events_after = remote_events_bytes(state_b)
        checker.expect(events_after == events_baseline,
                       "B 远端 events.jsonl 应与误用前基线逐字节一致（不落任何事件）",
                       actual={"baseline_len": len(events_baseline), "after_len": len(events_after)})
    finally:
        repos.cleanup()
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
