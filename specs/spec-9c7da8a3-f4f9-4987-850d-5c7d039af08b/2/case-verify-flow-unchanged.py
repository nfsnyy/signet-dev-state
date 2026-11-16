"""case-verify-flow-unchanged：verify 现有流程语义不回归（AC-05/REQ-5，现行即绿）。

in-proc 直调 service/lifecycle 领域函数（临时 git 仓 + 进程内临时 HOME）。
fixture 任务 interfaces 缺省（历史任务形态），全生命周期——
  init_task → freeze_task → claim → synchronize → submit → synchronize
  → verify_task(execute=True) 原样通过：
    · 冻结用例照常执行（净室子进程跑 python -c 探针）；
    · verification.initial 事件 payload 含 workspace_fingerprint（ship 指纹语义）；
    · 任务状态经 Verified 流转；
  self_review 归因不变：实现者 alias 任 verify 的 verifier 或 confirmed_by 均被
    verify.self_review 拒绝；
  人审落证不变：含 manual 行的卡 verify --execute 缺 --manual-results 被
    verify.manual_results_required 拒绝。
本用例起草态即绿（现行行为全成立）；conformance 阶段落地后任何一处转红 =
新阶段破坏了既有 verify 流程语义（REQ-5 违例）。
T13 实测全案 90s，提供 argv main/self-review/manual 三部；缺省 all 保留原样直跑。
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

PLATFORM = r"C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1"
sys.path.insert(0, PLATFORM)

USER = "nfsnyy"
IMPLEMENTER = "agent-t12fx"
VERIFIER = "t12-verifier"
CONFIRMER = "t12-confirmer"

REQUIREMENT_MD = """---
requirement_id: conformance-flow-probe
title: 验收流程探针 fixture
status: confirmed
priority: P1
owner: nfsnyy
created_at: 2026-11-13T01:00:00.000Z
updated_at: 2026-11-13T01:00:00.000Z
---

# 验收流程探针

## 判据条目

