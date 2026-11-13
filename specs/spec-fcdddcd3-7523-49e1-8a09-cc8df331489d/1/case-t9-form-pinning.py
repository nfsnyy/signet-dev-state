"""case-t9-form-pinning：T9 事故类回归钉扎（AC-04/REQ-4，规格目标红）。

T9 事故：「名称」字段未 refreeze 即删——冻结声明（卡面自然语言）有、实现无，
机器无感。本用例把该方向钉成机器断言：冻结声明的表单字段被删 → verify
conformance 红，错误指向该字段声明。

Part A（stub 对账面，精确复演「声明两字段 → 实现删一字段」）：
  fixture 冻结声明 FORM-01 两字段表单（label(text,必填)/scope(select,必填)，
  忠实缩小自 T9 PAT 表单），stub 活体面只渲染 scope（=实现删 label）；
  aidev.conformance.check_contract 必出恰 1 条 finding：
    code=c8.conformance_field_missing、declaration_id=FORM-01、field=label。

Part B（真实 verify 端到端 wiring）：
  fixture 任务（interfaces 缺省=false，携带表单声明）冻结较真实 /login 活体面
  多报一字段的 FORM-99（user/password/otp；otp 即「被删字段」方向等价物：
  冻结声明有、活体无）；走完 claim→submit→sync 至 Implemented 后
  verify_task(execute=True) 必须红：PlatformError code=c8.conformance_field_missing，
  details 指向 FORM-99/otp（str(details) 同时含两串）。
本用例起草期对现行平台两 Part 均规格目标红（Part A ImportError；Part B
verify 直过无 conformance），红态理由入 submit 报告。
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

PLATFORM = r"C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1"
sys.path.insert(0, PLATFORM)

REQUIREMENT_MD = """---
requirement_id: conformance-t9-probe
title: T9 事故钉扎探针 fixture
status: confirmed
priority: P1
owner: nfsnyy
created_at: 2026-11-13T01:00:00.000Z
updated_at: 2026-11-13T01:00:00.000Z
---

# T9 事故钉扎探针

## 判据条目

