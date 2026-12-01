# T33 两态冒烟摘要（起草轮）

基线 HEAD=8bbb587（平台仓工作副本原样）；run2=临时 git worktree（同 HEAD）应用
apply_reference_edits.py（16 对 old→new 唯一匹配 + 1 新建 .gitattributes）录得，
平台仓工作副本全程零改动（git status 仅既有未跟踪 signet-client-v1.0.0.zip）。

## run1 基线态（目标红=债务本体，stage=assert 真红；守护案绿）

| 案 | 结果 | 红/绿理由 | 实测 |
|---|---|---|---|
| case-registry-routing-decoupled | 红（rc=1） | P1 省略 repo→git.not_repository（非引导性错误）；P3 切换活动项目后省略 repo 仍 git.not_repository；P4 省略 repo 建任务 400；P2 注册/P5 弱 200/P6/P7 守护绿 | 10.8s |
| case-sync-rejected-resync | 红（rc=1） | D1 窗口恢复后旧拒绝提案 sync#2=duplicate（accepted=None）；enhancement.recorded 未落账；D3 仍无效提案重 sync=duplicate（非重估拒收）；D2 幂等守护绿 | 36.8s（首跑 76.6s） |
| case-gitattributes-eol | 红（rc=1） | E1 .gitattributes 缺席；E2 无法执行（随 E1 同红，非 fixture） | 0.0s |
| case-startup-docs-anchors | 红（rc=1） | 15 锚：README 中英启动节/CLI 入口节 12 锚 + operator skill「未绑定」+ agent skill「活动项目」+ guide「注册」缺席 | 1.4s |
| case-guard-counts | 绿（rc=0） | 23/12/10/13/34 全钉在场 | 3.6s |
| case-quick-layer-green | 绿（rc=0） | 快速层 34 案整层绿 | 42.6s |

## run2 修后绿态（worktree 应用参考修订，七案全绿）

| 案 | 结果 | 实测 |
|---|---|---|
| case-registry-routing-decoupled | 绿（rc=0） | 46.1s（声明 timeout 120） |
| case-sync-rejected-resync | 绿（rc=0） | 40.4s（声明 timeout 180） |
| case-gitattributes-eol | 绿（rc=0） | 18.2s |
| case-startup-docs-anchors | 绿（rc=0） | 1.2s |
| case-guard-counts | 绿（rc=0） | 4.1s |
| case-quick-layer-green | 绿（rc=0） | 44.3s（声明 timeout 600） |

## 直调冒烟纪律（T9 教训）

每条断言路径至少执行一次：run1 红案逐条红理由即断言路径执行证据（P1/P3/P4、
D1/D3、E1/E2、15 文本锚逐条列出）；run2 绿态证明同一断言路径在修后代码上转绿。
无 stage=fixture 型 verdict 混入（逐案末行 JSON 已核）。
