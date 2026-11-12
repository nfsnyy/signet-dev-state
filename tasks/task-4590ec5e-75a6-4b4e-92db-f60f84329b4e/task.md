---

{
  "created_at": "2026-11-11T06:27:20.629Z",
  "lease": null,
  "owner": "nfsnyy",
  "requirement": "requirement-management",
  "spec_id": "spec-3f4a77a8-e5af-403a-9d39-3432f7745d07",
  "spec_pin": {
    "acceptance_card": {
      "sha256": "f75e5a2df682793bd88c94576c289d8db987d4b996f25ec0a333b9ee6554e886",
      "version": "3"
    },
    "contract": {
      "sha256": "c5e2524546304e3ff76331921223ea39ac5815db44c844016252086ad5f554db",
      "version": "3"
    },
    "mapping": {
      "sha256": "7b6bb326619d8c2429df1af9e885333c7e739c2562960f79164762faa8ce86a9",
      "version": "3"
    },
    "spec_id": "spec-3f4a77a8-e5af-403a-9d39-3432f7745d07"
  },
  "state": "Done",
  "task_id": "task-4590ec5e-75a6-4b4e-92db-f60f84329b4e",
  "title": "T9 需求起草流闭环（settings/PAT 签发 + 需求五动词 + 条目确认 + 派生冻结门禁）",
  "updated_at": "2026-11-12T00:32:06.077Z",
  "void_reason": null
}
---

# T9 需求起草流闭环（settings/PAT 签发 + 需求起草三动词 + 条目逐条确认 + 派生/冻结门禁）

## 背景

走查反馈（nfsnyy，2026-11-10）："需求从哪来？页面上没有新增/录入按钮；REQ 条目怎么产生的？"——需求层只有后半截：需求靠 operator 直写状态仓，判据条目靠讨论起草，页面仅承载"派生任务"一个动作；条目应有的职责（验收基准锚 / 判据质量闸门 / 进度口径）全部未落地。

## 目标

需求有录入入口（起草流为主路径）：人从 settings 签发起草令牌 PAT 交给 session 里的起草 agent → agent 凭令牌调需求接口、与人澄清 → 生成 requirement.md + 判据条目草案 → submit 提请确认 → 人本人登录逐条打勾 confirm 生效；未确认需求不可派生；freeze 机检含 AC↔条目追溯对账，门禁未过不得冻结。

## 范围

- REQ-1：settings/PAT 签发面 + 需求起草动词 create / update / submit（PAT scope 仅授权此三动词）。
- REQ-2：confirm 动作（页面逐条打勾，落一个事件；confirm 只认人本人交互登录，PAT/sigt 不可代过）+ 条目状态推导展示。
- REQ-6：门禁①未确认需求不可派生；门禁②freeze 的 AC↔条目追溯对账（脱节即拒绝冻结）。

## 不做

- REQ-3（条目关联反查：init-task 记录 req_item、条目页反查承载任务与 AC 对应关系）不在本任务。
- REQ-4（进度口径 = 条目覆盖率、需求收口确认事件）不在本任务。
- REQ-5（来源留痕：需求来源字段、backlog 归并/立项落事件与跳转）不在本任务。
- archive 动词不在本任务（动作集五动词中 confirm 之外第四个未做动词）。
- 凭证模型不变量（负约束）：会话级 agent 无任何账号；confirm/签署类闸门只认人本人交互登录；人的登录密码永不出人的手。

## 参考

- 需求：signet-dev-state/requirements/requirement-management/requirement.md（边界节凭证模型不变量是全任务红线）。
- 原型基准：doc/prototype/settings.html、requirement-new.html、requirement-detail-entries.html。
- 机制同构：sigt HMAC 能力令牌（aidev/authn.py）、既有 freeze C 校验（aidev/specs.py validate_three_piece）。
- 三件套编写规范：doc/三件套编写规范.md；版式基准 T8 冻结件（spec-3da700d7，page-product-grade）。