- REQ-1：探针条目一。
- REQ-2：探针条目二。
- REQ-3：探针条目三。
- REQ-4：探针条目四。
- REQ-5：探针条目五。
"""

GOOD_REPORT = {
    "implemented": "T9 钉扎探针",
    "executed": [{"command": ["python", "probe.py"], "output": "probe ok"}],
    "not_executed": [],
    "deviations": [],
    "collaboration_requests": [],
}

CARD = {
    "card_id": "t12-t9-probe-card",
    "title": "T9 钉扎探针卡",
    "verify_notes": "fixture：in-proc 直调，临时 git 仓 + 临时 HOME。",
    "criteria": [
        {"criterion_id": "AC-F1", "strength": "must", "reqs": ["REQ-4"], "text": "探针判据一。"},
    ],
}

MAPPING = {
    "mapping_id": "t12-t9-probe-mapping",
    "rows": [
        {"criterion_id": "AC-F1", "manual": False, "reqs": ["REQ-4"], "case_ids": ["case-probe"]},
    ],
}

CONTRACT_BASE = {
    "contract_id": "t12-t9-probe-contract",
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
        {"case_id": "case-probe", "title": "探针用例",
         "command": ["python", "-c", "print('{\"ok\": true}')"],
         "fixtures": [],
         "expect": {"exit_code": 0, "stdout_contains": "\"ok\": true"}},
    ],
}

INTERFACES_A = {
    "version": 1,
    "forms": [
        {"id": "FORM-01", "page": "/fixture/pat", "fields": [
            {"name": "label", "type": "text", "required": True},
            {"name": "scope", "type": "select", "required": True},
        ]}
    ],
}

INTERFACES_B = {
    "version": 1,
    "forms": [
        {"id": "FORM-99", "page": "/login", "fields": [
            {"name": "user", "type": "text", "required": True},
            {"name": "password", "type": "password", "required": True},
            {"name": "otp", "type": "text", "required": True},
        ]}
    ],
}


def git(repo, *arguments, check=True):
    return subprocess.run(["git", "-C", str(repo), *arguments],
                          capture_output=True, text=True, check=check)


def write_json(path, document):
    Path(path).write_text(json.dumps(document, ensure_ascii=False, indent=1),
                          encoding="utf-8", newline="\n")


def make_surface_form_only(html_map):
    async def app(scope, receive, send):
        path = scope["path"]
        if path in html_map:
            await send({"type": "http.response.start", "status": 200,
                        "headers": [(b"content-type", b"text/html; charset=utf-8")]})
            await send({"type": "http.response.body", "body": html_map[path].encode("utf-8"),
                        "more_body": False})
            return
        await send({"type": "http.response.start", "status": 404,
                    "headers": [(b"content-type", b"application/json")]})
        await send({"type": "http.response.body", "body": b"{}", "more_body": False})
    return app


def part_a(failures):
    try:
        from aidev.conformance import check_contract
    except ImportError:
        failures.append("Part A: aidev.conformance 模块不存在（conformance 阶段未实现，规格目标红）")
        return
    surface = make_surface_form_only({
        # 实现删一字段：冻结声明有 label，活体面只剩 scope（忠实复演 T9 方向）
        "/fixture/pat": ('<form method="post" action="/fixture/pat">'
                         '<label>范围：<select name="scope" required></select></label>'
                         '<button type="submit">签发</button></form>'),
    })
    findings = check_contract(INTERFACES_A, surface, None)
    got = [(f.get("code"), f.get("declaration_id"), f.get("field")) for f in findings]
    if not bool(got == [("c8.conformance_field_missing", "FORM-01", "label")]):
        failures.append(f"Part A: 期望恰 1 条 c8.conformance_field_missing/FORM-01/label，实际 {got}")


def part_b(temporary, repo, failures):
    from aidev.errors import PlatformError
    from aidev.lifecycle import verify_task
    from aidev.service import claim, init_task, submit, synchronize
    from aidev.specs import freeze_task

    workspace = Path(temporary) / "ws-t9b"
    created = init_task(str(repo), str(workspace), "T9 钉扎端到端", "conformance-t9-probe",
                        "nfsnyy", "spec-t12")
    task_id = created["task_id"]
    tmp = Path(temporary) / "three-t9b"
    tmp.mkdir(exist_ok=True)
    card_file, contract_file, mapping_file = tmp / "card.json", tmp / "contract.json", tmp / "mapping.json"
    write_json(card_file, CARD)
    contract = dict(CONTRACT_BASE)
    contract["interfaces"] = INTERFACES_B
    write_json(contract_file, contract)
    write_json(mapping_file, MAPPING)
    freeze_task(str(repo), task_id, str(workspace), str(card_file), str(contract_file),
                str(mapping_file), None, "nfsnyy", "nfsnyy")
    claim(str(workspace), "agent-t12fx", "nfsnyy")
    synchronize(str(repo), [str(workspace)], "nfsnyy")
    evidence = Path(temporary) / "evidence-t9b.log"
    evidence.write_text("t9 pinning evidence\n", encoding="utf-8", newline="\n")
    report_path = Path(temporary) / "report-t9b.json"
    report_path.write_text(json.dumps(GOOD_REPORT, ensure_ascii=False), encoding="utf-8", newline="\n")
    submit(str(workspace), "agent-t12fx", "nfsnyy", str(report_path), [str(evidence)])
    synchronize(str(repo), [str(workspace)], "nfsnyy")

    try:
        verify_task(str(repo), task_id, "t12-verifier", "t12-confirmer", execute=True)
    except PlatformError as error:
        if not bool(error.code == "c8.conformance_field_missing"):
            failures.append(f"Part B: verify 应红 c8.conformance_field_missing，实际 {error.code}")
        else:
            text = json.dumps(getattr(error, "details", None) or {}, ensure_ascii=False)
            if not bool("FORM-99" in text and "otp" in text):
                failures.append(f"Part B: details 应指向 FORM-99/otp，实际 {text}")
    else:
        failures.append("Part B: verify --execute 未红（conformance 阶段未实现或漏检，规格目标红）")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t12-t9-") as temporary:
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
        req_dir = repo / "requirements" / "conformance-t9-probe"
        req_dir.mkdir(parents=True)
        (req_dir / "requirement.md").write_text(REQUIREMENT_MD, encoding="utf-8", newline="\n")
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "requirement")

        part_a(failures)
        part_b(temporary, repo, failures)

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
