# -*- coding: utf-8 -*-
"""case-frozen-face-zero-touch：REQ-5 零写入约束 + 语义变更失效面盘点（当场绿守护）。

探针：
① 冻结面逐件哈希恒等：frozen-baseline.json 在册的 spec-1d5032be(v1/v2) 与
   spec-36b34c92(v1) 全部文件（含两案体）现值与基线一致 → 施工期零写入实证；
② 引擎面零改动：AIDEV_ENGINE_MEMBERS 三件（conformance/specs/distribution）
   现值 == 基线 → REQ-4 client zip 重发行豁免依据成立；
③ 盘点覆盖：invalidation-inventory.json 在场，且 faces 覆盖 7 个盘点面、
   specs 面命中数 > 0（证明全扫历史冻结案体内嵌钉这条纪律真执行）、
   norms/skills/dispatch-template 三面命中数 == 0（本案实测：文档面无旧钉措辞，
   即失效面枚举的否定性结论也须留证——此结论支撑「三处文本只需增新条款、无需删旧句」）；
④ 退役两件的失效登记可追溯：inventory.disposition.retire_actions 含两 wrapper 键。
"""
import json
import sys
from pathlib import Path

from t41_probe import fail, platform_repo, settle, sha256_file, state_repo

HERE = Path(__file__).resolve().parent
BASELINE = HERE / "frozen-baseline.json"
INVENTORY = HERE / "invalidation-inventory.json"
REQUIRED_FACES = ("specs-frozen-cases", "specs-cards", "platform-tests", "norms",
                  "skills", "hints", "dispatch-template",
                   "workspaces-anchor-sites")
RETIRE_KEYS = ("platform-tests::tests/test_conformance_signet_guard.py",
               "platform-tests::tests/test_t40_zero_specialization_guard.py")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    platform = platform_repo()
    ledger = state_repo()
    if not BASELINE.is_file() or not INVENTORY.is_file():
        settle(["基线/盘点资产缺席 baseline=%s inventory=%s"
                % (BASELINE.is_file(), INVENTORY.is_file())], stage="fixture")
    snapshot = json.loads(BASELINE.read_text(encoding="utf-8"))
    inventory = json.loads(INVENTORY.read_text(encoding="utf-8"))

    # ① 冻结面零写入
    drift = []
    for key, declared in (snapshot.get("frozen_specs") or {}).items():
        relative = "specs/%s" % key
        path = ledger / relative
        if not path.is_file():
            drift.append("%s（文件被删）" % relative)
        elif sha256_file(path) != declared:
            drift.append("%s（内容被改）" % relative)
    if drift:
        fail("① specs/ 冻结目录出现写入（REQ-5 违例）：%s" % drift[:8])

    # ② 引擎面零改动（zip 重发行豁免依据）
    engine_drift = []
    for relative, declared in (snapshot.get("engine_face") or {}).items():
        path = platform / relative
        if not path.is_file():
            engine_drift.append("%s（缺席）" % relative)
        elif sha256_file(path) != declared:
            engine_drift.append("%s（哈希漂移）" % relative)
    if engine_drift:
        fail("② conformance/specs/distribution 引擎面被改动：%s"
             "——REQ-4「引擎面零改动即豁免重发行」依据失效，须改判重发行"
             % engine_drift[:6])

    # ③ 盘点覆盖与否定性结论
    faces = inventory.get("faces") or {}
    absent = [face for face in REQUIRED_FACES if face not in faces]
    if absent:
        fail("③ 失效面盘点缺面：%s" % absent)
    if not (faces.get("specs-frozen-cases") or []):
        fail("③ specs 冻结案体面零命中——全扫历史内嵌钉纪律未执行")
    for face in ("norms", "skills", "dispatch-template"):
        items = faces.get(face) or []
        if items:
            fail("③ 文档面「%s」出现计数钉命中（%s）——三处文本需同步删旧句，"
                 "与卡面「只需增新条款」结论不符，须复核" % (face, items[:2]))

    # ④ 退役件失效登记
    actions = (inventory.get("disposition") or {}).get("retire_actions") or {}
    missing = [key for key in RETIRE_KEYS if key not in actions]
    if missing:
        fail("④ 盘点处置缺退役登记：%s" % missing)

    # ④b REQ-6 迁移登记（返场并入）：迁移面在盘且不与退役面重复
    migrate = (inventory.get("disposition") or {}).get("migrate_actions") or {}
    if not migrate.get("modules"):
        fail("④b 盘点缺 REQ-6 迁移面登记（migrate_actions.modules 空）")
    else:
        overlap = set(migrate["modules"]) & {k.split("::")[-1] for k in actions}
        if overlap:
            fail("④b 迁移面与退役面重复列举：%s" % sorted(overlap))

    settle()


if __name__ == "__main__":
    main()
