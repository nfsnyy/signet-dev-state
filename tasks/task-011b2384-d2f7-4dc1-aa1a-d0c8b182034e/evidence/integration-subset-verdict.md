# 集成层影响面关联子集回归结论（2026-12-03，实现后工作副本）

命令：python -X utf8 -m unittest tests.test_core_workflow tests.test_collaboration
 tests.test_global_task_location_boundary tests.test_evidence_project_routing
 tests.test_project tests.test_sync_conflicts tests.test_freeze_submit_gates

结果：Ran 24 tests / FAILED (failures=1)，唯一失败=
 tests.test_core_workflow.CoreWorkflowTests.test_concurrent_claims_are_atomic_and_sync_is_idempotent
（sync 幂等重放 duplicate 断言）。

## 基线对照（定性：既有基线失败，非本任务回归）
- 基线 100b800 净室 worktree（git worktree add --detach tmp/t36-baseline-check HEAD）
  单测复跑：同测同败（Ran 1 test / FAILED，116.6s）。
- 实现后工作副本单测复跑：同败（112.7s）——两态一致，判定=基线既有失败/环境敏感，
  与本任务改动无关（本任务未触 sync 幂等/并发 claim 应用面）。
- 完整跑批日志=同目录 integration-subset-full.log。

## 影响面子集结论
除上述基线既有失败外 23/24 绿——claims/submission/collaboration/全局定位边界/
证据路由/项目注册/sync 冲突/freeze-submit 门全部零回退。
