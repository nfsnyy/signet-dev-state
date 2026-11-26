"""T26 起草自验：三件套对账（资产哈希 + 平台 validate_three_piece + 覆盖纪律）
+ 五案净室冒烟（env 仅 allowed_env 白名单；终态 verdict 逐案解析 stage，拒绝
fixture 假绿）。冒烟预期=全红（规格目标），红理由必须逐案可诊断。"""

import hashlib
import json
import os
import py_compile
import subprocess
import sys
import time
from pathlib import Path

PLATFORM_ROOT = Path(os.environ.get(
    "SIGNET_PLATFORM_REPO",
    r"C:/myFolder/dsh/ai-registry/辅助开发平台/iteration-1",
))
CONTRACT_DIR = Path(__file__).resolve().parent.parent / "contract"
EVIDENCE = Path(__file__).resolve().parent

CASE_TIMEOUTS = {
    "case-layer-classification.py": 120,
    "case-layer-entrypoints.py": 120,
    "case-full-run-unchanged.py": 120,
    "case-quick-layer-green.py": 420,
    "case-layer-wording-norms.py": 120,
    "case-layer-wording-skills.py": 120,
}

ALLOWED_ENV = [
    "SIGNET_PLATFORM_REPO", "PATH", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR",
    "USERPROFILE", "HOMEDRIVE", "HOMEPATH", "TEMP", "TMP", "PYTHONUTF8",
]


def sha256_file(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def self_check():
    sys.path.insert(0, str(PLATFORM_ROOT))
    from aidev.specs import validate_three_piece  # noqa: PLC0415

    card = json.loads((CONTRACT_DIR / "acceptance-card.json").read_text(encoding="utf-8"))
    contract = json.loads((CONTRACT_DIR / "contract.json").read_text(encoding="utf-8"))
    mapping = json.loads((CONTRACT_DIR / "mapping.json").read_text(encoding="utf-8"))

    result = {"checks": [], "ok": True}

    def record(name, ok, detail=""):
        result["checks"].append({"name": name, "ok": bool(ok), "detail": detail})
        if not ok:
            result["ok"] = False

    mismatches = []
    for name, expected in contract["assets"].items():
        path = CONTRACT_DIR / name
        if not path.is_file():
            mismatches.append(f"资产缺失: {name}")
        else:
            actual = sha256_file(path)
            if actual != expected:
                mismatches.append(f"资产哈希不符: {name} {actual[:12]} != {expected[:12]}")
    record("asset_hashes", not mismatches, "; ".join(mismatches))

    try:
        validate_three_piece(card, contract, mapping, None,
                             str(CONTRACT_DIR / "contract.json"))
        record("validate_three_piece", True)
    except Exception as error:  # noqa: BLE001
        record("validate_three_piece", False, repr(error))

    card_ids = [c["criterion_id"] for c in card["criteria"]]
    row_ids = [r["criterion_id"] for r in mapping["rows"]]
    record("card_eq_mapping_rows", sorted(card_ids) == sorted(row_ids),
           f"card={sorted(card_ids)} rows={sorted(row_ids)}")

    contract_cases = {c["case_id"] for c in contract["cases"]}
    mapped_cases = set()
    duplicate_rows = []
    for row in mapping["rows"]:
        for case_id in row["case_ids"]:
            if case_id in mapped_cases:
                duplicate_rows.append(case_id)
            mapped_cases.add(case_id)
    record("contract_cases_eq_mapping_union",
           contract_cases == mapped_cases and not duplicate_rows,
           f"contract={sorted(contract_cases)} mapping={sorted(mapped_cases)} dup={duplicate_rows}")

    req_ids = {"REQ-1", "REQ-2"}
    bad_anchors = [c["criterion_id"] for c in card["criteria"]
                   if not set(c.get("reqs") or []) <= req_ids]
    record("reqs_within_scope", not bad_anchors, f"越界锚: {bad_anchors}")

    manual_rows = [r["criterion_id"] for r in mapping["rows"] if r.get("manual")]
    record("manual_rows", manual_rows == ["AC-06"], f"manual={manual_rows}")

    path = EVIDENCE / "three-piece-self-check.json"
    path.write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n",
                    encoding="utf-8", newline="\n")
    return result["ok"]


def clean_env():
    env = {name: os.environ[name] for name in ALLOWED_ENV if name in os.environ}
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["SIGNET_PLATFORM_REPO"] = str(PLATFORM_ROOT)
    env.pop("SIGNET_STATE_REPO", None)
    env.pop("SIGNET_BASE_URL", None)
    return env


def last_json_line(text):
    for line in reversed(text.strip().splitlines()):
        stripped = line.strip()
        if stripped.startswith("{") and stripped.endswith("}"):
            try:
                return json.loads(stripped)
            except ValueError:
                continue
    return None


def smoke():
    summary = []
    for filename, timeout in CASE_TIMEOUTS.items():
        started = time.monotonic()
        try:
            py_compile.compile(str(CONTRACT_DIR / filename), doraise=True)
        except py_compile.PyCompileError as error:
            summary.append({"case": filename, "py_compile": False, "error": str(error)})
            continue
        try:
            completed = subprocess.run(
                [sys.executable, filename],
                cwd=str(CONTRACT_DIR), env=clean_env(),
                capture_output=True, timeout=timeout,
            )
            text = (completed.stdout or b"").decode("utf-8", "replace") + "\n" + (
                completed.stderr or b"").decode("utf-8", "replace")
            rc = completed.returncode
        except subprocess.TimeoutExpired:
            text, rc = "<timeout>", -9
        verdict = last_json_line(text)
        log_path = EVIDENCE / f"smoke-{filename.replace('.py', '.log')}"
        log_path.write_text(text, encoding="utf-8", newline="\n")
        fake_green = bool(
            verdict and verdict.get("ok") and verdict.get("stage") == "fixture")
        summary.append({
            "case": filename,
            "rc": rc,
            "wall_seconds": round(time.monotonic() - started, 1),
            "verdict_ok": (verdict or {}).get("ok"),
            "verdict_stage": (verdict or {}).get("stage"),
            "failures": (verdict or {}).get("failures"),
            "fake_green_fixture_bail": fake_green,
            "log": log_path.name,
        })
    fake_greens = [s["case"] for s in summary if s.get("fake_green_fixture_bail")]
    no_verdict = [s["case"] for s in summary
                  if s.get("verdict_ok") is None and "py_compile" not in s]
    all_red = all(
        s.get("verdict_ok") is False and s.get("verdict_stage") == "assert"
        for s in summary if "py_compile" not in s)
    outcome = {
        "expected": "all_red_target_cases",
        "all_cases_red_stage_assert": all_red,
        "fake_green_fixture_bail": fake_greens,
        "missing_verdict": no_verdict,
        "py_compile_ok": all(s.get("py_compile", True) for s in summary),
        "cases": summary,
    }
    outcome["ok"] = bool(
        outcome["all_cases_red_stage_assert"] and not fake_greens
        and not no_verdict and outcome["py_compile_ok"])
    path = EVIDENCE / "smoke-summary.txt"
    path.write_text(json.dumps(outcome, ensure_ascii=False, indent=1) + "\n",
                    encoding="utf-8", newline="\n")
    return outcome


def main():
    checks_ok = self_check()
    outcome = smoke()
    print(json.dumps({"self_check_ok": checks_ok, "smoke_ok": outcome["ok"],
                      "smoke": outcome}, ensure_ascii=False))
    return 0 if (checks_ok and outcome["ok"]) else 1


if __name__ == "__main__":
    sys.exit(main())
