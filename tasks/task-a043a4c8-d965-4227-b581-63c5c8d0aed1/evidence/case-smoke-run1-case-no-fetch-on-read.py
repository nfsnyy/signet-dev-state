{"ok": false, "failures": ["R1 读路径零网络未达：三连读窗口内 fetch 调用 2 次（#81 债务本体=每请求 fetch_integrate）", "R2 断连读零网络未达：fetch 调用 1 次、单次读 0.4s（期望零 fetch 且 <10s）", "R4 显式同步动作未达：期望 200，实际 404 {\"detail\":\"Not Found\"}〔基线=404 端点缺席〕", "R5 API 上次同步时间缺席：GET /api/projects/{pid} 无 last_sync_at 非空值", "R5 页面上次同步时间缺席：/projects/project-c53594cd-9560-4fd8-9faa-7c6c8c171906 HTML 不含「上次同步」（status=200）", "R7 失效面锚缺席：README.md 不含 '同步项目'（同步项目说明面）", "R7 失效面锚缺席：README.en.md 不含 'Sync project'（同步项目说明面）", "R7 失效面锚缺席：operator SKILL.md 不含 '同步项目'（同步项目说明面）"], "stage": "assert", "elapsed_seconds": 45.2, "case": "case-no-fetch-on-read"}

[stderr]
C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1\workspaces\t33-impl\contract\case-no-fetch-on-read.py:61: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
  from starlette.testclient import TestClient
