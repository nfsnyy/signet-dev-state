---
{
  "created_at": "2026-11-25T06:55:31.202Z",
  "lease": {
    "claimed_at": "2026-11-30T06:52:42.595Z",
    "claimed_by": "nfsnyy",
    "expires_at": "2026-12-01T06:56:52.787Z",
    "proposal_id": "proposal-6c6ff67e-6e48-4307-86e0-315449ef83e6"
  },
  "owner": "nfsnyy",
  "req_items": [],
  "requirement": "remote-platform-usage",
  "spec_id": "spec-36f07fb7-f0d8-48b8-b662-2da03d7087cf",
  "spec_pin": {
    "acceptance_card": {
      "sha256": "e45853f2cf374dfdf8d1899ccf55cda94f6f5b081fb9614375397786fe874c2e",
      "version": "2"
    },
    "contract": {
      "sha256": "40416ed49e2e322aed36fc5b371655f1fdf807383b1beb84fcb265e187ffefd2",
      "version": "2"
    },
    "mapping": {
      "sha256": "233632f50e8c1cec97bc666c6afbbe0c444e44a6d487e4a66d4fcc204edec8ba",
      "version": "2"
    },
    "spec_id": "spec-36f07fb7-f0d8-48b8-b662-2da03d7087cf"
  },
  "state": "In Progress",
  "task_id": "task-80fc21f2-04b0-45a2-b394-c49b58046a3b",
  "title": "remote-e2e-cleanroom：端到端净室总验收（REQ-9，REQ-8 可移植性约束随卡面固化）",
  "updated_at": "2026-11-30T06:56:52.816Z",
  "void_reason": null
}
---
# T25 remote-e2e-cleanroom（REQ-9 端到端净室总验收，REQ-8 随卡面固化）任务草稿

> 本文档经 `contract.environment.dependency_files` 声明为 `task-draft.md` 资产，freeze 时并入权威 task.md 正文。
> 范围 = remote-platform-usage 的 **REQ-9 全文** + **REQ-8 可移植性约束（随卡面固化）**；REQ-1~REQ-7、REQ-10 为已交付基线（T15/T16/T17/T22/T23/T24/T26/T27/T28 已 Done），本任务对装配后平台做统一端到端净室总验收（owner 原话：防止只修局部而拼接后仍不可用）。
> 本案非语义变更类任务：无既有文本被证伪，交付物为**新增编排验收资产 only**（见 §7 失效面盘点）。

## 1. 背景与债务口径

- **验收对象**：平台整体远程使用链路。REQ-9 原文：「在本地或自选测试环境准备一个服务端和两个无共享文件系统、无预置仓库及 server-secret 的干净客户端……从下载 skill/CLI 开始，用普通新项目完成注册、需求、起草、签署冻结、实现推送、本地独立验收、人审、服务端 close 入库及材料获取，并覆盖账号维护、SIGT 损坏重发、匿名/越权拒绝和断线续作；不以信箱或平台远程 runner 为前置。」
- ** REQ-8 随卡面固化**：skill/CLI/接入指南匿名下载、需求/任务/事件/任务包/项目数据默认鉴权、PAT/SIGT/会话令牌不进日志或证据、示例不写死 localhost/Windows 路径/Git Bash、不引入新复杂安全体系（HTTPS 由生产反向代理承担，带外运维非机测面）——其中可机测面（匿名下载面、默认鉴权面、凭据卫生、可移植性静态扫描）已固化进 AC-01/AC-09/AC-12。
- **总验收定位**：本案机测案=**净室编排**（每案真实启动一个服务端实例 + 两个干净客户端，走完全部动词面）。被测平台已全量落地，故本案**预期即绿=平台被接受**；红=净室拼接缺口（这正是 REQ-9 总验要抓的），红理由逐条抄 submit 报告并按 §8 裁决项处置。
- **明确不做（范围外）**：混沌/故障注入场景（owner 有扩充意向但未入 REQ-9 confirmed 文本——若要做须先需求修订+页面确认，另案；登记 enhancement，§8-3）；task-collab-mailbox；服务端测试 runner；客户端自更新（REQ-9 原文即不以信箱/远程 runner 为前置；client-self-update 已独立登记 draft enhancement）。