- REQ-1：探针条目一。
- REQ-2：探针条目二。
- REQ-3：探针条目三。
- REQ-4：探针条目四。
- REQ-5：探针条目五。
"""

GOOD_REPORT = {
    "implemented": "流程探针",
    "executed": [{"command": ["python", "probe.py"], "output": "probe ok"}],
    "not_executed": [],
    "deviations": [],
    "collaboration_requests": [],
}

CARD_ONE = {
    "card_id": "t12-flow-probe-card",
    "title": "流程探针卡",
    "verify_notes": "fixture：in-proc 直调，临时 git 仓 + 临时 HOME。",
    "criteria": [
        {"criterion_id": "AC-F1", "strength": "must", "reqs": ["REQ-1"],
         "text": "流程探针判据一。"},
    ],
}

CARD_MANUAL = {
    "card_id": "t12-flow-probe-card-m",
    "title": "流程探针卡（含人审行）",
    "verify_notes": "fixture：in-proc 直调，临时 git 仓 + 临时 HOME。",
    "criteria": [
        {"criterion_id": "AC-F1", "strength": "must", "reqs": ["REQ-1"],
         "text": "流程探针判据一。"},
        {"criterion_id": "AC-F2", "strength": "must", "reqs": ["REQ-2"],
         "text": "流程探针人审判据二。"},
    ],
}

CONTRACT = {
    "contract_id": "t12-flow-probe-contract",
    "contract_type": "target",
    "operation_set": None,
    "environment": {
        "runner": "python",
        "allowed_env": ["PATH", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "USERPROFILE",
                        "HOMEDRIVE", "HOMEPATH", "TEMP", "TMP"],
        "dependency_files": [],
        "endpoints": {},
    },
    "assets": {},
    "cases": [
        {"case_id": "case-probe", "title": "流程探针用例",
         "command": ["python", "-c", "print('{\"ok\": true}')"],
         "fixtures": [],
         "expect": {"exit_code": 0, "stdout_contains": "\"ok\": true"}},
    ],
}

MAPPING_ONE = {
    "mapping_id": "t12-flow-probe-mapping",
    "rows": [
        {"criterion_id": "AC-F1", "manual": False, "reqs": ["REQ-1"],
         "case_ids": ["case-probe"]},
    ],
}

MAPPING_MANUAL = {
    "mapping_id": "t12-flow-probe-mapping-m",
    "rows": [
        {"criterion_id": "AC-F1", "manual": False, "reqs": ["REQ-1"],
         "case_ids": ["case-probe"]},
        {"criterion_id": "AC-F2", "manual": True, "reqs": ["REQ-2"], "case_ids": []},
    ],
}


def git(repo, *arguments, check=True):
    return subprocess.run(["git", "-C", str(repo), *arguments],
                          capture_output=True, text=True, check=check)


def write_json(path, document):
    Path(path).write_text(json.dumps(document, ensure_ascii=False, indent=1),
                          encoding="utf-8", newline="\n")


def read_events(repo):
    path = Path(repo) / "events" / "events.jsonl"
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def lifecycle_fixture(temporary, repo, label, card, mapping):
    """搭一个 Implemented 态 fixture 任务，返回 task_id。"""
    from aidev.service import claim, init_task, submit, synchronize
    from aidev.specs import freeze_task

    workspace = Path(temporary) / ("ws-" + label)
    created = init_task(str(repo), str(workspace), "流程探针 " + label,
                        "conformance-flow-probe", USER, "spec-t12")
    task_id = created["task_id"]
    tmp = Path(temporary) / ("three-" + label)
    tmp.mkdir(exist_ok=True)
    card_file, contract_file, mapping_file = tmp / "card.json", tmp / "contract.json", tmp / "mapping.json"
    write_json(card_file, card)
    write_json(contract_file, CONTRACT)
    write_json(mapping_file, mapping)
    freeze_task(str(repo), task_id, str(workspace), str(card_file), str(contract_file),
                str(mapping_file), None, USER, USER)
    claim(str(workspace), IMPLEMENTER, USER)
    synchronize(str(repo), [str(workspace)], USER)
    evidence = Path(temporary) / ("evidence-" + label + ".log")
    evidence.write_text("flow probe evidence\n", encoding="utf-8", newline="\n")
    report_path = Path(temporary) / ("report-" + label + ".json")
    report_path.write_text(json.dumps(GOOD_REPORT, ensure_ascii=False), encoding="utf-8", newline="\n")
    submit(str(workspace), IMPLEMENTER, USER, str(report_path), [str(evidence)])
    synchronize(str(repo), [str(workspace)], USER)
    return task_id


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    part = sys.argv[1] if len(sys.argv) > 1 else "all"
    if part not in ("all", "main", "self-review", "manual"):
        print(json.dumps({"ok": False, "failures": [f"未知分部: {part}"]}, ensure_ascii=False))
        sys.exit(1)
    with tempfile.TemporaryDirectory(prefix="aidev-t12-flow-") as temporary:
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
        git(repo, "config", "user.name", "t12-probe")
        git(repo, "config", "user.email", "t12-probe@example.invalid")
        req_dir = repo / "requirements" / "conformance-flow-probe"
        req_dir.mkdir(parents=True)
        (req_dir / "requirement.md").write_text(REQUIREMENT_MD, encoding="utf-8", newline="\n")
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "requirement")

        from aidev.errors import PlatformError
        from aidev.lifecycle import verify_task
        from aidev.taskfile import read_task

        if part in ("all", "main"):
            # 主流程：null-interfaces 任务 verify --execute 原样通过
            task_id = lifecycle_fixture(temporary, repo, "main", CARD_ONE, MAPPING_ONE)
            try:
                verify_task(str(repo), task_id, VERIFIER, CONFIRMER, execute=True)
            except Exception as error:
                failures.append(f"verify --execute 应原样通过，实际 {type(error).__name__}: {error}")
            metadata, _ = read_task(repo / "tasks" / task_id / "task.md")
            if not bool(metadata.get("state") == "Verified"):
                failures.append(f"verify 后状态应 Verified，实际 {metadata.get('state')}")
            initials = [e for e in read_events(repo)
                        if e.get("task_id") == task_id and e.get("event_type") == "verification.initial"]
            if not bool(len(initials) == 1 and "workspace_fingerprint" in (initials[0].get("payload") or {})):
                failures.append(f"verification.initial 应恰 1 个且 payload 含 workspace_fingerprint，实际 {initials}")

        if part in ("all", "self-review"):
            # self_review：实现者任 verifier / confirmed_by 均拒
            task_sr = lifecycle_fixture(temporary, repo, "sr", CARD_ONE, MAPPING_ONE)
            try:
                verify_task(str(repo), task_sr, IMPLEMENTER, CONFIRMER, execute=True)
                failures.append("实现者任 verifier 未被 verify.self_review 拒绝")
            except PlatformError as error:
                if not bool(error.code == "verify.self_review"):
                    failures.append(f"verifier=实现者应 verify.self_review，实际 {error.code}")
            try:
                verify_task(str(repo), task_sr, VERIFIER, IMPLEMENTER, execute=True)
                failures.append("实现者任 confirmed_by 未被 verify.self_review 拒绝")
            except PlatformError as error:
                if not bool(error.code == "verify.self_review"):
                    failures.append(f"confirmed_by=实现者应 verify.self_review，实际 {error.code}")

        if part in ("all", "manual"):
            # 人审落证：manual 行缺 --manual-results 拒
            task_md = lifecycle_fixture(temporary, repo, "md", CARD_MANUAL, MAPPING_MANUAL)
            try:
                verify_task(str(repo), task_md, VERIFIER, CONFIRMER, execute=True)
                failures.append("manual 行缺 --manual-results 未被 verify.manual_results_required 拒绝")
            except PlatformError as error:
                if not bool(error.code == "verify.manual_results_required"):
                    failures.append(f"manual 缺件应 verify.manual_results_required，实际 {error.code}")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
