---
{
  "created_at": "2026-11-12T01:01:17.941Z",
  "lease": {
    "claimed_at": "2026-11-13T01:17:10.372Z",
    "claimed_by": "nfsnyy",
    "expires_at": "2026-11-14T01:17:10.372Z",
    "proposal_id": null
  },
  "owner": "nfsnyy",
  "requirement": "evidence-store",
  "spec_id": "spec-f2a23418-910e-4975-b3ea-31afdf1ffae8",
  "spec_pin": {
    "acceptance_card": {
      "sha256": "164f934d62873173a03bfaf97593368e8ea8f4a44abc55c57635af951f010cfc",
      "version": "2"
    },
    "contract": {
      "sha256": "90d7cb82e7de2475fa8f8404568f533905a4ac7fb7c4ca385d77f11ee7c97d10",
      "version": "2"
    },
    "mapping": {
      "sha256": "abc7a9d1bedbb8fc98585411e9e1cb2012dc4842eba22d1e99450c533b892f4c",
      "version": "2"
    },
    "spec_id": "spec-f2a23418-910e-4975-b3ea-31afdf1ffae8"
  },
  "state": "In Progress",
  "task_id": "task-b4b10a73-f2e5-4d79-8773-3743ef18ed10",
  "title": "T11 evidence-store：submit 证据入库 / 下载端点 / 时间线仓内路径渲染 / 防膨胀护栏",
  "updated_at": "2026-11-13T01:17:10.372Z",
  "void_reason": null
}
---

# T11 evidence-store：submit 证据入库 / 下载端点 / 时间线仓内路径渲染 / 防膨胀护栏

## 背景

走查反馈（nfsnyy，2026-11-11，T8 AC-05 走查）："事件时间线里面的证据里面出现了本地全路径。证据不应该在 repo 里面，或者可以通过平台拉取到吗？本地路径的证据有什么用？"——核实平台代码（`service.submit_authoritative` / `domain.apply_submit`）：submit 时证据字节经 HTTP 上传后仅取 `{path, sha256}` 记入账本，`evidence_manifest`（service.py）落的是提交 agent 本机绝对路径，内容不进状态仓（提交 commit 只含 task.md + events.jsonl）。证据内容因此只存在于提交 agent 的本地工作区，账本路径对其他人（他机/未来复盘/纠纷仲裁）是拿不到内容的死引用；sha256 无可比对对象，审计链断裂。对照：verify 的机器证据已落 `tasks/{id}/verification/`（`materialize_machine_evidence`，机制现成未复用）。

## 目标

提交证据内容随 submit 持久化到状态仓，报告/时间线/详情一律渲染仓内相对路径；任何持凭据者可通过平台拉取证据内容，离线克隆者可直读仓内文件；审计链（提交声明 → 内容寻址 → 哈希可复核）闭环。

## 谁触发

- **提交侧**：agent 经提案通道（CLI `submit` 落 outbox 提案 → operator `sync` 应用落账）或 sigt 直回流通道（工作区 `submit` 服务端直回流）提交实现时，触发证据字节入库。
- **读取侧**：任何持凭据者——登录用户令牌可读任意任务证据；本任务 sigt 持有者经下载端点拉取；人经任务详情页/时间线页浏览渲染。
- **配置侧**：operator 调整防膨胀上限值（contract environment 声明，refreeze 留痕可审计）。

## 怎么发生

1. **入库**（REQ-1）：submit 两条通道在落账的同一 git commit 内，把每份证据字节写入 `tasks/{task_id}/evidence/`（原文件名落盘；同任务内重名自动加短后缀，多份内容各自保留）；`task.submitted` 事件 payload 的证据清单（即提交报告的证据引用）一律改为仓内相对路径 `tasks/{task_id}/evidence/<name>` + sha256，且与落盘文件内容哈希一致。
2. **下载**（REQ-2）：新增 `GET /api/tasks/{task_id}/evidence/{name}`——授权为登录用户令牌可读、sigt 限定本任务（他任务 sigt 403）、未登录 401；复用资产端点（`/api/tasks/{id}/assets/{name}`）的穿越防护（拒绝绝对路径、`..`、目录逃逸）与媒体类型处理；证据名不在本任务清单 404。
3. **渲染**（REQ-3）：时间线/详情证据行一律渲染仓内相对路径——basename + sha256 短码 + 悬停完整仓内相对路径；新提交证据不得出现提交者本地工作区绝对路径；历史遗留的本地绝对路径引用渲染时标注"外部引用（未入库）"。
4. **护栏**（REQ-4）：单证据默认上限 1MB（超出拒绝并提示裁剪）、单任务证据总量默认上限 10MB；超限拒绝零副作用（不入库/不落事件/状态不变）；上限值入 contract environment 声明，调整经 refreeze 留痕。
5. **不追溯**（REQ-5）：T0–T8 既有任务的证据引用维持现状（事件 payload 不改写、不补建文件），渲染按第 3 条兜底标注；本需求自落地后的新提交起生效。

## 边界（本期不做）

- 不做证据内容的全文检索/索引（读路径=清单 + 单文件下载足够）。
- 不做证据去重/内容寻址存储（git 本身按内容寻址，重复文件名后缀即可）。
- 不动 verify 机器证据的既有落盘位置（`verification/` 保持，下载端点同一机制可复用）。

## 判据条目

- REQ-1：submit（提案通道与 sigt 直回流通道一致）将每份证据字节写入 `tasks/{task_id}/evidence/`（原文件名落盘；重名加短后缀），同一提交进同一 git commit；事件 payload 与报告中的证据引用一律为仓内相对路径（`tasks/{task_id}/evidence/<name>`）+ sha256。
- REQ-2：下载端点——`GET /api/tasks/{task_id}/evidence/{name}`（授权：/sigt 限定本任务；用户令牌可读），复用资产端点的穿越防护与媒体类型处理；证据名不在清单内 404。
- REQ-3：时间线/详情渲染——证据一律渲染仓内相对路径（basename + 短码 + 悬停全路径），不再出现提交者本地工作区绝对路径；历史遗留的本地绝对路径引用渲染时标注"外部引用（未入库）"。
- REQ-4：防膨胀护栏——单证据大小上限（默认 1MB，超出拒绝并提示裁剪）与单任务证据总量上限（默认 10MB）；上限值入 contract environment 或平台配置，可审计调整。
- REQ-5：历史任务不追溯（T0–T8 的既有证据引用维持现状，渲染按 REQ-3 兜底标注）；本需求自落地后的新提交起生效。
