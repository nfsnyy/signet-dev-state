# -*- coding: utf-8 -*-
"""case-veto-delay-env：VETO_DELAY_HOURS env 化（REQ-12⑥b，#46 原方向）。

目标形态：veto 冷却时长从环境变量读取（建议命名 SIGNET_VETO_DELAY_HOURS，
裁决项-7），缺省 24 不回退；随部署信任模型声明取值（单人部署可声明 0/短冷却）。
探针：env=1 → 冷却≈1h；env 缺席 → ≈24h（缺省零回退）；env=0 → 立即到期；
env 非法值 → 回落 24（建议裁决，docstring 注明：若裁=干净拒则断言翻转）。
红态根因：现行 vetoes.py:14 硬编码 24，env 读取面缺席——env=1/env=0 探针红。
"""
import json
import os
import sys
import tempfile
from datetime import datetime, timezone

from t37_probe import isolate_home, make_frozen_task, make_ledger, settle

ENV_NAME = "SIGNET_VETO_DELAY_HOURS"  # 裁决项-7 建议命名


def parse_iso(value):
    return datetime.fromisoformat(str(value).replace("Z", "+00:00"))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t37-vetodelay-") as temporary:
        isolate_home(temporary)
        from aidev.vetoes import propose_veto

        repo = make_ledger(temporary)
        task_id, (card, contract, mapping) = make_frozen_task(temporary, repo, "vetodelay")

        def propose_with_env(value):
            if value is None:
                os.environ.pop(ENV_NAME, None)
            else:
                os.environ[ENV_NAME] = value
            try:
                veto = propose_veto(str(repo), task_id, str(card), str(contract), str(mapping),
                                    f"探针 veto env={value!r}", "nfsnyy")
            finally:
                os.environ.pop(ENV_NAME, None)
            proposed = parse_iso(veto["proposed_at"])
            delay = parse_iso(veto["delay_until"])
            return (delay - proposed).total_seconds() / 3600.0

        probes = [
            ("1", 1.0, "env=1 应冷却≈1h（env 化主探针）"),
            (None, 24.0, "env 缺席应冷却≈24h（缺省零回退）"),
            ("0", 0.0, "env=0 应冷却≈0h（单人部署声明面）"),
            ("abc", 24.0, "env 非法值应回落 24h（建议裁决）"),
        ]
        for value, expected_hours, label in probes:
            try:
                hours = propose_with_env(value)
            except Exception as error:  # noqa: BLE001 —— env 化缺席时现行码不读 env，不崩；其他异常=红
                failures.append(f"{label}：propose 异常 {type(error).__name__}: {error}")
                continue
            if abs(hours - expected_hours) > 0.1:
                failures.append(f"{label}：实际冷却 {hours:.2f}h，期望≈{expected_hours}h")
    settle(failures)


if __name__ == "__main__":
    main()
