# T16 返场：verify 异步接线缺陷修复记录（agent-t16，2026-11-17）

## 缺陷（operator 复现确认）
- `aidev/web/app.py` 的 `verify_endpoint` 为 `async def`，在事件循环中直接同步调用
  阻塞的 `verify_task`（git 提交 + 净室子进程用例经 HTTP 回调同一 8124 服务）。
- 正式 verify --execute 时净室用例自回调全部 TimeoutError
  （证据：workspaces/operator-t16-verify/verify-debug-service/*.log 全超时；
  直接运行器 verify-debug/*.log 13/13 绿 → 环境无问题，确系异步接线）。
- 同类隐患：`sync_endpoint`（T16 本轮改为 async）同样经线程池修正。

## 修复（aidev/web/app.py / aidev/lifecycle.py / aidev/gitrepo.py，语义零变化）
- `verify_endpoint`/`sync_endpoint`：阻塞段（operator_repo 解析 + verify_task /
  synchronize_uploaded，含字段校验）整体包入 `starlette.concurrency.run_in_threadpool`
  执行的闭包，`await` 其结果；上传临时目录生命周期仍由 finally 覆盖整个 await。
- `verify_task` 净室窗口释放生命周期锁：T16 冻结案在净室中经 HTTP 合法触发
  reject/adjudicate/verify 等生命周期动词且须按其语义响应，外层 verify 不得在
  用例执行期间持有全仓生命周期锁——释放跑净室，落账前以 `lifecycle_lock_wait`
  自旋重取并复核任务状态/spec_pin 未被并发改动。
- `commit_paths` 全仓 git 提交串行锁（.aidev-git.lock 自旋）：异步端点经线程池后
  多请求可并发进入各自域锁的提交段，git add/commit 临界区必须全仓串行，否则
  add/commit 交错留下旁路 staged 文件触发 git.staged_changes_present 雪崩
  （本缺陷复现期的 AC-03/07 间歇性失败即此类交错）。
- 校验顺序保持：repo 解析（AC-01/02）→ 字段校验 → 业务调用。未触碰 v2 契约语义与冻结件。

## 复现定性（修复过程中）
- 仅线程池修复时，正式 verify 间歇性 AC-03/AC-07 红：根因为上述 git 提交交错 +
  净室外层持锁与用例生命周期动词互斥；两项加固后连续两轮全新克隆正式 verify
  全绿（见下）。

## 回归测试（tests/test_verify_async_wiring.py，新增）
- `test_verify_execute_keeps_service_responsive`：真实 HTTP CLI 走 verify --execute，
  冻结用例子进程回调 `/api/health`，断言 verify 期间事件循环仍可响应。
- 红态验证：临时还原同步调用后该测试 FAILED（59s，复现缺陷），恢复线程池后 PASS
  （54s）——断言路径真实有效。
- 全量基线：53 tests OK（52+1 只增不减，evidence/unittest-baseline.log 待本轮收尾更新）。

## 正式 verify 确认（8124 自引用 + 可弃置克隆）
- 干净克隆 + 空闲机器重跑 verify --execute：结果见 evidence/verify-execute-response.log
  与 verification 事件（13 机测案全绿 + AC-12 人审占位）。
- 过程中的两次失败均为自验环境操作问题（首次漏配 SIGNET_BASE_URL 服务端 env；
  二次基线并发负载致 60s 超时 + 被杀 run 弄脏克隆索引 git.staged_changes_present），
  与修复无关，已分别固化说明。

## 双跑稳定性确认与 round-2 submit 401 定性（2026-11-17 收尾）
- 双跑 round-1（全新 sink-1/state-1 克隆）：submit 200 → verify --execute 200，
  ok=True，commit ecbd4a15fe9b5cce774063a5149c80c1c2d4ef80，13 机测案全绿
  （state-1 tasks/<id>/verification/ 全量 case-*.log 已固化）。
- 双跑 round-2 submit 401 根因（已实证，非平台缺陷）：双跑脚本在同一 shell 内
  循环，round-1 尾声 `export USERPROFILE=<verifier-home>` 泄漏到 round-2，
  round-2 的 8124 服务端以 verifier-home 为 HOME 启动 → 该目录无 server-secret，
  启动时 ensure_data_dir 重新生成 → 平台签发的 handoff sigt 验签失败 → 401。
  证据：verifier-home/.signet/server-secret 与 users.json mtime=14:38（round-2
  服务启动时刻），r2 服务端日志仅有本次 401 且无任何 login 记录。
  平台行为正确：密钥不同的实例拒绝他实例签发的 sigt 属预期。
- round-3（修复 env 后全新 sink-3/state-3 克隆复跑）：verify ok=True，
  commit 6dabbfbf6fd9cc7b435f2d7187357a03a75a1f13，13 机测案 exit_code 全 0
  （evidence/verify-formal-r3-case-logs/）。修复后累计三轮全新克隆正式 verify
  全绿（5fb72ced / ecbd4a15 / 6dabbfbf），稳定性确认。

