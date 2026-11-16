"""case-ai-review-provenance：异源标识进报告头并忠实落账（REQ-2/AC-05，规格目标红）。

in-proc 直调（临时 git 仓 + 进程内临时 HOME）。两判据 fixture 任务附报告
verify --execute：
  · 报告头 model_identity（含 model/harness 及附加会话标识键）原样落入
    verification.initial payload.ai_review.model_identity（浅结构忠实，不少键不改值）；
  · report_sha256 与 tasks/{task_id}/verification/ai-review-report.json 磁盘
    字节一致、report_path 为账本相对路径；
  · summary 逐档统计正确（pass=2/fail=0/doubt=0、degraded 空）。
现行平台无该参数与负载：调用点 TypeError → 本案红。
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

PLATFORM = r"C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1"
sys.path.insert(0, PLATFORM)

USER = "nfsnyy"
IMPLEMENTER = "agent-t14fx"
VERIFIER = "t14-verifier"
CONFIRMER = "t14-confirmer"

REQUIREMENT_MD = """---
requirement_id: cross-review-probe
title: 异源评审探针 fixture
status: confirmed
priority: P1
owner: nfsnyy
created_at: 2026-11-13T09:00:00.000Z
updated_at: 2026-11-13T09:00:00.000Z
---

# 异源评审探针

## 判据条目

