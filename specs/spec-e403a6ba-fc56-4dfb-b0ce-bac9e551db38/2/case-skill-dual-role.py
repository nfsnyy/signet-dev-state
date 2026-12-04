# -*- coding: utf-8 -*-
"""case-skill-dual-role：/api/skill 双角色化（REQ-12①/机测锚①）。

裁决项-1 两态断言（起草轮按建议裁决=「?role=operator」落笔）：
  - 建议裁决：GET /api/skill?role=operator 返回 operator skill（标识行 + 仓内
    skills/aidev-operator/SKILL.md 逐字节）；缺省与 role=agent 逐字节零回退；
    未知 role 干净拒 400 skill.invalid_role。
  - 备选裁决（/api/skill/operator 独立端点）：operator 探针 URL 翻转为
    /api/skill/operator，bogus 探针删除（owner 裁定后改断言）。
裁决项-2（匿名可读，建议=匿名）：全部探针不携任何凭据。
"""
import re
import sys
import tempfile
from pathlib import Path

from t37_probe import PLATFORM, http, isolate_home, settle, start_service, stop_service

OPERATOR_ANCHORS = ("## 1. 岗位边界", "## 2. 动词清单", "## 7. 对账清单")
MARKER_RE = re.compile(r"^<!-- signet-skill v([^@]+)@([0-9a-f]{7,40}) -->\n")


def expected_body(role_dir):
    source = Path(PLATFORM) / "skills" / role_dir / "SKILL.md"
    return source.read_text(encoding="utf-8")


def check_marked(failures, label, status, body, role_dir):
    if status != 200:
        failures.append(f"{label}: 应 200，实际 {status}")
        return
    text = body.decode("utf-8")
    marker = MARKER_RE.match(text)
    if not marker:
        failures.append(f"{label}: 首行缺标识行 <!-- signet-skill v{{version}}@{{commit}} -->")
        return
    rest = text[marker.end():]
    expected = expected_body(role_dir)
    if rest != expected:
        failures.append(f"{label}: 标识行以下与仓内 skills/{role_dir}/SKILL.md 不逐字节一致"
                        f"（实长 {len(rest)} / 期望 {len(expected)}）")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t37-skill-") as temporary:
        isolate_home(temporary)
        base = start_service()
        try:
            # 缺省 = agent 现行行为零回退（逐字节）
            status, _, body = http("GET", base + "/api/skill")
            check_marked(failures, "缺省(agent)", status, body, "aidev-agent")
            # 显式 role=agent 与缺省同字节（若实现不支持显式 agent 亦须 200 同字节——建议裁决）
            status, _, body = http("GET", base + "/api/skill?role=agent")
            check_marked(failures, "role=agent", status, body, "aidev-agent")
            # role=operator：新分发面（本批红→绿主探针）
            status, _, body = http("GET", base + "/api/skill?role=operator")
            check_marked(failures, "role=operator", status, body, "aidev-operator")
            if status == 200:
                text = body.decode("utf-8")
                for anchor in OPERATOR_ANCHORS:
                    if anchor not in text:
                        failures.append(f"role=operator: 关键章节锚缺席 {anchor!r}")
            # 未知 role 干净拒（建议错误码 skill.invalid_role）
            status, _, body = http("GET", base + "/api/skill?role=bogus")
            if status != 400:
                failures.append(f"role=bogus: 应 400 干净拒，实际 {status}")
            elif b"skill.invalid_role" not in body:
                failures.append(f"role=bogus: 错误码应 skill.invalid_role，实际 {body[:200]!r}")
        finally:
            stop_service()
    settle(failures)


if __name__ == "__main__":
    main()