## 2. 交付（验收资产）

### 交付①：三件套（task-draft.md + acceptance-card.json + contract.json + mapping.json）

- 14 条 AC（AC-01~AC-13 机测 + AC-14【人工】总验签署）；REQ-8 可移植性/凭据卫生条款固化进 AC-09/AC-12 与 verify_notes。
- 机测 13 案（case_t25_common.py 公共净室夹具 + 13 个案文件），一案一 AC；interfaces 显式 null（沿 T22/T28 裁决）。

### 交付②：净室编排资产（冻结用例）

- `case_t25_common.py`：净室纪律程序化——被测实例（临时服务端 HOME、绑定可弃置克隆 origin 挂 bare 汇仓 +refspec、HEAD 指 main、8124+ 端口段）、干净客户端工厂（独立 USERPROFILE/HOME、匿名下载 CLI zip 并校验 sha256）、薄客户端动词 runner、确定性重铸/事件对账助手。
- 13 个案文件：见 §4 表。

### 交付③：裁决项清单（§8，等 operator/owner）

### 配套：红态与冒烟记录（evidence/）

- 起草轮直调冒烟逐案日志（case-smoke-run1.log）+ 主旅程冒烟（smoke_walk）+ 横切面冒烟（smoke_scenarios）记录；逐案时长实测。

## 3. 接口

contract.interfaces 显式 null——本案无新增端点；既有面（公开下载面/需求/任务/冻结/验收/close/账号/claims/sig 端点）行为符合性由 13 案净室探针守护。operation_set=null。

## 4. 机测规划（13 案 + task-draft.md，全部净室自建被测实例）

| case_id | AC | 性质 | 探针要点 | 起草轮实测 |
|---|---|---|---|---|
| case-bootstrap-downloads | AC-01 | 预期绿 | 双干净客户端匿名下载 CLI zip（sha256/manifest/双角色入口/七件/空 workspaces 骨架）、skill（版本标识行）/指南/规范匿名可达、HOME 无 server-secret/账号表、health 免登录| 5.7s（run3 定稿） |
| case-project-register | AC-02 | 预期绿 | 注册八键回显、骨架单笔提交推送、hints.md 反哺节+规范引用不内嵌、project.registered 落绑定仓、缺 code_repo 400| 41.4s（run3 定稿） |
| case-requirement-confirm | AC-03 | 预期绿 | 创建→修订→提交→第二人本人 confirm 状态机、commit 逐笔、详情回显 confirmed| 26.4s（run3 定稿） |
| case-task-freeze | AC-04 | 预期绿 | 起草材料经 /api/norms 获取、init-task 投影落地、freeze 双签 push →Ready+spec_pin、冻结资产经任务包获取 sha256 对账| 75.1s（run3 定稿） |
| case-dispatch-zero-login | AC-05 | 预期绿 | 权威 claim 携 sigt（actor/task 对账）、文件交接无尾换行、inspect 未验签回显、执行者零登录接管任务包落地| 89.2s（run3 定稿） |
| case-implement-push-submit | AC-06 | 预期绿（整链） | 克隆/种 main/task 分支/推送、五段报告+证据+code 恰三键、服务端对账远端 commit→Implemented、sync 受理| 131.0s（run3 定稿） |
| case-verify-local-human | AC-07 | 预期绿（整链） | verify --execute：冻结资产拉取、精确 commit 建 worktree、用例本机执行（SIGNET_CODE_WORKTREE）、results+证据上传、attest 对账→Verified、manual-results 人审段| 161.7s（run3 定稿） |
| case-close-ship | AC-08 | 预期绿（整链） | close --ship 服务端 merge+push、Done+task.shipped(via=server-push)、外部 clone 对账 main、幂等重 close idempotent| 163.3s（run3 定稿） |
| case-portability-hygiene | AC-09 | 预期绿 | 下载内容静态扫描（零 localhost/盘符/Git Bash 形态）、客户端输出与证据无令牌形态秘密、审计日志无令牌明文| 7.8s（run3 定稿，真红保留=平台 guide 路径示例，§8-9） |
| case-accounts-maintenance | AC-10 | 预期绿 | user-create/disable/reset-password 远程通道全生命周期、审计归因 actor+source=api| 8.2s（run3 定稿） |
| case-sigt-corrupt-reissue | AC-11 | 预期绿 | 单字节翻转拒识（inspect+claim）、零副作用、reissue 确定性重铸逐字一致、重发 sigt 恢复接管| 118.6s（run3 定稿） |
| case-anon-overreach-reject | AC-12 | 预期绿（safety-veto 提案） | 匿名 401 族+公开面 200 不回退、错任务 403 task_mismatch、operator 面 403 operator_only、?repo= 跨项目 403 project_denied、事件数+元数据零变更| 105.6s（run3 定稿） |
| case-disconnect-resume | AC-13 | 预期绿 | 凭票接管→中断→同 sigt 重 claim 幂等续期（lease.renewed+expires 顺延）、工作区增量复用、续作 submit 通畅| 150.4s（run3 定稿） |

