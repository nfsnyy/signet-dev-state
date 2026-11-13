---
{
  "created_at": "2026-11-13T06:49:54.441Z",
  "lease": {
    "claimed_at": "2026-11-13T08:13:01.016Z",
    "claimed_by": "nfsnyy",
    "expires_at": "2026-11-14T08:13:01.016Z",
    "proposal_id": "proposal-095e3a15-4597-422d-859a-7278da98a2db"
  },
  "owner": "nfsnyy",
  "req_items": [
    "REQ-1",
    "REQ-2",
    "REQ-3"
  ],
  "requirement": "verify-hygiene",
  "spec_id": "spec-fcdddcd3-7523-49e1-8a09-cc8df331489d",
  "spec_pin": {
    "acceptance_card": {
      "sha256": "81ea6637094f0fc844cc81342f8eea7c4a5f31edfe7d843ef49695af5e45e0e5",
      "version": "1"
    },
    "contract": {
      "sha256": "4f3a9a539d61b33dc27e6d7157c204db173eef59dd0cc10603dd120c778fa7cf",
      "version": "1"
    },
    "mapping": {
      "sha256": "2db642fbf88ce8c6b15b4c015d7b7653ccd4f5158abdd3babff102865a3047b6",
      "version": "1"
    },
    "spec_id": "spec-fcdddcd3-7523-49e1-8a09-cc8df331489d"
  },
  "state": "In Progress",
  "task_id": "task-859aeb3b-8da4-4c12-bbc7-80d062a735c5",
  "title": "T13 验收环境卫生：任务说明吞并回填 + verify 用例时长治理（#30①/#41）",
  "updated_at": "2026-11-13T08:13:01.016Z"
}
---
# T13 验收环境卫生：任务说明吞并回填 + verify 用例时长治理

## 背景

设计稿 §15 #30（含附记二）记录：init-task 写入的「待补充」占位贯穿 freeze/refreeze 至终态，contract/task-draft.md 没有自动进入权威 task.md，T9–T12 连续依靠人工回填。#41 记录：runner 每案 60 秒硬顶令 T12 schema 案净室 60.6 秒超时，最终拆成四部。T13 同时消除这两条反复出现的验收摩擦，并保留 T12 已落地的契约机检能力。

## 目标

freeze/refreeze 自动把 task-draft.md 吞并进任务正文、留下可审计事件负载并同步任务包；无 draft 的历史任务保留占位和 annex 口径。verify 每案超时支持 SIGNET_CASE_TIMEOUT 与 cases[].timeout_seconds，缺省仍为 60 秒。起草规范以缺省环境下 45 秒为拆案阈值，避免再次贴线被动拆分。

## 谁触发

- operator 执行 freeze/refreeze 时触发任务说明吞并；起草会话不增加任何新动作。
- verify 执行冻结 cases 时，runner 为每案解析有效超时；服务进程环境提供 SIGNET_CASE_TIMEOUT，单案契约提供 cases[].timeout_seconds。
- 人与 agent 起草三件套、operator 派活与对账时执行时长 lint；任务详情页仅在既有占位正文分支显示存档提示。

## 怎么发生

1. **吞并与留痕（REQ-1）**：task-draft.md 必须列入 environment.dependency_files 并在 assets 钉 SHA-256，确保 copy_contract_assets 把它带入冻结目录。freeze/refreeze 以其全文替换权威 task.md 正文，同步工作区 task.md 与 build_task_package.task_md。既有 specification.frozen/refrozen payload 增加 task_draft={path:'task-draft.md',sha256:<正文 SHA-256>}，不新增事件类型。重复同内容只替换、不追加；无 draft 时省略 task_draft。
2. **历史占位（REQ-1）**：无 task-draft.md 的任务保持原正文；占位正文在任务详情页显示「历史任务无说明存档」，已有正文或 annex 回填不显示。annex 机制不删除、不改写。
3. **超时可调（REQ-2）**：每案有效超时优先取 cases[].timeout_seconds，其次取 runner 进程环境 SIGNET_CASE_TIMEOUT，最后缺省 60。run_clean_command 把有效值传给 subprocess.run(timeout=...)，其余 cases 判定和证据结构不变。
4. **时长 lint（REQ-3）**：三件套编写规范与 operator skill 增补同一半条——按探针数/子进程调用逐案估算净室时长，SIGNET_CASE_TIMEOUT 缺省 60s 下预估 >45s 必须拆案并写理由；提高 env 或单案上限不取消这一缺省口径。T12 case-interfaces-schema 以 argv 分 core/auth/shape/conflict 四部为固定示例，不新增运行期 lint 门。
5. **红绿交付**：五个新能力案在起草期红并抄录红理由；T12 v2 原九案和 case-current-semantics 当场绿。原九案实测后，auth 58s、verify-flow 90s、gates 79s 超过 45s，继续按 argv 分部且探针全集不变；本契约以十四组 T12 分部案承载原九组能力。逐案净室估值如下，均不超过 45s；schema 四部沿用 #41 的拆分理由（单案 23 探针实测 60.6s，拆后留超时余量且定位更快）。

