"""AC-06（must）：双 skill 与机测锚同步修订——静态走查（凭票零登录/sigts 单轨）。

探针（纯静态文本走查，SIGNET_PLATFORM_REPO 定位；目标红=skill 尚未修订）：
operator SKILL：
1. §1 岗位边界 do-list 删 "agent-tN 账号建/停"（基线在场 → 红）。
2. §4 生命周期流程行删 "建 agent-tN 账号" 步骤（基线在场 → 红）。
3. §7.9 返场四要素身份要求改 sigt 单轨："login 谁" 消失 + "sigt 单轨" 在场（基线反置 → 红）。
references/dispatch-card.md：
4. 入场段无 "`login`" 命令、"login 谁" 消失、"sigt" 身份要求在场（基线反置 → 红）。
agent SKILL：
5. §1.1 凭票零登录锚在场（"凭票零登录"）、"client.json" 与 "aidev-operator.py login"
   旧锚消失（基线反置 → 红）。
6. §6.2 收尾无 "编排账号" 清理项（基线在场 → 红）。
机测锚（守护，基线即绿）：
7. tests/test_operator_skill.py 与 tests/test_skill.py 不含旧纪律锚
   （"login 谁"/"agent-tN 账号"/"client.json" 防再残留）。
"""
import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t28_common import platform_root, rehome_private_home, report  # noqa: E402


def _read(path):
    return path.read_text(encoding="utf-8")


def _section_line(text, heading_prefix, needle):
    """返回含 needle 的、处于 heading_prefix 小节内的行集合（粗粒度：标题行之后到下个同级/上级标题）。"""
    lines = text.splitlines()
    captured, in_section = [], False
    for line in lines:
        if line.startswith("## "):
            in_section = line.startswith(heading_prefix)
            continue
        if in_section and needle in line:
            captured.append(line)
    return captured


def main():
    started = time.monotonic()
    failures = []
    rehome_private_home("t28-skill-home-")
    root = platform_root()
    operator_skill = _read(root / "skills" / "aidev-operator" / "SKILL.md")
    operator_dispatch = _read(root / "skills" / "aidev-operator" / "references" / "dispatch-card.md")
    agent_skill = _read(root / "skills" / "aidev-agent" / "SKILL.md")
    test_operator_skill = _read(root / "tests" / "test_operator_skill.py")
    test_agent_skill = _read(root / "tests" / "test_skill.py")

    # 探针 1：operator §1 岗位边界删账号建/停职责。
    boundary_lines = _section_line(operator_skill, "## 1.", "agent-tN 账号建")
    if boundary_lines:
        failures.append("operator §1 岗位边界仍含 agent-tN 账号建/停 职责")

    # 探针 2：operator §4 流程行删建号步骤。
    ceremony_lines = _section_line(operator_skill, "## 4.", "建 agent-tN 账号")
    if ceremony_lines:
        failures.append("operator §4 生命周期流程仍含建 agent-tN 账号步骤")

    # 探针 3：operator §7.9 返场四要素 sigt 单轨化。
    return_lines = _section_line(operator_skill, "## 7.", "返场指令四要素")
    joined = "\n".join(return_lines)
    if "login 谁" in joined:
        failures.append("operator §7.9 返场四要素仍要求 login 谁（未改 sigt 单轨）")
    if "sigt 单轨" not in joined:
        failures.append("operator §7.9 返场四要素缺 sigt 单轨 锚")

    # 探针 4：dispatch-card 入场/身份要求 sigt 单轨化。
    entry_lines = [line for line in operator_dispatch.splitlines() if "入场" in line]
    entry_joined = "\n".join(entry_lines)
    if "`login`" in entry_joined:
        failures.append("dispatch-card 入场段仍含 `login` 命令")
    if "login 谁" in operator_dispatch:
        failures.append("dispatch-card 身份要求仍含 login 谁")
    identity_lines = [line for line in operator_dispatch.splitlines() if "身份要求" in line]
    if identity_lines and not any("sigt" in line for line in identity_lines):
        failures.append("dispatch-card 身份要求未落 sigt 表述")

    # 探针 5：agent §1.1 凭票零登录、旧锚消失。
    if "凭票零登录" not in agent_skill:
        failures.append("agent SKILL 缺 凭票零登录 锚")
    if "client.json" in agent_skill:
        failures.append("agent SKILL 仍含 client.json 身份依赖")
    if "aidev-operator.py login" in agent_skill:
        failures.append("agent SKILL 仍含 aidev-operator.py login 旧入场")

    # 探针 6：agent §6.2 收尾无编排账号清理项。
    closing_lines = _section_line(agent_skill, "### 6.2", "编排账号")
    if closing_lines:
        failures.append("agent §6.2 收尾仍含编排账号清理项")

    # 探针 7：双测试文件旧纪律锚防残留（守护）。
    for label, text in (("test_operator_skill.py", test_operator_skill),
                        ("test_skill.py", test_agent_skill)):
        for token in ("login 谁", "agent-tN 账号", "client.json"):
            if token in text:
                failures.append(f"{label} 残留旧纪律锚 {token!r}")

    return report(not failures, failures, started, stage="assert", case="case-skill-anchor-sync")


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        print(json.dumps({"ok": False, "failures": [f"意外异常：{error!r}"],
                          "stage": "fixture"}, ensure_ascii=False))
        sys.exit(1)
