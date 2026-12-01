"""AC-03（must）：回归锚静态面 + 快速层断言形貌复核——T25/T28/T29 冻结件零
implementer 断言（机器证明），且平台快速层唯一涉门断言的形貌在 in-proc 复核保持绿。

探针：
1. 经 SIGNET_STATE_REPO 定位三锚冻结件：T25 v2（spec-36f07fb7…/2/）、T28 v1
   （spec-6548ed80…/1/）、T29 v1（spec-ecba6dd6…/1/）——contract.json 在场、
   案数钉值一致、assets 钉值自洽（重算各资产 sha256 与清单一致，防复跑对象
   漂移/被替换）。
2. 三锚冻结件全量（*.py + 三件套 JSON）grep
   r"self_review|latest_claim_implementer|implementer" 零命中——机器断言
   "三锚不涉 implementer 判定"，本案改动面（aidev/lifecycle.py
   latest_claim_implementer 唯一消费点=verify 门）对三锚行为零影响；
   未来 refreeze 若偷渡 implementer 断言即被本案探针抓出。
3. 快速层断言形貌 in-proc 复核：平台快速层唯一 verify.self_review 断言在
   tests.test_lifecycle::test_block_verify_close_and_reject_paths（提案流夹具
   claim/submit 均 actor=agent/obo=owner）——该案经 CLI 子进程驱动、单机
   实跑 >200s，不宜入冻结案；本案以 in-proc 同形世界复核其断言形貌：
   提案流（workspace claim+sync+submit+sync，actor=agent-t30p/obo=owner）
   于案级自建绑定仓，verify(verifier=agent-t30p, confirmed_by=owner) 应
   verify.self_review（现行规则=verifier 臂触发；新规则=confirmed_by 臂触发，
   同码）——基线绿、修复后绿。快速层全量实跑为实现轮 §2.3 口径内职责，不在
   冻结案重复承载。
"""
import hashlib
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t30_common import (  # noqa: E402
    fixture_fail, load_aidev, make_bound_repo, rehome_private_home, report,
    write_three_piece,
)

ANCHORS = (
    ("T25", Path("specs/spec-36f07fb7-f0d8-48b8-b662-2da03d7087cf/2"), 13),
    ("T28", Path("specs/spec-6548ed80-72f0-465d-832a-e20db31f9c04/1"), 6),
    ("T29", Path("specs/spec-ecba6dd6-cc3b-40fc-a849-81491f6fac3c/1"), 2),
)
PATTERN = re.compile(r"self_review|latest_claim_implementer|implementer")


