# T34 两态冒烟摘要（起草轮留证）

基线 HEAD=44bc49e（T33 v2 已落地）；run2 录制面=临时 git worktree（HEAD  detached + apply_reference_edits.py 13 对 old→new 唯一匹配断言，7 文件，diff --stat=27+/15-）；平台仓工作副本全程零改动（git status 仅既有未跟踪 signet-client-v1.0.0.zip）。案脚本终版 py_compile 全过。

## run1 基线态（SIGNET_PLATFORM_REPO=平台仓工作副本）

| 案 | rc | 时长 | 结论 |
|---|---|---|---|
| case-allowed-env-dual-os-anchors | 1 | 0.0s | **目标红**：24 静态锚缺席/在场（stage=assert 真红）——双集钉名/tests 双锚/wiring 使用面/troubleshooting 三条/双 skill 环境行/norms 节全缺席，旧措辞全在场；⑦hints addendum 在场守护绿 |
| case-local-verify-env-conditional | 1 | 0.1s | **目标红**：L 分支 USERPROFILE/HOMEDRIVE/HOMEPATH 三变量被基线无条件注入（stage=assert 真红）；W 分支守护绿 |
| case-windows-set-guard | 0 | 3.0s | 绿（现行即绿守护） |
| case-wiring-usage-follows | 0 | 57.2s | 绿（现行即绿守护） |
| case-quick-layer-green | 0 | 71.2s | 绿（快速层 34 案整层，终版案体重录） |

## run2 修后绿态（SIGNET_PLATFORM_REPO=临时 worktree）

| 案 | rc | 时长 | 结论 |
|---|---|---|---|
| case-allowed-env-dual-os-anchors | 0 | 0.0s | 绿（24 锚全转绿） |
| case-local-verify-env-conditional | 0 | 0.2s | 绿（L 分支三变量缺席+HOME/PYTHONPATH/PYTHONUTF8/STATE 摘除全过；W 分支零回退） |
| case-windows-set-guard | 0 | 4.2s | 绿 |
| case-wiring-usage-follows | 0 | 85.9s | 绿（使用面随行后 T16 全链路零回退） |
| case-quick-layer-green | 0 | 75.0s | 绿（双集锚断言对改写后 SKILL 文本转绿；终版案体重录） |

## 抖动披露（task-draft 偏差-8）

run2 快速层首跑（旧版案体）verdict ok:false（count=34）一次——unittest TextTestRunner 失败明细走 stderr，旧案体只扫 stdout 致明细未捕获、当次原因未定；案体修诊断面（stdout+stderr 双流扫描）后：同 worktree 直跑 2 轮 + 三连探针 + 终版案体重录 run1/run2 = **5/5 全绿**。按一次性抖动披露；verify 若复现，终版案体将捕获 FAIL/ERROR 明细行。

## 案体自身缺陷修复留痕（§2.4 stage 纪律实证）

1. case-local-verify-env-conditional 首跑 fixture 红：patch.dict(clear=True) 窗口内取 SIGNET_PLATFORM_REPO 致 KeyError——窗口外取值修复，复跑呈真红（L 分支断言）。
2. 同案二跑 fixture 红：全局 mock os.name=posix 致 pathlib 实例化 PosixPath NotImplementedError——改 lv 命名空间委托对象手法（os/sys 引用替换、全局零污染）修复。
3. case-quick-layer-green 诊断面：失败明细扫描 stdout→stdout+stderr 双流（run2 首跑红明细未捕获教训）。

逐案日志：evidence/case-smoke-run{1,2}-*.log（终版案体重录口径）。
