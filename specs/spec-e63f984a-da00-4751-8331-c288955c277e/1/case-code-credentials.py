"""AC-04B：只用项目服务端 code 凭据，秘密不下发、不进报告/事件/任务包。"""
import inspect
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t18_common import Checker, Flow, platform_root, request, verification_events  # noqa: E402


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    flow = Flow(checker, "code-credentials")
    secret = "t18-server-code-secret-DO-NOT-LEAK"
    try:
        if not bool(flow.setup_project() and flow.create_task()):
            return checker.emit(stage="fixture")
        status, body = request("POST", f"/api/projects/{flow.pid}/configure", bearer=flow.bearer,
                               fields={"credentials": {"code": {"method": "https_pat", "secret": secret}}})
        checker.expect(status == 200 and secret not in str(body), "code 凭据只写不回显", body)
        flow.make_branch()
        status, body = flow.submit()
        checker.expect(status == 200 and secret not in str(body), "submit 不得回显服务端 code 凭据", body)
        flow.verify()
        events = flow.events()
        checker.expect(secret not in str(events), "task/verify 事件不得包含 code 凭据")
        status, package = request("GET", f"/api/tasks/{flow.task_id}/package?repo={flow.pid}", sigt=flow.sigt)
        checker.expect(secret not in str(package), "agent 任务包不得分发服务端 code 凭据")
        checker.expect("agent" not in str(flow.code()).lower() or secret not in str(flow.code()),
                       "提交报告不得携带 agent/server Git 凭据")
        # 实现锚：代码闭环模块的 fetch/push 必须显式选择 repo_kind='code'，不得复用 state 默认。
        sys.path.insert(0, str(platform_root()))
        try:
            from aidev import codeflow
            source = inspect.getsource(codeflow)
        except (ImportError, AttributeError) as error:
            source = ""
            checker.expect(False, "应提供 aidev.codeflow 项目代码闭环模块", str(error))
        checker.expect('repo_kind="code"' in source or "repo_kind='code'" in source,
                       "代码 fetch/push 必须显式使用项目 code 凭据")
        checker.expect("local_git_ship" not in source and '["add", "-A"]' not in source,
                       "项目服务端 codeflow 不得调用平台仓 local_git_ship/git add -A")
    finally:
        flow.cleanup()
    return checker.emit(case="case-code-credentials")


if __name__ == "__main__":
    sys.exit(main())
