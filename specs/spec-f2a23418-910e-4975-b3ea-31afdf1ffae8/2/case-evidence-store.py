"""case-evidence-store：submit 双通道证据入库与仓内相对路径审计引用（REQ-1 / AC-01）。

in-proc 直调 service 领域函数（临时 git 仓 + 临时 HOME），真实跑通两条通道——
  提案通道：init_task → freeze_task（现场生成的自足 mini 三件套 fixture）→ claim
    → submit → synchronize；
  sigt 直回流通道：手工 In Progress 任务（持活跃租约）→ submit_authoritative。
断言——
  每份证据字节落盘 tasks/{task_id}/evidence/（原文件名；同 basename 两份各自保留）；
  证据文件与该次提交的 task.md、events.jsonl 在同一 git commit（git show HEAD）；
  task.submitted 事件 payload 每项证据 path=仓内相对路径 + sha256，且与落盘字节一致；
  读面（task_detail 时间线事件）负载中的证据 path 同为仓内相对路径。
被测能力尚未实现：现行提交 commit 只含 task.md + events.jsonl、payload 为本机绝对路径，
上述断言即红态交付（failures 即完成定义）。
"""
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

PLATFORM = r"C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1"
sys.path.insert(0, PLATFORM)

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

REPORT = {
    "implemented": "探针实现",
    "executed": [{"command": ["python", "probe.py"], "output": "probe ok"}],
    "not_executed": [],
    "deviations": [],
    "collaboration_requests": [],
}


def write_requirement(repo):
    directory = Path(repo) / "requirements" / "evidence-store"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "requirement.md").write_text(REQUIREMENT_MD, encoding="utf-8", newline="\n")


def git(repo, *arguments, check=True):
    return subprocess.run(["git", "-C", str(repo), *arguments],
                          capture_output=True, text=True, check=check)


def git_setup(repo):
    git(repo, "config", "user.name", "t11-probe")
    git(repo, "config", "user.email", "t11-probe@example.invalid")


