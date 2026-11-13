# T13 起草交接

## 进展

- 任务 task-859aeb3b-8da4-4c12-bbc7-80d062a735c5 已经 sigt 验签（valid=true）并权威领取，起草时状态 In Progress、spec_pin=null。
- 工作区 contract/ 交付三件套、task-draft.md、六个新案及 T12 回归脚本；task-draft.md 经 environment.dependency_files 声明。
- 五个新能力案按预期红：task-draft 吞并、无说明存档提示、SIGNET_CASE_TIMEOUT、cases[].timeout_seconds、时长 lint 条款。
- case-current-semantics 当场绿。T12 v2 原九案全部绿；实测 auth 58s、verify-flow 90s、gates 79s，已按 45s 纪律继续 argv 分部，探针全集不变。
- 未 freeze、未改平台仓、未 push、未 commit。

## 等 operator 裁决项（未裁前起草选择仅为提案）

### 裁决 1：吞并事件形态与钉名

- 选项 A：新增事件类型（例如 task.description_merged）。
- 选项 B：扩展既有 specification.frozen / specification.refrozen payload。
- 本草稿选 B，钉为 `task_draft={"path":"task-draft.md","sha256":<正文 SHA-256>}`；无 draft 省略该键。理由：派活卡明确本任务非接口类、无新事件类型，且 freeze/refrozen 已是同一次原子动作的事件载体。
- 请 operator 裁定是否确认 B 及 `task_draft` 键形。若改 A 或改键，卡面、task-draft、case-task-draft-merge 与回归断言须一起 refreeze，实现不得自行改名。

### 裁决 2：per-case 覆盖字段位置与钉名

- 选项 A：`cases[].timeout_seconds`。
- 选项 B：`environment.case_timeout_seconds`（按 case 配置）。
- 本草稿选 A，优先级=`cases[].timeout_seconds` → `SIGNET_CASE_TIMEOUT` → 60；未声明案回落 env/60。
- 请 operator 裁定字段位置与名称。改选 B 或改名会影响 AC-04、case-timeout-per-case、task-draft 和 contract 示例，必须整体 refreeze。

### 裁决 3：45s lint 与可调超时的联动

- 选项 A：固定缺省口径——只在 SIGNET_CASE_TIMEOUT 缺省 60s 下以预估 >45s 强制拆案；提高 env/单案上限不放宽该纪律。
- 选项 B：按有效 cap 动态计算（例如 75%），非默认 env/per-case 下阈值随 cap 改变。
- 本草稿选 A，仅落实需求明确的“env 缺省下 45s”，未自行引入比例公式，也未新增运行期 lint 门。
- 请 operator 裁定是否维持 A；若选 B，须给出明确公式、env 与 per-case 同时存在时的取值顺序，再同步两份规范锚与用例。

## 红理由对账

- case-task-draft-merge：freeze 与两次 refreeze 后，权威正文/工作区正文/task_md 均为「待补充」；specification.frozen/refrozen 的 payload.task_draft 均为 None。dependency_files 冻结资产断言已实际通过。
- case-task-draft-placeholder：占位正文保留与非占位不误报路径通过；任务详情缺「历史任务无说明存档」提示。
- case-timeout-env：缺省 60 路径通过；SIGNET_CASE_TIMEOUT=120 时 subprocess timeout 实际仍为 60。
- case-timeout-per-case：cases[].timeout_seconds=7 实际为 60；未声明案在 env=120 下实际也为 60；cases 判定与证据结构断言通过。
- case-duration-lint：规范缺 SIGNET_CASE_TIMEOUT/60s/45s/拆案/理由/case-interfaces-schema；operator skill 另缺子进程与 argv 锚。
- 完整逐条 failures 见 evidence/new-capability/*.log，submit 报告 deviations 逐项复述。

## 对账要点

1. 三件套互一致：7 条 AC、7 行 mapping；一案一行，一案不多挂。AC-06 挂十四组 T12 分部案，其余每行一案。
2. 资产：contract.assets 覆盖 task-draft.md + 12 个 Python 文件，全部 sha256 对账磁盘；dependency_files 仅 task-draft.md，cases fixtures 仅各自脚本。
3. 非接口类：interfaces=null，不声明端点/表单/事件类型；吞并留痕是既有事件 payload 扩展。
4. 红绿：新五案红为完成定义，current-semantics 与全部 T12 回归绿；证据分别在 evidence/new-capability/、evidence/t12-regression/、evidence/split-regression/。
5. 时长：原九案绿但超时三案未原样入契约；细分后实测 auth-a/auth-b=31/21s、verify 三部=33/30/22s、gates 三部=32/45/8s，全部绿且无分部 >45s，未用调大 timeout 规避。
6. 验证：12 个 Python 文件 py_compile 通过；validate_three_piece + validate_interfaces_presence + validate_traceability 通过；13 个 assets 哈希复算与 copy_contract_assets 冒烟通过（evidence/static-validation.log）。
7. 净室：现行 runner 全 20 案首跑仅 case-verify-flow-main 因 OSError[28] 磁盘写满而意外红，其余 19 案红绿符合预期；磁盘恢复后以同一净室路径单案复跑转绿（evidence/cleanroom-rerun/summary.json）。这不是断言失败或规格豁免，首跑与复跑证据均保留。
8. 下一步：operator 先裁上述三项，再组织 H1/H2 签署；本任务 freeze 时才首次触发吞并，初冻不涉及 veto 门。

## 环境残留与接续

- 无私建服务、端口、编排账号；所有机测均使用 tempfile 临时仓/临时 HOME。
- 私有 HOME 保留于工作区 .home，sigt 与登录令牌未写入交付文档。
- 后台回归进程结束后无自持进程；接续先 status，异常先 log，再读取本文件与 evidence 摘要。
