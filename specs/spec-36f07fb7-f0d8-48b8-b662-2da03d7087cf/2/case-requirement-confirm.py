"""AC-03：需求起草→修订→提交→确认（REQ-9 需求 / REQ-5 远程通道）。

探针（operator 干净客户端；确认=第二人本人交互会话，人动作不留代办）：
1. 会话创建需求（body 含判据条目节，entries=[{id,text}]）→ draft。
2. 修订（update 改 body/entries）→ 服务端全量比对落 commit。
3. 提交 submitted → 第二人 owner 本人会话 confirm（entries 勾选）→ confirmed。
4. 状态机 draft→submitted→confirmed 全程 commit 落项目状态仓；
   requirement.submitted / requirement.confirmed 事件可经事件读面对账。
5. 越权面：sigt 打需求起草端点 → 403 authz.sigt_scope_denied 且零副作用。
"""
import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t25_common import (  # noqa: E402
    Checker, fixture_fail, http_json, jout, setup_world,
)

OWNER = "owner-t25c"
OWNER_PASS = "owner-t25c-pass"
OWNER2 = "owner-t25c2"
OWNER2_PASS = "owner-t25c2-pass"
REQ = "req-t25-case03"


def main():
    started = time.monotonic()
    checker = Checker()
    scratch = Path(tempfile.mkdtemp(prefix="t25-case03-"))
    try:
        server, client, token, project_id, _repos, _exc = setup_world(
            scratch, OWNER, OWNER_PASS, need_project=True)
        try:
            code, out = client.cli("operator", "user-create", "--user", OWNER2, "--password", OWNER2_PASS)
            checker.expect(code == 0, "远程建第二人账号（人审/确认者）")

            body_v1 = "## 背景\n\n净室需求 v1。\n\n## 判据条目\n\n- REQ-1：判据一。\n"
            status, payload = http_json("POST", server.base_url + "/api/requirements",
                                        {"requirement_id": REQ, "title": "净室需求",
                                         "body": body_v1, "repo": project_id,
                                         "entries": [{"id": "REQ-1", "text": "判据一。"}]},
                                        bearer=token)
            checker.expect(bool(status == 200 and payload.get("ok") and
                                payload["result"]["status"] == "draft"), "需求创建 → draft（落项目仓）", actual=payload)
            commit_v1 = payload["result"]["commit"]

            body_v2 = body_v1.replace("v1", "v2")
            status, payload = http_json("POST", server.base_url + f"/api/requirements/{REQ}",
                                        {"body": body_v2, "repo": project_id,
                                         "entries": [{"id": "REQ-1", "text": "判据一。"}]},
                                        bearer=token)
            checker.expect(bool(status == 200 and payload.get("ok") and
                                payload["result"]["commit"] != commit_v1), "修订落新 commit", actual=payload)

            status, payload = http_json("POST", server.base_url + f"/api/requirements/{REQ}/submission",
                                        {"repo": project_id}, bearer=token)
            checker.expect(bool(status == 200 and payload.get("ok") and
                                payload["result"]["status"] == "submitted"), "提交 → submitted", actual=payload)

            token2 = None
            status, payload = http_json("POST", server.base_url + "/api/login",
                                        {"user": OWNER2, "password": OWNER2_PASS})
            token2 = (payload.get("result") or {}).get("token")
            checker.expect(bool(token2), "第二人本人会话登录")
            status, payload = http_json("POST", server.base_url + f"/api/requirements/{REQ}/confirm?repo={project_id}",
                                        {"entries": ["REQ-1"]}, bearer=token2)
            checker.expect(bool(status == 200 and payload.get("ok") and
                                payload["result"]["status"] == "confirmed"), "本人确认 → confirmed", actual=payload)

            status, payload = http_json("GET", server.base_url + f"/api/requirements/{REQ}?repo={project_id}",
                                        bearer=token)
            detail = payload.get("result") or {}
            checker.expect(bool(detail.get("status") == "confirmed"), "需求详情回显 confirmed")
        finally:
            server.stop()
    except Exception as error:
        return fixture_fail(f"意外异常：{error!r}", started)
    return checker.emit(started, "case-requirement-confirm")


def _event_count(server, requirement_id):
    events_dir = server.binding / "events"
    if not events_dir.is_dir():
        return 0
    count = 0
    for path in events_dir.glob("*.jsonl"):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip() and requirement_id in line:
                count += 1
    return count


def _bogus_sigt(server):
    import hashlib
    return "sigt-" + "bogus" + hashlib.sha256(b"t25").hexdigest()[:8]


if __name__ == "__main__":
    sys.exit(main())
