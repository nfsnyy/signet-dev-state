---

{
  "created_at": "2026-11-12T01:01:10.134Z",
  "lease": null,
  "owner": "nfsnyy",
  "requirement": "requirement-management",
  "spec_id": "spec-1d3c3bba-ea18-4eb2-8c74-4052e02e4e06",
  "spec_pin": {
    "acceptance_card": {
      "sha256": "4b7be86caa9724ef31ce8439cff690ffa23cea8a19713d64b567a2f36e612c8d",
      "version": "2"
    },
    "contract": {
      "sha256": "bfe26b59bace87f2791e9603804892828915aa8ee88c31fde99a56719c588c2f",
      "version": "2"
    },
    "mapping": {
      "sha256": "7e2f7c1f214798db42bea5b6c6690a4c4de3fe871d25915f64552359a460a5c6",
      "version": "2"
    },
    "spec_id": "spec-1d3c3bba-ea18-4eb2-8c74-4052e02e4e06"
  },
  "state": "Implemented",
  "task_id": "task-175ebb9b-8f9c-4e65-b06f-5f33ebc19eeb",
  "title": "T10 需求页切片二：REQ-3 条目反查 / REQ-4 进度收口 / REQ-5 来源留痕 + #7 三列表合一 + #28 读面缓存",
  "updated_at": "2026-11-12T07:56:08.528Z",
  "void_reason": null
}
---

# T10 需求页切片二：REQ-3 条目反查 / REQ-4 进度收口 / REQ-5 来源留痕 + #7 三列表合一 + #28 读面缓存

## 背景

需求管理闭环（requirement-management）T9 切片一已交付 REQ-1（settings/PAT 签发 + 起草三动词）/ REQ-2（confirm 逐条打勾 + 条目状态推导）/ REQ-6（派生闸门 + freeze AC↔条目追溯对账）。走查与设计稿（v0.9.4）遗留五笔：条目与任务的关联只能正查（任务→需求）不能反查（条目→任务/AC）；进度仍是任务数口径，条目覆盖率与收口确认未落地；需求来源无字段无渲染；需求详情页同一实体三副面孔（判据条目/条目状态推导/逐条确认，#7 复发症）；需求读面进程内缓存致人直改仓后不重启看不到新状态（#28 hints-review 实发）。

## 目标

条目可反查承载任务与验收卡 AC 对应关系；进度口径=条目覆盖率，收口=全部条目 Done + 人确认落事件；每条需求留痕来源，backlog 归并/立项落事件并可跳转需求条目；详情页条目区三列表合一为单表；读面直改仓即见（mtime 失效校验）。

## 范围

- REQ-3：init-task 记录 req_item 引用（metadata.req_items，会话路径校验命中已确认需求现存条目）；条目区反查承载任务及钉扎验收卡 AC↔条目对应（metadata.req_items 与卡 reqs 锚点两来源并集）。
- REQ-4：进度=已覆盖条目数/条目总数（条目已覆盖=承载任务非空且全部非 Void 承载任务 Done）；收口动作 closeout（只认本人交互登录）：全条目覆盖时 status→closed、落 requirement.closed 事件；closed 视同未确认（派生/freeze 均拒绝）。
- REQ-5：来源字段 source（枚举：走查反馈 / backlog 归并 / 讨论沉淀 / 外部输入；create/update 可写、确认后锁定）+ 列表/详情渲染；backlog「归并/立项」动作（POST /api/requirements/{id}/backlog-merge，本人会话）落 requirement.merged 事件并可跳转需求条目（行锚点 id="entry-{REQ-x}"）。
- #7：详情页条目区合一为单表「编号 | 内容 | 状态 | 操作」（submitted 态操作列可勾选确认，其余态只读）。
- #28：requirements 读面（列表/详情/进度）不得陈旧——人直改仓后同进程下一次读立即反映；若引入进程内缓存，读前 mtime（或等价版本号）校验失效。

## 不做

- REQ-1 / REQ-2 / REQ-6 的已有行为不变（T9 交付，回归面入用例）。
- 不做条目间依赖（DAG）、需求版本历史（修订走 git 留痕）。
- archive 动词不在本任务（动作集五动词中未做项）。
- 凭证模型不变量（负约束）：收口确认与 backlog 归并只认本人交互登录，PAT/sig 一律 403；会话级 agent 无任何账号；人的登录密码永不出人的手。

## 参考

- 需求：signet-dev-state/requirements/requirement-management/requirement.md（判据条目 REQ-3/4/5 + 边界节凭证模型不变量）。
- 设计稿：doc/迭代3-平台产品化设计.md 条目 7（三列表合一，v0.9.4 用户走查裁定）与条目 28（读面缓存，hints-review 实发）。
- 教材：specs/ 冻结件（T9 req-loop 三件套 t9-req-loop-card/contract/mapping 为最近同族样例）；三件套编写规范 doc/三件套编写规范.md。
- 既有机制：freeze C6 追溯对账（aidev/specs.py validate_traceability）、confirm 双通道（aidev/service.py confirm_requirement）、条目状态推导（aidev/web/pages.py _entry_derived_status）。
