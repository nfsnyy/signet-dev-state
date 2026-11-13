# T13 起草交付证据摘要

## 交付面

- 三件套：acceptance-card.json（7 AC）、contract.json（20 cases、13 assets）、mapping.json（7 rows）。
- 六节 task-draft.md 已列入 environment.dependency_files；interfaces=null，无新端点/表单/事件类型。
- 新案：吞并、占位提示、env 超时、per-case 覆盖、lint 条款共 5 案预期红；case-current-semantics 为现行护栏。
- 回归：T12 v2 原九案全量直跑绿；为 45s 纪律将 auth/verify-flow/gates 继续 argv 分部，契约内 14 组 T12 案探针全集不变。

## 静态与资产校验

`python -m py_compile contract/*.py`：12 文件通过。

三件套实跑校验结果：

```json
{"ok": true, "py_compile": 12, "criteria": 7, "cases": 20, "mapping_rows": 7, "assets": 13, "copied_assets": 13, "traceability": "REQ-1~3 confirmed"}
```

validate_three_piece、validate_interfaces_presence、validate_traceability 均通过；assets 全部 sha256 对账磁盘，copy_contract_assets 将 13/13 资产带入临时冻结目录。详见 static-validation.log。

## 新能力红与现行护栏绿（直跑）

| case | 结果 | 时长 |
|---|---|---:|
| case-task-draft-merge | 预期红 rc=1 | 30s |
| case-task-draft-placeholder | 预期红 rc=1 | 17s |
| case-timeout-env | 预期红 rc=1 | 5s |
| case-timeout-per-case | 预期红 rc=1 | 4s |
| case-duration-lint | 预期红 rc=1 | 3s |
| case-current-semantics | 绿 rc=0 | 30s |

完整逐条红理由在 new-capability/*.log 与 submit-report.json deviations。

## T12 原九案回归（直跑）

| case | rc | 时长 |
|---|---:|---:|
| case-interfaces-schema-auth | 0 | 58s |
| case-interfaces-schema-shape | 0 | 39s |
| case-interfaces-schema-conflict | 0 | 27s |
| case-interfaces-schema | 0 | 32s |
| case-conformance-diff | 0 | 6s |
| case-freeze-gate | 0 | 32s |
| case-t9-form-pinning | 0 | 40s |
| case-verify-flow-unchanged | 0 | 90s |
| case-gates-regression | 0 | 79s |

原案虽全绿，但 auth/verify-flow/gates 超过 45s，未原样写入契约。

## 超时分部回归（直跑）

| case | rc | 时长 |
|---|---:|---:|
| case-interfaces-schema-auth-a | 0 | 31s |
| case-interfaces-schema-auth-b | 0 | 21s |
| case-verify-flow-main | 0 | 33s |
| case-verify-flow-self-review | 0 | 30s |
| case-verify-flow-manual | 0 | 22s |
| case-gates-c1-c2 | 0 | 32s |
| case-gates-c3-c4 | 0 | 45s |
| case-gates-c6 | 0 | 8s |

分部后无 >45s 案；未通过调大 SIGNET_CASE_TIMEOUT 规避拆案。

## 现行 runner 净室对账

全 20 案首跑：5 个新能力案均为预期红，14 个回归案绿，case-current-semantics 绿；唯一意外项 case-verify-flow-main 在写临时工作区时抛 `OSError: [Errno 28] No space left on device`，非断言失败。首跑 summary 与该案日志均保留。

磁盘恢复后以同一 execute_contract_cases 净室路径单案复跑：

```json
{"case_id": "case-verify-flow-main", "expected": "green", "actual": "green", "exit_code": 0, "first_run_error": "OSError: [Errno 28] No space left on device"}
```

因此全部回归案均有当场绿证据，全部新能力案均有预期红证据。

## 清洁度

- 平台仓 git status 干净；状态仓仅见入场前已有的三个 specs/**/__pycache__，本轮未新增或清理用户既有文件。
- 工作区无 __pycache__；未 freeze、未 push、未 commit 平台仓。
- 无私建服务/端口/编排账号；后台用例进程均已结束；私有 HOME 保留。
