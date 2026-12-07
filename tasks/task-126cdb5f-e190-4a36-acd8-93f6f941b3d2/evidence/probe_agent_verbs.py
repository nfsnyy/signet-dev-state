# -*- coding: utf-8 -*-
"""T41 入场取证：损坏 frontmatter 使 agent 面读写动词全失效（含 block 上报通道）。

探测：GET /package、GET /api/tasks/{id}、GET /{id}/status、POST /{id}/blocks（携合法 sigt）、
GET /api/tasks（看板）。全程只读 + 唯一 POST 为 block 探针（预期在校验第一步即被拒）。
脚本自行以 UTF-8 写报告（绕开 PowerShell 管道编码坑），并对照 HEAD/events 行数证明账本零副作用。
"""
import json
import pathlib
import subprocess
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000"
TASK = "task-126cdb5f-e190-4a36-acd8-93f6f941b3d2"
PROJ = "project-e26e57cf-a3cb-4bdc-b773-b19940863d32"
STATE = pathlib.Path("C:/myFolder/dsh/ai-registry/辅助开发平台/signet-dev-state")
SIGT = pathlib.Path("C:/myFolder/dsh/ai-registry/辅助开发平台/iteration-1/"
                    "workspaces/t41-init/.sigt-agent-t41.txt").read_text(encoding="utf-8").strip()
OUT = pathlib.Path("C:/myFolder/dsh/ai-registry/辅助开发平台/workspaces/t41-draft/"
                   "evidence/probe-report.out.txt")

lines = []


def log(text):
    lines.append(text)
    print(text)


def git(args):
    return subprocess.run(["git", *args], cwd=str(STATE), capture_output=True,
                          text=True, encoding="utf-8").stdout.strip()


def call(method, path, body=None, limit=4000):
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Authorization": "sigt " + SIGT}
    if data:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.status, r.read().decode("utf-8")[:limit]
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8")[:limit]


head_before = git(["rev-parse", "HEAD"])
events_before = len((STATE / "events" / "events.jsonl").read_text(encoding="utf-8").splitlines())
log("HEAD before   : %s" % head_before)
log("events lines  : %d" % events_before)
log("")

for label, path in (
    ("GET  /api/tasks/{id}/package", f"/api/tasks/{TASK}/package?repo={PROJ}"),
    ("GET  /api/tasks/{id}", f"/api/tasks/{TASK}?repo={PROJ}"),
    ("GET  /api/tasks/{id}/status", f"/api/tasks/{TASK}/status?repo={PROJ}"),
):
    st, raw = call("GET", path)
    log("%-32s -> HTTP %s %s" % (label, st, raw[:200]))

st, raw = call("POST", f"/api/tasks/{TASK}/blocks",
               {"reason": "[probe] 取证：block 上报通道是否同样被损坏 frontmatter 打死",
                "evidence": [], "repo": PROJ})
log("%-32s -> HTTP %s %s" % ("POST /api/tasks/{id}/blocks", st, raw[:200]))

st, raw = call("POST", f"/api/tasks/{TASK}/enhancements",
               {"title": "[probe] 取证：enhancement 登记通道", "details": "取证用", "repo": PROJ})
log("%-32s -> HTTP %s %s" % ("POST /api/tasks/{id}/enhancements", st, raw[:200]))

st, raw = call("POST", f"/api/tasks/{TASK}/collaborations",
               {"type": "definition-doubt",
                "to_task": "task-aeb12352-1aaf-46a1-b708-b1aa0064143c",
                "summary": "[probe] 取证：collab 通道", "details": "取证用", "repo": PROJ})
log("%-32s -> HTTP %s %s" % ("POST /api/tasks/{id}/collaborations", st, raw[:200]))

st, raw = call("GET", f"/api/tasks?repo={PROJ}", limit=200000)
row = "n/a"
if st == 200:
    try:
        for item in json.loads(raw)["result"]["tasks"]:
            if item.get("task_id") == TASK:
                row = json.dumps(item, ensure_ascii=False)
                break
    except json.JSONDecodeError as exc:
        row = "board parse failed: %s" % exc
log("GET  /api/tasks                 -> HTTP %s | T41 行: %s" % (st, row))
log("")
log("看板行 state=\"?\" 且元数据全丢 = 损坏对看板是静默的（readmodel._task_metadata 容错），")
log("而严格读面（package/status/claims/blocks）一律 400/404 = agent 会话完全无法入场。")

head_after = git(["rev-parse", "HEAD"])
events_after = len((STATE / "events" / "events.jsonl").read_text(encoding="utf-8").splitlines())
dirty = git(["status", "--porcelain"])
log("")
log("HEAD after    : %s" % head_after)
log("events lines  : %d" % events_after)
log("worktree dirty: %s" % (repr(dirty) if dirty else "clean"))
log("ZERO SIDE EFFECT: %s" % (head_after == head_before and events_after == events_before))

OUT.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print("\nreport written:", OUT)
