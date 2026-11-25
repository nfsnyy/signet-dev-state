# T21 逐步实施证据（实现 session 自记）

环境：8124 一次性被测服务（.sandbox/state-repo 可弃置克隆 + 私有 HOME + t18-orch），
SIGNET_PLATFORM_REPO=平台仓工作副本。基线 commit b521de18a725e62a3a5e93c68de881ee08c0dd05。

## 入场基线扫场（claim 后、改动前）
- 9 护栏案全绿：routes 1.7s / imports 1.4s / createapp 2.1s / baseline-count 5.0s(收集75) /
  behavior-smoke 28.6s / cli-smoke 8.7s / boundary 1.4s / diff-scope 1.3s / contract-interfaces（见偏差①修复后绿）
- 3 目标形态案红（规格红）：structure-projects（48 钉名由兼容面自身实现+模块数0）、
  structure-client（34 钉名同）、step-commits（0<4）

## 偏差①（环境，非冻结件改动）：task-draft.md 行尾
- 现象：入场时 case-contract-interfaces 红「资产 hash 不符: task-draft.md」。
- 根因：v1/v2 冻结的 task-draft.md 资产哈希按 CRLF 工作树字节钉扎（dev-state 工作树 CRLF，
  34 资产全部匹配）；但仓内 .gitattributes `* text=auto eol=lf` 使 git blob 为 LF，
  任何新鲜克隆工作树为 LF → 哈希不符。T18/T20 冻结件 pinned==blob==worktree（LF），无此问题。
- 处置：沙箱状态仓内按 dev-state 权威工作树字节复制 v1/v2 task-draft.md（CRLF），
  案转绿。冻结件零改动。对正式 verify 环境的潜在影响见 submit 报告 collaboration_requests。

## S1（commit 0950efc）projects 注册表与生命周期域 → registry.py
- 包化：aidev/projects.py → aidev/projects/{__init__.py, registry.py, _pending.py}
- verify_move：baseline_names=79 moved_byte_identical=79 extra=[]（唯一白名单调整：
  search_task_repo 内 from .domain → from ..domain）
- py_compile OK；import 冒烟 OK；in-proc 轻量函数冒烟 OK
- 针对性回归：test_project + test_evidence_project_routing + test_global_task_location_boundary
  + test_core_workflow = 15 tests OK（310s）
- 9 护栏案全绿（behavior-smoke 23.0s / cli-smoke 8.4s 等）
- diff 范围：D aidev/projects.py + A aidev/projects/{__init__,registry,_pending}.py（允许域内）

## S2（提交号见下）projects 凭据与 askpass 域 → credentials.py
- 首跑发现 _pending import 清单漏 credentials 域名字（git_auth_env 等 + git_credential_metadata），
  behavior-smoke NameError 当场抓获，未带红提交；修生成器后新增 check_imports 静态闸
  （函数级全局引用可解析性）防复发。
- verify_move：79/79 逐字节一致；check_imports OK；py_compile OK
- 9 护栏案全绿（behavior-smoke 13.8s / cli-smoke 7.8s 等）
- case-structure-projects 提前转绿（截止 S4，允许）；client/step-commits 仍规格红
- 针对性回归：test_git_credential_hygiene + test_clone_maintenance + test_evidence_project_routing
  = 16 tests OK（138s）

## S3（commit f7bfa45）projects 克隆与同步域 → clones.py
- ensure_clone/fetch_integrate/_local_and_upstream/_git_template_dir；_pending 剩骨架域
- verify_move 79/79；check_imports OK；py_compile OK
- 针对性回归：test_clone_maintenance + test_global_task_location_boundary
  + test_evidence_project_routing = 15 tests OK（171s）
- 9 护栏案全绿

## S4（commit 2abc2b9）projects 骨架与注册初始化域 → bootstrap.py
- skeleton_tree/register_project/_probe_clone/project_credentials_view；_pending.py 删除
- 生成器 bootstrap import 块漏 git_credential_metadata 被 check_imports 抓获，修后全过
- verify_move 79/79；check_imports OK；py_compile OK
- 针对性回归：test_project + test_git_credential_hygiene = 9 tests OK（93s）
- case-regression-t17 直跑绿；9 护栏案全绿；case-structure-projects 保持绿

## S5（commit 0c1d5ec）client HTTP/配置 + 凭据/SIGT 域 → http.py/credentials.py
- signet_client.py 包化；emit_error/emit_unreachable 置 http.py（输出原语下沉，
  避免 credentials.inspect_handoff→cli 反向边成环——task-draft 允许粒度调整，钉名不变）
- verify_move 46/46；check_imports OK；py_compile OK
- 针对性回归：test_skill + test_operator_skill = 23 tests OK（2s）
- 9 护栏案全绿（cli-smoke 6.4s）

## S6（commit 964e46d）client 投影/任务材料 + local ship → projection.py/legacy_ship.py
- verify_move 46/46；check_imports OK；py_compile OK
- case-regression-builtin 直跑绿；case-cli-smoke 绿；9 护栏案全绿

## S7（commit e87a480）client 请求构造 + parser/分发 → requests.py/cli.py
- _pending.py 删除；六域齐备（http/credentials/projection/legacy_ship/requests/cli）
- verify_move 46/46；check_imports OK；py_compile OK
- 针对性回归：test_skill + test_operator_skill = 23 tests OK
- case-submit-shape-a 直跑绿；9 护栏案全绿
- 三目标形态案全绿：structure-projects / structure-client / step-commits（7 提交 ≥4）

## 最终对照
- 总 diff（b521de1..HEAD）：14 文件全部落在 aidev/projects.py、aidev/projects/**、
  signet_client.py、signet_client/**；入口脚本/tests/web/service/skills 零触碰；无未跟踪文件
- verify_move 终态：projects 79/79、client 46/46 逐字节一致（唯一白名单调整为
  search_task_repo 的 ..domain 层级）
- 兼容面公开名对照：projects 基线 65 公开名零缺失、client 基线 42 公开名零缺失
  （仅新增子模块自身属性）
- 最终 34 案与全量 unittest 结果见 final-34-cases.log / final-unittest.log
