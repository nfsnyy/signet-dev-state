# -*- coding: utf-8 -*-
"""case-guide-operator-journey：/guide 补 operator 入场旅程节（REQ-12③）。

裁决项-4（建议=并列节，页面零新路由）：/guide 在 agent 三步之外新增 operator
入场旅程节——拿 operator skill（新分发端点）→ login/PAT → 建任务/派活/验收动线。
agent 既有节（第零步~第三步）零回退守护并入本案。
断言锚为文案级关键词（页面文案裁决后按实现锚微调，锚义不变）。
"""
import sys
import tempfile

from t37_probe import http, isolate_home, settle, start_service, stop_service

AGENT_SECTION_ANCHORS = (
    "第零步：获取薄客户端",
    "第一步：获取 skill",
    "第二步：按角色取得凭据",
    "第三步：凭任务令牌领取任务",
)
OPERATOR_SECTION_ANCHORS = (
    "operator 入场",
    "/api/skill?role=operator",
    "login",
    "建任务",
    "派活",
    "验收",
)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t37-guide-") as temporary:
        isolate_home(temporary)
        base = start_service()
        try:
            status, _, body = http("GET", base + "/guide")
            if status != 200:
                failures.append(f"/guide 应匿名 200，实际 {status}")
            else:
                text = body.decode("utf-8")
                for anchor in AGENT_SECTION_ANCHORS:
                    if anchor not in text:
                        failures.append(f"agent 既有节零回退破坏：锚缺席 {anchor!r}")
                for anchor in OPERATOR_SECTION_ANCHORS:
                    if anchor not in text:
                        failures.append(f"operator 入场节锚缺席 {anchor!r}（REQ-12③ 未落地）")
        finally:
            stop_service()
    settle(failures)


if __name__ == "__main__":
    main()
