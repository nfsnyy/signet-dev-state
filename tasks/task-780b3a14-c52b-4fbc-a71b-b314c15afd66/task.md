---
{
  "code_class": true,
  "created_at": "2026-11-26T02:23:21.655Z",
  "lease": {
    "claimed_at": "2026-11-26T10:13:50.898Z",
    "claimed_by": "nfsnyy",
    "expires_at": "2026-11-27T10:13:50.898Z",
    "proposal_id": "proposal-3ad44fef-50ee-410e-9a85-8206b558ac61"
  },
  "owner": "nfsnyy",
  "req_items": [],
  "requirement": "test-layering",
  "spec_id": "spec-0c240888-94ae-4e0c-b345-641796d3473f",
  "spec_pin": {
    "acceptance_card": {
      "sha256": "8c89e6ca2b8c2f5b0cd7d53becfa0d50cdabc9810f81538daca8df452657130e",
      "version": "1"
    },
    "contract": {
      "sha256": "72b79252bba0f303b0681b9f38c13cf189c39fefc5bcde0d21c598ce8b70fa4f",
      "version": "1"
    },
    "mapping": {
      "sha256": "e33773e8d6d516c15366276d9f31d1b77a5c262a508a3ff5e4cfcabbcf248ca5",
      "version": "1"
    },
    "spec_id": "spec-0c240888-94ae-4e0c-b345-641796d3473f"
  },
  "state": "In Progress",
  "task_id": "task-780b3a14-c52b-4fbc-a71b-b314c15afd66",
  "title": "T26 测试分层与卡面回归口径：unittest 快速/集成层分离 + 三件套编写规范分层措辞（#54①②）",
  "updated_at": "2026-11-26T10:13:50.898Z"
}
---
# T26 测试分层与卡面回归口径：unittest 快速/集成层分离 + 三件套编写规范分层措辞（任务草稿）

## 范围

test-layering 的 REQ-1/REQ-2，债务 #54 偿还方向①②（③ operator 验收基线+delta
口径已固化于 skill §7.10，本案不重复建设）。背景：平台 tests/ 现有 17 个
test_*.py、75 个用例方法，大量为起服务的集成测试，全量约 50 分钟（T23 验收
实跑 1366.9s），回归信号模糊；历史卡面 AC 习惯写"既有测试集跑绿"，把 #52 已
裁定的分层回归口径拉回全量重播。本案把 75 案分为快速层（纯单元，分钟级）与
集成层（起服务），并把分层口径写成三件套编写规范与双 skill 的强制措辞。

## 时序前置（硬约束）

**实现排在 T24 ship 之后入场**。T24 在飞改动正碰 tests/test_execution.py 与
tests/test_verify_async_wiring.py（平台仓工作树未提交），此时动 tests/ 必撞车。
本案验收卡的"基线红"均以 T24 ship 后 HEAD 为实现轮入场面；实现轮入场时若
T24 未 ship，停止并等 operator（不得自行合入 T24 半成品）。

## REQ-1：unittest 分层落地

- **归类口径（成文，验收组成）**：集成层 = 用例直接或间接起被测平台服务
  （helpers.start_service() 起的 uvicorn 实例、TestClient(create_app(...))
  应用实例），或经 CLI 子进程以 SIGNET_BASE_URL 打被测服务；快速层 = 不触被
  测服务（直调 aidev 模块、纯文档断言、git 子进程、本地替身 HTTP 桩）。
- **落地机制（打标，非分目录）**：每个 tests/test_*.py 中的具体 TestCase 类
  显式携带类属性 `layer = "quick" | "integration"`；helpers.WorkflowTestCase
  不设缺省（新增类漏标即分层用例红）。**选择打标的理由**：① 冻结件钉名模块
  路径（spec-0a2a49a9 钉 `python -m unittest tests.test_operator_skill`、
  spec-cf06bbd5 钉 tests/test_skill.py、spec-e63f984a 点名
  tests/test_freeze_submit_gates.py）原样不动；② T24 在飞改动零撞车（只加
  属性与新增 tests/run.py，不迁移文件）；③ 逐案再归类/调层成本=改属性一行。
  分目录方案会同时踩中①②，不取。
- **钉扎归类清单（75 案逐文件）**：快速层 4 文件 34 案
  （test_clone_maintenance 4、test_git_credential_hygiene 7、
  test_operator_skill 13、test_skill 10）；集成层 13 文件 41 案
  （test_collaboration 4、test_core_workflow 2、
  test_evidence_project_routing 5、test_execution 3、
  test_freeze_submit_gates 3、test_global_task_location_boundary 6、
  test_init_repository 3、test_lifecycle 2、test_project 2、
  test_refreeze 4、test_sync_conflicts 2、test_verify_async_wiring 1、
  test_veto 4）。helpers.py 为基础设施，不参与分层。
- **按层运行入口**：新增 tests/run.py——
  `python -m tests.run {quick|integration|all} [--collect-only]`；all 收集 ≡
  `python -m unittest discover -s tests`（既有全量方式零改动保持可用）；
  末行 JSON 结算 `{"ok","layer","count"}`（机测案对账面）。快速层墙钟 ≤5 分钟
  （基线 4 文件实测 102s 含 1 基线红；目标全绿轮预估 ≤150s）。
- **既有全量方式保持可用**：不打断任何冻结件钉名命令；tests/run.py 非
  test*.py 命名，不进 discover 收集面；快速层执行零服务依赖。

