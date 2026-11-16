"""case-ai-review-schema：评审报告 schema 与 subject 比对（REQ-1/AC-02，规格目标红）。

in-proc 直调（临时 git 仓 + 进程内临时 HOME）。同一 fixture 任务两次附报告
verify --execute，均为拒签路径（任务保持 Implemented，可重试）：
  · 报告缺 model_identity 键 → verify.ai_review_invalid_report；
  · subject.spec_pin 与任务 spec_pin 不一致 → verify.ai_review_invalid_report。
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

CARD_ONE = {
    "card_id": "t14-review-probe-card",
    "title": "评审探针卡",
    "verify_notes": "fixture：in-proc 直调，临时 git 仓 + 临时 HOME。",
    "criteria": [
        {"criterion_id": "AC-F1", "strength": "must", "reqs": ["REQ-1"],
         "text": "评审探针判据一。"},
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
        {"case_id": "case-probe", "title": "评审探针用例",
         "command": ["python", "-c", "print('{\"ok\": true}')"],
         "fixtures": [],
         "expect": {"exit_code": 0, "stdout_contains": "\"ok\": true"}},
    ],
}

MAPPING_ONE = {
    "mapping_id": "t14-review-probe-mapping",
    "rows": [
        {"criterion_id": "AC-F1", "manual": False, "reqs": ["REQ-1"],
         "case_ids": ["case-probe"]},
    ],
}


def git(repo, *arguments, check=True):
    return subprocess.run(["git", "-C", str(repo), *arguments],
                          capture_output=True, text=True, check=check)


def write_json(path, document):
    Path(path).write_text(json.dumps(document, ensure_ascii=False, indent=1),
                          encoding="utf-8", newline="\n")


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


def verdicts_all(task_id):
    return [
        {"criterion_id": "AC-F1", "verdict": "pass", "rationale": "实现与判据一致",
         "evidence_refs": ["tasks/{0}/task.md:1".format(task_id)]},
    ]


def expect_invalid_report(verify_task, repo, task_id, report, label, failures):
    report_path = Path(repo).parent / ("schema-" + label + ".json")
    write_json(report_path, report)
    try:
        verify_task(str(repo), task_id, VERIFIER, CONFIRMER, execute=True,
                    review_report_file=str(report_path))
        failures.append(f"[{label}] 结构不符报告应被 verify.ai_review_invalid_report 拒签，实际通过")
    except TypeError as error:
        failures.append(f"[{label}] verify_task 未接线 review_report_file 参数: {error}")
    except Exception as error:  # noqa: BLE001
        code = getattr(error, "code", type(error).__name__)
        if not bool(code == "verify.ai_review_invalid_report"):
            failures.append(f"[{label}] 应 verify.ai_review_invalid_report，实际 {code}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t14-schema-") as temporary:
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

        task_id, spec_pin = lifecycle_fixture(temporary, repo, "schema", CARD_ONE, MAPPING_ONE)

        missing_identity = {
            "subject": {"task_id": task_id, "spec_pin": spec_pin},
            "verdicts": verdicts_all(task_id),
        }
        expect_invalid_report(verify_task, repo, task_id, missing_identity, "缺model_identity", failures)

        wrong_pin = {
            "model_identity": {"model": "reviewer-model-a", "harness": "reviewer-harness-a"},
            "subject": {"task_id": task_id, "spec_pin": {"spec_id": "spec-wrong", "acceptance_card": {"version": "999"}}},
            "verdicts": verdicts_all(task_id),
        }
        expect_invalid_report(verify_task, repo, task_id, wrong_pin, "spec_pin不符", failures)

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
