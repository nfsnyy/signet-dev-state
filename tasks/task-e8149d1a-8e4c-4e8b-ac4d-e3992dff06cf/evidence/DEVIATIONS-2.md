# T17 实现偏差与契约疑问证据（agent-t17 自验记录）

日期：2026-11-18。自验环境：8124 被测服务（临时 HOME 数据目录）+ 可弃置状态仓克隆
（origin 挂 bare 汇仓）+ 净室 allowed_env 逐案直调（与冻结契约 environment 声明一致）。

## 结论速览

22 冻结用例中 **20 案全绿**；2 案各含 **1～2 个机械不可满足探针**（与平台实现无关，
任何符合其余探针的实现都无法令其转绿），证据如下。除这两处外，全部探针绿。

| 用例 | 未转绿探针 | 性质 |
|---|---|---|
| case-bootstrap-clean（AC-13） | `specs/` 应为空、`tasks/` 应为空（2 探针） | git 对象模型限制（证据 A） |
| case-state-conflict（AC-08） | 外部提交应为新 HEAD 祖先（1 探针） | 用例对象库缺对象（证据 B） |

## 证据 A：git 无法「跟踪空目录」⇒ specs//tasks/ 空目录与外部可写互斥

冻结探针要求（case-bootstrap-clean）：

```python
checker.expect(list((work / "specs").iterdir()) == [], "specs/ 应为空")
checker.expect(list((work / "tasks").iterdir()) == [], "tasks/ 应为空")
```

其中 `work` 是**用例自己对项目远端 sink 的 fresh clone**。git 检出新克隆的工作树时
物化空目录的机制只有子模块 gitlink（mode 160000）条目（实验 1～7 矩阵实证）：

- gitlink（可解析 commit）→ clone 物化空目录 ✓，但 `git add -A` 把该路径视为
  子模块内部，**其下任何新文件被忽略**（`git add -A` 后 `git status --porcelain`
  为空、`git commit` 报 nothing to commit）——平台自身的 `tasks/<id>/task.md`
  提交与 case-state-fetch 的**外部 tasks/ 写入**同时被破坏；
- gitlink（悬垂哈希）→ clone 退出码 128（checkout failed），用例 `clone_remote`
  的 `check=True` 直接崩溃；
- 空树条目（040000→空树）/类型错配条目 → 检出时整体跳过，目录不物化；
- 尾空格 NTFS 条目 → clone 退出码 128。

即：**「fresh clone 里 specs//tasks/ 为空目录」与「tasks/ 可被外部 clone 正常提交」
在原生 git 2.40 下不可能同时成立**。platform 取舍：骨架含 `.gitkeep` 占位（业界通行
做法），全部其余探针（顶层恰=骨架全集、requirements/ 恰 getting-started.md、
hints.md 引用 /api/norms 不内嵌规范、单笔提交、外部写入/冲突/推送语义）全绿；
仅「恰好为空」两探针未过。

证据文件：experiments/git-empty-dir-matrix.log（机制矩阵实测输出）。

## 证据 B：case-state-conflict 的 merge-base 在用例克隆中解析不到 head2

冻结探针（case-state-conflict）：

```python
checker.expect(is_ancestor(work, head1, head2), "外部提交应为新 HEAD 祖先（不丢外部提交）")
```

`work` 是用例在 push 外部提交 head1 前克隆的；head2 是**平台在服务端克隆中新造并
push** 的提交对象。`git -C work merge-base --is-ancestor head1 head2` 在 work 的
对象库中解析不到 head2（fatal: Not a valid commit name，exit 128），用例全程未对
work 做 fetch——**任何平台实现都无法让 head2 出现在 work 的对象库里**，该探针对
任意正确实现均为假。实证（experiments/merge-base-missing-object.log）：

```
is_ancestor(unknown head2) rc: 128 fatal: Not a valid commit name 73b84...
after fetch rc: 0            ← 用例缺这一步，平台侧无法替代
```

平台侧的 behind 整合本身正确（服务端克隆 `git log --format=%h %p`：
`8e44118 ff533c2`——head2 的父提交即外部提交 head1；ff-only 整合后外部提交不丢），
同案其余全部探针（behind 整合成功、远端再前进、diverged 拒 sync.diverged_remote、
拒绝零副作用三件套、恢复后写动词恢复、注册表不受影响）全绿。

## 附带环境预警（非实现偏差）

T17 契约 interfaces 声明了 pat.issued/pat.revoked 事件六键/两键 payload，
conformance 阶段对**被验状态仓 events.jsonl 全量历史事件**严格对账。开发主状态仓
（signet-dev-state）现存 9 笔旧形态 pat.issued（5 键）与 9 笔 pat.revoked（1 键）
历史事件（experiments/dev-state-historical-pat-events.log）。若验收可弃置克隆包含
该历史，conformance 将对历史事件报 field_missing——建议验收环境裁剪事件历史或从
干净账本起步（operator 裁定，非本任务范围）。

## 处置请求

以上两处探针按纪律 8 保留证据报 operator 裁决：建议按「冻结用例修订（refreeze
该两案探针：`.gitkeep` 白名单 / 探针前补 fetch）」或「验收人豁免说明」处理；实现侧
不私改冻结件。

---

# v2 复跑轮追加（2026-11-18 20:5x，等 operator 验收后由 owner 签署 v2 触发）

## ★ 两项冻结件缺陷已由 v2 闭合（closed_by_v2）

owner 于 2026-11-18T12:15:17Z 签署 v2 最小修复（contract/version.json 在场）：

1. **证据 A（case-bootstrap-clean）已闭合**：v2 探针改为「specs/ 应仅含 .gitkeep 占位 /
   tasks/ 应仅含 .gitkeep 占位」（白名单方案，即本实现的取舍）。
2. **证据 B（case-state-conflict）已闭合**：v2 探针在 `merge-base --is-ancestor`
   之前补 `git fetch origin main`（对象可达，平台侧本就正确）。

v2 权威复跑（同规格全新可弃置环境 + 最终代码自有 8124 实例，净室 allowed_env）：
**22/22 全绿**，含该两案（evidence/case-bootstrap-clean.log、case-state-conflict.log
均 exit_code=0；汇总 evidence/frozen-cases-summary-v2.json）。

## 仍然开放的环境预警（非实现偏差，operator 裁定项）

- 预警①（开发主状态仓 18 笔历史 pat 事件 vs EVT-05/06 对账）仍旧开放，
  与 v2 无关：建议验收环境裁剪历史或以干净账本起步。
- 预警②（8000 簿记服务 18:44 被重启加载 T17 开发中途快照）仍旧开放，
  建议 operator 以最终代码/ship 版重启 8000。
- 预警③（本轮新观察）：v2 复跑轮开场发现 8124 被一孤儿实例占用（20:24:18 启动、
  父进程已死；探明其绑定可弃置环境+最终代码后已杀掉并以自有实例重跑权威轮）。
  来源不明，提请 operator 留意是否有并行的环境预置动作。