## REQ-2：回归口径成文（编写规范 + 双 skill 同步）

- **doc/三件套编写规范.md 增补条款**（钉锚）：机测案与验收卡禁止"全量回归"
  无差别措辞，必须写明分层口径——默认=快速层全绿 + 集成层影响面关联子集；
  全量集成层仅在定时/发布/重大核心变更时跑；含"既有测试集跑绿"字样的卡面
  条款一律按上述口径落地；与 operator skill §7.10 基线+delta 适用条件衔接。
- **skills/aidev-operator/SKILL.md §7.10 同步**：末句前向引用
  （"随 #54 立项后修订三件套编写规范"）改写为落定口径（共享锚
  "快速层全绿 + 集成层影响面关联子集"、"定时/发布/重大核心变更"出现，
  前向引用句消失）。
- **skills/aidev-agent/SKILL.md 同步**：自验/收尾面新增分层口径条款（共享锚
  + "除非卡面另有钉名"纪律锚——除非卡面另有钉名，自验与收尾不得自行扩为
  全量回归）。
- **防漂移用例同步（落地组成，非可选）**：tests/test_operator_skill.py 与
  tests/test_skill.py 各新增分层措辞防漂移用例（锚 layering_wording），
  归快速层。

## 接口

contract.interfaces 显式 null——本案非接口类任务（无新增/变更端点、表单、
事件负载；分层入口是仓内测试基建，不声明进 interfaces）。

## 验收环境与红态说明

- 基线 = 平台仓 HEAD 6dd507f + T24 在飞未提交改动
  （tests/test_execution.py、tests/test_verify_async_wiring.py，改动面与本案
  正交）；实现时序前置见上文（T24 ship 后入场）。
- 字面环境：SIGNET_PLATFORM_REPO=平台仓工作副本（用例经其定位被测代码；
  禁止硬编码绝对路径）。本案六案探针全部无服务端编排——不起被测服务、
  不写状态仓、不建账号、不依赖 8000 空闲以外的任何端口状态；机测案=静态
  walks + 净室子进程跑 tests 分层入口（cwd=平台仓，env 仅 allowed_env 白名单
  + PYTHONUTF8）。
- 红态声明：AC-01/AC-02/AC-04/AC-05 目标红（缺 layer 属性/入口/措辞锚，
  红理由=缺失能力本身，逐案见 submit 报告 executed 段）；**既有基线红 1 例**
  test_operator_verbs_match_cli（operator skill 动词表仍含 ship、CLI argparse
  已无 ship——T24 动词退役面漂移，归属实现轮入场核对，列裁决项，不属本案
  修复范围，但挡快速层全绿）。
- 快速层基线实测：4 文件 34 案 102s（clone_maintenance 28s /
  git_credential_hygiene 64s / operator_skill 5s 含上述红 / skill 5s）。
- 时长：case-quick-layer-green 为整层执行单探针（拆案只分摊探针、不得裁剪
  探针全集——整层不可按案拆），按 T24 先例声明 cases[].timeout_seconds=300；
  其余五案静态/收集探针净室预估 ≤30s，均低于 45s 拆案线。
- 终态 verdict 区分 stage（#53）：fixture 前置失败（环境缺失、超时、意外
  异常）一律 ok:false + stage=fixture；能力缺失/不符 stage=assert；冻结前
  自验须确认"全绿"清单无 stage=fixture 型。

## 边界

不动 verify runner 语义与 cases 判定口径（#41 已治理，超时 env 化沿用）；
不吞并 #52 全量范围——冻结档案与当前回归集分离、代码/API 面到用例索引仍属
#52 后续；operator 验收纪律（§7.10）不重复建设；历史已冻结卡面不回溯改写，
措辞规范只约束新起草。本案只覆盖 REQ-1/REQ-2。

## 设计决定（起草方裁定，待 operator 确认）

1. **打标而非分目录**：理由见 REQ-1（冻结件钉名路径、T24 撞车、再归类成本）。
   operator 若改分目录 → 需 refreeze 并同步修订历史钉名条款。
2. **入口钉形 tests.run**：`python -m tests.run {quick|integration|all}
   [--collect-only]` + 末行 JSON 结算（ok/layer/count）。实现改名 → refreeze。
3. **快速层时长口径 ≤5 分钟**（分钟级）：基线实测 102s，目标轮预估 ≤150s；
   验收机超线 → 实现轮拆案（按文件四案）或上调预算，需裁决。
4. **分钟级全绿含基线红处置**：快速层全绿 AC 被 test_operator_verbs_match_cli
   基线红阻挡；该红=operator skill §2 动词表 ship 行与 CLI 的漂移，归属实现轮
   入场核对（可能是 T24 动词退役的同步尾巴）。operator 裁定归属。
5. **措辞锚文本**：REQ-2 四处锚（规范两锚 + 双 skill 共享锚/独有锚 + 禁句）
   以 case-layer-wording-* 为准；operator 调整措辞 → refreeze 同步用例锚。
6. **code_class 标注**：任务实体 frontmatter 缺省 false；本案实现面=平台仓
   tests/doc/skills 改动，freeze 前由 operator 裁定 code_class（缺省 false
   时验收走严格五段、无 ship 推送）。
7. **新增类漏标防线**：layer 属性不设缺省 + 分层用例兜底；是否再加平台
   防漂移用例（遍历 tests/ 断言 layer 在场）由实现轮自选，不强制钉。
