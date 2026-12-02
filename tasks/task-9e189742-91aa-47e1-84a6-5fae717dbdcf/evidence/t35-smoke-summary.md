# T35 两态冒烟记录（起草轮，2026-12-02）

基线 HEAD=9c5dce9（平台仓工作副本原样）；run2=临时 git worktree（`git worktree add --detach`）应用 apply_reference_edits.py（9 对 old→new 唯一匹配断言全过）录得；平台仓工作副本全程零改动（git status 仅既有未跟踪 zip，证据 run2-platform-repo-git-status.log）。worktree 用后已 remove。

## run1 基线态（SIGNET_PLATFORM_REPO=平台仓工作副本）

| 案 | verdict | stage | 时长 | 红/绿理由 |
|---|---|---|---|---|
| case-askpass-exec-bit | ok:false | assert | 0.8s | 目标红：P1 chmod 序列=[0o600]（十进制 384）、P2 零 chmod 调用——#89 两病灶在场 |
| case-register-existing-ledger | ok:false | assert | 20.4s | 目标红：F1 应拒未拒（注册异账本仓成功）+毁账实证（远端 main cb4045a8→6226fab1、events.jsonl 3→1 行、project.json 身份改写）+注册表/克隆残留；F2/F3 绿（F3 本轮呈回填变体，偏差-7） |
| case-os-port-audit-anchors | ok:false | assert | 0.2s | 目标红：P1 normalize POSIX 语义 2 断言（lower 判等+反斜杠转换）；A1~A5/P2 绿 |
| case-regression-guard | ok:true | assert | 3.7s | 现行即绿守护 |
| case-quick-layer-green | ok:true | assert | 49.3s | 现行即绿守护（count=34） |

## run2 修后绿态（SIGNET_PLATFORM_REPO=worktree）

| 案 | verdict | stage | 时长 |
|---|---|---|---|
| case-askpass-exec-bit | ok:true | assert | 0.9s |
| case-register-existing-ledger | ok:true | assert | 17.9s |
| case-os-port-audit-anchors | ok:true | assert | 0.9s |
| case-regression-guard | ok:true | assert | 4.4s |
| case-quick-layer-green | ok:true | assert | 47.9s |

## 偏差-8 披露（两态冒烟有效性实证）

run2 首跑 case-register-existing-ledger F1 全组红（与基线同形）——参考修订首版 #90① 账本闸读探测克隆**工作树** project.json，而探测克隆为 --no-checkout（工作树未填充），闸恒不触发。修正=闸读 git 树 `HEAD:project.json`（apply_reference_edits.py ③ 已更新，worktree 重建重应用）后复跑 5/5 绿。上表 run2 为修正后录制；首跑红日志未单独留存（被复跑覆盖），缺陷机理与修正落点录此。

## 环境面注记

- Windows 瞬时锁（WinError 5）：run1/run2 注册探针经 register_with_retry 环境容忍（task-draft 偏差-3），未影响 verdict 口径。
- 全程 PYTHONIOENCODING=utf-8（控制台 GBK 防乱码）；案脚本末行 verdict 均 JSON 可解析、ok:true 带 stage=assert、无 stage=fixture 型假绿。