拆案与时长口径（§2.2/T24 先例）：定稿轮（run3）逐案实测如上表；旅程后段三案（implement-push-submit / verify-local-human / close-ship）为**整链执行类**——旅程探针全集不可再拆（拆案只许分摊探针、不许裁剪探针全集），单案净室预估 >45s，按 T24 先例声明 `timeout_seconds`（240/300/360，对账条款见 verify_notes-10），含项目注册的世界 setup 七案（register/requirement-confirm/task-freeze/dispatch-zero-login/sigt-corrupt-reissue/anon-overreach-reject/disconnect-resume）因平台注册探针克隆在验收机 Windows 实测抖动超预期（实现轮 run4 四案实测 145-200s，证据 case-smoke-run4.log；平台探针自身 timeout=120s），声明 timeout_seconds=240。其余三案（bootstrap-downloads/portability-hygiene/accounts-maintenance）缺省 60s 口径 <45s。每案自带完整环境隔离（案级临时目录即弃），可单案独立执行。

## 5. 验收字面环境与红态说明

- 三件套 env：SIGNET_BASE_URL=被测服务自引用（本案=各案自建实例，编排案取服务端进程环境）；SIGNET_STATE_REPO=可弃置克隆（编排基准仓）；SIGNET_PLATFORM_REPO=平台仓工作副本。8000 验收时须空闲（本案实例全部 8124+）。
- 净室形态：两干净客户端独立临时 HOME、无共享 FS、无预置仓库、无 server-secret；唯一凭据=operator 交互会话令牌 + 派活 sigt 文件（卡面/资产禁止出现令牌本体）。
- 带外运维：首个 owner 经 `aidev-admin.py create-user`（服务端数据目录）；executor 为标签非账号（REQ-10）。
- 编排副作用与清理：各案真实建号/建项目/写状态仓与 bare 仓，全部落案级临时目录即弃；编排账号（owner-t25* 系）随案级服务端数据目录清理。
- 红态声明：总验收预期即绿；起草轮逐案冒烟三轮——run1（旧绑定克隆基线，部分案超时）、run2=8/13（3 案修+1 探针语义修正+1 平台真红）、run3 定稿=12/13 绿（evidence/case-smoke-run3.log，总时长 1084.4s）；唯一保留真红=case-portability-hygiene（平台 /guide 含 Windows 路径示例，违 REQ-8 字面），红理由与字节证据见 evidence/portability-guide-red.md，处置列裁决项 §8-9；stage 纪律按 §2.4（13 案终态 ok:true 均带 stage=assert；真红 ok:false+stage=assert；无 stage=fixture 型假绿）。
- 分层归类：13 案全部集成层；快速层 34 案计数不回退、tests/ 零改动（如需动断言列裁决项，§8-5）。

## 6. 边界

