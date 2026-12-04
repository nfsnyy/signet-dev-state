# -*- coding: utf-8 -*-
"""case-veto-self-approve：veto approve 显式自批通道（REQ-12⑥a，F-11/#46 合流）。

目标形态：decide_veto/CLI/API 增 self_approve_ack（理由）通道——提案人本人携理由
可 approve 自己的 veto，veto 记录与事件留痕 self_approved:true + 理由；
不携 ack 的同人 approve 仍 veto.self_approve 拒（多人语义零回退）；
他人 approve 不需 ack 且不留 self_approved。
CLI 面：aidev-operator.py veto --help 含 --self-approve-ack。
红态根因：现行 decide_veto 无 self_approve_ack 参数（vetoes.py:213 签名）、
CLI 无该选项——探针 2/4 红；探针 1/3 为现行即绿守护面。
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from t37_probe import PLATFORM, git, make_frozen_task, make_ledger, settle

ACK = "单用户部署无第二 operator，owner 裁定自批（F-11）"


def read_events(repo):
    path = Path(repo) / "events" / "events.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t37-vetoack-") as temporary:
        from t37_probe import isolate_home
        isolate_home(temporary)
        from aidev.errors import PlatformError
        from aidev.vetoes import decide_veto, latest_vetoes, propose_veto

        repo = make_ledger(temporary)
        task_id, (card, contract, mapping) = make_frozen_task(temporary, repo, "vetoack")

        # 探针 1（守护，现行即绿）：无 ack 同人 approve 仍 veto.self_approve 拒
        veto1 = propose_veto(str(repo), task_id, str(card), str(contract), str(mapping),
                             "探针 veto 一", "nfsnyy")
        try:
            decide_veto(str(repo), veto1["veto_id"], "approve", "nfsnyy")
            failures.append("守护破坏：无 ack 同人 approve 未被 veto.self_approve 拒")
        except PlatformError as error:
            if error.code != "veto.self_approve":
                failures.append(f"无 ack 同人 approve 应 veto.self_approve，实际 {error.code}")

        # 探针 2（红→绿主探针）：携 ack 同人 approve 成功 + 留痕
        veto2 = propose_veto(str(repo), task_id, str(card), str(contract), str(mapping),
                             "探针 veto 二", "nfsnyy")
        try:
            decided = decide_veto(str(repo), veto2["veto_id"], "approve", "nfsnyy",
                                  self_approve_ack=ACK)
        except TypeError as error:
            failures.append(f"自批通道缺席：decide_veto 不接受 self_approve_ack（{error}）")
            decided = None
        except PlatformError as error:
            failures.append(f"携 ack 同人 approve 应成功，实际拒 {error.code}")
            decided = None
        if decided is not None:
            if decided.get("status") != "approved":
                failures.append(f"携 ack approve 后状态应 approved，实际 {decided.get('status')!r}")
            if decided.get("self_approved") is not True:
                failures.append("veto 记录缺 self_approved:true 留痕")
            record_text = json.dumps(decided, ensure_ascii=False)
            if ACK not in record_text:
                failures.append("veto 记录缺自批理由留痕")
            stored = latest_vetoes(str(repo)).get(veto2["veto_id"]) or {}
            if stored.get("self_approved") is not True or ACK not in json.dumps(stored, ensure_ascii=False):
                failures.append("vetoes.jsonl 落账记录缺 self_approved/理由留痕")
            approved_events = [event for event in read_events(repo)
                               if event.get("event_type") == "veto.approved"
                               and (event.get("payload") or {}).get("veto_id") == veto2["veto_id"]]
            if not approved_events:
                failures.append("事件链缺 veto.approved 事件")
            elif (approved_events[-1].get("payload") or {}).get("self_approved") is not True:
                failures.append("veto.approved 事件 payload 缺 self_approved:true 留痕")

        # 探针 3（守护）：他人 approve 不需 ack、不留 self_approved（多人语义零回退）
        veto3 = propose_veto(str(repo), task_id, str(card), str(contract), str(mapping),
                             "探针 veto 三", "nfsnyy")
        try:
            decided3 = decide_veto(str(repo), veto3["veto_id"], "approve", "reviewer-b")
            if decided3.get("self_approved"):
                failures.append("他人 approve 不应留 self_approved 标记")
        except PlatformError as error:
            failures.append(f"他人 approve 应成功（多人语义），实际拒 {error.code}")

        # 探针 4：CLI --self-approve-ack 选项在场
        result = subprocess.run(
            [sys.executable, str(Path(PLATFORM) / "aidev-operator.py"), "veto", "--help"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
        if "--self-approve-ack" not in (result.stdout or ""):
            failures.append("CLI veto --help 缺 --self-approve-ack 选项（卡面钉名）")
    settle(failures)


if __name__ == "__main__":
    main()
