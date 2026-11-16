# T16 起草 handoff（task-34a4df69-7329-4e15-9e7c-9db27c8ecc5e）

## 进展

三件套 + 12 用例资产 + task-draft.md 全部落 `contract/`（资产全部与 contract.json 同目录——CLI 按
contract 所在目录解析夹具）。一致性自检（平台真门：validate_mapping/validate_operations/
validate_environment_and_cases/validate_interfaces + 集合互洽 + 64 位资产哈希 + py_compile +
零硬编码结构探针）全绿，证据 `evidence/selfcheck_three_piece.py` 输出。

净室冒烟（字面环境：bare 汇仓 + 可弃置克隆 + 临时 HOME + 8124 被测服务，脚本
`evidence/smoke_runner.py` 自建自拆）：目标形态用例起草态全红（红=规格目标），回归护栏
case-public-gates-regression 现行绿。逐条红理由见 `evidence/smoke2.log`（首轮 smoke.log 留档，
其中暴露的两处用例缺陷——GET 探针缺凭据、任务包断言走错通道——已修复，修复记录见 submit 报告偏差段）。

## 交付清单

- contract/acceptance-card.json：AC-01~AC-12，reqs 锚点全命中 REQ-1~5（AC-12 三锚）。
- contract/contract.json：target 型；allowed_env=标准 9 项+三变量；dependency_files=[task-draft.md]；
  interfaces v1（EP-01~15 变更后形态：POST 端点四凭据族矩阵 [200,400]/[401]/[403]；GET 读面精确钉形；
  EVT-01 specification.tamper_detected 五键）；12 机测用例 + assets 全量 64 位哈希。
- contract/mapping.json：一案一行；AC-10 双案（回归 a/b）；AC-12 人工。
- contract/task-draft.md：变更面清单（15 端点×变更点矩阵）+ 设计决策（逻辑 id 形态/摘要校验/sync
  提案上传/投影拉取/#34 并入）+ 范围外声明。
- 用例 12 件：全部目标形态（SIGNET_PLATFORM_REPO env 定位被测代码，零字面量 sys.path 注入）。

## 需要 operator 裁决/执行的事项

1. **freeze 前补写 interface_class**：T16 是接口类任务，但 init_task 不支持该 metadata，账本
   task.md frontmatter 无 interface_class 字段——请像 T12（22edd8b 回填）一样补写 true，否则
   c2.interfaces_missing 门不生效（interfaces 声明仍会携带并被 conformance 校验，但判型信号缺失）。
2. **随 freeze 上传 task-draft.md 资产**：dependency_files 已声明，吞并机制会把变更面清单并入
   账本正文（解决 #30 类占位断链）。
3. **编排账号**：verify 前用 aidev-admin.py 建 t16-orch（口令 t16-orch-pass-123 与用例夹具一致，
   verify_notes 已声明；close 后 disable）。验收字面环境见卡面 verify_notes（8124 被测服务 +
   可弃置克隆 + 8000 空闲）。
4. **AC-12 人工项**：双实例模拟走查（8124 + 异目录客户端全链路）+ 全量回归执行记录。

## 环境残留

- 无。冒烟脚本 finally 收口 8124 服务进程；两轮临时目录在 %TEMP%（aidev-t16-smoke-*），
  已被 TemporaryDirectory 清理（首轮被杀一次的残留目录无害、Windows 自动回收）。
- 开发主状态仓：仅 T16 任务正常事件（claimed 等），无任何编排污染（冒烟全程在可弃置克隆）。

## 下一步

submit 后等 operator 对账 → 裁决上述 4 项 → H1/H2 签署 → freeze（起草侧不 freeze、不宣布完成）。
