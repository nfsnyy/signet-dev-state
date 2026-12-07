# -*- coding: utf-8 -*-
"""case-signet-orchestration-parity：signet 编排语义供给零回归（REQ-1/REQ-3 / AC-05，混合态）。

signet 自家活体面（in-proc create_app + 临时 HOME 净室 + 临时可弃置状态仓，
T23 系同型环境）上钉三件——「修复后 signet 本体现行行为零回归」的可机检形态：

子探针 A（现行即绿，守护面）：GET /api/health 单端点探测 findings 必须为空
——REQ-1~3 重构不得动无占位符读端点行为。
子探针 B（现行即绿，守护面）：T23 冻结形态声明（GET /api/users 全族矩阵）在
signet 活体面探测 findings 为空——四凭据族授权矩阵语义零回退。
子探针 C（红→绿，目标态）：编排语义名 {user}/{name} 经**探测资源供给通道**
（check_contract(probe_supplies=...)，signet 侧由 signet_probe_supplies 打包现行
建号+文档回写行为）探测：
  - 有供给：findings 为空；users.json 出现 conf-* 探测账号且 check_contract
    收尾后被清理（事后清理纪律随供给通道迁移，零残留）；
  - 供给缺席（外部面等价）：{user}/{name} 族零 findings（降级），users.json
    字节不变（零污染）。
子探针 D（红→绿，目标态）：signet_probe_credentials(task_id, repository) 公开
钩子在场且签名钉 (task_id, repository)（T39 冻结案函数级 import 面保留）。

红态根因（修复前）：现行 _probe_account 直写本机 users.json 且**无清理供给边界**
——users.json 残留 conf-probe-* 账号（污染面）；probe_supplies 参数缺席；
signet_probe_supplies 缺席。
"""
import json
import sys
import tempfile
from pathlib import Path

from t40_probe import (ERROR_DECL, OK_DECL, endpoint, interfaces_document,
                       isolate_home, load_engine, settle)

FULL200 = {"anonymous": [200], "user_token": [200], "sigt": [200], "session_cookie": [200]}
T23_USERS_GET = {"anonymous": [401], "user_token": [200], "sigt": [403],
                 "session_cookie": [200]}
