# -*- coding: utf-8 -*-
"""case-veto-self-approve-authz：自批通道授权面（REQ-12⑥a 安全闸，safety-veto 机测面）。

安全命题：自批通道仅本人交互登录（用户令牌/会话 cookie）可用——
  ① sigt 凭据携 ack approve → 403（能力令牌不得触自批通道）；
  ② PAT 凭据携 ack approve → 403；
  ③ 匿名 → 401；
  ④ 本人用户令牌不携 ack 同人 approve → veto.self_approve 拒（多人语义零回退）；
  ⑤ 请求体塞 self_approved=true（不携 ack）→ 仍拒——留痕字段由服务端写，请求体不采纳；
  ⑥ 本人用户令牌携 ack → 200，记录 self_approved:true 由服务端落账。
任一凭据面放宽即安全门洞开，失败必须当场喊停（机测 + 验证时人工复跑双轨）。
"""
import json
import sys
import tempfile

from t37_probe import http, isolate_home, make_frozen_task, make_ledger, settle, start_service, stop_service

ACK = "单用户部署自批（safety 探针）"
PASSWORD = "t37-probe-pass"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t37-vetoauthz-") as temporary:
        isolate_home(temporary)
        from aidev import authn
        from aidev.vetoes import latest_vetoes, propose_veto

        authn.create_user("nfsnyy", PASSWORD, audit_actor="t37-probe")
        repo = make_ledger(temporary)
        task_id, (card, contract, mapping) = make_frozen_task(temporary, repo, "vetoauthz")
        veto = propose_veto(str(repo), task_id, str(card), str(contract), str(mapping),
                            "safety 探针 veto", "nfsnyy")
        veto_id = veto["veto_id"]

        base = start_service(default_repo=str(repo))
        try:
            def approve(headers, extra=None):
                form = {"actor": "nfsnyy", "veto_id": veto_id, "approve": "true"}
                form.update(extra or {})
                return http("POST", base + "/api/vetoes", form=form, headers=headers)

            # ① sigt 凭据携 ack → 403
            sigt = authn.mint_sigt(task_id, "nfsnyy", "t37-probe-repo")
            status, _, body = approve({"Authorization": f"sigt {sigt}"}, {"self_approve_ack": ACK})
            if status != 403:
                failures.append(f"sigt 携 ack approve 应 403，实际 {status}: {body[:200]!r}")

            # ② PAT 凭据携 ack → 403
            from datetime import datetime, timedelta, timezone
            pat_exp = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()
            pat = authn.mint_pat("nfsnyy", ["requirement:create"], "nfsnyy", pat_exp)
            authn.register_pat("nfsnyy", "t37-probe", ["requirement:create"], "nfsnyy", "30d", pat)
            status, _, body = approve({"Authorization": f"Bearer {pat}"}, {"self_approve_ack": ACK})
            if status != 403:
                failures.append(f"PAT 携 ack approve 应 403，实际 {status}: {body[:200]!r}")

            # ③ 匿名 → 401
            status, _, body = approve({}, {"self_approve_ack": ACK})
            if status != 401:
                failures.append(f"匿名 approve 应 401，实际 {status}")

            # 本人用户令牌
            status, _, body = http("POST", base + "/api/login",
                                   body={"user": "nfsnyy", "password": PASSWORD})
            if status != 200:
                print(json.dumps({"ok": False, "stage": "fixture",
                                  "failures": [f"登录失败 {status}"]}, ensure_ascii=False))
                sys.exit(1)
            token = json.loads(body.decode("utf-8"))["result"]["token"]
            bearer = {"Authorization": f"Bearer {token}"}

            # ④ 无 ack 同人 approve → veto.self_approve（多人语义零回退）
            status, _, body = approve(bearer)
            payload = json.loads(body.decode("utf-8"))
            code = (payload.get("error") or {}).get("code")
            if status == 200 or code != "veto.self_approve":
                failures.append(f"无 ack 同人 approve 应拒 veto.self_approve，实际 {status}/{code!r}")

            # ⑤ 请求体塞 self_approved=true 不采纳 → 仍拒
            status, _, body = approve(bearer, {"self_approved": "true"})
            payload = json.loads(body.decode("utf-8"))
            code = (payload.get("error") or {}).get("code")
            if status == 200 or code != "veto.self_approve":
                failures.append(f"请求体伪造 self_approved 应仍拒 veto.self_approve，实际 {status}/{code!r}")

            # ⑥ 携 ack → 200 + 服务端落账 self_approved:true
            status, _, body = approve(bearer, {"self_approve_ack": ACK})
            if status != 200:
                failures.append(f"本人携 ack approve 应 200，实际 {status}: {body[:200]!r}")
            else:
                stored = latest_vetoes(str(repo)).get(veto_id) or {}
                if stored.get("self_approved") is not True:
                    failures.append("服务端落账缺 self_approved:true")
                if ACK not in json.dumps(stored, ensure_ascii=False):
                    failures.append("服务端落账缺自批理由")
        finally:
            stop_service()
    settle(failures)


if __name__ == "__main__":
    main()
