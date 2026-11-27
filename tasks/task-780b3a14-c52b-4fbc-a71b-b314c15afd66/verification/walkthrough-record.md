# T26 AC-06 人工走查记录（task-780b3a14-c52b-4fbc-a71b-b314c15afd66）

走查人：nfsnyy（用户本人，对话中明确"通过"）；记录：operator；日期：2026-11-27。
被测面：平台仓工作树（HEAD beb3367 + T26 实现 20 改 1 新，未提交）；冻结基线 spec-0c240888 v2。

## ① 抽核 75 案归类与 #54 债务口径一致

- 走查人抽核 tests/ 类属性 layer 与钉扎清单（spec v2 task-draft.md）一致，重点争议案归属：
  - test_git_credential_hygiene → quick（本地替身 HTTP 桩，口径明示不触被测服务）
  - test_clone_maintenance → quick（纯 git 子进程）
  - test_execution → integration（helpers.start_service 起被测服务）
- operator 独立复核：v2 冻结案 case-layer-classification 本机实跑绿——19 个具体 TestCase 类
  逐类显式 layer、34/41/75 与钉扎清单逐文件一致、quick 层零服务信号、integration 层均有
  服务信号、helpers.WorkflowTestCase 无缺省、冻结件钉名模块路径可解析。
- 争议案归属裁定留痕：spec v2 task-draft.md「REQ-1 归类口径」段 + 本记录。

## ② 全量实跑裁定（operator skill §7.10 基线+delta 四条件）

- 本轮 delta：tests/ 打标（+38 行级）+ tests/run.py 新增 + doc/skills 措辞，平台服务代码零改动。
- 既有全量证据：v1 轮 `python -m unittest discover -s tests` 75 案全绿（2654.8s，
  evidence/impl-discover-full.log）；此后平台仓工作树零 delta（git status 21 项逐一致、
  HEAD 仍 beb3367）；v2 相对 v1 仅状态仓冻结案修复，实现面不变。
- 裁定：按默认口径（快速层全绿 + 集成层影响面关联子集）**无需重复全量实跑**——本轮影响面
  即测试基建自身，集成层 41 案已含于 v1 轮 75 绿且树面至今逐一致；快速层 34 案于验收日
  复跑全绿（墙钟 ≤300s 预算内）。走查人认可该裁定。
- stale-service 探针条款：本案六案零服务编排（不触 8000 实例），条款不适用（验收卡
  verify_notes 第 1 条声明）。

## ③ REQ-2 落定措辞与 #54 偿还方向①②一致

- doc/三件套编写规范.md §2.3：四锚在（无差别 / 快速层全绿 + 集成层影响面关联子集 /
  定时/发布/重大核心变更 / 既有测试集跑绿），并衔接 operator §7.10 适用条件。
- skills/aidev-operator/SKILL.md §7.10：末句前向引用（"随 #54 立项后修订三件套编写规范"）
  已消失，落定口径两共享锚在。
- skills/aidev-agent/SKILL.md §6.2：分层条款在（两共享锚 + "除非卡面另有钉名"纪律锚）。
- 防漂移：tests/test_operator_skill.py 与 tests/test_skill.py 的 drift 方法内含
  layering_wording 断言（并入既有方法、未新增测试方法——快速层 34 计数钉守住，
  该落法已经 operator 裁决接受，见 submit 报告 deviations 第 1 条）。
- 走查人核对：措辞与 #54 偿还方向①（unittest 分层落地）②（卡面回归口径成文）一致。

## 结论

AC-06 三项走查全部通过。机测六案由 operator 本机 verify --execute 复跑（结果随
results.json 落账），本记录为人工段证据。
