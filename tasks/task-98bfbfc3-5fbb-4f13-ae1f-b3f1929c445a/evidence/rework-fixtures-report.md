# T38 返场报告：契约 fixtures 接线修正（refreeze v2 前置，待 operator refreeze）

修正对象 = refreeze 源 `workspaces/t38-init/draft/contract.json`（t38-impl/contract/ 为 v1 冻结钉扎副本，一字未动）。未调任何服务端写动词，未 submit / 未 freeze。

## 修正 diff（仅 4 行 fixtures 接线，其余键零改动）

| case_id | 修正前 | 修正后 |
|---|---|---|
| case-full-endpoints-freeze | ["t38_freeze_probe.py"] | ["case-full-endpoints-freeze.py", "t38_freeze_probe.py"] |
| case-type-as-list | ["t38_freeze_probe.py"] | ["case-type-as-list.py", "t38_freeze_probe.py"] |
| case-interfaces-keys | ["t38_freeze_probe.py"] | ["case-interfaces-keys.py", "t38_freeze_probe.py"] |
| case-c2-regression-guard | ["t38_freeze_probe.py"] | ["case-c2-regression-guard.py", "t38_freeze_probe.py"] |

- 用例 .py 零改动：修正后 assets 段与 v1 逐字节一致（程序比对 `assets identical: True`），5 件哈希均与冻结钉值相符。
- contract.json 非 cases 键零改动（程序比对 `non-cases keys changed: none`）；cases 内除 fixtures 外各字段零改动。

## 收集清单核对（直调 signet_client.projection.contract_assets 模拟 freeze 上传面）

收集 5/5 全、逐件 pin-match、无「声明未收集」项：

```
case-full-endpoints-freeze.py  21daaaaf3e23  pin-match
t38_freeze_probe.py            ae05488aa706  pin-match
case-type-as-list.py           b92ed3e245b5  pin-match
case-interfaces-keys.py        ae5671846d5f  pin-match
case-c2-regression-guard.py    1ac522659c65  pin-match
RESULT: OK 5/5
```

对照修正前（v1 冻结面）只收集 t38_freeze_probe.py 1 件——与 verify 发现的冻结目录缺口吻合，根因确认=fixtures 未引用用例自身。

## dependency_files 核对结论（按 T36 范式，存疑点报 operator 裁定）

T36（spec-84e0ad77 v1/v2）dependency_files=['task-draft.md']，task-draft.md 随冻入 spec 目录并触发 merged_task_draft 吞并 task.md 正文。本次**未**随修列入，理由：① 返场指令范围=「只补 fixtures 接线」，加 dependency_files 需同步在 assets 增钉 task-draft.md 哈希（c3.asset_hash_missing 门），超出接线面；② 会改变 refreeze v2 的 task.md 正文吞并行为（v1 未吞并，任务说明现为占位「待补充」）。若 operator/owner 要在 v2 一并对齐 T36 范式（补 task-draft.md 入 dependency_files+assets），请示下，改动同样是本地两行。

## 状态

- 平台仓 aidev/specs.py 实现改动保持原样（+11/-2，未 commit 未 push）。
- 等 operator refreeze v2。
