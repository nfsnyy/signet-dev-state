"""AC-01（must，目标红→修后绿）：allowed_env OS 双集与环境文本双 OS 口径——静态锚。

锚面（§15 #87 偿还方向 a/c，逐条对应 task-draft §7 失效面盘点）：
① operator SKILL §7 对账清单第 5 条（:147）：allowed_env 按执行宿主 OS 取标准集——
   Windows 9 项钉名不回退 + Linux 标准 6 项新钉 + 旧单集措辞「含标准 9 项」退场；
② tests/test_operator_skill.py:9 锚：STANDARD_ENV_WINDOWS/STANDARD_ENV_LINUX 双集
   定义在场（旧 STANDARD_ENV 单集定义退场）；
③ tests/test_verify_async_wiring.py:50 使用面：按宿主 OS 取集（内联 Windows 9 项
   字面量退场）；
④ operator references/troubleshooting.md：净室红条目双 OS 口径 + 私有 HOME 条目
   Linux 对应 + taskkill 条目 Windows-only 标注与 Linux 对应；
⑤ agent SKILL §6.1（:114）：Git Bash C:/ 铁律 Windows-only 标注 + Linux 对应；
⑥ operator SKILL §3 环境约定（:102/:106）：C:/ 示例与 Git Bash 铁律的 OS 标注；
⑦ hints-linux-addendum.md 随案资产在场（hints.md Linux 节草案，close 时 operator
   落笔——hints 为状态仓文本，本案不直接改）。

全部目标红=现行文本即债务本体（stage=assert 真红，非 fixture 假绿）；
⑦为随案资产在场守护（基线与修后均绿）。
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t34_common import (  # noqa: E402
    LINUX_SET_LITERAL, STANDARD_ENV_LINUX, STANDARD_ENV_WINDOWS,
    assert_tokens, fixture_fail, read_case_asset, read_platform_text, report,
)


def main():
    started = time.monotonic()
    case = "case-allowed-env-dual-os-anchors"
    failures = []

    try:
        operator_skill = read_platform_text("skills/aidev-operator/SKILL.md")
        agent_skill = read_platform_text("skills/aidev-agent/SKILL.md")
        troubleshooting = read_platform_text("skills/aidev-operator/references/troubleshooting.md")
        operator_test = read_platform_text("tests/test_operator_skill.py")
        wiring_test = read_platform_text("tests/test_verify_async_wiring.py")
        norms_doc = read_platform_text("doc/三件套编写规范.md")
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"夹具读取平台仓文本失败：{error!r}", started, case)

    # ① operator SKILL §7-5：双集钉名 + 旧单集措辞退场；Windows 9 项逐名不回退。
    assert_tokens(operator_skill,
                  ["按执行宿主 OS", LINUX_SET_LITERAL] + STANDARD_ENV_WINDOWS,
                  ["`allowed_env` 含标准 9 项"],
                  "operator SKILL §7-5 allowed_env 双集", failures)

    # ② tests/test_operator_skill.py：双集定义锚（旧单集定义退场）。
    assert_tokens(operator_test,
                  ["STANDARD_ENV_WINDOWS", "STANDARD_ENV_LINUX", "TMPDIR"],
                  ["STANDARD_ENV = ["],
                  "tests/test_operator_skill.py 双集锚", failures)

    # ③ tests/test_verify_async_wiring.py：使用面随行（内联 9 项字面量退场）。
    assert_tokens(wiring_test,
                  ["STANDARD_ENV_WINDOWS", "STANDARD_ENV_LINUX", "os.name"],
                  ['"SYSTEMDRIVE"'],
                  "tests/test_verify_async_wiring.py 使用面", failures)

    # ④ troubleshooting.md：净室红条目双 OS + 私有 HOME Linux 对应 + taskkill 标注。
    assert_tokens(troubleshooting,
                  ["Linux 6 项", "Linux 覆盖 HOME", "Windows-only", "kill -9"],
                  ["allowed_env 缺标准 9 项（#21）→"],
                  "operator troubleshooting.md 双 OS 口径", failures)

    # ⑤ agent SKILL §6.1：C:/ 铁律 Windows-only 标注 + Linux 对应。
    assert_tokens(agent_skill,
                  ["Windows-only", "Linux 宿主直用 POSIX 绝对路径"],
                  ["- Git Bash 下环境变量路径必须 `C:/` 形态"],
                  "agent SKILL §6.1 环境行", failures)

    # ⑥ operator SKILL §3：C:/ 示例与 Git Bash 铁律 OS 标注。
    assert_tokens(operator_skill,
                  ["Linux 宿主用 POSIX 绝对路径", "Windows-only 铁律"],
                  ["- Git Bash 环境变量路径一律 `C:/` 形态（`/c/...` 静默失效）。"],
                  "operator SKILL §3 环境约定", failures)

    # ⑥b doc/三件套编写规范.md：allowed_env 系统变量示例双 OS 口径（起草轮补获失效面）。
    assert_tokens(norms_doc,
                  ["按宿主 OS", "TMPDIR"],
                  [],
                  "doc/三件套编写规范.md allowed_env 节", failures)

    # ⑦ hints addendum 随案资产在场（hints.md Linux 节草案；基线/修后均绿的在场守护）。
    try:
        addendum = read_case_asset("hints-linux-addendum.md")
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"夹具读取 hints addendum 失败：{error!r}", started, case)
    assert_tokens(addendum,
                  ["## 环境（Linux）", LINUX_SET_LITERAL, "kill -9", "POSIX"],
                  [],
                  "hints-linux-addendum.md", failures)

    return report(not failures, failures, started, case=case)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:  # noqa: BLE001
        import json
        print(json.dumps({"ok": False, "failures": [f"意外异常：{error!r}"], "stage": "fixture"},
                         ensure_ascii=False))
        sys.exit(1)
