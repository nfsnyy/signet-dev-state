"""AC-04（失效面文本锚，语义变更类硬闸）：#80 落地后被证伪的现存文本必须同步
改写——README 中英启动节与 CLI 入口节、operator skill §3 环境约定、agent skill
§1.1 --repo 口径、/guide 首跑指引。

失效面（派活卡盘点 + 起草轮补获）：
① README.md「服务启动」节（现写 --repo 显式绑定为启动前置）与「CLI 入口」节
  （"省略落服务端绑定仓"——未绑定宿主新语义下为假话）；
② README.en.md 对应两节（"binds the authoritative state repo explicitly" /
  "omission falls to the server-bound repo"）；
③ skills/aidev-operator/SKILL.md §3（8000 启动命令与 --repo 口径须补未绑定
  宿主语义；绑定启动命令本身保留=老部署守护）；
④ skills/aidev-agent/SKILL.md §1.1（log/status --repo「省略=服务端绑定存储」
  须补活动项目优先口径）；
⑤ /guide 页面（新用户首跑指引：注册/切换活动项目）。

探针：静态文本锚（present/absent 逐条，bool 显式包裹）+ in-proc TestClient
匿名 GET /guide。全部目标红=现行文本即债务本体（stage=assert 真红）。
"""
import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t33_common import (  # noqa: E402
    assert_tokens, fixture_fail, load_aidev, read_platform_text,
    rehome_private_home, report,
)


def _section(text, heading):
    """取 '## <heading>' 节文本（至下一 '## ' 标题）；节缺席返回 None。"""
    marker = f"## {heading}"
    start = text.find(marker)
    if start < 0:
        return None
    rest = text[start + len(marker):]
    nxt = rest.find("\n## ")
    return rest if nxt < 0 else rest[:nxt]


def main():
    started = time.monotonic()
    case = "case-startup-docs-anchors"
    failures = []
    rehome_private_home("t33-docs-home-")
    try:
        load_aidev()
        readme_zh = read_platform_text("README.md")
        readme_en = read_platform_text("README.en.md")
        operator_skill = read_platform_text("skills/aidev-operator/SKILL.md")
        agent_skill = read_platform_text("skills/aidev-agent/SKILL.md")
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"夹具读取平台仓文本失败：{error!r}", started, case)

    # ① README.md 服务启动节 + CLI 入口节。
    section = _section(readme_zh, "服务启动")
    if section is None:
        failures.append("README.md「服务启动」节缺席")
    else:
        assert_tokens(section, ["/projects", "活动项目", "可选"],
                      ["**显式绑定**权威状态仓"], "README.md 服务启动节", failures)
    section = _section(readme_zh, "CLI 入口")
    if section is None:
        failures.append("README.md「CLI 入口」节缺席")
    else:
        assert_tokens(section, ["活动项目"], ["省略落服务端绑定仓"],
                      "README.md CLI 入口节", failures)

    # ② README.en.md Service Startup + CLI Entry Points。
    section = _section(readme_en, "Service Startup")
    if section is None:
        failures.append("README.en.md「Service Startup」节缺席")
    else:
        assert_tokens(section, ["/projects", "active project", "optional"],
                      ["binds the authoritative state repo explicitly"],
                      "README.en.md Service Startup", failures)
    section = _section(readme_en, "CLI Entry Points")
    if section is None:
        failures.append("README.en.md「CLI Entry Points」节缺席")
    else:
        assert_tokens(section, ["active project"], ["omission falls to the server-bound repo"],
                      "README.en.md CLI Entry Points", failures)

    # ③ operator skill §3：未绑定宿主语义注记在场；绑定启动命令保留（守护）。
    assert_tokens(operator_skill, ["未绑定", "活动项目"], [],
                  "operator SKILL.md", failures)
    assert_tokens(operator_skill, ["SIGNET_STATE_REPO=<状态仓>"], [],
                  "operator SKILL.md 绑定启动命令守护", failures)

    # ④ agent skill §1.1：--repo 省略口径补活动项目优先。
    assert_tokens(agent_skill, ["活动项目"], [], "agent SKILL.md", failures)

    # ⑤ /guide 首跑指引（匿名 200；未绑定宿主同口径）。
    try:
        import os
        from aidev.web.app import create_app
        from starlette.testclient import TestClient
        saved = os.environ.pop("SIGNET_STATE_REPO", None)
        try:
            app = create_app()
        finally:
            if saved is not None:
                os.environ["SIGNET_STATE_REPO"] = saved
        response = TestClient(app).get("/guide")
        if not bool(response.status_code == 200):
            return fixture_fail(f"夹具 GET /guide 非 200：{response.status_code}", started, case)
        assert_tokens(response.text, ["首次部署", "注册项目并切换活动项目", "repo.no_active_project"], [],
                      "/guide 首跑指引", failures)
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"夹具 guide 页面执行异常：{error!r}", started, case)

    return report(not failures, failures, started, case=case)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:  # noqa: BLE001
        print(json.dumps({"ok": False, "failures": [f"意外异常：{error!r}"], "stage": "fixture"},
                         ensure_ascii=False))
        sys.exit(1)
