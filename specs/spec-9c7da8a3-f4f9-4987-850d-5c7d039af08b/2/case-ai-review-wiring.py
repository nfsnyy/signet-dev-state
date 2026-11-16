"""case-ai-review-wiring：ai_review 阶段接线与落证（REQ-1/AC-01，规格目标红）。

in-proc 直调（临时 git 仓 + 进程内临时 HOME）。fixture 任务经完整链至
Implemented 后，随 verify --execute 附带评审报告（钉名参数 review_report_file）：
  · 全 pass 有效报告 → verify 通过 Verified；
  · verification.initial payload 含 ai_review 键（report_sha256/report_path/
    model_identity/summary/degraded）；
  · 报告原文落盘 tasks/{task_id}/verification/ai-review-report.json，
    磁盘 sha256 与 payload 一致；机测用例日志同目录（证据链完整）。
现行平台无该参数与阶段：调用点 TypeError → 本案红。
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


def read_events(repo):
    path = Path(repo) / "events" / "events.jsonl"
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def lifecycle_fixture(temporary, repo, label, card, mapping):
    """搭一个 Implemented 态 fixture 任务，返回 (task_id, spec_pin)。"""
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


def review_report(task_id, spec_pin):
    return {
        "model_identity": {"model": "reviewer-model-a", "harness": "reviewer-harness-a"},
        "subject": {"task_id": task_id, "spec_pin": spec_pin},
        "verdicts": [
            {"criterion_id": "AC-F1", "verdict": "pass", "rationale": "实现与判据一致",
             "evidence_refs": ["tasks/{0}/task.md:1".format(task_id)]},
        ],
    }


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t14-wire-") as temporary:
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

        task_id, spec_pin = lifecycle_fixture(temporary, repo, "wire", CARD_ONE, MAPPING_ONE)
        report_path = Path(temporary) / "ai-review-report.json"
        write_json(report_path, review_report(task_id, spec_pin))
        try:
            verify_task(str(repo), task_id, VERIFIER, CONFIRMER, execute=True,
                        review_report_file=str(report_path))
        except TypeError as error:
            failures.append("verify_task 未接线 review_report_file 参数（ai_review 阶段缺失）: " + str(error))
        except Exception as error:  # noqa: BLE001
            failures.append(f"附有效报告 verify 应通过，实际 {type(error).__name__}: {error}")
        else:
            metadata, _ = read_task(repo / "tasks" / task_id / "task.md")
            if not bool(metadata.get("state") == "Verified"):
                failures.append(f"verify 后状态应 Verified，实际 {metadata.get('state')}")
            initials = [e for e in read_events(repo)
                        if e.get("task_id") == task_id and e.get("event_type") == "verification.initial"]
            review_info = None
            if bool(len(initials) == 1):
                review_info = (initials[0].get("payload") or {}).get("ai_review")
            if not bool(isinstance(review_info, dict)):
                failures.append(f"verification.initial payload 应含 ai_review 键，实际 {initials}")
            else:
                if not bool(set(["report_sha256", "report_path", "model_identity", "summary", "degraded"]) <= set(review_info)):
                    failures.append(f"ai_review 键缺子键，实际 {sorted(review_info)}")
                target = repo / "tasks" / task_id / "verification" / "ai-review-report.json"
                if not bool(target.is_file()):
                    failures.append(f"报告应落盘 {target}")
                else:
                    import hashlib
                    digest = hashlib.sha256(target.read_bytes()).hexdigest()
                    if not bool(digest == review_info.get("report_sha256")):
                        failures.append(f"落盘报告 sha256 应与 payload 一致，实际 {digest} vs {review_info.get('report_sha256')}")
                if not bool((review_info.get("summary") or {}).get("pass") == 1):
                    failures.append(f"summary.pass 应=1，实际 {review_info.get('summary')}")
                if not bool(isinstance(review_info.get("degraded"), list) and not review_info.get("degraded")):
                    failures.append(f"degraded 应为空列表，实际 {review_info.get('degraded')}")
            if not bool((repo / "tasks" / task_id / "verification" / "case-probe.log").is_file()):
                failures.append("机测用例日志 case-probe.log 应同链落盘")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
