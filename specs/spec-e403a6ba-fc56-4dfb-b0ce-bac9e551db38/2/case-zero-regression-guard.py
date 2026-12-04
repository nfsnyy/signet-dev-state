# -*- coding: utf-8 -*-
"""case-zero-regression-guard：agent 面零回退守护 + 计数钉 25/12/34（REQ-12④，must-not 面）。

守护清单：
  ① GET /api/skill 缺省响应 = 标识行 + 仓内 skills/aidev-agent/SKILL.md 逐字节（双角色化不得扰动 agent 面）；
  ② 双 CLI 动词计数钉：operator 25 / agent 12（--help 动词枚举，#64 口径；veto 新选项是参数不是动词，计数不变）；
  ③ 快速层 collect 计数钉 34（python -m tests.run quick --collect-only，T26 口径：必须 -m 模块入口）；
  ④ /guide agent 既有节锚零回退。
现行即绿守护面（基线 2026-12-03 实测 25/12/34 全绿）；任一漂移即红。
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from t37_probe import PLATFORM, http, isolate_home, settle, start_service, stop_service

MARKER_RE = re.compile(r"^<!-- signet-skill v([^@]+)@([0-9a-f]{7,40}) -->\n")
GUIDE_ANCHORS = ("第零步：获取薄客户端", "第一步：获取 skill", "第二步：按角色取得凭据", "第三步：凭任务令牌领取任务")
PIN_OPERATOR, PIN_AGENT, PIN_QUICK = 25, 12, 34


def cli_verb_count(role):
    result = subprocess.run(
        [sys.executable, str(Path(PLATFORM) / f"aidev-{role}.py"), "--help"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    if result.returncode != 0:
        raise RuntimeError(f"aidev-{role}.py --help 退出 {result.returncode}")
    groups = re.findall(r"\{([^{}]+)\}", result.stdout or "")
    if not groups:
        raise RuntimeError(f"aidev-{role}.py --help 无动词枚举")
    group = max(groups, key=lambda item: len(item.split(",")))
    return len({item.strip() for item in group.split(",") if item.strip()})


def quick_collect_count():
    result = subprocess.run(
        [sys.executable, "-m", "tests.run", "quick", "--collect-only"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=300, cwd=PLATFORM)
    for line in reversed((result.stdout or "").splitlines()):
        line = line.strip()
        if line.startswith("{") and '"count"' in line:
            return json.loads(line)["count"]
    raise RuntimeError(f"collect-only 无计数输出（退出 {result.returncode}）：{(result.stderr or '')[-200:]}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t37-guard-") as temporary:
        isolate_home(temporary)
        base = start_service()
        try:
            status, _, body = http("GET", base + "/api/skill")
            expected = (Path(PLATFORM) / "skills" / "aidev-agent" / "SKILL.md").read_text(encoding="utf-8")
            if status != 200:
                failures.append(f"/api/skill 缺省应 200，实际 {status}")
            else:
                text = body.decode("utf-8")
                marker = MARKER_RE.match(text)
                if not marker:
                    failures.append("/api/skill 缺省响应缺标识行")
                elif text[marker.end():] != expected:
                    failures.append("agent 面零回退破坏：/api/skill 缺省响应与仓内 aidev-agent/SKILL.md 不逐字节一致")
            status, _, body = http("GET", base + "/guide")
            if status != 200:
                failures.append(f"/guide 应 200，实际 {status}")
            else:
                text = body.decode("utf-8")
                for anchor in GUIDE_ANCHORS:
                    if anchor not in text:
                        failures.append(f"/guide agent 节零回退破坏：锚缺席 {anchor!r}")
        finally:
            stop_service()
        try:
            operator_count = cli_verb_count("operator")
            agent_count = cli_verb_count("agent")
            if operator_count != PIN_OPERATOR:
                failures.append(f"计数钉漂移：operator 动词 {operator_count} ≠ {PIN_OPERATOR}")
            if agent_count != PIN_AGENT:
                failures.append(f"计数钉漂移：agent 动词 {agent_count} ≠ {PIN_AGENT}")
        except RuntimeError as error:
            failures.append(f"CLI 动词计数探针失败：{error}")
        try:
            quick_count = quick_collect_count()
            if quick_count != PIN_QUICK:
                failures.append(f"计数钉漂移：快速层 collect {quick_count} ≠ {PIN_QUICK}")
        except RuntimeError as error:
            failures.append(f"快速层计数探针失败：{error}")
    settle(failures)


if __name__ == "__main__":
    main()
