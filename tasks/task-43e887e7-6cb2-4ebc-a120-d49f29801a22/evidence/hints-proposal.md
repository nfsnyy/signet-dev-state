# t24-impl hints 提案（submit 后由 operator 评审合入状态仓 hints.md）

- codeflow 镜像 fetch 系 refspec 必须带 `+`（fetch_branch/fetch_main/close_push_state）：镜像语义=跟随远端；AC-07「恢复后重试」会 force 回卷远端 main，非 + refspec 被 non-fast-forward 拒绝，ship.push_failed 假阳（T24 实现期实踩，case-ship-failure-no-done 探针 3 抓出）。
- 基线回归起跑后再动 aidev/ 既有文件 = 基线污染（T12 教训复犯）：本次边改边跑导致基线作废，只信改后全量；要么等基线跑完再动手，要么一开始就别跑。
- 历史冻结案钉名面随新任务退役是常态（T21 结构案钉的 read_server_secret 等已被 T22 移除、T22 zip 成员清单被 T24 同步）：评估「保留 vs 删除」时先 grep 后续任务冻结案的函数级 import（本次 legacy_ship.py 因 T23 case-code-repo 函数级消费而保留仓内、仅出 zip）。
- 平台仓有两个 workspaces 根：外层 `辅助开发平台/workspaces/`（现行任务工作区）与 `iteration-1/workspaces/`（T18~T23 历史工作区）——找历史冻结案草稿去后者。
- CLI 本机执行器（local_verify）的净室 env 从 CLI 进程环境按 allowed_env 取值：operator 验收 T24 这类平台任务时，SIGNET_PLATFORM_REPO/STATE_REPO/BASE_URL 三件套必须在 CLI 进程环境里（verify_notes 字面环境），缺 SIGNET_PLATFORM_REPO 时 interfaces 非空的 conformance 阶段 fail-closed。
