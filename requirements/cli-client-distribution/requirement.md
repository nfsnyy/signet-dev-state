---
requirement_id: cli-client-distribution
title: CLI 客户端分发与安装：新用户无需获取平台工程
status: draft
priority: P1
owner: nfsnyy
created_at: 2026-11-17T00:39:14.000Z
updated_at: 2026-11-17T00:39:14.000Z
---

# CLI 客户端分发与安装

## 背景

T15 首次接入走查发现：skill 和规范材料已经可以经平台 API 获取，但走查命令仍从平台仓执行 `python aidev-agent.py`。这暴露了客户端本体的分发缺口。

已核实：`aidev-agent.py` 与 `signet_client.py` 构成仅使用 Python 标准库的 HTTP 薄客户端，不 import 服务端 `aidev` 包；平台业务逻辑仍在服务端。用户不需要整个平台工程。

本需求是 T15 合约外的后续增强，不改变 T15 的冻结范围或验收判据。

## 目标

新用户从平台取得独立客户端，在只安装 Python 运行时的机器上连接远端平台，无需克隆或复制平台工程。

## 判据条目（草案）

- REQ-1：平台提供 agent CLI 客户端包下载通道；包内包含入口与 HTTP 公共客户端，不依赖平台仓目录结构或服务端代码。
- REQ-2：接入指南提供客户端下载、安装、`SIGNET_BASE_URL` 配置与首次登录说明；全程不把平台仓本地路径作为获取渠道。
- REQ-3：在全新目录中使用下载的客户端完成登录、sigt 领取、任务包落地和提交；客户端只通过平台 API 执行这些业务操作。
- REQ-4：客户端包携带平台版本/commit 与内容摘要，下载后可核对版本；既有 skill 与规范材料分发行为不回归。

## 边界（草案）

- 不要求向用户分发服务端 `aidev/`、状态仓或整个平台工程。
- 不在本需求中修改 T15 已冻结的验收范围。
- operator CLI 的远程参数去路径化由 `api-remote-ready` 承担；本需求聚焦客户端本体的获取与安装。