def write_fixture_three_piece(temporary, case_filename):
    """探针任务冻结用的自足 mini 三件套（写临时目录；资产哈希按 CWD 用例文件实算）。

    不用真三件套：runner 执行用例时只拷 dependency_files + fixtures，
    contract.json 因资产清单自引用哈希不可固定点不能随行，故 fixture 合同
    由用例现场生成（结构校验口径与真冻结同一套 validate_three_piece）。
    """
    import hashlib
    card = {
        "card_id": "t11-fixture-card",
        "title": "入库探针 fixture 卡",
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


def sha256_bytes(data):
    import hashlib
    return hashlib.sha256(data).hexdigest()


def read_events(repo):
    path = Path(repo) / "events" / "events.jsonl"
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def submitted_event(repo, task_id):
    events = [e for e in read_events(repo)
              if e.get("task_id") == task_id and e.get("event_type") == "task.submitted"]
    return events[-1] if events else None


def head_files(repo):
    result = git(repo, "show", "--pretty=", "--name-only", "HEAD")
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def assert_submit_materialized(repo, task_id, expected_contents, failures, label):
    """REQ-1 落账结果断言：文件落盘 / 同 commit / payload 仓内相对路径 + sha256 可复核。"""
    task_dir = Path(repo) / "tasks" / task_id
    evidence_dir = task_dir / "evidence"
    files = sorted(evidence_dir.iterdir()) if evidence_dir.is_dir() else []
    if not bool(evidence_dir.is_dir() and len(files) == len(expected_contents)):
        failures.append(f"{label}: tasks/{task_id}/evidence/ 应含 {len(expected_contents)} 份证据文件，"
                        f"实际 {[f.name for f in files]}")
        return
    # AC-01「重名自动加短后缀，多份内容各自保留、引用互不覆盖」：
    # 同目录文件名必然唯一，旧断言 {(name,bytes)} 集合相等要求两个同名目录项
    # 并存，违反文件系统唯一名不变式——v2 改为内容多重集 + 文件名唯一 + 原名保留。
    disk = [(f.name, f.read_bytes()) for f in files]
    names = {f.name for f in files}
    if not bool(sorted(content for _n, content in disk) == sorted(content for _n, content in expected_contents)):
        failures.append(f"{label}: 落盘证据内容应与提交一致（多份内容各自保留），实际文件名 {[n for n, _c in disk]}")
    if not bool(len(names) == len(disk)):
        failures.append(f"{label}: 落盘证据文件名应互不相同（重名加后缀、引用互不覆盖），实际 {[n for n, _c in disk]}")
    for original in {name for name, _content in expected_contents}:
        if not bool(original in names):
            failures.append(f"{label}: 原文件名应原样落盘至少一份，实际 {sorted(names)}")
    commit_files = head_files(repo)
    missing = [f"tasks/{task_id}/evidence/{name}" for name in names
               if f"tasks/{task_id}/evidence/{name}" not in commit_files]
    if not bool(not missing):
        failures.append(f"{label}: 证据未与提交同 commit（git show HEAD 缺 {missing}）")
    for fixed in (f"tasks/{task_id}/task.md", "events/events.jsonl"):
        if not bool(fixed in commit_files):
            failures.append(f"{label}: 同 commit 断言缺 {fixed}")
    event = submitted_event(repo, task_id)
    if not bool(event):
        failures.append(f"{label}: task.submitted 事件缺失")
        return
    payload_evidence = (event.get("payload") or {}).get("evidence") or []
    if not bool(len(payload_evidence) == len(expected_contents)):
        failures.append(f"{label}: payload 证据应 {len(expected_contents)} 项，实际 {len(payload_evidence)}")
        return
    for item in payload_evidence:
        path = str(item.get("path") or "")
        digest = str(item.get("sha256") or "")
        prefix = f"tasks/{task_id}/evidence/"
        if not bool(path.startswith(prefix) and Path(path).name in names):
            failures.append(f"{label}: payload 证据 path 应为仓内相对路径 {prefix}<name>，实际 {path!r}")
            continue
        content = (Path(repo) / path).read_bytes()
        if not bool(digest == sha256_bytes(content)):
            failures.append(f"{label}: payload 证据 sha256 与落盘字节不符: {path}")
    if not bool(all(not Path(str(i.get("path") or "")).is_absolute() for i in payload_evidence)):
        failures.append(f"{label}: payload 仍含绝对路径: "
                        f"{[i.get('path') for i in payload_evidence]}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t11-store-") as temporary:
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
        git_setup(repo)

        from aidev.readmodel import task_detail
        from aidev.service import (claim, init_task, submit, submit_authoritative,
                                   synchronize)
        from aidev.specs import freeze_task
        from aidev.taskfile import read_task, write_task

        write_requirement(repo)
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "requirement")

        # 证据源文件：两份同 basename、内容不同（重名后缀场景）
        source_a = Path(temporary) / "src-a"
        source_b = Path(temporary) / "src-b"
        source_a.mkdir()
        source_b.mkdir()
        (source_a / "run.log").write_text("probe run A\n", encoding="utf-8", newline="\n")
        (source_b / "run.log").write_text("probe run B\n", encoding="utf-8", newline="\n")
        expected = [("run.log", b"probe run A\n"), ("run.log", b"probe run B\n")]

        report_path = Path(temporary) / "report.json"
        report_path.write_text(json.dumps(REPORT, ensure_ascii=False), encoding="utf-8", newline="\n")
        card_file, contract_file, mapping_file = write_fixture_three_piece(
            temporary, "case-evidence-store.py")

        # ---- 通道一：提案通道（submit → outbox 提案 → synchronize 落账）----
        workspace = Path(temporary) / "ws-proposal"
        try:
            created = init_task(str(repo), str(workspace), "T11 入库探针", "evidence-store",
                                "nfsnyy", "spec-t11")
            task_id = created["task_id"]
            freeze_task(str(repo), task_id, str(workspace),
                        card_file, contract_file, mapping_file,
                        None, "nfsnyy", "nfsnyy")
            claim(str(workspace), "agent-t11", "nfsnyy")
            synchronize(str(repo), [str(workspace)], "nfsnyy")
            submit(str(workspace), "agent-t11", "nfsnyy", str(report_path),
                   [str(source_a / "run.log"), str(source_b / "run.log")])
            synchronize(str(repo), [str(workspace)], "nfsnyy")
        except Exception as error:  #  setup 失败即红：诊断后退出
            failures.append(f"提案通道 setup 失败: {type(error).__name__}: {error}")
            task_id = None
        if task_id:
            metadata, _ = read_task(repo / "tasks" / task_id / "task.md")
            if not bool(metadata.get("state") == "Implemented"):
                failures.append(f"提案通道: 提交后状态应 Implemented，实际 {metadata.get('state')}")
            assert_submit_materialized(repo, task_id, expected, failures, "提案通道")
            detail = task_detail(str(repo), task_id)
            timeline_paths = []
            for event in (detail or {}).get("events") or []:
                for item in (event.get("payload") or {}).get("evidence") or []:
                    if isinstance(item, dict):
                        timeline_paths.append(str(item.get("path") or ""))
            if not bool(timeline_paths and all(p.startswith(f"tasks/{task_id}/evidence/") for p in timeline_paths)):
                failures.append(f"提案通道: 读面时间线证据 path 应全为仓内相对路径，实际 {timeline_paths}")

        # ---- 通道二：sigt 直回流通道（submit_authoritative）----
        task_two = "task-t11-direct-probe"
        now = datetime.now(timezone.utc)
        metadata_two = {
            "task_id": task_two, "title": "T11 直回流探针", "requirement": "evidence-store",
            "owner": "nfsnyy", "state": "In Progress", "spec_id": "spec-probe",
            "spec_pin": None, "lease": {
                "claimed_by": "spec-t11", "claimed_at": now.isoformat(),
                "expires_at": (now + timedelta(hours=24)).isoformat(),
                "proposal_id": "proposal-probe",
            },
            "created_at": now.isoformat(), "updated_at": now.isoformat(),
        }
        task_dir_two = repo / "tasks" / task_two
        task_dir_two.mkdir(parents=True)
        write_task(task_dir_two / "task.md", metadata_two, "# 直回流探针\n")
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "task two")
        report_two = Path(temporary) / "report-two.json"
        report_two.write_text(json.dumps(REPORT, ensure_ascii=False), encoding="utf-8", newline="\n")
        try:
            submit_authoritative(str(repo), task_two, "spec-t11", str(report_two),
                                 [str(source_a / "run.log"), str(source_b / "run.log")],
                                 "spec-t11")
        except Exception as error:
            failures.append(f"直回流通道 setup 失败: {type(error).__name__}: {error}")
        metadata_two, _ = read_task(task_dir_two / "task.md")
        if not bool(metadata_two.get("state") == "Implemented"):
            failures.append(f"直回流通道: 提交后状态应 Implemented，实际 {metadata_two.get('state')}")
        assert_submit_materialized(repo, task_two, expected, failures, "直回流通道")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