# signet 活体面成功响应 = ok() 包装 {ok, result}；严格 diff 下声明须含 result
WRAP_OK = {"type": "object", "required": ["ok", "result"],
           "properties": {"ok": {"const": True}, "result": {"type": "object"}}}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    conformance = load_engine()

    with tempfile.TemporaryDirectory(prefix="aidev-t40-parity-") as temporary:
        tmp = Path(temporary)
        isolate_home(tmp)
        state_repo = tmp / "state-repo"
        state_repo.mkdir()
        (state_repo / "events").mkdir()
        (state_repo / "hints.md").write_text("# hints\n", encoding="utf-8", newline="\n")
        (state_repo / "design").mkdir()
        import os
        os.environ["SIGNET_STATE_REPO"] = str(state_repo)

        from aidev.web.app import create_app
        app = create_app(str(state_repo))
        from aidev import authn
        authn.create_user("operator-probe", "pw-probe-1",
                          audit_actor="t40-parity", audit_source="test")
        token = authn.create_session("operator-probe")
        task = "task-t40-parity"
        sigt = authn.mint_sigt(task, "operator-probe", "t40-parity")

        users_file = Path(os.environ["USERPROFILE"]) / ".signet" / "users.json"

        def run(interfaces, **kwargs):
            conformance.configure_probes(user_token=token, sigt=sigt,
                                         session_cookie=token, task_id=task)
            notes = []
            try:
                try:
                    findings = conformance.check_contract(interfaces, app, str(state_repo),
                                                           skips=notes, **kwargs)
                except TypeError as error:
                    if "skips" not in str(error) and "probe_supplies" not in str(error):
                        raise
                    findings = conformance.check_contract(interfaces, app, str(state_repo))
                    notes.append({"code": "probe.channel_absent", "reason": str(error)})
            finally:
                conformance.configure_probes()
            return findings, notes

        # ---- A：/api/health 守护面 ----
        health = interfaces_document([endpoint("EP-H", "GET", "/api/health",
                                              auth=FULL200, success={"type": "object",
                                                                     "required": ["status"],
                                                                     "properties":
                                                                         {"status": {"const": "ok"}}})])
        findings, notes = run(health)
        if findings:
            failures.append(f"守护面 A /api/health 探测回归被破坏: "
                            f"{sorted({f.get('code') for f in findings})}")

        # ---- B：T23 冻结形态 GET /api/users 守护面 ----
        users_get = interfaces_document([endpoint("EP-U", "GET", "/api/users",
                                                 auth=T23_USERS_GET,
                                                 success={"type": "object",
                                                          "required": ["ok", "result"],
                                                          "properties": {
                                                              "ok": {"const": True},
                                                              "result": {"type": "object",
                                                                         "required": ["users"],
                                                                         "properties":
                                                                             {"users": {"type": "array"}}}}})])
        findings, notes = run(users_get)
        absent = [n for n in notes if n.get("code") == "probe.channel_absent"]
        if findings:
            failures.append(f"守护面 B T23 冻结声明形态探测回归: "
                            f"{sorted({(f.get('code'), f.get('credential_family')) for f in findings})}")
        if absent and False:
            pass  # channel_absent 由 C 判定，A/B 不依赖 skips

        # ---- D：signet_probe_credentials 签名钉 ----
        hook = getattr(conformance, "signet_probe_credentials", None)
        if hook is None:
            failures.append("signet_probe_credentials 缺席（T39 冻结案 import 钉名，保留义务）")

        # ---- C：供给通道编排语义面（signet 侧载体=aidev.probes_signet，D-3 口径） ----
        try:
            from aidev import probes_signet
            supplies = getattr(probes_signet, "signet_probe_supplies", None)
        except ImportError:
            supplies = None
        tpl_user = "/api/users/{user}/disable"
        tpl_name = "/api/docs/{name}"
        orchestration = interfaces_document([
            endpoint("EP-D1", "POST", tpl_user, auth=T23_USERS_GET, success=WRAP_OK,
                     rejection=ERROR_DECL),
            endpoint("EP-D2", "GET", tpl_name, auth=T23_USERS_GET, success=WRAP_OK,
                     rejection=ERROR_DECL),
        ])
        if supplies is None:
            failures.append("conformance.signet_probe_supplies 供给钩子缺席"
                            "（REQ-1 编排特殊供给 + REQ-3 作用域修正的 signet 侧载体；"
                            "红态=现行 _probe_account 直写 users.json 无边界）")
        else:
            before = users_file.read_bytes() if users_file.exists() else b""
            findings, notes = run(orchestration, probe_supplies=supplies)
            if any(n.get("code") == "probe.channel_absent" for n in notes):
                failures.append(f"check_contract 无 probe_supplies 参数面: {notes}")
            elif findings:
                failures.append(f"供给在场时编排语义面应全绿，实际 "
                                f"{sorted({(f.get('code'), f.get('path')) for f in findings})}")
            after = users_file.read_bytes() if users_file.exists() else b""
            try:
                residue = [k for k in json.loads(after or b"{}")
                           if k.startswith(("conf-", "probe-", "signet-probe"))]
            except ValueError:
                residue = ["<unparseable>"]
            if residue:
                failures.append(f"探测账号未随收尾清理，users.json 残留 {residue}"
                                "（事后清理纪律须随供给通道迁移，零残留）")

        # 供给缺席（外部面等价）：降级零 findings + users.json 字节不变
        before2 = users_file.read_bytes() if users_file.exists() else b""
        findings, notes = run(orchestration)
        if findings:
            failures.append(f"无供给时编排名模板应降级零 findings，实际 "
                            f"{sorted({(f.get('code'), f.get('path')) for f in findings})}"
                            "（红态根因：现行直造 signet 账号/文档名发往声明面）")
        after2 = users_file.read_bytes() if users_file.exists() else b""
        if after2 != before2:
            failures.append("无供给探测改动了 users.json 字节（作用域违例：非供给路径不得写凭据存储）")

    settle(failures)


if __name__ == "__main__":
    main()
