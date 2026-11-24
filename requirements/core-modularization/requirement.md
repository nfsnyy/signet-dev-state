---
requirement_id: core-modularization
title: 核心控制面模块化与客户端职责拆分
status: submitted
priority: P1
owner: nfsnyy
source: 讨论沉淀
created_at: 2026-11-23T08:59:40.981Z
updated_at: 2026-11-24T04:29:17.136Z
---

## 背景

2026-11-23 工程化检查确认核心代码存在明显单文件多职责：aidev/web/app.py 约 2067 行且 create_app() 单函数约 1547 行；aidev/service.py 约 1590 行、61 个顶层函数，混合需求、任务领取、提交、同步、证据和任务包；signet_client.py 约 1072 行；aidev/projects.py 约 898 行、59 个函数，混合注册表、凭据、askpass、克隆同步和项目初始化。行数为 T18 实现中的快照，只用于识别结构问题，不作为拆分后的机械指标。

这些边界缺失已经增加 agent 阅读、修改冲突与验收归因成本。后续 remote-platform-usage 会集中修改 Web、服务、项目与客户端，若把搬文件和行为变更混在同一任务，将难以定位回归来源。

owner 于 2026-11-23 认可登记独立工程化 enhancement：T18 后先做核心模块化，再实施纯远程化；不做一次性全仓大重构。

## 排期与任务拆分意向

排在 T18（task-16185860-6f6b-4c9b-bb31-cef4e7d54ef4）完成之后、remote-platform-usage 实现之前。当前只登记，不创建任务。后续经 review/confirm 和 owner 明确排期后，原则上拆两个独立零行为变化任务：

1. Web 与领域服务模块化：web/app.py、service.py。
2. 项目与客户端模块化：projects.py、signet_client.py。

pages.py、specs.py 和 T18 正在修改的 lifecycle.py 不在首批强制范围；后续触及相应功能时再按同样原则小步拆分。

## 目标

在不改变任何外部行为的前提下，让 Web 组合、领域服务、项目凭据与客户端工作区各自具有清晰模块边界，降低后续远程化和平台开发的认知与回归成本。

## 边界

- 不新增功能，不改变 API、错误码、事件、状态机、存储格式或权限语义。
- 不顺手做全仓格式化、大规模改名、依赖升级或架构重写。
- 不把本 enhancement 并入 T18 或 remote-platform-usage 的冻结范围。
- 不以减少行数为目标拆分；只有职责和依赖边界改善才算完成。
- 本次登记不包含架构文档自动生成或文档漂移治理，后者另走 remote-platform-usage 材料上下文讨论。

## 判据条目

- REQ-1：Web 层模块化：将 web/app.py 中请求模型、鉴权/会话/公开路径、上传与资产处理、需求/任务/项目/生命周期 API 和页面路由按职责拆分；create_app() 最终只负责应用组合、中间件与路由注册，不再承载全部业务实现。
- REQ-2：领域服务模块化：将 service.py 中需求 CRUD/确认、submit/block、claim/租约、提案同步、证据存储与任务包/材料清单按既有函数群拆成清晰模块；保持领域函数签名或提供明确兼容适配，禁止借拆分重写业务规则。
- REQ-3：项目与客户端模块化：projects.py 分离项目注册表、Git 凭据/askpass、服务端克隆同步和项目骨架；signet_client.py 分离 HTTP/配置、凭据与 SIGT、workspace 投影、agent/operator 请求构造、CLI parser 及内置项目旧 local ship，客户端仍保持薄壳与既定运行时约束。
- REQ-4：零行为变化与兼容性：重构前后 API 路由、请求/响应、鉴权矩阵、错误码、事件负载、任务状态、Git 副作用、存储布局和公开导入保持兼容；不做无关格式化或改名，不以兼容适配层长期堆积重复实现。
- REQ-5：每个重构任务必须独立验收：全量 unittest、T18 最终冻结用例及受触及领域的历史回归全部通过；增加结构护栏覆盖路由唯一注册、关键导入与模块边界，重构 diff 仅含目标领域文件移动和必要引用调整。
- REQ-6：实施顺序与小步交付：不得在 T18 在飞时搬动其修改文件；Web/服务与项目/客户端原则上分任务、分提交验收，每一步只搬一个内聚领域并可独立回退，完成核心模块化后才放行 remote-platform-usage 实现。
