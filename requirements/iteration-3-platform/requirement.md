---
requirement_id: iteration-3-platform
title: 迭代 3：平台产品化（API-first 平台 + 能力令牌 + 页面）
status: accepted
priority: P0
owner: nfsnyy
created_at: 2026-11-06T00:00:00.000Z
updated_at: 2026-11-06T00:00:00.000Z
---

# 迭代 3：平台产品化

把已验证的 MVP 工具链做成完整平台：平台服务（FastAPI）+ 全动词 API 为唯一逻辑所在；CLI（双入口）薄壳化为 API 客户端；handoff ID 升级为 HMAC 签名能力令牌，服务端按凭据类型隔离 agent/operator/页面三类访问；登录只给身份（无角色）；project 与需求只读（需求录=直写本仓）；任务管理全流程（建任务、领取签发令牌、agent 凭令牌经 API 干活、状态页面回流）。

设计文档：`doc/迭代3-平台产品化设计.md`（v0.8）。验收以各任务钉扎的三件套为准。

## 任务清单

- T0 平台 README 与启动脚本（全流程试点）
- T1 服务骨架、测试基建与全动词 API 化（CLI 薄壳化）
- T2 登录、授权与能力令牌
- T3 project 与需求只读面（API + 页面）
- T4 任务看板、详情与页面建任务
- T5 handoff 令牌全流程与 skill 更新
- T6 迭代 3 收尾验收与债务登记
