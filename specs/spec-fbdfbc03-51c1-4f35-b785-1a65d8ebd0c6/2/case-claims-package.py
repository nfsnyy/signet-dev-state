"""AC-01：claim 账号路径响应补任务包（目标红：基线恰六键缺 package）。

探针：
1. Ready 钉扎任务 POST /claims（Bearer）→ 响应恰七键（原六键 + package）；
   package.metadata.spec_pin 与账本钉扎一致；assets/materials/workspace_files 在场。
2. sigt 接管路径（同一任务）→ 同样含 package；两路径 package 在剔除续期差字段
   （metadata.lease、metadata.updated_at、顶层 lease_expires_at）后全等——同源同构见证。
3. Draft 任务（spec_pin=null）POST /claims（Bearer）→ 200 且带包、spec_pin 空、不报错。
基线红理由=缺失能力本身：响应恰六键、无 package（#53 债务本体）。
"""
import json
import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t27_common import (  # noqa: E402
    OPERATOR_PASSWORD, OPERATOR_USER, git, git_commit, load_aidev, login_token,
    make_bound_repo, make_operator, make_pinned_task, rehome_private_home, report,
)

LEGACY_KEYS = {"task_id", "state", "lease", "handoff_token", "authoritative", "commit"}


def _without_lease(document):
    # 剔除 lease 本体及续期差字段：sigt 续期（T17 语义）必刷 metadata.lease、
    # metadata.updated_at 与顶层 lease_expires_at（毫秒时间戳），同源见证不比对它们。
    clone = json.loads(json.dumps(document))
    metadata = clone.get("metadata")
    if isinstance(metadata, dict):
        metadata.pop("lease", None)
        metadata.pop("updated_at", None)
    clone.pop("lease_expires_at", None)
    return clone


def main():
    started = time.monotonic()
    failures = []
    rehome_private_home("t27-claims-package-home-")
    root = Path(tempfile.mkdtemp(prefix="t27-claims-package-"))
    bound = make_bound_repo(root)
    aidev = load_aidev()
    from aidev.web.app import create_app
    from starlette.testclient import TestClient

    make_operator()
    app = create_app(str(bound))
    client = TestClient(app)
    token = login_token(client, OPERATOR_USER, OPERATOR_PASSWORD)
    if not token:
        return report(False, ["夹具 operator 登录失败（环境异常）"], started, stage="fixture")
    headers = {"Authorization": "Bearer " + token}

    task_id, spec_pin = make_pinned_task(bound, aidev, "t27-claims-package")
    response = client.post(f"/api/tasks/{task_id}/claims", headers=headers,
                           json={"on_behalf_of": OPERATOR_USER})
    if not bool(response.status_code == 200 and response.json().get("ok") is True):
        return report(False, [f"账号路径 claim 应 200：{response.status_code} {response.text[:200]}"],
                      started, stage="fixture")
    result = response.json()["result"]
    keys = set(result)
    if not bool(LEGACY_KEYS <= keys):
        failures.append(f"响应缺既有六键之一：实际 {sorted(keys)}")
    if not bool(keys == LEGACY_KEYS | {"package"}):
        failures.append(f"响应应恰为六键 + package 七键，实际 {sorted(keys)}（#53 目标红：缺 package 能力）")
    package = result.get("package")
    if not isinstance(package, dict):
        failures.append(f"package 应为任务包对象，实际 {type(package).__name__}")
    else:
        for field in ("metadata", "assets", "materials", "workspace_files", "acceptance_card"):
            if field not in package:
                failures.append(f"package 缺字段 {field}")
        pinned = (package.get("metadata") or {}).get("spec_pin")
        if pinned != spec_pin:
            failures.append("package.metadata.spec_pin 与账本钉扎不一致")

    # sigt 接管路径：同任务续期，package 与账号路径同源（剔除续期差字段后全等）。
    from aidev import authn
    sigt = authn.mint_sigt(task_id, OPERATOR_USER, str(bound.resolve()))
    response2 = client.post(f"/api/tasks/{task_id}/claims",
                            headers={"Authorization": "sigt " + sigt}, json={})
    if not bool(response2.status_code == 200 and response2.json().get("ok") is True):
        failures.append(f"sigt 接管应 200：{response2.status_code} {response2.text[:200]}")
    else:
        result2 = response2.json()["result"]
        if "package" not in result2:
            failures.append("sigt 接管响应缺 package（不回退要求）")
        elif isinstance(package, dict):
            if _without_lease(result2["package"]) != _without_lease(package):
                failures.append("账号路径与 sigt 路径 package 不同源（剔除续期差字段后应全等）")

    # Draft 任务编排领取：带包且 spec_pin 空、不报错。
    draft_task, _ = make_pinned_task(bound, aidev, "t27-claims-package-draft", state="Draft")
    from aidev.domain import task_path
    from aidev.taskfile import read_task, write_task
    path = task_path(bound, draft_task)
    metadata, body = read_task(path)
    metadata["spec_id"] = None
    metadata["spec_pin"] = None
    write_task(path, metadata, body)
    git(bound, "add", "-A")
    git_commit(bound, f"Fixture {draft_task} Draft unpinned")
    response3 = client.post(f"/api/tasks/{draft_task}/claims", headers=headers, json={})
    if not bool(response3.status_code == 200 and response3.json().get("ok") is True):
        failures.append(f"Draft 编排领取应 200：{response3.status_code} {response3.text[:200]}")
    else:
        result3 = response3.json()["result"]
        package3 = result3.get("package")
        if not isinstance(package3, dict):
            failures.append("Draft 领取响应缺 package")
        elif (package3.get("metadata") or {}).get("spec_pin"):
            failures.append("Draft 任务 package.metadata.spec_pin 应为空")

    return report(not failures, failures, started, stage="assert", case="case-claims-package")


if __name__ == "__main__":
    sys.exit(main())
