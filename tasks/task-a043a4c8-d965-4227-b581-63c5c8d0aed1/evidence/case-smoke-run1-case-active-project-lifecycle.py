{"ok": false, "failures": ["L2 切换+读窗口 fetch 调用 1 次（#81 读零网络未达，远端项目切换被每请求 fetch 放大）", "L4 清除活动项目通道未达：POST /projects/clear 期望 302/303，实际 405〔基线=404 通道缺席〕", "L4 清除后回退引导语义未达：期望 400 repo.no_active_project，实际 200 code=None", "L6 概况页标题未跟随活动项目：切 A 后 H1='signet 平台概况' 应含 't33-alpha'〔基线=写死 'signet 平台概况'〕", "L6 概况页标题未跟随活动项目：切 B 后 H1='signet 平台概况' 应含 't33-beta'", "L8 失效面锚缺席：/guide 不含「清除活动项目」", "L8 失效面锚缺席：README.md 不含 '清除活动项目'", "L8 失效面锚缺席：README.en.md 不含 'Clear active project'", "L8 失效面锚缺席：operator SKILL.md 不含 '清除活动项目'", "L8 失效面锚缺席：agent SKILL.md 不含 '清除活动项目'"], "stage": "assert", "elapsed_seconds": 24.3, "case": "case-active-project-lifecycle"}

[stderr]
C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1\workspaces\t33-impl\contract\case-active-project-lifecycle.py:70: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
  from starlette.testclient import TestClient
