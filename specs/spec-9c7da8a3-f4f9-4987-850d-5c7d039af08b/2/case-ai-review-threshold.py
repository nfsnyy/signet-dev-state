"""case-ai-review-threshold：判定质量门槛与 pass 降级（REQ-3/AC-04，规格目标红）。

in-proc 直调（临时 git 仓 + 进程内临时 HOME）。三判据 fixture 任务三次附报告
verify --execute：
  · fail 判定 evidence_refs 为空 → verify.ai_review_invalid_report（拒签，
    任务保持 Implemented）；
  · doubt 判定 evidence_refs 为空 → verify.ai_review_invalid_report（拒签，
    与 fail 同门槛）；
  · pass 无引用 + doubt 有引用混合报告 → verify 通过（doubt 不阻断），
    payload ai_review.degraded 记降级条目、summary 按降级后口径统计。
现行平台无 review_report_file 参数：调用点 TypeError → 本案红。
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

CARD_THREE = {
    "card_id": "t14-review-probe-card-c3",
    "title": "评审探针卡（三判据）",
    "verify_notes": "fixture：in-proc 直调，临时 git 仓 + 临时 HOME。",
    "criteria": [
        {"criterion_id": "AC-C1", "strength": "must", "reqs": ["REQ-1"],
         "text": "评审探针判据一。"},
        {"criterion_id": "AC-C2", "strength": "must", "reqs": ["REQ-1"],
         "text": "评审探针判据二。"},
        {"criterion_id": "AC-C3", "strength": "must", "reqs": ["REQ-1"],
         "text": "评审探针判据三。"},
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
        {"case_id": "case-probe-3", "title": "评审探针用例三",
         "command": ["python", "-c", "print('{\"ok\": true}')"],
         "fixtures": [],
         "expect": {"exit_code": 0, "stdout_contains": "\"ok\": true"}},
    ],
}

MAPPING_THREE = {
    "mapping_id": "t14-review-probe-mapping-c3",
    "rows": [
        {"criterion_id": "AC-C1", "manual": False, "reqs": ["REQ-1"],
         "case_ids": ["case-probe-1"]},
        {"criterion_id": "AC-C2", "manual": False, "reqs": ["REQ-1"],
         "case_ids": ["case-probe-2"]},
        {"criterion_id": "AC-C3", "manual": False, "reqs": ["REQ-1"],
         "case_ids": ["case-probe-3"]},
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


def base_report(task_id, spec_pin):
    return {
        "model_identity": {"model": "reviewer-model-a", "harness": "reviewer-harness-a"},
        "subject": {"task_id": task_id, "spec_pin": spec_pin},
        "verdicts": [],
    }


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t14-thresh-") as temporary:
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
        from aidev.taskfile import read_task

        task_id, spec_pin = lifecycle_fixture(temporary, repo, "thresh", CARD_THREE, MAPPING_THREE)

        fail_no_refs = base_report(task_id, spec_pin)
        fail_no_refs["verdicts"] = [
            {"criterion_id": "AC-C1", "verdict": "pass", "rationale": "一致", "evidence_refs": ["probe:1"]},
            {"criterion_id": "AC-C2", "verdict": "fail", "rationale": "实现缺项", "evidence_refs": []},
            {"criterion_id": "AC-C3", "verdict": "pass", "rationale": "一致", "evidence_refs": ["probe:3"]},
        ]
        report_path = Path(temporary) / "thresh-fail-no-refs.json"
        write_json(report_path, fail_no_refs)
        try:
            verify_task(str(repo), task_id, VERIFIER, CONFIRMER, execute=True,
                        review_report_file=str(report_path))
            failures.append("[fail无引用] 应被 verify.ai_review_invalid_report 拒签，实际通过")
        except TypeError as error:
            failures.append(f"[fail无引用] verify_task 未接线 review_report_file 参数: {error}")
        except Exception as error:  # noqa: BLE001
            code = getattr(error, "code", type(error).__name__)
            if not bool(code == "verify.ai_review_invalid_report"):
                failures.append(f"[fail无引用] 应 verify.ai_review_invalid_report，实际 {code}")

        doubt_no_refs = base_report(task_id, spec_pin)
        doubt_no_refs["verdicts"] = [
            {"criterion_id": "AC-C1", "verdict": "pass", "rationale": "一致", "evidence_refs": ["probe:1"]},
            {"criterion_id": "AC-C2", "verdict": "doubt", "rationale": "证据未附", "evidence_refs": []},
            {"criterion_id": "AC-C3", "verdict": "pass", "rationale": "一致", "evidence_refs": ["probe:3"]},
        ]
        report_path_doubt = Path(temporary) / "thresh-doubt-no-refs.json"
        write_json(report_path_doubt, doubt_no_refs)
        try:
            verify_task(str(repo), task_id, VERIFIER, CONFIRMER, execute=True,
                        review_report_file=str(report_path_doubt))
            failures.append("[doubt无引用] 应被 verify.ai_review_invalid_report 拒签，实际通过")
        except TypeError as error:
            failures.append(f"[doubt无引用] verify_task 未接线 review_report_file 参数: {error}")
        except Exception as error:  # noqa: BLE001
            code = getattr(error, "code", type(error).__name__)
            if not bool(code == "verify.ai_review_invalid_report"):
                failures.append(f"[doubt无引用] 应 verify.ai_review_invalid_report，实际 {code}")

        mixed = base_report(task_id, spec_pin)
        mixed["verdicts"] = [
            {"criterion_id": "AC-C1", "verdict": "pass", "rationale": "一致", "evidence_refs": ["probe:1"]},
            {"criterion_id": "AC-C2", "verdict": "pass", "rationale": "表面一致但未留证", "evidence_refs": []},
            {"criterion_id": "AC-C3", "verdict": "doubt", "rationale": "证据链看不全", "evidence_refs": ["event:task.claimed"]},
        ]
        report_path2 = Path(temporary) / "thresh-mixed.json"
        write_json(report_path2, mixed)
        try:
            verify_task(str(repo), task_id, VERIFIER, CONFIRMER, execute=True,
                        review_report_file=str(report_path2))
        except TypeError as error:
            failures.append(f"[混合报告] verify_task 未接线 review_report_file 参数: {error}")
        except Exception as error:  # noqa: BLE001
            failures.append(f"[混合报告] doubt/降级场景 verify 应通过，实际 {type(error).__name__}: {error}")
        else:
            metadata, _ = read_task(repo / "tasks" / task_id / "task.md")
            if not bool(metadata.get("state") == "Verified"):
                failures.append(f"[混合报告] verify 后状态应 Verified，实际 {metadata.get('state')}")
            initials = [e for e in read_events(repo)
                        if e.get("task_id") == task_id and e.get("event_type") == "verification.initial"]
            review_info = (initials[0].get("payload") or {}).get("ai_review") if bool(len(initials) == 1) else None
            if not bool(isinstance(review_info, dict)):
                failures.append(f"[混合报告] payload.ai_review 缺失，实际 {initials}")
            else:
                degraded = review_info.get("degraded")
                if not bool(degraded == [{"criterion_id": "AC-C2", "from": "pass"}]):
                    failures.append(f"[混合报告] degraded 应恰为 AC-C2 自 pass 降级，实际 {degraded}")
                summary = review_info.get("summary") or {}
                if not bool(summary.get("pass") == 1 and summary.get("fail") == 0 and summary.get("doubt") == 2):
                    failures.append(f"[混合报告] summary 应 pass=1/fail=0/doubt=2（降级后口径），实际 {summary}")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
