# -*- coding: utf-8 -*-
"""case-register-guidance：注册动线引导 + repo.no_active_project 文案人话化（REQ-12⑤，#102①③）。

裁决项-5 两态断言（起草轮按建议裁决=「注册成功后自动设为活动项目 + 成功提示一句」落笔）：
  - 建议裁决：页面注册成功后 session 活动项目即新项目，项目详情页含「已设为活动项目」提示锚。
  - 备选裁决（成功页显式切换按钮）：活动项目断言翻转为「仍无活动项目 + 详情页含
    『切换到该项目』按钮锚」（owner 裁定后改断言）。
文案人话化（#102③）：repo.no_active_project 消息区分「会话活动项目」与「绑定默认」
两概念——断言含两概念词、旧混称句「未配置默认项目」退役。
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from t37_probe import git, http, isolate_home, settle, start_service, stop_service

PASSWORD = "t37-probe-pass"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t37-register-") as temporary:
        isolate_home(temporary)
        from aidev import authn

        authn.create_user("t37probe", PASSWORD, audit_actor="t37-probe")
        base = start_service()  # 未绑定宿主（无 default_repo）
        try:
            # 登录拿会话（页面路由认 cookie）
            status, _, body = http("POST", base + "/api/login",
                                   body={"user": "t37probe", "password": PASSWORD})
            if status != 200:
                print(json.dumps({"ok": False, "stage": "fixture",
                                  "failures": [f"登录失败 {status}: {body[:200]!r}"]}, ensure_ascii=False))
                sys.exit(1)
            token = json.loads(body.decode("utf-8"))["result"]["token"]
            cookie = {"Cookie": f"signet_session={token}"}
            bearer = {"Authorization": f"Bearer {token}"}

            # 造两个本地 git 仓作注册对象（state/code 均必填，非账本走骨架写盘通道）
            local_repo = Path(temporary) / "local-project"
            code_repo = Path(temporary) / "local-code"
            for path in (local_repo, code_repo):
                path.mkdir()
                subprocess.run(["git", "init", str(path)], capture_output=True, text=True, check=True)
                git(path, "config", "user.name", "t37-probe")
                git(path, "config", "user.email", "t37-probe@example.invalid")

            # 页面注册（urllib 自动跟随 303 → 项目详情页）
            status, _, body = http("POST", base + "/projects",
                                   form={"name": "t37 注册探针", "state_repo": str(local_repo),
                                         "code_repo": str(code_repo),
                                         "state_credential": "", "code_credential": ""},
                                   headers=cookie)
            detail = body.decode("utf-8", errors="replace")
            if status != 200:
                failures.append(f"页面注册应 303→详情页 200，实际 {status}")
            # 裁决项-5 建议形态：注册成功即自动设为活动项目
            session = authn.find_session(token) or {}
            projects_status, _, projects_body = http("GET", base + "/api/projects", headers=bearer)
            records = []
            if projects_status == 200:
                records = json.loads(projects_body.decode("utf-8"))["result"]["projects"]
            probe_records = [item for item in records if item.get("name") == "t37 注册探针"]
            if not probe_records:
                failures.append("注册后项目列表查不到探针项目（注册本身失败）")
            else:
                pid = probe_records[0]["project_id"]
                if session.get("active_project") != pid:
                    failures.append(f"注册成功未自动设为活动项目：session.active_project="
                                    f"{session.get('active_project')!r}，期望 {pid!r}（裁决项-5 建议形态）")
                if "已设为活动项目" not in detail:
                    failures.append("成功提示锚缺席：项目详情页应含「已设为活动项目」提示（裁决项-5 建议形态）")

            # repo.no_active_project 文案人话化：新会话（无活动项目）省略 repo 触发
            authn.create_user("t37probe2", PASSWORD, audit_actor="t37-probe")
            status, _, body = http("POST", base + "/api/login",
                                   body={"user": "t37probe2", "password": PASSWORD})
            token2 = json.loads(body.decode("utf-8"))["result"]["token"]
            status, _, body = http("GET", base + "/api/tasks",
                                   headers={"Authorization": f"Bearer {token2}"})
            if status == 200:
                failures.append("无活动项目且未绑定宿主省略 repo 应报 repo.no_active_project，实际 200")
            else:
                payload = json.loads(body.decode("utf-8"))
                error = payload.get("error") or {}
                if error.get("code") != "repo.no_active_project":
                    failures.append(f"错误码应 repo.no_active_project，实际 {error.get('code')!r}")
                message = error.get("message") or ""
                if "活动项目" not in message or "绑定" not in message or "会话" not in message:
                    failures.append(f"文案未区分「会话活动项目」与「绑定默认」两概念：{message!r}")
                if "未配置默认项目" in message:
                    failures.append(f"旧混称句「未配置默认项目」应退役：{message!r}")
        finally:
            stop_service()
    settle(failures)


if __name__ == "__main__":
    main()