- REQ-1：探针条目一。
"""

CARD_TWO = {
    "card_id": "t14-review-probe-card-c2",
    "title": "评审探针卡（两判据）",
    "verify_notes": "fixture：in-proc 直调，临时 git 仓 + 临时 HOME。",
    "criteria": [
        {"criterion_id": "AC-P1", "strength": "must", "reqs": ["REQ-1"],
         "text": "评审探针判据一。"},
        {"criterion_id": "AC-P2", "strength": "must", "reqs": ["REQ-1"],
         "text": "评审探针判据二。"},
    ],
}

CONTRACT = {
    "contract_id": "t14-review-probe-contract",
    "contract_type": "target",
    "operation_set": None,
    "environment": {
        "runner": "python",
        "allowed_env": ["PATH", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "USERPROFILE",
                        "HOMEDRIVE", "HOMEPATH", "TEMP", "TMP"],
        "dependency_files": [],
        "endpoints": {},
    },
    "interfaces": None,
    "assets": {},
    "cases": [
        {"case_id": "case-probe-1", "title": "评审探针用例一",
         "command": ["python", "-c", "print('{\"ok\": true}')"],
         "fixtures": [],
         "expect": {"exit_code": 0, "stdout_contains": "\"ok\": true"}},
        {"case_id": "case-probe-2", "title": "评审探针用例二",
         "command": ["python", "-c", "print('{\"ok\": true}')"],
         "fixtures": [],
         "expect": {"exit_code": 0, "stdout_contains": "\"ok\": true"}},
    ],
}

MAPPING_TWO = {
    "mapping_id": "t14-review-probe-mapping-c2",
    "rows": [
        {"criterion_id": "AC-P1", "manual": False, "reqs": ["REQ-1"],
         "case_ids": ["case-probe-1"]},
        {"criterion_id": "AC-P2", "manual": False, "reqs": ["REQ-1"],
         "case_ids": ["case-probe-2"]},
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
    from aidev.service import claim, init_task, submit, synchronize
    from aidev.specs import freeze_task
    from aidev.taskfile import read_task

    workspace = Path(temporary) / ("ws-" + label)
    created = init_task(str(repo), str(workspace), "评审探针 " + label,
                        "cross-review-probe", USER, "spec-t14")
    task_id = created["task_id"]
    tmp = Path(temporary) / ("three-" + label)
    tmp.mkdir(exist_ok=True)
    card_file = tmp / "card.json"
    contract_file = tmp / "contract.json"
    mapping_file = tmp / "mapping.json"
    write_json(card_file, card)
    write_json(contract_file, CONTRACT)
    write_json(mapping_file, mapping)
    freeze_task(str(repo), task_id, str(workspace), str(card_file), str(contract_file),
                str(mapping_file), None, USER, USER)
    claim(str(workspace), IMPLEMENTER, USER)
    synchronize(str(repo), [str(workspace)], USER)
    evidence = Path(temporary) / ("evidence-" + label + ".log")
    evidence.write_text("review probe evidence\n", encoding="utf-8", newline="\n")
    report_path = Path(temporary) / ("report-" + label + ".json")
    report_path.write_text(json.dumps({
        "implemented": "评审探针",
        "executed": [{"command": ["python", "probe.py"], "output": "probe ok"}],
        "not_executed": [],
        "deviations": [],
        "collaboration_requests": [],
    }, ensure_ascii=False), encoding="utf-8", newline="\n")
    submit(str(workspace), IMPLEMENTER, USER, str(report_path), [str(evidence)])
    synchronize(str(repo), [str(workspace)], USER)
    metadata, _ = read_task(repo / "tasks" / task_id / "task.md")
    return task_id, metadata.get("spec_pin")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    identity = {"model": "distinct-model-zzz", "harness": "distinct-harness-qq",
                "session": "review-session-0001"}
    with tempfile.TemporaryDirectory(prefix="aidev-t14-prov-") as temporary:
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
        git(repo, "config", "user.name", "t14-probe")
        git(repo, "config", "user.email", "t14-probe@example.invalid")
        req_dir = repo / "requirements" / "cross-review-probe"
        req_dir.mkdir(parents=True)
        (req_dir / "requirement.md").write_text(REQUIREMENT_MD, encoding="utf-8", newline="\n")
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "requirement")

        from aidev.lifecycle import verify_task

        task_id, spec_pin = lifecycle_fixture(temporary, repo, "prov", CARD_TWO, MAPPING_TWO)
        report = {
            "model_identity": identity,
            "subject": {"task_id": task_id, "spec_pin": spec_pin},
            "verdicts": [
                {"criterion_id": "AC-P1", "verdict": "pass", "rationale": "一致",
                 "evidence_refs": ["tasks/{0}/task.md:1".format(task_id)]},
                {"criterion_id": "AC-P2", "verdict": "pass", "rationale": "一致",
                 "evidence_refs": ["event:task.claimed"]},
            ],
        }
        report_path = Path(temporary) / "ai-review-report.json"
        write_json(report_path, report)
        try:
            verify_task(str(repo), task_id, VERIFIER, CONFIRMER, execute=True,
                        review_report_file=str(report_path))
        except TypeError as error:
            failures.append("verify_task 未接线 review_report_file 参数（ai_review 阶段缺失）: " + str(error))
        except Exception as error:  # noqa: BLE001
            failures.append(f"附有效报告 verify 应通过，实际 {type(error).__name__}: {error}")
        else:
            initials = [e for e in read_events(repo)
                        if e.get("task_id") == task_id and e.get("event_type") == "verification.initial"]
            review_info = (initials[0].get("payload") or {}).get("ai_review") if bool(len(initials) == 1) else None
            if not bool(isinstance(review_info, dict)):
                failures.append(f"verification.initial payload 应含 ai_review 键，实际 {initials}")
            else:
                if not bool(review_info.get("model_identity") == identity):
                    failures.append(f"model_identity 应原样落账（含附加键），实际 {review_info.get('model_identity')}")
                if not bool(review_info.get("report_path") == f"tasks/{task_id}/verification/ai-review-report.json"):
                    failures.append(f"report_path 应为账本相对路径，实际 {review_info.get('report_path')}")
                target = repo / "tasks" / task_id / "verification" / "ai-review-report.json"
                if not bool(target.is_file()):
                    failures.append(f"报告应落盘 {target}")
                else:
                    digest = hashlib.sha256(target.read_bytes()).hexdigest()
                    if not bool(digest == review_info.get("report_sha256")):
                        failures.append(f"report_sha256 应与磁盘一致，实际 {digest} vs {review_info.get('report_sha256')}")
                summary = review_info.get("summary") or {}
                if not bool(summary.get("pass") == 2 and summary.get("fail") == 0 and summary.get("doubt") == 0):
                    failures.append(f"summary 应 pass=2/fail=0/doubt=0，实际 {summary}")
                if not bool(isinstance(review_info.get("degraded"), list) and not review_info.get("degraded")):
                    failures.append(f"degraded 应为空列表，实际 {review_info.get('degraded')}")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
