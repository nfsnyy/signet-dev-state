"""case-evidence-regression：既有行为回归护栏（AC-07，must-not，现行即绿）。

in-proc 直调 service 领域函数 + ASGI 直调端点（临时 git 仓 + 进程内临时 HOME）。
断言（全部现行成立，防 REQ-1~4 实现引入回归）——
  提案通道端到端不变：init_task → freeze → claim → submit → synchronize 正常落账
    Implemented；task.submitted payload 证据为 {path, sha256, size} 结构；
  五段报告校验不变：缺段报告被 submit.invalid_report 拒绝；
  sigt 直回流宽松报告归一化不变：ran/skipped 段报告被接受（submit_authoritative）；
  既有资产端点不变：GET /api/tasks/{id}/assets/{name} 200/404/穿越 4xx；
  caption 人读句不退化：「证据 1 件」。
本用例起草态即绿；任何一条转红 = 实现破坏了既有行为。
"""
import asyncio
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

PLATFORM = r"C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1"
sys.path.insert(0, PLATFORM)

USER = "nfsnyy"
PASSWORD = "pass-t11-regression"
AUDITOR = "t11rg-auditor"
AUDITOR_PASSWORD = "pass-t11-regression-auditor"

REQUIREMENT_MD = """---
requirement_id: evidence-store
title: 证据入库（探针 fixture）
status: confirmed
priority: P1
owner: nfsnyy
created_at: 2026-11-11T11:20:00.000Z
updated_at: 2026-11-11T12:10:00.000Z
---

# 证据入库

## 判据条目

- REQ-1：submit（提案通道与 sigt 直回流通道一致）将每份证据字节写入 `tasks/{task_id}/evidence/`（原文件名落盘；重名加短后缀），同一提交进同一 git commit；事件 payload 与报告中的证据引用一律为仓内相对路径（`tasks/{task_id}/evidence/<name>`）+ sha256。
- REQ-2：下载端点——`GET /api/tasks/{task_id}/evidence/{name}`（授权：/sigt 限定本任务；用户令牌可读），复用资产端点的穿越防护与媒体类型处理；证据名不在清单内 404。
- REQ-3：时间线/详情渲染——证据一律渲染仓内相对路径（basename + 短码 + 悬停全路径），不再出现提交者本地工作区绝对路径；历史遗留的本地绝对路径引用渲染时标注"外部引用（未入库）"。
- REQ-4：防膨胀护栏——单证据大小上限（默认 1MB，超出拒绝并提示裁剪）与单任务证据总量上限（默认 10MB）；上限值入 contract environment 或平台配置，可审计调整。
- REQ-5：历史任务不追溯（T0–T8 的既有证据引用维持现状，渲染按 REQ-3 兜底标注）；本需求自落地后的新提交起生效。
"""

GOOD_REPORT = {
    "implemented": "回归探针",
    "executed": [{"command": ["python", "probe.py"], "output": "probe ok"}],
    "not_executed": [],
    "deviations": [],
    "collaboration_requests": [],
}

LOOSE_REPORT = {
    "implemented": "宽松探针",
    "ran": "orchestration fixture ran",
    "skipped": "nothing skipped",
    "deviations": [],
    "collaboration_requests": [],
}


