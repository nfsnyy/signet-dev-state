# T41 REQ-4 状态仓 hints.md 簿记提案（待 operator 验收时评审合入 ledger）

> 合入位置：`signet-dev-state/hints.md`。本件是**提案文本**（被 contract.assets 钉值），
> 账本写入由 operator 在 verify/close 时执行——agent 不直改权威账本（AGENTS.md 约束）。

## 计数钉换轨完成

- **计数钉换轨完成（T41，§15 #109 偿还）**：回归守护案的计数口径自本批起为**自证锚**——
  钉本规格自身案集合（案数 + 案体 sha256 集合，声明于 contract.assets/自证锚索引件可机械
  对账）；`python -m tests.run quick --collect-only` 全仓聚合数作等值断言属**禁用反模式**
  （跨规格互斥必然性见 #109）。三处文本互洽：三件套编写规范 §2.5 / operator skill §7.12 /
  agent skill §6.2；历史已 close 任务不回填、随触发换轨。首例吃新范式的契约=T41 自身
  （draft/cases/case-self-anchoring-count 当场绿自证）。

## 旧计数纪律条换轨注记（改 :232 / :249 两条）

- :232「复核计数钉时 25/12=双 CLI 动词集…」句末加：**（换轨注记 T41/#109：动词集与
  tests 方法数是本规格自身集合钉，仍可用；被禁的是全仓 collect 等值钉。）**
- :249「计数钉失效面盘点必须全扫历史冻结案体内嵌钉」句末加：**（换轨注记 T41/#109：
  新范式下不再新增此类钉，本条转为历史件盘点纪律——盘点面仍须含 `specs/*/*/case-*.py`
  内嵌钉，用于评估既有休眠钉随触发换轨的范围。）**

## 换轨后 quick 层常驻面口径

- **quick 层不得再常驻绝对全局钉案**：需要长期守护某规格交付案集合时，写自证锚案
  （钉自身案数 + 案体哈希）；需要历史案体可追溯时用 `tests/_retired_<task>/` 归档目录
  （无 `__init__.py`，不入 discover 收集面）+ 退役注记，而非删除或直接钉全仓计数。
- **整层全绿口径须显式声明范围外红集**：卡面写「quick 全绿」时，若存在归属他任务/
  环境敏感的已知红，必须逐件点名并把红名单写成机检断言（红名单恰好性），
  不容静默扩大处置面或静默遗留（T41 D-1/D-2 教训）。

## 结果层不得锚定出生层（T41/REQ-6，owner 2026-12-08 裁定 D-1 全量入批）

- **结果层（进 git 的测试）不得锚定出生层（workspaces 草稿）**：`tests/` 里运行的
  每一个文件，其全部输入必须是 git 可跟踪面（平台仓自身、状态仓 specs/ 冻结件经
  SIGNET_STATE_REPO 定位、或 tests/ 内自包含副本+同源台账）。锚 `iteration-1/workspaces/…`
  草稿目录=把测试的生死押在一个**被 .git/info/exclude 排除、clean checkout 必缺席**的
  出生层目录上：本机绿、他机红、worktree/verify 沙箱红，且件数随宿主目录状态漂移
  （T41 实证：工作副本 9 件 vs 干净检出 13 件）。**过程层测试随便依赖工作区，但自己也
  只准活在工作区**——draft/cases 的案要进 quick 层复跑时，正确通道是随 freeze 进
  specs/ 冻结面后由 wrapper 锚 specs/（形态 A），或自包含复制进 tests/ + 同源台账
  （形态 B）；绝不允许 wrapper 直瞄 workspaces。
- **定位助手先行**：形态 A 的 wrapper 统一经 `tests/frozen_cases.py:case_dir(spec_id,
  filename)` 定位（最新版优先、逐旧版回退、缺席即 FileNotFoundError 人话报错）；
  禁各 wrapper 自行拼版本号路径（钉具体版本=又一种会漂移的静态锚）。

