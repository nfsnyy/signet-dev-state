"""AC-05（#77）：/guide 第二步 login 文案改写为双角色分述。

§15 #77：指南三步流程第二步仍为「登录」文案——REQ-10 后 agent 面凭票零登录
（login 仅 operator/人本人面），干净 agent 照指南字面会去找 login（2026-12-01
T31 实现轮新发现，enhancement 撞 #74 时序门被拒转登）。

探针（in-proc TestClient，基线红=旧文案在场）：
P1 GET /guide 匿名 200，第二步卡为双角色分述：operator=经 /login 登录拿本机令牌；
   agent=凭票零登录、领到任务 sigt 后直接 claim --handoff、无需 login/账号。
P2 旧文案缺席：「CLI 侧用 login 动词写入本机令牌」「登录并开启 session」均缺席。
P3 步骤序守护：第零步→第一步→第二步→第三步递增（T31 第零步不回退）。
P4 OS 中性守护（T29 同口径）：guide 全文无 C:\\Users/C:/Users/127.0.0.1/localhost 字面。
"""
import json
import re
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t32_common import (  # noqa: E402
    fixture_fail, load_aidev, make_bound_repo, rehome_private_home, report,
)

PRESENT_TOKENS = ["第二步：按角色取得凭据", "凭票零登录", "claim --handoff", "无需 login"]
ABSENT_TOKENS = ["CLI 侧用 login 动词写入本机令牌", "登录并开启 session"]
OS_NEUTRAL_VIOLATIONS = ("C:\\Users", "C:/Users", "127.0.0.1", "localhost")


def main():
    started = time.monotonic()
    case = "case-guide-login-dual-role"
    failures = []
    rehome_private_home("t32-guide-home-")
    root = Path(tempfile.mkdtemp(prefix="t32-guide-"))
    try:
        bound = make_bound_repo(root)
        load_aidev()
        from aidev.web.app import create_app
        from starlette.testclient import TestClient
        app = create_app(str(bound))
        client = TestClient(app)
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"夹具建立失败：{error!r}", started, case)

    response = client.get("/guide")
    if not bool(response.status_code == 200):
        return fixture_fail(f"夹具 GET /guide 非 200：{response.status_code}", started, case)
    text = response.text

    for token in PRESENT_TOKENS:
        if not bool(token in text):
            failures.append(f"在场锚缺席：{token!r}")
    for token in ABSENT_TOKENS:
        if bool(token in text):
            failures.append(f"缺席锚仍在：{token!r}")

    steps = []
    for marker in ("第零步", "第一步", "第二步", "第三步"):
        match = re.search(re.escape(marker), text)
        steps.append(match.start() if match else -1)
    if not bool(all(index >= 0 for index in steps)):
        failures.append(f"步骤锚缺席：{steps}")
    elif not bool(steps == sorted(steps)):
        failures.append(f"步骤序错乱：{steps}")

    for violation in OS_NEUTRAL_VIOLATIONS:
        if not bool(violation not in text):
            failures.append(f"OS 中性违例字面在场：{violation!r}")

    return report(not failures, failures, started, case=case)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:  # noqa: BLE001
        print(json.dumps({"ok": False, "failures": [f"意外异常：{error!r}"], "stage": "fixture"},
                         ensure_ascii=False))
        sys.exit(1)