- 不做混沌/故障注入（§8-3）；不验 HTTPS（生产反向代理承担，带外）；不测客户端自更新；不依赖 task-collab-mailbox（REQ-9 不以信箱为前置，本案亦不引用 collab 面探针——collab 动词面由 T27 前基线覆盖）。
- 净室内项目代码仓 clone/push 用 file:// 直连（同机净室语义；REQ 边界=用户自行使执行环境具备目标项目仓 clone/push 能力，跨机部署由环境提供 git 可达地址）——裁决项 §8-4。
- 不动平台任何代码与 tests/；冻结机测案=本案回归唯一承载。
- 旅程需求 ceremony（创建/修订/确认）由 AC-03 专案覆盖；链式后段案为控时长跳过 ceremony 直接冻结（init-task 不要求需求已确认——既有语义，非新规）。

## 7. 失效面盘点（硬闸：语义变更类必附；本案=非语义变更类，登记为新增资产 only）

- 无既有平台文本/行为被本案证伪或变更：交付物=13 冻结用例 + 公共夹具 + 三件套 + task-draft（新增资产 only）。
- 护栏确认：快速层 34 案计数不回退（本案不增改 tests/）；集成层新增 13 案（本案承载）；不动 skills/、doc/、aidev/、signet_client/ 任何文件。
- 需要 operator 对账的既有锚：T17 钉名的鉴权顺序（先项目边界后任务绑定，AC-12 探针对账）、T23 重铸确定性（AC-11）、T24 close --ship 服务端入库（AC-08）、T28 凭票零登录（AC-05/AC-11/AC-13）——本案为**消费侧回归**，不回改其冻结件。

## 8. 裁决请求（必列，等 operator/owner 裁定）

1. **AC-12 强度指派**：提案 safety-veto（匿名/越权零副作用=安全红线，失败必须当场喊停）；verify 随附 manual_rerun（operator 亲跑命令+日志证据）。是否照准。
2. **三整链案 timeout_seconds 声明**（240/300/360）：T24 整层执行类先例的旅程版延伸；是否照准，或要求进一步拆案（拆案将重复前置旅程、探针全集不变）。
3. **混沌/故障注入范围外确认**：owner 扩充意向未入 REQ-9 confirmed 文本，本案登记 enhancement 不纳入；确认后由 operator 登记 backlog。
4. **净室内 file:// 直连语义**：普通新项目用 file:// bare 汇仓（免密、案级即弃）符合 REQ 边界「用户自行使执行环境具备 clone/push 能力」；确认或要求改用本机 loop 远程形态。
5. **tests/ 零改动口径**：本案不动 tests/ 既有断言；若实现轮认定必须新增平台 unittest（#52 口径），按 T26 计数钉演化处置并标记——默认不新增。
6. **【人工】AC-14 签署人**：owner 亲自走查签署（confirm≠实现者规则不破）；或由 owner 指定验收人。默认 owner。
7. **基线漂移核对**：本案起草轮实测基于平台仓 HEAD=66285dd（T28 ship 后）；freeze 前若平台仓前进，13 案需按新基线复跑冒烟（operator 对账时确认基线 commit）。
8. 本案歧义一律 refreeze 通道，不口头裁定（#24 合规）。
9. **REQ-8 guide 路径示例真红处置（起草轮实证）**：case-portability-hygiene 抓出平台现存违规——接入指南页（`aidev/web/pages.py:307`）含 Windows 路径示例「C:\Users\\<你>\\.kimi-code\\...」，按 REQ-8 字面（示例不写死 Windows 路径）与 AC-09 严格断言呈红。两条处置请 owner 裁：① 冻结前平台侧小微修订（guide 示例改写为 `%USERPROFILE%` 或 `~` 形态，2 行内，AC-09 转绿）；② AC-09 收窄为「T15 AC-10 同款口径=平台仓/状态仓本机路径不得入分发材料」并 refreeze。起草方建议①（REQ-8 字面从严且修订面极小）；范围闸下本案不改平台代码，已登记 enhancement 待 operator 分拣。