| case_id | 净室预估 | 分部/理由 |
|---|---:|---|
| case-task-draft-merge | 35s | 三次冻结链，覆盖 freeze/refreeze/事件/任务包/幂等；<45s 不拆 |
| case-task-draft-placeholder | 20s | 无 draft 与页面分支；<45s 不拆 |
| case-timeout-env | 5s | mock 截获真实 subprocess 参数；<45s 不拆 |
| case-timeout-per-case | 5s | 两案共享一次 execute_contract_cases；<45s 不拆 |
| case-duration-lint | 5s | 两文件静态锚；<45s 不拆 |
| case-current-semantics | 35s | freeze/refreeze/runner 护栏；<45s 不拆 |
| case-interfaces-schema-auth-a | 30s | 原 auth 实测 58s，再拆授权矩阵 3 探针 |
| case-interfaces-schema-auth-b | 30s | 原 auth 实测 58s，再拆响应形态 3 探针 |
| case-interfaces-schema-shape | 40s | T12 argv shape 部，6 探针；实测 39s |
| case-interfaces-schema-conflict | 30s | T12 argv conflict 部，5 探针；实测 27s |
| case-interfaces-schema | 35s | T12 argv core 部，6 探针；实测 32s |
| case-conformance-diff | 10s | in-proc stub；实测 6s，不拆 |
| case-freeze-gate | 35s | 四次冻结与静态锚；实测 32s，不拆 |
| case-t9-form-pinning | 45s | stub + 真实 verify wiring；实测 40s，不拆；超出须再拆 |
| case-verify-flow-main | 35s | 原案实测 90s，拆主流程一部 |
| case-verify-flow-self-review | 35s | 原案实测 90s，拆 self_review 双探针 |
| case-verify-flow-manual | 35s | 原案实测 90s，拆人审落证探针 |
| case-gates-c1-c2 | 35s | 原案实测 79s，拆 c1/c2 五探针 |
| case-gates-c3-c4 | 40s | 原案实测 79s，拆 c3/c4 六探针 |
| case-gates-c6 | 10s | 原案实测 79s，拆 c6 单探针 |

## 边界（本期不做）

- 不动 veto 门（#40 另案），不改 runner 其余语义与 cases 判定口径。
- 不做页面在线编辑，不删除 annex 附页机制，不追溯制造 T0–T8 的 draft 资产。
- 不新增端点、表单或事件类型；interface_class 缺省 false，interfaces=null。
- 不把时长 lint 变成 freeze/verify 新门禁，不规定无效超时值的新错误码。
- SIGNET_CASE_TIMEOUT 非缺省值是否按比例调整 45s lint 阈值不在起草侧扩义；当前条款只钉缺省 60s 下的固定 45s 纪律。

## 判据条目

- REQ-1：任务说明吞并：freeze/refreeze 把 contract/task-draft.md 内容写进权威 task.md 正文（覆盖占位"待补充"；吞并动作落事件留痕；任务包投影随之携带正文）。无 task-draft.md 资产的任务保留占位、页面渲染"无说明存档"提示（T0–T8 历史任务口径沿用 #30）。幂等：重复冻结同一版本内容不产生重复追加。
- REQ-2：verify 运行器超时可调：每案超时上限 env 化（SIGNET_CASE_TIMEOUT，缺省 60 保持既有回归），契约可声明单案覆盖（environment 或 case 级字段，缺省回落 env/60）。
- REQ-3：起草期时长 lint：三件套编写规范 + operator skill 增补半条——按探针数/子进程调用估算案时长，预估超 45s（env 缺省下）应主动拆案并写明拆分理由；附 T12 schema 案拆四部为示例。
