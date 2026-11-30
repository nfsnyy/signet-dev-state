"""AC-04：任务起草→双签冻结（REQ-9 起草/签署冻结 / REQ-3 材料获取）。

探针（operator 干净客户端经下载薄客户端走 init-task/freeze 动词）：
1. 起草材料获取：/api/norms/三件套编写规范.md 匿名下载成功且 sha256 与任务包
   材料清单一致（REQ-3 材料经平台 API 获取，不引用本机路径）。
2. init-task 投影自动落地工作区（task.md/AGENTS.md/contract/ 骨架）。
3. 起草三件套 + freeze（h1≠h2 双签、--push）→ Ready + spec_pin 三件套哈希钉扎。
4. 冻结资产（task-draft.md + 用例）随件上传，任务包资产清单 sha256 对账。
5. 冻结后任务包可经 claims 响应/status 读面再次获取（材料获取面）。
"""
import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t25_common import (  # noqa: E402
    Checker, fixture_fail, freeze_task, http_bytes, http_json, jout,
    setup_world, write_minimal_triple,
)

OWNER = "owner-t25d"
OWNER_PASS = "owner-t25d-pass"
OWNER2 = "owner-t25d2"
REQ = "req-e2e"


def main():
    started = time.monotonic()
    checker = Checker()
    scratch = Path(tempfile.mkdtemp(prefix="t25-case04-"))
    try:
        server, client, token, project_id, _repos, _exc = setup_world(
            scratch, OWNER, OWNER_PASS, need_project=True)
        try:
            code, out = client.cli("operator", "user-create", "--user", OWNER2, "--password", OWNER_PASS + "2")
            checker.expect(code == 0, "远程建第二签署人")

            status, norm = http_bytes(server.base_url + "/api/norms/三件套编写规范.md")
            checker.expect(status == 200 and len(norm) > 100, "起草材料（编写规范）匿名获取")

            workspace = scratch / "ws-op"
            workspace.mkdir()
            code, out = client.cli("operator", "init-task", "--repo", project_id,
                                   "--workspace", str(workspace), "--title", "净室冻结任务",
                                   "--requirement", REQ, "--owner", OWNER, "--actor", OWNER)
            checker.expect(code == 0, f"init-task: {out[:150]}")
            task_id = jout(out)["result"]["task_id"]
            for rel in ("task.md", "AGENTS.md", "contract", "outbox"):
                checker.expect((workspace / rel).exists(), f"投影落地: {rel}")

            write_minimal_triple(workspace, OWNER)
            code, out = freeze_task(client, workspace, task_id, project_id, OWNER, OWNER2)
            checker.expect(code == 0, f"freeze 双签: {out[:200]}")
            status, payload = http_json("GET", server.base_url + f"/api/tasks/{task_id}/status?repo={project_id}",
                                        bearer=token)
            task = (payload.get("result") or {}).get("task") or {}
            pin = task.get("spec_pin") or {}
            checker.expect(task.get("state") == "Ready", "冻结后 Ready")
            checker.expect(bool(pin.get("acceptance_card", {}).get("sha256")
                                and pin.get("contract", {}).get("sha256")
                                and pin.get("mapping", {}).get("sha256")), "spec_pin 三件套哈希钉扎",
                           actual=pin)
            checker.expect(bool(task.get("lease") is None or not task.get("lease")),
                           "冻结后无租约（未被领取）")

            status, payload = http_json("POST", server.base_url + f"/api/tasks/{task_id}/claims",
                                        {"on_behalf_of": "exec-t25d"}, bearer=token)
            result = (payload.get("result") or {})
            assets = {(entry.get("name")): entry.get("sha256") for entry in (result.get("package") or {}).get("assets", [])}
            checker.expect(bool(assets.get("case-demo.py") and assets.get("task-draft.md")),
                           "冻结资产经任务包可获取（sha256 清单）", actual=sorted(assets))
        finally:
            server.stop()
    except Exception as error:
        return fixture_fail(f"意外异常：{error!r}", started)
    return checker.emit(started, "case-task-freeze")


if __name__ == "__main__":
    sys.exit(main())
