---
requirement_id: api-remote-ready
title: API 远程可用性：operator 侧去路径化（repo 逻辑标识 + 内容上传 + 工作区投影客户端拉取）
status: confirmed
priority: P1
owner: nfsnyy
created_at: 2026-11-11T09:50:00.000Z
updated_at: 2026-11-11T12:30:00.000Z
---

# API 远程可用性（operator 侧去路径化）

## 背景

平台的动词早已全部是 HTTP API（CLI 只是客户端），但 operator 侧动词的参数仍是"路径透传"：`--repo` / `--workspace` / 三件套文件都按**服务端本地文件系统路径**解析，服务端收到后直接按路径读写。单机部署成立，跨机部署全断——2026-11-11 走查实证：freeze 从错误的 CWD 执行时报 `c2.invalid_contract: invalid JSON: contract/contract.json`，即服务端按自身工作目录解析 client 传来的相对路径。agent 侧已远程就绪（任务包内容 over HTTP、workspace 客户端本地落盘、资产下载端点），operator 侧未做。

## 目标

任何一台机器上的 CLI（operator 或 agent）都能对远端平台完成全部动词操作，不依赖共享文件系统；服务端只接触自己的存储配置，不接触 client 的文件系统路径。

## 判据条目

- REQ-1：repo 引用去路径化——API 不再接受文件系统路径作为 repo 标识，改用 project/repo 逻辑 id；服务端按绑定配置（SIGNET_STATE_REPO 或后续 db）解析到自己的存储。
- REQ-2：三件套签署/冻结走内容上传——operator 本地读文件内容 POST 给服务端，服务端校验 sha256 后写入自己的状态仓；服务端不再按 client 传来的路径读文件。范围含**冻结用例资产的路径去耦合**：现冻结件内 `sys.path.insert(0, r"C:\...iteration-1")` 硬编码平台仓绝对路径，跨机部署时 verify（服务端跑用例）在该路径不存在即挂——用例改为从 `SIGNET_PLATFORM_REPO` 环境变量取值（该变量已在标准 allowed_env 清单）。
- REQ-3：工作区投影客户端拉取——task.md / contract 投影刷新改为客户端调 API 拉内容自行落盘（复用 agent 侧 `claim --handoff` 任务包模式）；服务端不再向 client 传来的 workspace 路径写文件。
- REQ-4：agent 侧既有远程能力不回退（任务包下载、submit、资产下载、sigt 通道）。
- REQ-5：落地同步修订清单（本需求验收的一部分，不是可选项）——① `skills/aidev-operator/SKILL.md` §3「单机假设声明」整段改写（该声明由本需求引入，`64cb2ad`），配套 `tests/test_operator_skill.py` 护栏同步更新；② `doc/operator手册.md` 环境约定与命令模板章节同步；③ operator skill §6 派活卡模板中与服务端路径相关的命令示例同步；④ `doc/三件套编写规范.md` 用例编写规范改为"平台仓路径一律从环境变量取值，禁止硬编码绝对路径"。

## 边界（本期不做）

- 不做多项目建仓/多租户（platform 侧 repo 管理能力另案）。
- 不改 agent 侧已远程就绪的链路。

## 关联

- 债务 #6（多机部署）的前置需求。
- T7 freeze 死锁（起草会话 submit → Implemented 后 freeze/refreeze 均无门）的流程侧补丁（freeze 接受 Implemented 未钉扎）已随平台代码修复，本需求是架构侧根治。
