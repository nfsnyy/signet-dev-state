---
{
  "created_at": "2026-11-24T11:01:29.521Z",
  "lease": {
    "claimed_at": "2026-11-25T04:14:05.519Z",
    "claimed_by": "nfsnyy",
    "expires_at": "2026-11-26T04:14:05.519Z",
    "proposal_id": "proposal-b74c5a73-bfc8-4ed6-aa0f-34b44025ef83"
  },
  "owner": "nfsnyy",
  "req_items": [],
  "requirement": "remote-platform-usage",
  "spec_id": "spec-c1ae9bef-adca-4bd5-a592-fad50c6d0182",
  "spec_pin": {
    "acceptance_card": {
      "sha256": "806fde8cc487d8e4cc21e46a09d1d68752ef63c9551593472c2cb7e36f8bbbc3",
      "version": "1"
    },
    "contract": {
      "sha256": "e7603646640edb8e9b3861c26824faeaa59333933551ea3798566adc54a60486",
      "version": "1"
    },
    "mapping": {
      "sha256": "0fefc0a63466cdcb4e6bf05cba5932c594a96bc4b5de0a0d5ed9580470fe6ba9",
      "version": "1"
    },
    "spec_id": "spec-c1ae9bef-adca-4bd5-a592-fad50c6d0182"
  },
  "state": "In Progress",
  "task_id": "task-b17ad7cf-1531-46a5-9ffc-62d918051f13",
  "title": "remote-platform-bootstrap：客户端自举、SIGT 服务端验签与任务包落盘",
  "updated_at": "2026-11-25T04:14:05.519Z",
  "void_reason": null
}
---
# T22 remote-platform-bootstrap：客户端自举、SIGT 服务端验签与任务包落盘（任务草稿）

## 范围

remote-platform-usage 的 REQ-1~REQ-3，一个总需求、多实现任务中的首个实现任务：
REQ-4~REQ-9（CODE_REPO 抽象、远程 operator 生命周期、本地独立机器验收、服务端
close/ship、最小安全与可移植性、端到端净室）不在本案；客户端自动更新、远程
runner、信箱均为独立后续。沿用并补齐现有任务包，不新建按角色/阶段选择材料的体系。

## 接口（contract.interfaces，interface_class=true）

- EP-01 `GET /api/client/download`：匿名 200，返回版本化 zip 薄客户端包字节。
- EP-02 `GET /api/client/version`：匿名 200，result 恰四键 client_version/api_version/
  sha256/size；sha256 与 size 等于下载包字节，版本值与包内 manifest.json 一致。
- EP-03 `GET /api/tasks/{task_id}/package`：既有任务包读面钉住（匿名 401，三凭据族
  200），响应含 task_id/materials/requirement_body/workspace_files。

## 客户端包结构（REQ-1）

zip 钉名内容：双角色入口 aidev-agent.py、aidev-operator.py；公共标准库客户端模块包
signet_client/（钉名成员恰好：__init__.py、http.py、credentials.py、projection.py、
legacy_ship.py、requests.py、cli.py——T21 已将 signet_client.py 包化为该七件结构）；
manifest.json 携 client_version/api_version 与 files[] 逐文件 sha256（只覆盖文件条目，
目录条目如 workspaces/ 不必列入）；空 workspaces/ 骨架。zip 不含 skill（经 /api/skill
单独下载）、不含服务端 aidev/ 包、不含 server-secret、不含任务材料。解压后配置
SIGNET_BASE_URL 即可使用。

## 客户端版本协商（REQ-1）

signet_client/ 包内全部 .py 中恰有一个钉名模块级常量 API_VERSION（整数）声明客户端
支持的 API 协议版本（首版服务器 api_version=1）。登录前与 EP-02 核对：不一致即
非零退出（退出码钉 4）且输出含「不兼容」「更新」的明确提示。不做客户端自动更新。

## SIGT 纯服务端验签（REQ-2）

客户端不得持有 server-secret：handoff-inspect 只做格式检查与明确标注「未验签」
（verified=false）的解析展示；claim --handoff 取消本地 HMAC 预检，合法/伪造令牌
一律交服务端裁决——伪造 401 auth.required、跨任务 403 authz.task_mismatch、跨项目
403 authz.project_denied，全部零副作用（task.md 字节与事件行数不变）。服务端 secret
绝不下发：skill/规范/任务包/页面/zip 中不得出现 secret 字节，任何候选路径不可取
（AC-07 safety-veto，机测 + 人工复跑双轨）。

## 任务包自动落盘（REQ-3）

claim/sync 投影落地后客户端自动落盘并校验：工作区根 requirement.md（需求正文随包
字节一致）；materials/norms/ 下任务包材料清单全部 /api/norms/ 规范（清单条目携
sha256，逐字节核验，不符即中止报 material.hash_mismatch、不留半成品，材料下载复用
客户端统一请求出口 signet_client.perform）；协作消息逐条落 inbox/<message_id>.json。
workspace 跨 session 持久化：同工作区重 claim（续期）不清本地文件、不改已落盘材料
字节。材料 via 只能是 package 或 /api/ 绝对路径——派活材料不得引用本机教材或源码
路径。

## 验收环境与红态说明

- SIGNET_BASE_URL=被测服务自引用：真实服务案自建 8124+ 随机端口实例，in-proc 案
  进程内 create_app 直调；默认 8000 必须空闲。
- SIGNET_STATE_REPO=可弃置克隆（origin 挂 bare sink）：用例自建临时绑定仓+私有临时
  HOME，编排真实建号/建任务/写事件/签 sigt，结束即清理。
- SIGNET_PLATFORM_REPO=平台仓工作副本（定位被测代码与 doc/ 规范源）。
- 基线自验（e87a4801，T21 完成 signet_client 包化后）：现行即绿 2 案
  （case-sigt-server、case-materials-remote）；目标红 8 案——失败理由即缺失能力
  （/api/client/download|version 匿名 401；基线客户端 auth.secret_missing 先行退出；
  需求正文/规范/协作消息未落盘）。
- interface_class=true，verify --execute conformance 对 EP-01~EP-03 逐项 diff；
  单案预算均低于 45s 拆案线；全量回归与人工端到端走查归 AC-11【人工】。
