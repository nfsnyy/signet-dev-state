---
requirement_id: evidence-store
title: 证据入库：提交证据内容持久化到状态仓，审计链闭环
status: confirmed
priority: P1
owner: nfsnyy
created_at: 2026-11-11T11:20:00.000Z
updated_at: 2026-11-11T12:10:00.000Z
---

# 证据入库

## 背景

走查反馈（nfsnyy，2026-11-11，T8 AC-05 走查）："事件时间线里面的证据里面出现了本地全路径。证据不应该在 repo 里面，或者可以通过平台拉取到吗？本地路径的证据有什么用？"——核实平台代码（`service.submit_authoritative` / `domain.apply_submit`）：submit 时证据字节经 HTTP 上传后仅取 `{path, sha256}` 记入账本，内容不进状态仓（提交 commit 只含 task.md + events.jsonl）。证据内容因此只存在于提交 agent 的本地工作区，账本路径对其他人（他机/未来复盘/纠纷仲裁）是拿不到内容的死引用；sha256 无可比对对象，审计链断裂。对照：verify 的机器证据已落 `tasks/{id}/verification/`（机制现成未复用）。

## 目标

提交证据内容随 submit 持久化到状态仓，报告/时间线/详情一律渲染仓内相对路径；任何持凭据者可通过平台拉取证据内容，离线克隆者可直读仓内文件；审计链（提交声明 → 内容寻址 → 哈希可复核）闭环。

## 判据条目

- REQ-1：submit（提案通道与 sigt 直回流通道一致）将每份证据字节写入 `tasks/{task_id}/evidence/`（原文件名落盘；重名加短后缀），同一提交进同一 git commit；事件 payload 与报告中的证据引用一律为仓内相对路径（`tasks/{task_id}/evidence/<name>`）+ sha256。
- REQ-2：下载端点——`GET /api/tasks/{task_id}/evidence/{name}`（授权：/sigt 限定本任务；用户令牌可读），复用资产端点的穿越防护与媒体类型处理；证据名不在清单内 404。
- REQ-3：时间线/详情渲染——证据一律渲染仓内相对路径（basename + 短码 + 悬停全路径），不再出现提交者本地工作区绝对路径；历史遗留的本地绝对路径引用渲染时标注"外部引用（未入库）"。
- REQ-4：防膨胀护栏——单证据大小上限（默认 1MB，超出拒绝并提示裁剪）与单任务证据总量上限（默认 10MB）；上限值入 contract environment 或平台配置，可审计调整。
- REQ-5：历史任务不追溯（T0–T8 的既有证据引用维持现状，渲染按 REQ-3 兜底标注）；本需求自落地后的新提交起生效。

## 边界（本期不做）

- 不做证据内容的全文检索/索引（读路径=清单 + 单文件下载足够）。
- 不做证据去重/内容寻址存储（git 本身按内容寻址，重复文件名后缀即可）。
- 不动 verify 机器证据的既有落盘位置（`verification/` 保持，下载端点同一机制可复用）。

## 关联

- 设计稿 #18（git 状态仓唯一事实源）的缺口偿还；与 api-remote-ready 的"内容 over HTTP"方向一致但独立可先行（本需求不改 API 形态，只加持久化与端点）。
- 走查来源：T8 AC-05（2026-11-11）。
