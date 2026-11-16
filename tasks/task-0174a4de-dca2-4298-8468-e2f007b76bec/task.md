---
{
  "created_at": "2026-11-16T05:56:31.861Z",
  "lease": {
    "claimed_at": "2026-11-16T07:06:06.568Z",
    "claimed_by": "nfsnyy",
    "expires_at": "2026-11-17T07:06:06.568Z",
    "proposal_id": "proposal-5af0ee93-90e2-4310-b338-6513675cac9b"
  },
  "owner": "nfsnyy",
  "req_items": [
    "REQ-1",
    "REQ-2",
    "REQ-3",
    "REQ-4",
    "REQ-5",
    "REQ-6"
  ],
  "requirement": "skill-distribution",
  "spec_id": "spec-5f9fee46-a3ed-40e1-a630-f4df922d7888",
  "spec_pin": {
    "acceptance_card": {
      "sha256": "a412219f440a1ce1262be89d221aeb908d861b6f9fb4c799b033666f86e77d03",
      "version": "1"
    },
    "contract": {
      "sha256": "6099e1b47e79a92a663cda4c79ef8aa8b2c744cac5f05a2ada7dcdab7f7c548e",
      "version": "1"
    },
    "mapping": {
      "sha256": "79b5f7c7c807cc8a933ae663eed14946538ff0b2b602e1641fe751414f320dfc",
      "version": "1"
    },
    "spec_id": "spec-5f9fee46-a3ed-40e1-a630-f4df922d7888"
  },
  "state": "In Progress",
  "task_id": "task-0174a4de-dca2-4298-8468-e2f007b76bec",
  "title": "T15 skill 分发与平台可获取性：任务包自举、接入指南、版本护栏",
  "updated_at": "2026-11-16T07:06:06.568Z"
}
---
# T15 skill 分发与平台可获取性：任务包自举、接入指南、版本护栏（skill-distribution）

## 背景

skill 是 agent 与平台交互的协议载体，但现状唯一存在形态是平台仓内文件 `skills/aidev-agent/SKILL.md`——换机器/换用户无任何分发通道（用户 2026-11-11 T8 走查原话："第一次使用这个平台做开发，最需要的是拿到 skill"）。11-12 用户原则扩展（REQ-6，设计稿 §1 硬规则"平台可获取性原则"）：凡 session 执行所需材料必须经平台 API/任务包随取，禁止本地文件路径作分发渠道。现状勘察（本卡起草一手证据，起草人经 API 与本地路径双侧核验）：

| 材料 | 事实源位置 | 现状获取通道 |
|---|---|---|
| skill（aidev-agent） | 平台仓 `skills/aidev-agent/SKILL.md` | 仅本地路径；`GET /api/skill` 不存在（匿名 401 门拦截） |
| 三件套编写规范 | 平台仓 `doc/三件套编写规范.md` | 仅本地路径 |
| 页面呈现规范 | 平台仓 `doc/页面呈现规范.md` | 仅本地路径 |
| operator 手册 | 平台仓 `doc/operator手册.md` | 仅本地路径 |
| 原型（9 页） | 平台仓 `doc/prototype/*.html` | 仅本地路径 |
| 派活卡模板 | operator skill §5 五段模板（债务 #36，无独立文件） | 仅 operator session 本地 skill |
| hints | 状态仓根 `hints.md` | 任务包注入通道已有（build_task_package 注入 workspace_files），无读端点 |
| 需求正文 | 状态仓 `requirements/<id>/requirement.md` | **已通 API**：`GET /api/requirements/<id>`（本卡起草实测 200） |
| 任务/事件/证据/资产 | 状态仓 | **已通 API**：任务详情/events/evidence/assets 端点 |

REQ-6 要根治的即上表前七行"仅本地路径"。

## 目标

- skill 有唯一事实源、两条分发通道：agent 随任务包自动获得（REQ-2 落地 EN-06）；人经「接入指南」页下载 + 放置指引（REQ-3）。
- 版本护栏：全文含版本/commit 标识；启动自检漂移告警（REQ-4，operator 裁决拆两层机测：锚点断言 + 自检纯函数直调）。
- 机测护栏：端点存在性、章节锚点、任务包 skill 字段入冻结用例（REQ-5）。
- 平台可获取性：`GET /api/norms/<name>` 读端点分发 doc/ 规范材料（REQ-6）。

## 谁触发

- **agent 侧**：任何经 sigt 领取任务的 session——claim 响应任务包自带 skill 与材料清单，工作区落地 `.signet-skill.md`。
- **人侧**：新用户/新机器首次接入——登录页或导航进「接入指南」，下载 SKILL.md 放入本机 coder agent skills 目录，登录开 session，凭 operator 签发的 sigt 干活。
- **operator 侧**：平台仓升级后 skill 标识随 commit 自动漂移检出（启动自检告警）。

## 怎么发生

