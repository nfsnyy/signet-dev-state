---
requirement_id: cli-client-distribution
title: CLI 客户端分发与安装：新用户无需获取平台工程
status: draft
priority: P1
owner: nfsnyy
source: 讨论沉淀
created_at: 2026-11-17T00:39:14.000Z
updated_at: 2026-11-24T10:56:02.759Z
---

## 背景

T15 首次接入走查发现：skill 和规范材料已经可以经平台 API 获取，但走查命令仍从平台仓执行 python aidev-agent.py。这暴露了客户端本体的分发缺口。

已核实：当前 aidev-agent.py 与 signet_client.py 构成仅使用 Python 标准库的 HTTP 薄客户端，不 import 服务端 aidev 包；平台业务逻辑仍在服务端。用户不需要整个平台工程。

## 归并结论（2026-11-24）

owner 决定将本需求并入 remote-platform-usage REQ-1/REQ-9，不再独立 confirm 或立项。本文及下列条目只保留为归并来源与设计背景，具体验收口径以 remote-platform-usage 最新确认版本为准。

远程首版采用版本化 zip 包，包含 agent/operator 两个入口、公共客户端模块和空 workspaces 骨架；skill 单独下载。包携带客户端/API 协议版本与 SHA-256，首版不兼容时只明确提示更新。客户端自更新已另登记为 client-self-update，不在本归并条目中重复实现。

## 原目标

新用户从平台取得独立客户端，在只安装 Python 运行时的机器上连接远端平台，无需克隆或复制平台工程。

## 原边界

- 不要求向用户分发服务端 aidev/、状态仓或整个平台工程。
- 不修改 T15 已冻结的验收范围。
- operator CLI 的远程参数去路径化由 api-remote-ready 承担；本文原聚焦客户端本体获取与安装。

## 判据条目

- REQ-1：【已归并 remote-platform-usage】平台提供 agent CLI 客户端包下载通道；包内包含入口与 HTTP 公共客户端，不依赖平台仓目录结构或服务端代码。
- REQ-2：【已归并 remote-platform-usage】接入指南提供客户端下载、安装、SIGNET_BASE_URL 配置与首次登录说明；全程不把平台仓本地路径作为获取渠道。
- REQ-3：【已归并 remote-platform-usage】在全新目录中使用下载的客户端完成登录、sigt 领取、任务包落地和提交；客户端只通过平台 API 执行这些业务操作。
- REQ-4：【已归并 remote-platform-usage】客户端包携带平台版本/commit 与内容摘要，下载后可核对版本；既有 skill 与规范材料分发行为不回归。
