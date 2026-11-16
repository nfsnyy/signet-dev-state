"""case-public-gates-regression：AC-10（公开面与门族不回归——现行即绿护栏）。

公开面：/api/health 匿名 200、/api/norms 前缀匿名 200、/guide 匿名 200；
守卫：/api/tasks 匿名 401、任务读面匿名 200（T6 CRLF 语义）、events 匿名 401；
门族抽查：interface_class 任务缺省 interfaces → c2.interfaces_missing 拒冻（HTTP 冻结路径），
mapping 一案多行 → c1.duplicate_case 拒冻。本案现行即应全绿。
"""
import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t16_common import (Checker, api_freeze, api_init_task, base_url, freeze_files,
                             login, mini_three, ready_task, request, state_repo, unique)


def main():
    checker = Checker()
    bearer = login()
    task, _card = ready_task(bearer, unique("t16 gates 夹具"))

    # 公开面
    status, payload = request("GET", "/api/health")
    checker.expect(status == 200 and payload.get("status") == "ok", f"health 应匿名 200，实际 {status}", payload)
    status, _payload = request("GET", "/api/norms/%E4%B8%89%E4%BB%B6%E5%A5%97%E7%BC%96%E5%86%99%E8%A7%84%E8%8C%83.md")
    checker.expect(status == 200, f"/api/norms 前缀应匿名 200，实际 {status}", status)
    import urllib.request
    req = urllib.request.Request(base_url() + "/guide", headers={"Accept": "text/html"}, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            checker.expect(resp.status == 200, f"/guide 应匿名 200，实际 {resp.status}", resp.status)
    except Exception as error:  # noqa: BLE001
        checker.expect(False, f"/guide 匿名访问异常: {error}")

    # 守卫
    status, _payload = request("GET", "/api/tasks")
    checker.expect(status == 401, f"/api/tasks 匿名应 401，实际 {status}", status)
    status, _payload = request("GET", f"/api/tasks/{task}")
    checker.expect(status == 200, f"任务读面匿名应 200，实际 {status}", status)
    status, _payload = request("GET", f"/api/tasks/{task}/status")
    checker.expect(status == 200, f"status 读面匿名应 200，实际 {status}", status)
    status, _payload = request("GET", f"/api/tasks/{task}/events")
    checker.expect(status == 401, f"events 匿名应 401，实际 {status}", status)

    # 门族：c2.interfaces_missing（HTTP 冻结路径，frontmatter 补写 interface_class）
    probe = api_init_task(bearer, unique("t16 gates iface 夹具"))
    task_md = state_repo() / "tasks" / probe / "task.md"
    text = task_md.read_text(encoding="utf-8")
    metadata = json.loads(text.split("---\n", 2)[1])
    metadata["interface_class"] = True
    header = json.dumps(metadata, ensure_ascii=False, sort_keys=True, indent=2)
    task_md.write_text("---\n" + header + "\n---\n" + text.split("---\n", 2)[2], encoding="utf-8", newline="\n")
    card, contract, mapping = mini_three()
    fields, files = freeze_files(card, contract, mapping)
    status, payload = request("POST", f"/api/tasks/{probe}/freeze", bearer=bearer, fields=fields, files=files)
    checker.expect(status == 400, f"缺 interfaces 应 400，实际 {status}", payload)
    code = (payload or {}).get("error", {}).get("code") if isinstance(payload, dict) else None
    checker.expect(code == "c2.interfaces_missing", f"应 c2.interfaces_missing，实际 {code!r}", payload)

    # 门族：c1.duplicate_case
    probe2 = api_init_task(bearer, unique("t16 gates dupcase 夹具"))
    card2, contract2, mapping2 = mini_three()
    mapping2["rows"] = [
        {"criterion_id": "AC-F1", "manual": False, "reqs": ["REQ-1"], "case_ids": ["case-t16-fixture-probe"]},
        {"criterion_id": "AC-F1", "manual": False, "reqs": ["REQ-1"], "case_ids": ["case-t16-fixture-probe"]},
    ]
    fields2, files2 = freeze_files(card2, contract2, mapping2)
    status, payload = request("POST", f"/api/tasks/{probe2}/freeze", bearer=bearer, fields=fields2, files=files2)
    checker.expect(status == 400, f"重复判据映射应 400，实际 {status}", payload)
    code = (payload or {}).get("error", {}).get("code") if isinstance(payload, dict) else None
    checker.expect(code == "c1.duplicate_criterion", f"应 c1.duplicate_criterion，实际 {code!r}", payload)
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
