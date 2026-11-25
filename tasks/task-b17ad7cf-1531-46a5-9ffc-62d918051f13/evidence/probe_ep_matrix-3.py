"""T22 自验探针：EP-01/EP-02/EP-03 四凭据族矩阵对照 contract.interfaces 声明。

in-proc create_app（私有 HOME + 临时绑定仓），逐族打三端点，实际状态码与
contract/contract.json interfaces.auth 声明逐格比对；附 EP-02 四键形态与
EP-03 result 钉名键核查。输出 JSON（ok/failures）。
"""

import json
import os
import sys
import tempfile
import time
from pathlib import Path

_PRIVATE_HOME = tempfile.mkdtemp(prefix="t22-matrix-home-")
os.environ["USERPROFILE"] = _PRIVATE_HOME
os.environ["HOME"] = _PRIVATE_HOME
os.environ["HOMEDRIVE"] = "C:"
os.environ["HOMEPATH"] = _PRIVATE_HOME

WORKSPACE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WORKSPACE / "contract"))
from case_t22_common import make_bound_repo, make_ready_task, load_aidev, report, PROJECT_ID  # noqa: E402


def main():
    started = time.monotonic()
    failures = []
    aidev = load_aidev()
    from aidev import authn
    from aidev.web.app import create_app
    from starlette.testclient import TestClient

    contract = json.loads((WORKSPACE / "contract" / "contract.json").read_text(encoding="utf-8"))
    declared = {ep["id"]: ep for ep in contract["interfaces"]["endpoints"]}

    temporary = tempfile.TemporaryDirectory(prefix="t22-matrix-")
    bound = make_bound_repo(Path(temporary.name))
    client = TestClient(create_app(str(bound)))
    task_id = make_ready_task(bound, aidev, "t22-matrix-task")
    authn.create_user("agent-t22-matrix", "t22-matrix-password")
    token = authn.create_session("agent-t22-matrix")
    sigt = authn.mint_sigt(task_id, "agent-t22-matrix", PROJECT_ID)
    cookie = authn.create_session("agent-t22-matrix")

    families = {
        "anonymous": {},
        "user_token": {"Authorization": "Bearer " + token},
        "sigt": {"Authorization": "sigt " + sigt},
        "session_cookie": {},
    }
    matrix = {}
    for ep_id, ep in sorted(declared.items()):
        path = ep["path"].replace("{task_id}", task_id)
        matrix[ep_id] = {}
        for family, expected_list in ep["auth"].items():
            if family == "session_cookie":
                response = client.get(path, cookies={authn.SESSION_COOKIE: cookie})
            else:
                response = client.get(path, headers=families[family])
            actual = response.status_code
            matrix[ep_id][family] = actual
            if actual not in expected_list:
                failures.append(f"{ep_id} {family} 应 {expected_list}，实际 {actual}")
    # EP-02 result 恰四键
    version = client.get("/api/client/version").json()
    result = version.get("result") or {}
    if set(result) != {"client_version", "api_version", "sha256", "size"}:
        failures.append(f"EP-02 result 键不符: {sorted(result)}")
    # EP-03 result 钉名键
    package = client.get(f"/api/tasks/{task_id}/package", headers={"Authorization": "sigt " + sigt}).json()
    package_result = package.get("result") or {}
    for key in ("task_id", "materials", "requirement_body", "workspace_files"):
        if key not in package_result:
            failures.append(f"EP-03 result 缺钉名键: {key}")
    norms_entries = [m for m in package_result.get("materials", []) if str(m.get("via", "")).startswith("/api/norms/")]
    if not all(isinstance(m.get("sha256"), str) and m["sha256"] for m in norms_entries):
        failures.append("EP-03 materials 规范条目缺 sha256")
    print(json.dumps({"matrix": matrix, "norms_entries": len(norms_entries)}, ensure_ascii=False))
    temporary.cleanup()
    return report(True, failures, started)


if __name__ == "__main__":
    sys.exit(main())
