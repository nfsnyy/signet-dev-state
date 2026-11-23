# T18 实现摘要（multi-project-support REQ-5~REQ-8）

## 变更面（平台仓，T17 基线 d97523f 之上）

新增：
- `aidev/codeflow.py` — 项目代码闭环模块：bare 代码镜像（code-mirrors/<pid>.git）、
  按 task_id 隔离的源/预合并验收 worktree（code-verifications/<task_id>/{source,merge}）、
  submit 六键校验钩子（钉名拒绝码全集）、verify 源 pin 对账 + 精确源副本 + --no-ff 预合并、
  close --ship 服务端单 ref 非强制推送 + 失败恢复对账。全部远端操作显式 repo_kind="code"。

修改：
- `aidev/domain.py` — validate_report 增 allow_code（非内置已钉扎任务接受第六段 code，
  形状不符 → submit.code_required；内置/起草任务严格五段不变）；apply_submit 增
  code_validator 钩子（校验通过后归一化 report["code"] 并钉入 metadata["code_submission"]）。
- `aidev/service.py` — submit_authoritative 与 _synchronize_core（提案/sync 通道）按
  code_task_context 装配 code_validator。
- `aidev/lifecycle.py` — verify_task：reverify 形参（仅 Verified 项目任务可显式重验，
  否则 409 verify.invalid_state；源 pin 对账 → 重建验收副本 → 预合并 → 全部既有门
  之后执行；verification.initial 增 code_verification 完整八字段；净室经
  os.environ SIGNET_CODE_WORKTREE 指向源副本，finally 摘除）。close_task：非内置项目
  ship 走服务端推送（复核 Verified + 源 pin + 验收 merge_commit；main 前进 → 409
  ship.reverification_required；远端失败 → 409 ship.push_failed；代码 push 先于账本，
  账本失败由 commit_paths 回滚本地半态，重试识别远端已有 merge_commit 只补一笔；
  重复 close --ship → 200 idempotent=true；不接受外部 ship_commit/ship_fingerprint）。
  ship_task：非内置项目 → 409 ship.use_close（内置与旧本地仓路径不变）。
- `aidev/web/app.py` — verify 端点解析 reverify（multipart 与 JSON 双形态）。
- `signet_client.py` — operator verify 增 --reverify；close --ship 双通道：显式 --repo
  经服务端注册表判定，非内置项目跳过本机 local_git_ship（零本机 git 副作用），省略
  repo 或内置项目维持本机兼容路径；未知 repo 本机零副作用交由服务端钉名拒绝。

## 关键语义决策（依冻结用例精确口径）

- code_repo_id 恰为任务所属 project_id；submit 时 commit 必须携带所报分支 tip
  （merge-base --is-ancestor tip hash，拒绝 main 祖先/旁支冒充）；verify 时源 commit
  只需为所报分支祖先（分支提交后可继续前进，源 pin 不变）。
- branch 任务分支绑定：恰等于 task/<task_id>，或以 task/<task_id>- 为前缀的变体
  按远端存在性报 branch_not_found（冻结探针口径），其余非本任务分支报
  branch_task_mismatch。
- 拒绝全部零副作用：状态/租约不动、无 task.submitted、无验收事件、无远端写。

## 兼容性

内置项目五段报告、local_git_ship add/commit/push、workspace_fingerprint、T17 项目
能力、未钉扎起草五段流程、门族与 norms 公开面、四端点凭据族行为：全部保持
（18 项现行即绿回归案自证）。
