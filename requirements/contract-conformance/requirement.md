---
requirement_id: contract-conformance
title: 契约机检化：interfaces 声明 + verify conformance 阶段 + 三件套编写规范新条款
status: confirmed
priority: P1
owner: nfsnyy
source: 讨论沉淀
created_at: 2026-11-13T01:58:15.070Z
updated_at: 2026-11-13T02:00:46.311Z
---

# 契约机检化

## 背景

2026-11-13 验收体系复盘（nfsnyy 提问"agent 写的代码和 contract 有出入现在会 check 吗"引出）：形态类出入（字段删除/类型漂移/状态码矩阵/授权范围）机器可检但平台未检——T9「名称」字段未 refreeze 即删事故即此类（该字段当时只存在于卡面自然语言，无机器断言把守，靠用户走查才暴露）。设计稿 #35 将"契约机检化"升为主方向：契约携带机器可读接口声明，verify 自动 conformance diff。

## 目标

contract 增加 interfaces 机器可读声明段（API 端点/页面表单/事件负载三类），verify 新增 conformance 阶段对活体端点逐项 diff 冻结声明——形态层出入（缺字段/多字段/类型漂移/状态码矩阵不符/授权矩阵不符）机检必红，错误指向声明条目；接口类任务不声明 interfaces 不给冻结。形态层归机检、语义层（人话/友好/合理）归人工，分工干净。T9 事故类（冻结声明字段被删）在此机制下必被抓，"口头裁定改字段"被物理封死。

## 边界（本期不做）

- 不对卡面自然语言语义做机检（#35 的异源评审/措辞 lint/verify 抽 must/隐瞒威慑不在本期）；
- 不改动既有 endpoints 字段语义（名称→地址映射，继续服务用例编排）；
- 历史任务（interfaces 缺省）不追溯补声明；
- 语义层判断（可读性/友好度）不机检化，维持人工走查。

## 判据条目

- REQ-1：interfaces 声明 schema——contract.json 新增 interfaces 段：API 端点声明（方法+路径+授权矩阵（匿名/用户令牌/sigt/会话 cookie 四系组合）+响应 JSON schema，覆盖成功与拒绝形态）、页面表单字段清单（字段名/类型/必填）、事件负载形态声明；声明自身良构校验入 freeze（结构非法/与既有 contract 结构冲突 → 拒冻，c2/c3 族错误码）。
- REQ-2：verify conformance 阶段——verify --execute 在冻结用例之外新增 conformance 步：按冻结 interfaces 对活体（in-proc app 或被测实例）逐项 diff，响应字段缺/多、类型漂移、状态码矩阵不符、授权矩阵不符即红；错误码 c8.conformance_* 族，失败详情精确指向（端点/字段/声明条目号）；interfaces 为 null 的任务本步零输出跳过。
- REQ-3：规范与门禁条款——三件套编写规范 + operator skill 增补：接口类任务（新增/变更端点、表单、事件负载）必须声明 interfaces，缺省即 freeze 拒收（c2 族新校验并入既有 c1-c7 门）；非接口类任务 interfaces 可显式 null；声明编写范式随规范给例。
- REQ-4：T9 事故类回归钉扎——表单字段级出入必抓：至少一个机测用例钉扎「冻结声明的表单字段被删除/重命名/改类型 → verify conformance 红」（fixture 任务：声明两字段表单，实现删一字段，断言红且错误指向该字段声明）。
- REQ-5：既有行为不回归——conformance 阶段不改变 verify 现有流程与语义（冻结用例执行/人审落证/归因 self_review/ship 指纹）；既有已关闭任务的冻结件在 interfaces 缺省下验收路径原样（回归护栏用例随本任务冻结）；operation_set/endpoints/allowed_env 语义不变。