def probe3_prop_flow(root, aidev, failures):
    """提案流形 self_review 断言形貌复核（案级自建绑定仓，不写 SIGNET_STATE_REPO）。"""
    from aidev.errors import PlatformError
    from aidev.lifecycle import verify_task
    from aidev.service import claim, init_task, submit, synchronize
    from aidev.specs import freeze_task
    bound = make_bound_repo(root / "prop-bound")
    workspace = root / "ws-prop"
    created = init_task(str(bound), str(workspace), "t30 prop-flow probe",
                        "remote-platform-usage", "owner-x", "owner-x",
                        req_items=None, validate_req_items=False)
    task_prop = created["task_id"]
    tp = root / "three-prop"
    card_path, contract_path, mapping_path = write_three_piece(tp, "AC-P1")
    freeze_task(str(bound), task_prop, str(workspace), str(card_path),
                str(contract_path), str(mapping_path), None, "owner-x", "owner-x",
                push=False)
    # REQ-3 起服务端不写 workspace：投影由客户端经任务包落地——夹具按包内容原样落。
    from aidev.domain import task_path
    from aidev.taskfile import read_task, write_task
    metadata_prop, body_prop = read_task(task_path(bound, task_prop))
    write_task(workspace / "task.md", metadata_prop, body_prop)
    contract_dir = workspace / "contract"
    contract_dir.mkdir(parents=True, exist_ok=True)
    for src, name in ((card_path, "acceptance-card.json"),
                      (contract_path, "contract.json"),
                      (mapping_path, "mapping.json")):
        (contract_dir / name).write_bytes(src.read_bytes())
    claim(str(workspace), "agent-t30p", "owner-x")
    synchronize(str(bound), [str(workspace)], "owner-x")
    # sync 只写权威仓：工作区投影按包内容刷新（同 CLI 行为），submit 读工作区态。
    metadata_prop, body_prop = read_task(task_path(bound, task_prop))
    write_task(workspace / "task.md", metadata_prop, body_prop)
    prop_report = root / "report-prop.json"
    prop_report.write_text(json.dumps({
        "implemented": "prop flow probe",
        "executed": [{"command": ["python", "--version"], "output": "probe"}],
        "not_executed": [], "deviations": [], "collaboration_requests": [],
    }, ensure_ascii=False), encoding="utf-8", newline="\n")
    prop_evidence = root / "evidence-prop.log"
    prop_evidence.write_text("prop flow evidence\n", encoding="utf-8", newline="\n")
    submit(str(workspace), "agent-t30p", "owner-x", str(prop_report),
           [str(prop_evidence)])
    synchronize(str(bound), [str(workspace)], "owner-x")
    metadata_text = (bound / "tasks" / task_prop / "task.md").read_text(encoding="utf-8")
    spec_pin = json.loads(metadata_text.split("---")[1])["spec_pin"]
    prop_results = root / "results-prop.json"
    prop_results.write_text(json.dumps({
        "verifier": "agent-t30p",
        "spec_pin": spec_pin,
        "results": [{"criterion_id": "AC-P1", "passed": True,
                     "evidence": [{"path": "verification.log",
                                   "sha256": "x" * 64}]}],
    }, ensure_ascii=False), encoding="utf-8", newline="\n")
    try:
        verify_task(str(bound), task_prop, "agent-t30p", "owner-x",
                    results_file=str(prop_results))
        failures.append("探针3 提案流形：应 verify.self_review，实际通过")
    except PlatformError as error:
        if not bool(error.code == "verify.self_review"):
            failures.append(f"探针3 提案流形：应 verify.self_review，实际 {error.code}")
    print("PROBE3 prop-flow self_review shape OK", flush=True)


def main():
    started = time.monotonic()
    case = "case-regression-anchor-static"
    failures = []
    state_repo = Path(os.environ["SIGNET_STATE_REPO"])
    rehome_private_home("t30-anchor-home-")
    root = Path(tempfile.mkdtemp(prefix="t30-anchor-"))
    aidev = load_aidev()
    try:
        for name, relative, case_count in ANCHORS:
            spec_dir = state_repo / relative
            contract_path = spec_dir / "contract.json"
            if not bool(contract_path.is_file()):
                failures.append(f"{name} 冻结 contract 不在场：{contract_path}")
                continue
            contract = json.loads(contract_path.read_text(encoding="utf-8"))
            cases = contract.get("cases") or []
            if not bool(len(cases) == case_count):
                failures.append(f"{name} 冻结契约案数应 {case_count}，实际 {len(cases)}")
            for asset_name, pinned in (contract.get("assets") or {}).items():
                asset_path = spec_dir / asset_name
                if not bool(asset_path.is_file()):
                    failures.append(f"{name} 资产不在场：{asset_name}")
                    continue
                actual = hashlib.sha256(asset_path.read_bytes()).hexdigest()
                if not bool(actual == pinned):
                    failures.append(f"{name} 资产哈希不符：{asset_name}")
            scanned = 0
            for path in sorted(spec_dir.rglob("*")):
                if not path.is_file() or path.suffix not in (".py", ".json"):
                    continue
                scanned += 1
                text = path.read_text(encoding="utf-8", errors="replace")
                if PATTERN.search(text):
                    failures.append(f"{name} 冻结件含 implementer 断言：{path.name}")
            print(f"ANCHOR {name}: spec_dir={relative} files_scanned={scanned}",
                  flush=True)
        probe3_prop_flow(root, aidev, failures)
    except Exception as error:
        return fixture_fail(f"意外异常：{error!r}", started, case)
    return report(not failures, failures, started, case)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        print(json.dumps({"ok": False, "failures": [f"意外异常：{error!r}"],
                          "stage": "fixture", "case": "case-regression-anchor-static"},
                         ensure_ascii=False))
        sys.exit(1)
