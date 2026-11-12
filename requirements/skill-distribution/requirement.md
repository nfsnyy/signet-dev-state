---
requirement_id: skill-distribution
title: 规范材料分发（原 skill-distribution 扩展）：agent 随任务包拿、人随页面下载、全部规范经 API 可达
status: confirmed
priority: P1
owner: nfsnyy
created_at: 2026-11-11T11:40:00.000Z
updated_at: 2026-11-11T12:10:00.000Z
---

# skill 分发与首次接入

## 背景

用户提问（nfsnyy，2026-11-11，T8 走查）："第一次使用这个平台做开发，最需要的是拿到 skill。是否有 API 获取 skill，或能从页面下载 skill 添加到 coder agent 中？"——现状：skill 唯一存在形态是平台仓内文件（`skills/aidev-agent/SKILL.md`），本机 session 靠 skill 注册直接指向该文件才能用；换机器/换用户无任何分发通道。skill 是 agent 与平台交互的协议载体（全部动词用法、工作区纪律、收尾协议都在里面），拿不到 skill 的平台接入形同虚设。同机假设是 api-remote-ready 列的同族缺陷，但本需求独立先行（不改 API 形态，只加读通道）。

## 目标

skill 有唯一事实源、两条分发通道：agent 侧随任务包自动获得（EN-06 落地）；人侧页面可下载 + 有放置指引。任何新用户/新机器首次接入不再依赖克隆平台仓或同机文件路径。

## 判据条目

- REQ-1：唯一事实源——skill 内容以平台仓 `skills/aidev-agent/SKILL.md` 为唯一权威版本，服务端读取同一份（随平台代码版本走，禁止第二份拷贝漂移）。
- REQ-2：agent 通道（EN-06 落地）——任务包附带 skill 全文：`claim --handoff` 落地工作区时 SKILL.md 随包写入工作区（如 `.signet-skill.md`），任务包 API 响应含 skill 字段（版本标识 + 全文）；agent 凭 sigt 即可自举，无需任何本机先验文件。
- REQ-3：人通道——页面「接入指南」入口（登录页与登录后导航均可见）提供：SKILL.md 原文下载（端点 `GET /api/skill`，登录前后均可读——skill 非机密）、按主流 coder agent 的放置说明（kimi-code skills 目录等至少一种）、三步接入步骤（拿 skill → 登录开 session → 凭任务令牌干活）。
- REQ-4：版本护栏——skill 全文含平台版本/commit 标识；服务端启动时校验仓内 skill 标识与运行版本一致（漂移即告警日志），下载/任务包附带的总是当前运行版本。
- REQ-5：机测护栏——下载端点存在性、内容含关键章节锚点（动词表/工作区纪律/收尾协议）、任务包含 skill 字段，入平台回归。
- REQ-6（11-12 用户原则扩展）：**平台可获取性**——凡 session 执行所需材料（skill、三件套编写规范、页面呈现规范、operator 手册、hints、派活卡模板、原型）经平台读端点随取（如 `GET /api/norms/<name>`，事实源=平台仓 doc/，版本随 commit）；任务包/起草包声明其完整材料清单且全部可经 API 取到；本地文件路径仅作开发期过渡，不作为分发渠道（设计稿 §1 硬规则"平台可获取性原则"）。

## 边界（本期不做）

- 不做材料在线编辑/管理页（编辑走 git 工作流，随平台代码评审入库）。
- 不做多 skill/插件市场（v1 仅一个 agent skill）。
- 首次账号开通仍走现有 admin CLI（账号开通页面化在债务 #2，独立偿还）。

## 关联

- EN-06（任务包附带 skill）在此落地为 REQ-2；走查来源 T8 AC-05（2026-11-11）。
- 与 api-remote-ready 同族（同机假设），但独立先行；与 requirement-management 无交集（PAT 是另一凭证通道）。
