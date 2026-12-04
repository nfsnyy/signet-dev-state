# -*- coding: utf-8 -*-
"""EP-01/EP-02 conformance 直调冒烟（派活卡 §范围-10）：
以冻结 contract.json 的 interfaces 声明对 in-proc 活体面跑 check_contract，
观察 text/plain 成功体（EP-01）与 /api/vetoes（EP-02）对账结论。
两态：未注入探测凭据（占位形态）与注入真实探测凭据（verify 形态）。
"""
import json
import os
import sys
import tempfile
from pathlib import Path

PLATFORM = os.environ["SIGNET_PLATFORM_REPO"]
sys.path.insert(0, PLATFORM)
sys.path.insert(0, os.getcwd())  # t37_probe 所在 contract 目录（以 cwd 运行）

from t37_probe import isolate_home  # noqa: E402


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="aidev-t37-ep-smoke-") as temporary:
        isolate_home(temporary)
        from aidev import authn, conformance
        from aidev.web.app import create_app
        from t37_probe import make_frozen_task, make_ledger
        from aidev.vetoes import propose_veto

        authn.create_user("nfsnyy", "t37-smoke-pass", audit_actor="t37-smoke")
        repo = make_ledger(temporary)
        task_id, (card, contract, mapping) = make_frozen_task(temporary, repo, "epsmoke")
        veto = propose_veto(str(repo), task_id, str(card), str(contract), str(mapping),
                            "EP 冒烟 veto", "nfsnyy")
        from aidev.vetoes import decide_veto
        decide_veto(str(repo), veto["veto_id"], "approve", "reviewer-b")

        saved = {}
        for name in ("SIGNET_STATE_REPO", "SIGNET_PLATFORM_REPO"):
            if name in os.environ:
                saved[name] = os.environ.pop(name)
        try:
            app = create_app(str(repo))
        finally:
            os.environ.update(saved)

        interfaces = json.loads(Path("contract.json").read_text(encoding="utf-8"))["interfaces"]

        # 形态一：占位探测（未注入凭据）
        conformance.configure_probes()
        findings_placeholder = conformance.check_contract(interfaces, app, repository=str(repo))

        # 形态二：真实探测凭据（verify 注入形态）
        token = authn.create_session("nfsnyy")
        sigt = authn.mint_sigt(task_id, "nfsnyy", "t37-smoke-repo")
        conformance.configure_probes(user_token=token, sigt=sigt, session_cookie=token,
                                     task_id=task_id)
        findings_real = conformance.check_contract(interfaces, app, repository=str(repo))
        conformance.configure_probes()

        print(json.dumps({
            "ok": not findings_placeholder and not findings_real,
            "placeholder_findings": findings_placeholder,
            "real_probe_findings": findings_real,
        }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