def write_fixture_three_piece(temporary, case_filename):
    """探针任务冻结用的自足 mini 三件套（写临时目录；资产哈希按 CWD 用例文件实算）。

    不用真三件套：runner 执行用例时只拷 dependency_files + fixtures，
    contract.json 因资产清单自引用哈希不可固定点不能随行，故 fixture 合同
    由用例现场生成（结构校验口径与真冻结同一套 validate_three_piece）。
    """
    import hashlib
    card = {
        "card_id": "t11-fixture-card",
        "title": "回归探针 fixture 卡",
        "verify_notes": "fixture：in-proc 直调，临时 git 仓 + 临时 HOME，同主契约字面环境。",
        "criteria": [
            {"criterion_id": f"AC-F{n}", "strength": "must", "reqs": [f"REQ-{n}"],
             "text": f"fixture 条目 {n}。"}
            for n in range(1, 6)
        ],
    }
    mapping = {
        "mapping_id": "t11-fixture-mapping",
        "rows": [
            {"criterion_id": f"AC-F{n}", "manual": False, "reqs": [f"REQ-{n}"],
             "case_ids": [f"case-fixture-{n}"]}
            for n in range(1, 6)
        ],
    }
    digest = hashlib.sha256(Path(case_filename).read_bytes()).hexdigest()
    contract = {
        "contract_id": "t11-fixture-contract",
        "contract_type": "target",
        "operation_set": None,
        "environment": {
            "runner": "python",
            "allowed_env": ["PATH", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "USERPROFILE",
                            "HOMEDRIVE", "HOMEPATH", "TEMP", "TMP"],
            "dependency_files": [],
            "endpoints": {},
        },
        "assets": {case_filename: digest},
        "cases": [
            {"case_id": f"case-fixture-{n}", "title": f"fixture 用例 {n}",
             "command": ["python", case_filename],
             "fixtures": [case_filename],
             "expect": {"exit_code": 0, "stdout_contains": "\"ok\": true"}}
            for n in range(1, 6)
        ],
    }
    paths = {}
    for name, document in (("fixture-card.json", card), ("fixture-contract.json", contract),
                           ("fixture-mapping.json", mapping)):
        path = Path(temporary) / name
        path.write_text(json.dumps(document, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
        paths[name.split(".")[0].split("-")[1]] = str(path)
    return paths["card"], paths["contract"], paths["mapping"]


def write_requirement(repo):
    directory = Path(repo) / "requirements" / "evidence-store"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "requirement.md").write_text(REQUIREMENT_MD, encoding="utf-8", newline="\n")


def git(repo, *arguments, check=True):
    return subprocess.run(["git", "-C", str(repo), *arguments],
                          capture_output=True, text=True, check=check)


def read_events(repo):
    path = Path(repo) / "events" / "events.jsonl"
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


async def asgi_request(app, method, path, headers=None, body=b""):
    raw = json.dumps(body).encode("utf-8") if isinstance(body, (dict, list)) else body
    scope = {
        "type": "http", "method": method, "path": path,
        "query_string": b"", "headers": [
            (key.lower().encode("latin-1"), value.encode("latin-1"))
            for key, value in (headers or {}).items()
        ],
    }
    messages = []

    async def receive():
        return {"type": "http.request", "body": raw, "more_body": False}

    async def send(message):
        messages.append(message)

    await app(scope, receive, send)
    status = next(m["status"] for m in messages if m["type"] == "http.response.start")
    payload = b"".join(m.get("body", b"") for m in messages if m["type"] == "http.response.body")
    return status, payload


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t11-reg-") as temporary:
        os.environ["HOME"] = temporary
        os.environ["USERPROFILE"] = temporary
        os.environ["HOMEDRIVE"] = "C:"
        os.environ["HOMEPATH"] = temporary
        repo = Path(temporary) / "repo"
        repo.mkdir()
        init = subprocess.run(["git", "init", str(repo)], capture_output=True, text=True)
        if init.returncode != 0:
            print(json.dumps({"ok": False, "failures": ["git init 失败: " + init.stderr]}, ensure_ascii=False))
            sys.exit(1)
        git(repo, "config", "user.name", "t11-probe")
        git(repo, "config", "user.email", "t11-probe@example.invalid")

        from aidev.authn import create_user
        from aidev.errors import PlatformError
        from aidev.service import (claim, init_task, submit, submit_authoritative,
                                   synchronize)
        from aidev.specs import freeze_task
        from aidev.taskfile import read_task, write_task
        from aidev.web import eventcaption
        from aidev.web.app import create_app

        write_requirement(repo)
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "requirement")

        workspace = Path(temporary) / "ws-reg"
        evidence = Path(temporary) / "regression.log"
        evidence.write_text("regression evidence\n", encoding="utf-8", newline="\n")
        report_path = Path(temporary) / "report.json"
        report_path.write_text(json.dumps(GOOD_REPORT, ensure_ascii=False), encoding="utf-8", newline="\n")
        bad_report_path = Path(temporary) / "report-bad.json"
        bad_report_path.write_text(json.dumps({"implemented": "缺段"}, ensure_ascii=False),
                                   encoding="utf-8", newline="\n")
        card_file, contract_file, mapping_file = write_fixture_three_piece(
            temporary, "case-evidence-regression.py")

        task_id = None
        try:
            created = init_task(str(repo), str(workspace), "T11 回归探针", "evidence-store",
                                "nfsnyy", "spec-t11")
            task_id = created["task_id"]
            freeze_task(str(repo), task_id, str(workspace),
                        card_file, contract_file, mapping_file,
                        None, "nfsnyy", "nfsnyy")
            claim(str(workspace), "agent-t11", "nfsnyy")
            synchronize(str(repo), [str(workspace)], "nfsnyy")
        except Exception as error:
            failures.append(f"setup（init/freeze/claim/sync）失败: {type(error).__name__}: {error}")

        if task_id:
            # 五段报告校验不变（缺段拒绝）
            try:
                submit(str(workspace), "agent-t11", "nfsnyy", str(bad_report_path), [str(evidence)])
                failures.append("缺段报告未被 submit.invalid_report 拒绝")
            except PlatformError as error:
                if not bool(error.code == "submit.invalid_report"):
                    failures.append(f"缺段报告错误码应 submit.invalid_report，实际 {error.code}")

            # 正常提案提交落账
            try:
                submit(str(workspace), "agent-t11", "nfsnyy", str(report_path), [str(evidence)])
                synchronize(str(repo), [str(workspace)], "nfsnyy")
            except Exception as error:
                failures.append(f"提案提交/sync 失败: {type(error).__name__}: {error}")
            metadata, _ = read_task(repo / "tasks" / task_id / "task.md")
            if not bool(metadata.get("state") == "Implemented"):
                failures.append(f"提案通道状态应 Implemented，实际 {metadata.get('state')}")
            submitted = [e for e in read_events(repo)
                         if e.get("task_id") == task_id and e.get("event_type") == "task.submitted"]
            if not bool(len(submitted) == 1):
                failures.append(f"task.submitted 应恰 1 个，实际 {len(submitted)}")
            else:
                payload_evidence = (submitted[0].get("payload") or {}).get("evidence") or []
                if not bool(len(payload_evidence) == 1 and
                            all(k in payload_evidence[0] for k in ("path", "sha256", "size"))):
                    failures.append(f"payload 证据结构应保持 {{path, sha256, size}}，实际 {payload_evidence}")
                caption = eventcaption.describe_event(submitted[0], "T11 回归探针")
                if not bool("证据 1 件" in caption):
                    failures.append(f"caption 人读句退化: {caption!r}")

        # sigt 直回流宽松报告归一化不变
        task_two = "task-t11-reg-direct"
        now = datetime.now(timezone.utc)
        metadata_two = {
            "task_id": task_two, "title": "回归直回流探针", "requirement": "evidence-store",
            "owner": "nfsnyy", "state": "In Progress", "spec_id": "spec-probe",
            "spec_pin": None,
            "lease": {"claimed_by": "spec-t11", "claimed_at": now.isoformat(),
                      "expires_at": (now + timedelta(hours=24)).isoformat(),
                      "proposal_id": "proposal-probe"},
            "created_at": now.isoformat(), "updated_at": now.isoformat(),
        }
        task_dir_two = repo / "tasks" / task_two
        task_dir_two.mkdir(parents=True)
        write_task(task_dir_two / "task.md", metadata_two, "# 回归直回流探针\n")
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "task two")
        loose_path = Path(temporary) / "report-loose.json"
        loose_path.write_text(json.dumps(LOOSE_REPORT, ensure_ascii=False), encoding="utf-8", newline="\n")
        try:
            submit_authoritative(str(repo), task_two, "spec-t11", str(loose_path),
                                 [str(evidence)], "spec-t11")
        except Exception as error:
            failures.append(f"宽松报告归一化回归: {type(error).__name__}: {error}")
        metadata_two, _ = read_task(task_dir_two / "task.md")
        if not bool(metadata_two.get("state") == "Implemented"):
            failures.append(f"宽松报告直回流后状态应 Implemented，实际 {metadata_two.get('state')}")

        # 既有资产端点行为不变（需登录会话）
        if task_id:
            create_user(AUDITOR, AUDITOR_PASSWORD)
            app = create_app(default_repo=str(repo))
            status, payload = asyncio.run(asgi_request(
                app, "POST", "/api/login",
                headers={"Content-Type": "application/json"},
                body={"user": AUDITOR, "password": AUDITOR_PASSWORD},
            ))
            if not bool(status == 200):
                failures.append(f"setup: /api/login 应 200，实际 {status}")
            else:
                token = (json.loads(payload.decode("utf-8")).get("result") or {}).get("token") or ""
                cookie = {"Cookie": f"signet_session={token}"}

                async def get(path, headers=None):
                    return await asgi_request(app, "GET", path, headers=headers or {})

                status, body = asyncio.run(get(f"/api/tasks/{task_id}/assets/mapping.json", cookie))
                if not bool(status == 200 and body):
                    failures.append(f"资产端点 mapping.json 应 200 非空，实际 {status}")
                status, _body = asyncio.run(get(f"/api/tasks/{task_id}/assets/not-a-file.bin", cookie))
                if not bool(status == 404):
                    failures.append(f"资产端点缺文件应 404，实际 {status}")
                status, _body = asyncio.run(get(f"/api/tasks/{task_id}/assets/..%2F..%2Fevents%2Fevents.jsonl", cookie))
                if not bool(status in (400, 403, 404, 422)):
                    failures.append(f"资产端点穿越应 4xx，实际 {status}")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
