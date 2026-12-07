# -*- coding: utf-8 -*-
"""case-signet-legacy-parity：signet 存量声明全量活体探测 findings 恒等（REQ-4② / AC-04）。

失效面①（signet 自家契约在飞面全列）的活体可机检形态：
读冻结资产 legacy-signet-endpoints.json（46 条去重端点声明=各 spec 最新版本
auth/responses 原样），对**真 signet 活体应用**（create_app + 临时 HOME 净室 +
临时 git 状态仓，确定种子=operator 账号/会话/sigt/固定不存在任务/hints.md+design/，
两态同种子）跑 check_contract，findings 与冻结基线 legacy-findings-baseline.json
（修复前 HEAD=2eb4fd6 引擎、三字面+白名单体形态）比对。

恒等律（精确口径）：
① 基线无红集 → 修复后必须仍无红（零回归主钉：任何新增红=供给缺位/行为漂移）；
② 基线红条目清除仅允许**可归因集**：(a) POST 无 request 声明且非 signet 供给
   路径、actual ∈ {400,404,422} **且该凭证族声明集合本身含 4xx 族码**的
   status_mismatch（REQ-2 缺省 4xx 容纳只在声明面已承认 4xx 时构成可归因清除；
   正只声明——仅 2xx——的行不得因容纳清除，真漂移仍须报出，清除即越界），
   (b) 携 task_id 以外未知占位符声明的假 404 类（REQ-1 效果基准）；其余基线红
   条目必须原样保持（同 code/family/field/actual）——含 GET 404 族（种子任务
   不存在两态同因）与 signet 供给路径族（供给体等价喂入，探得 4xx 不容纳）；
③ **声明含 4xx** 的可归因 (a) 集修复后仍存红 = 容纳未生效（REQ-2 违例）——
   与 ②(a) 同条件双向钉：同族声明无 4xx 的行不在此面（引擎对正只声明本就不
   以空体容纳论，见 §2 口径），其存红属 ①/原样保持面而非 ③ 面。

signet 供给路径集（测试夹具常量，非引擎字面）：POST /api/users、
/api/users/{user}/password、/api/tasks/{task_id}/sigt、/api/docs/{name}。

红态根因（修复前跑恒等对面）：aidev.probes_signet 模块缺席（signet 供给通道
未落地）→ 直接红并报缺失。
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from t40_probe import isolate_home, load_engine, settle

HERE = Path(__file__).resolve().parent
INVENTORY = HERE / "legacy-signet-endpoints.json"
BASELINE = HERE / "legacy-findings-baseline.json"

SPECIAL_SUBSTITUTED = {"task_id", "user", "name"}
SIGNET_SUPPLY_PATHS = {"/api/users", "/api/users/{user}/password",
                       "/api/tasks/{task_id}/sigt", "/api/docs/{name}"}
TOLERATED = {400, 404, 422}


def shape(findings):
    return sorted((f.get("code"), f.get("declaration_id"), f.get("credential_family"),
                   f.get("field"), f.get("actual"), f.get("method")) for f in findings)


def declared_for(by_id, decl_id, family):
    """该声明在该凭证族上的声明集合（list 形态）；无该族声明 → None。"""
    auth = (by_id.get(decl_id) or {}).get("auth") or {}
    if family not in auth:
        return None
    declared = auth[family]
    return declared if isinstance(declared, list) else [declared]


def declares_4xx(by_id, decl_id, family):
    """族声明集合是否含至少一个非 2xx 码（正只声明=[200] 类返回 False）。

    REQ-2 缺省容纳的可归因性判据：声明面已承认 4xx 族，空体探得 4xx 的清除才是
    「容纳生效」；声明面只有 2xx（正只声明）时，空体 4xx 属真漂移——参考引擎
    故意不以其清除（真漂移仍报），故此类基线条目必须原样保持。
    """
    declared = declared_for(by_id, decl_id, family)
    if not declared:
        return False
    return any(not 200 <= int(code) <= 299 for code in declared)


def seed_world(temporary):
    """两态共用的确定种子：临时 git 状态仓 + 账号/会话/sigt + 固定不存在任务。"""
    tmp = Path(temporary)
    isolate_home(tmp)
    state_repo = tmp / "state-repo"
    state_repo.mkdir()
    (state_repo / "events").mkdir()
    (state_repo / "design").mkdir()
    (state_repo / "requirements").mkdir()
    (state_repo / "hints.md").write_text("# hints\n", encoding="utf-8", newline="\n")
    git = ["git", "-C", str(state_repo)]
    subprocess.run(git + ["init", "--initial-branch=main"], capture_output=True, check=True)
    subprocess.run(git + ["config", "user.name", "t40-parity"], capture_output=True)
    subprocess.run(git + ["config", "user.email", "t40-parity@example.invalid"],
                   capture_output=True)
    (state_repo / "README").write_text("seed\n", encoding="utf-8")
    subprocess.run(git + ["add", "-A"], capture_output=True)
    subprocess.run(git + ["commit", "-m", "seed"], capture_output=True)
    os.environ["SIGNET_STATE_REPO"] = str(state_repo)

    from aidev.web.app import create_app
    from aidev import authn
    app = create_app(str(state_repo))
    authn.create_user("operator-probe", "pw-probe-1",
                      audit_actor="t40-parity", audit_source="test")
    token = authn.create_session("operator-probe")
    task_id = "task-t40-parity-seed"
    sigt = authn.mint_sigt(task_id, "operator-probe", "parity-probe")
    return app, token, sigt, task_id, state_repo


def run_full(conformance, inventory, app, token, sigt, task_id, state_repo, mode):
    """mode=snapshot（现行引擎）/ target（修复后 + signet 供给）。"""
    interfaces = {
        "version": 1,
        "endpoints": [
            {"id": item["id"], "method": item["method"], "path": item["path"],
             "auth": item["auth"], "responses": item["responses"]}
            for item in inventory["endpoints"]
        ],
        "forms": [], "events": [],
    }
    conformance.configure_probes(user_token=token, sigt=sigt,
                                 session_cookie=token, task_id=task_id)
    notes = []
    try:
        kwargs = {}
        if mode == "target":
            try:
                from aidev import probes_signet
            except ImportError:
                return None, ["aidev.probes_signet 供给模块缺席（signet 编排语义供给通道"
                              "未落地——REQ-1 {user}/{name} 特殊供给 + REQ-3 作用域修正的"
                              "signet 侧载体）"]
            supplies = getattr(probes_signet, "signet_probe_supplies", None)
            if supplies is None:
                return None, ["probes_signet.signet_probe_supplies 缺席"]
            kwargs = {"probe_supplies": supplies, "skips": notes}
        try:
            findings = conformance.check_contract(interfaces, app, str(state_repo), **kwargs)
        except TypeError as error:
            if "skips" in str(error) or "probe_supplies" in str(error):
                return None, [f"check_contract 目标参数面缺席: {error}"]
            raise
    finally:
        conformance.configure_probes()
    return findings, notes


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    conformance = load_engine()
    if not INVENTORY.is_file():
        print(json.dumps({"ok": False, "stage": "fixture",
                          "failures": [f"缺存量声明资产 {INVENTORY.name}"]},
                         ensure_ascii=False))
        sys.exit(1)
    inventory = json.loads(INVENTORY.read_text(encoding="utf-8"))
    snapshot_mode = "--snapshot" in sys.argv
    if snapshot_mode and BASELINE.exists():
        BASELINE.unlink()

    by_id = {item["id"]: item for item in inventory["endpoints"]}
    with tempfile.TemporaryDirectory(prefix="aidev-t40-parity-") as temporary:
        app, token, sigt, task_id, state_repo = seed_world(temporary)
        if snapshot_mode:
            findings, _ = run_full(conformance, inventory, app, token, sigt, task_id,
                                   state_repo, mode="snapshot")
            if findings is None:
                failures.append("快照模式运行失败")
            else:
                document = {
                    "generated_at_head": "2eb4fd6",
                    "engine": "pre-fix (three-literal substitution + POST whitelist bodies)",
                    "inventory_digest": hashlib.sha256(INVENTORY.read_bytes()).hexdigest(),
                    "findings": findings,
                }
                BASELINE.write_text(json.dumps(document, ensure_ascii=False, indent=1) + "\n",
                                    encoding="utf-8", newline="\n")
                failures.append(f"基线快照已生成（{len(findings)} findings @ pre-fix）——"
                                "起草轮留证运行，冻结件含生成后资产")
            settle(failures)
            return

        baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
        if baseline.get("inventory_digest") != hashlib.sha256(INVENTORY.read_bytes()).hexdigest():
            failures.append("基线快照与声明资产不匹配（清单漂移，须重新生成基线）")
        findings, notes = run_full(conformance, inventory, app, token, sigt, task_id,
                                   state_repo, mode="target")
        if findings is None:
            failures.extend(notes)
            settle(failures)
            return
        current, want = shape(findings), shape(baseline["findings"])

        def allow_clear(row):
            _code, decl_id, fam, _field, actual, method = row
            item = by_id.get(decl_id) or {}
            placeholders = set(item.get("placeholder_names") or [])
            unknown = placeholders - SPECIAL_SUBSTITUTED
            if method != "POST":
                return bool(unknown)
            if item.get("path") in SIGNET_SUPPLY_PATHS or "request" in item:
                return False
            # (a) 容纳可归因清除须**同族声明含 4xx 族码**：正只声明（仅 2xx）的
            # 行不得按容纳论清除——空体撞 4xx 属真漂移，条目必须原样保持。
            tolerated_clear = actual in TOLERATED and declares_4xx(by_id, decl_id, fam)
            return tolerated_clear or bool(unknown)

        for row in want:
            if row in current:
                continue
            if not allow_clear(row):
                failures.append(f"基线红条目被非法清除（行为漂移/容纳越界）: {row}")
        for row in current:
            if row not in want:
                failures.append(f"修复后新增红条目（零回归违例）: {row}")
        for row in want:
            if row not in current or row[0] != "c8.conformance_status_mismatch":
                continue
            _code, decl_id, fam, _field, actual, method = row
            item = by_id.get(decl_id) or {}
            if (method == "POST" and item.get("path") not in SIGNET_SUPPLY_PATHS
                    and "request" not in item and actual in TOLERATED
                    and declares_4xx(by_id, decl_id, fam)):
                failures.append(f"声明含 4xx 的无声明 POST 空体 4xx 容纳未生效（条目仍红）: "
                                f"{row}——REQ-2 缺省容纳须作用于 signet 面同型形态"
                                "（正只声明行不在此面：其存红属原样保持面，非违例）")
    settle(failures)


if __name__ == "__main__":
    main()