1. **唯一事实源（REQ-1/AC-01）**：新增 `aidev/distribution.py`，`read_skill(platform_root)` 读平台仓唯一文件，输出 = 标识行 + 原文；三处分发（`/api/skill`、任务包 `skill` 字段、`workspace_files[".signet-skill.md"]`）同源同字节。仓内禁止第二份拷贝（机测 git ls-files 全量锚定平台仓+状态仓）。
2. **任务包自举（REQ-2/AC-02、REQ-6/AC-08）**：`build_task_package` 增 `skill`（version+content）与 `materials`（name+via 清单：skill/需求/验收卡/资产/hints 经 package，规范经 /api/norms、需求经 /api/requirements）两键；`workspace_files` 增 `.signet-skill.md`；新增只读幂等端点 `GET /api/tasks/{task_id}/package`（匿名 401，凭据 200）——同时为 conformance 提供探针安全的任务包读面（claims POST 不入 interfaces 声明，避免探测写状态）。
3. **接入指南（REQ-3/AC-03）**：`GET /guide` 匿名可读；`/login` 与登录后顶栏挂入口；内容锚点：/api/skill 下载链接、kimi-code 放置说明（".kimi-code/skills"）、三步文案（获取 skill/登录并开启 session/凭任务令牌）；T8 骨架呈现断言（topbar/h1+muted/无 script）。
4. **版本护栏（REQ-4/AC-04、AC-05 safety-veto）**：标识行 `<!-- signet-skill v{version}@{commit} -->` 由 read_skill 注入（解 commit 自指）；纯函数 `aidev/skillguard.py: check_skill_version_alignment(skill_text, version, commit)` 覆盖版本不符/commit 不符/标识缺失/不可解析四类漂移；`aidev/web/server.py: startup_skill_check(platform_root=None)` 启动自检、漂移 WARNING 不静默。
5. **规范读端点（REQ-6/AC-07）**：`GET /api/norms/{name}`（`read_norm(platform_root, name)`）——doc/ 相对路径白名单（三件套编写规范.md、页面呈现规范.md、operator手册.md、prototype/*）、防穿越、404 norm.not_found / 400 norm_invalid、X-Signet-Norm 头携 v@commit。
6. **不回归（AC-09/AC-10）**：无新事件类型/凭据族；PUBLIC_PATHS 仅增三处；抽样冻结案（case-conformance-diff、case-current-semantics）当场绿；页面与分发内容不得含 "git clone" 指引。
7. **红绿交付**：五个新能力案起草期红并逐条抄录 failures；case-skill-regression 与两抽样案现行即绿。

| case_id | 净室预估 | 分部/理由 |
|---|---:|---|
| case-skill-source | 8s | in-proc 直调 + 2 次 git ls-files 子进程 + 文件比对；<45s 不拆 |
| case-skill-package | 25s | fixture 链（git init×2 + init_task + claim_authoritative + ASGI 探针，T14 同型链 ≈20s 口径）+ materials 逐项探针 ≈5s；<45s 不拆 |
| case-skill-onboard | 8s | in-proc ASGI 页面断言（/guide、/login、带 cookie 的 / 导航）；<45s 不拆 |
| case-skill-version | 5s | 纯函数四模式漂移 + 启动自检日志捕获（in-proc logging）；<45s 不拆 |
| case-skill-norms | 8s | read_norm 名册 20 项 + 404/穿越负例 + ASGI 头断言；<45s 不拆 |
| case-skill-regression | 15s | freeze 门 spot-check + 匿名门稳定性探针（in-proc）；<45s 不拆 |
| case-conformance-diff | 6s | T12 抽样冻结案（T13 实测 6s）；<45s 不拆 |
| case-current-semantics | 35s | T13/T14 抽样冻结案（T13 实测 35s）；<45s 不拆 |

## 边界（本期不做）

- 不做材料在线编辑/管理页（编辑走 git 工作流，随平台代码评审入库）。
- 不做多 skill/插件市场（v1 仅一个 agent skill；norms 名册 v1 只收 doc/ 四规范+原型，派活卡模板仍居 operator skill §5，偿还走债务 #36）。
- 首次账号开通仍走现有 admin CLI（账号开通页面化在债务 #2）。
- hints 维持任务包注入通道，不新增读端点；norms 保持匿名可读（规范非机密），若 operator 裁决收紧为凭据可读，EP-02 授权矩阵随 refreeze 同步。
- AC-06 的「动词表」锚点需实现侧把 SKILL.md「动词清单」节标题对齐（三处章节锚点小改，REQ-5 原文用词为准）。

## 关联

- 需求 skill-distribution REQ-1~6（status=confirmed，owner=nfsnyy）；EN-06 经 REQ-2 落地。
- 设计稿 §1「平台可获取性原则」（v0.9.4 用户裁定）；债务 #36（派活卡生成平台化，同族不本期偿还）。
- 接口范式遵循 spec-fb64d0cb（T12）interfaces 声明；呈现断言遵循 T8 页面呈现规范。
