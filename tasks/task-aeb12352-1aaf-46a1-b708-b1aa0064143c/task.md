---
{
  "code_class": true,
  "created_at": "2026-12-04T07:32:33.910Z",
  "interface_class": true,
  "lease": {
    "claimed_at": "2026-12-07T02:27:03.619Z",
    "claimed_by": "nfsnyy",
    "expires_at": "2026-12-08T02:37:38.274Z",
    "proposal_id": "proposal-312f03f1-2c8d-4de2-ae7b-34f9ef92d4f3"
  },
  "owner": "nfsnyy",
  "req_items": [
    "REQ-1",
    "REQ-2",
    "REQ-3",
    "REQ-4",
    "REQ-5"
  ],
  "requirement": "conformance-probe-generality",
  "spec_id": "spec-36b34c92-f195-4a46-901b-64d33b836902",
  "spec_pin": {
    "acceptance_card": {
      "sha256": "350cd270a3cf389f6072b8bc30954f1fca4abd6b0178973a59475a00aeeb401c",
      "version": "1"
    },
    "contract": {
      "sha256": "3de035a5f4c6d9afe30ee6cf2708c2961df00b6401e5bfa75970d406bb8f8387",
      "version": "1"
    },
    "mapping": {
      "sha256": "d86c96a162c30cc85220c4bcd1f0aac54e2dc0e76e42ce20b50b5536fbd6d6f3",
      "version": "1"
    },
    "spec_id": "spec-36b34c92-f195-4a46-901b-64d33b836902"
  },
  "state": "In Progress",
  "task_id": "task-aeb12352-1aaf-46a1-b708-b1aa0064143c",
  "title": "T40 conformance 探测通用化（§15 #107/F-13）：路径参数替换通用化 + 探测体按契约声明合成 + 探测账号作用域修正 + client zip 0.3.1 重发行",
  "updated_at": "2026-12-07T02:37:38.433Z",
  "void_reason": null
}
---
# T40 task-draft — conformance 探测通用化（§15 #107/F-13）

- 任务：task-aeb12352-1aaf-46a1-b708-b1aa0064143c（spec-36b34c92-f195-4a46-901b-64d33b836902，Draft 未冻结）
- 需求锚：conformance-probe-generality（REQ-1~REQ-5，owner 已确认，status=confirmed）
- 起草：agent-t40（2026-12-04）；人审账号面（operator 已定）：执行者 agent-t40、verify verifier=operator-nfsnyy、confirmed_by=nfsnyy
- 基线 HEAD=2eb4fd6；code_class=true；interface_class=true（operator 须在 task.md frontmatter 补旗标——init-task 后 read_task/write_task 补写，hints 先例）
- 交付物：`draft/acceptance-card.json` + `draft/contract.json` + `draft/mapping.json` + `draft/cases/`（九案 + 夹具 t40_probe.py + 两基线资产 legacy-signet-endpoints.json / legacy-findings-baseline.json）+ 本文件
- 入场异常（回报 operator）：**工作区无 `.sigt-agent-t40.txt`**（全盘检索仅存 operator-cli-head/dispatch_t40_sigt.py 铸票脚本；账本无 task.claimed 事件、无 contract/ 副本、materials 有而 token 无）。按纪律停手项=claim/submit 通道；起草产出（纯本地）已全部完成。**请 operator 重铸 sigt 并权威 claim 后，本会话返场走 submit**，或直接按本目录对账。

## 0. 根因与目标（已核实）

`aidev/conformance.py` 检查器对 signet 自家路径写死特化（§15 #107 novel dogfood F-13：外部项目 verify 19 findings 中 15 条=检查器缺陷）：

1. `_check_endpoint:394-398` 仅替换 `{task_id}/{user}/{name}` 三字面——其余占位符原样发出。实证：存量冻结契约声明全集 46 条端点中 8 条携未知占位符（{project_id}×6、{pat_id}、{message_id}…按去重路径计），外部项目模板必假 404；
2. `_probe_body:234-249` 按四个钉死 signet 路径白名单合成 POST 体，其余 POST 一律空体——外部项目正确返 400/422 撞缺省声明 [200] 判 mismatch；实证：存量 signet 面基线 10 findings（含 POST blocks/lease/submission 的 4xx 族）；
3. `_probe_account:198-218` 直写 signet 服务端 users.json（`authn.load_users/save_users`，本机 `~/.signet/`）——对 http/asgi 外部实例语义错位（造出的账号在被测面不存在 → 假 404），且起草轮红态实证：外部面探测在隔离 HOME 下仍写出 `.signet/users.json`（case-probe-account-scope ①留证）。

目标 = 探测对被测项目的路径形态与请求形态零先验：契约声明什么就探什么；signet 自家语义全部迁出引擎（特殊供给通道），引擎零具体业务路径字面量。

## 1. 修复设计（三面根修，实现轮按此施工）

### 1.1 REQ-1 路径参数替换通用化（`_check_endpoint`）

- 按 path 模板正则解析**全部**占位符名集合；逐名供给优先级：
  1. `task_id` ← 现行 `_probe_task_id()`（configure_probes/sigt 解析，语义不变）；
  2. `user` / `name` ← **探测资源供给钩子** `probe_supplies(task_id, repository)["params"]`（signet 侧载体 `aidev/probes_signet.py:signet_probe_supplies`，D-3 裁决项）；无供给 → 该端点正向 2xx 族显式降级（见 1.3）；
  3. 其余未知名 → 引擎通用合成 syntactically-valid 探测 id：`f"probe-{hashlib.sha256(f'{declaration_id}:{name}').hexdigest()[:12]}"` 形态（匹配 `^[A-Za-z0-9][A-Za-z0-9._-]{5,63}$`；同声明内槽位互异、四族间稳定——合成值按 (declaration_id, 参数名) 确定性派生）。
- 效果基准（卡面 AC-01 + e2e AC-05③）：外部模板修复前假 404 集 → 修复后合法命中。
- 零回归论据（存量 task_id 族）：`{task_id}` 替换语义逐字保留（18 条存量声明）；合成值不撞静态路由由 case ④ 形态钉。

### 1.2 REQ-2 探测体按契约声明合成（`_probe_body` 退役）

- interfaces 端点新增**可选** `request` 键：`{"body": <schema 子集>}`，body 必须 `type=object`，复用 `_validate_schema_subset` 良构面（specs.py）；仅 POST/PUT/PATCH/DELETE 可携。
- 合成规则（引擎内，零路径字面）：按 body 声明的 `required` 键集合成最小合法值——string→随机 hex、integer→随机 int、number→int、boolean→True、array→[]、object→{}、const→字面值、未声明 type→字符串；**键集恰等于 required 集**（properties 超集不合成、required ⊆ properties 由 c2 保证）。
- 无声明的写方法：保持空体探测；**缺省期望容纳 4xx**：`method ∈ {POST,PUT,PATCH,DELETE}` 且无 request 声明且实际 ∈ {400,404,422} → 不判 status_mismatch（允许/拒绝位反转仍判 auth_mismatch；GET/HEAD 面 4xx 不容纳——读端点漂移必须可见）。实现口径：在 findings 判定处（`actual not in declared` 分支）加容纳条件，**不改 declared_list**（响应体 diff 路径按 rejection 宽松面走，容纳条目跳过 diff 因非 2xx 本就走 rejection）。
- signet 白名单四路等价承接：`probes_signet.signet_probe_supplies["bodies"]` 按 path 模板给现行等价体（users 建号/password/sigt actor/docs 幂等回写 base_sha256+content）——**从引擎字面量迁到供给面**，行为等价（AC-04②白名单六路仍绿钉 + case-2 ⑥ 声明式等价钉）。存量冻结契约无 request 声明 → 走 bodies 供给 map（新引擎读旧契约仍正向 200，零回归）。
- 声明范式双载体：c2 校验（specs.py `_validate_endpoint_request` 并入 validate_interfaces 门链，错误码 c2.interfaces_invalid、消息指向 `endpoint {id}.request`）+ `doc/三件套编写规范.md §2.1`（新增小节，文本见 §3）。

### 1.3 REQ-3 探测账号作用域（`_probe_account` 退役）

- surface 新增**可选**键 `probe_supplies`（`module:attr` 形态，kind=asgi/http 皆可携；c2 校验同 credentials）。bootstrap（local_verify CONFORMANCE_BOOTSTRAP）装载：与 credentials 同型 importlib 装载，传 `check_contract(..., probe_supplies=hook)`。
- `check_contract` 签名扩展：`check_contract(interfaces, surface, repository=None, skips=None, probe_supplies=None)`——`skips` 为 list 出参（降级留痕收集面，D-1 裁决项；缺省 None=不留痕收集但降级语义不变）。
- 作用域规则：
  - **无供给钩子**：携编排名占位（user/name 且非 task_id）的端点，**正向 2xx 声明族跳过探测**（不发请求、不出 finding），`skips` 记 `{code:"probe.resource_unavailable", declaration_id, families, reason}`；声明非 2xx 族照常探测（授权层拒绝面与资源无关）。**零被测面/本机存储写入**（users.json 等不得出现）。
  - **有供给钩子**：params 值用于 {user}/{name} 替换、bodies 值用于无声明写端点；signet 侧钩子内部自管建号+收尾清理（teardown 经返回值 `cleanup` callable，check_contract finally 调用）。
  - **钩子异常**：捕获折算 `probe.supplies_failed` 留痕，该端点按无供给降级处理（不炸整阶段）。
- signet in-proc 面零回归：现行行为（建 conf-probe 账号→探测→清理、hints.md 幂等回写）整体迁入 `probes_signet.py`，函数级保名 `signet_probe_credentials`（T39 冻结案 import 钉，不动）；LEGACY_DEFAULT_SURFACE 不增 probe_supplies 键（存量 verify 走容纳/降级新语义但结论不变——AC-04 parity 活体钉兜底，D-3 含「legacy surface 是否补 supplies 键」子项）。

### 1.4 形态汇总（实现轮改动文件清单）

| 文件 | 改动 |
|---|---|
| aidev/conformance.py | 1.1/1.2/1.3 引擎面；删 `_probe_body`/`_probe_account`/`_probe_doc_body`/`PROBE_DOC_NAME`/`PROBE_SIGT_ACTOR`（迁供给面）；模块 docstring T23 段改写为通用口径（引用 conformance 通用方法学，不再钉 signet 路径） |
| aidev/probes_signet.py（新） | signet_probe_supplies（params/bodies/cleanup）+ 保留 signet_probe_credentials 引用位（或 re-export，D-3） |
| aidev/specs.py | request 键 + probe_supplies 键 c2 校验（并入既有门链） |
| signet_client/local_verify.py | CONFORMANCE_BOOTSTRAP 装载 probe_supplies + skips 透传输出；LEGACY_DEFAULT_SURFACE 零改动（D-3 子项若裁「补键」则随动） |
| aidev/__init__.py | 0.3.0→0.3.1 |
| aidev/distribution.py | **零改动**（=0.3.0 同集合 __init__/conformance）：probes_signet import aidev.authn 属平台侧模块，不入 client 包（外部 bootstrap 的 probe_supplies 装载指向被测项目自己的模块）；版本随动由 __init__.py 行承载 |
| doc/三件套编写规范.md | §2.1 新范式 + T23 段改写（保留成文锚，见 §3） |
| RELEASE_NOTES_0.3.1.md（新） | 0.3.1 发行说明（novel operator 换包复跑指引：修后 zip 对外部项目免自证 404/422 + 可选 request 声明范式） |
| tests/（实现轮） | 九案同型入 quick 层（wrapper 范式=T39 test_conformance_* 五件），计数钉 38→47 |

## 2. 机测锚（九案，一案一行见 mapping）

| case_id | AC | 覆盖 | 红态（2eb4fd6 实测，evidence/red-smoke.log） | 实测 | timeout |
|---|---|---|---|---|---|
| case-probe-path-generality | AC-01 | REQ-1 合成/互异/稳定/不撞静态/零回退 | 红：占位符原样发出 404 假 mismatch 全组 | 1.0s | 120 |
| case-probe-body-by-declaration | AC-02 | REQ-2 声明合成/空体 4xx 容纳/GET 严格/auth 反转/嵌套 | 红：orders 空体 422 不识别声明、4xx 不容纳（3 码族） | 0.9s | 120 |
| case-probe-account-scope | AC-03 | REQ-3 降级留痕/零写入/供给等价/异常折算/幂等 | 红：skips/probe_supplies 参数面缺席 + conf-probe 直写 users.json 实害留证 | 1.1s | 120 |
| case-signet-legacy-parity | AC-04 | 46 存量声明×真 create_app×基线恒等（①无红仍无红②清除仅可归因③白名单六路仍绿） | 目标态对面红：probes_signet 缺席（快照模式已生成基线 10 findings 入资产） | 5.3s | 300 |
| case-signet-orchestration-parity | AC-04 | {user}/{name} 编排面：守护 A/B 现行即绿 + 供给通道 C + 签名钉 D | 混合：A/B 绿（零回退守护面）、C/D 红（供给缺席 + 直造名 findings） | 2.9s | 180 |
| case-probe-declaration-c2 | AC-05 | request 键良构/六非法形态 + probe_supplies 键 + §2.1 新锚 + T39 锚零擦除 | 红：非法 request 六形态全不拒、probe_supplies 被未知键拒、四新锚缺席 | 0.6s | 120 |
| case-external-project-effect-baseline | AC-05 | verify 真实装载链路端到端：无 aidev worktree + http surface + 新范式合装契约 run_conformance_locally 零抛 | 红：c8.conformance_status_mismatch 抛出（三类缺陷合集现场复刻） | 2.3s | 180 |
| case-zero-specialization-guard | AC-06 **safety-veto** | AST 零业务路径/零资源名字面（docstring 豁免）+ 白名单分支退役 + 私有引用零断裂 + 计数钉 47 | 红：四路白名单字面+conf-probe/hints.md 残留 + 38≠47 | 3.4s | 300 |
| case-client-package-031 | AC-07 | 0.3.1 版本钉/构建确定性/manifest 逐件哈希/成员恰好（引擎子集=0.3.0 同集合，反向钉 probes_signet 不入包）/zip 副本零特判/解压旅程 | 红：0.3.0≠0.3.1、副本含白名单字面、旅程面缺席 | 1.7s | 120 |

- 九案净室全实测 <45s（最长 9.5s 含 collect 子进程），无需拆案；末行 JSON 结算，ok:true 仅 stage=assert，fixture 失败 ok:false+stage=fixture（§2.4 纪律，run-smoke 驱动逐案解析拒 stage=fixture 假绿）。
- AC-08 人工（文档质量 + 资产对账 + 裁决确认 + 两态记录复核）。
- 两态证据：red-smoke.log（修复前 9 案全红=规格目标，TALLY red=9）+ green-smoke.log（参考修复 worktree `git worktree add --detach HEAD` 应用 §1.4 修订 + 九 test wrapper 入 quick（38→47 实测）→ TALLY green=9，§29 起草轮先例通道，共享平台仓工作副本零触碰）+ reference-implementation.diff（七件全量 diff 供对账：5 改 __init__/conformance/specs/§2.1/local_verify + 2 新增 probes_signet/RELEASE_NOTES_0.3.1；distribution 零改动实证）。参考实现要点（供实现轮施工/核对）：①`_probe_body` 供给 bodies 值支持 dict 或 **per-family callable 工厂**（signet 建号面一族一号语义随迁——静态体会致第 4 族 admin.user_exists 400 新增红，parity ① 活体抓到并修复）；②缺省 4xx 容纳限**无声明空体面**（声明体/供给体探得 4xx=真漂移仍报；GET/HEAD 不容纳）；③降级留痕每声明一条聚合（families 列表，非 per-family 条目）；④probes_signet **不入 client zip**（import aidev.authn 属平台侧，包成员维持 __init__/conformance 两件=0.3.0 同集合）。

## 3. §2.1 规范同步文本（实现轮按此落笔，T39 锚零擦除）

在 §2.1「T23 写端点探测方法学」节后新增/改写（保留 {user}/{name}/事后清理字面以守 T39 锚 ④-38① 成文义务）：

- **探测方法学改标题**为「写端点探测方法学（#38① 成文 → T40 通用化改写）」：路径模板替换=全占位符通用合成（signet 编排语义 {task_id}/{user}/{name} 经供给钩子特殊供给，其余名合成合法探测 id）；POST 最小合法请求体=**按 endpoint.request.body 声明合成**（signet 四路白名单已退役，等价体由 signet 供给面承接）；探测账号=**作用域收归供给钩子**（无供给时正向族显式降级留痕 probe.resource_unavailable，零被测面写入；有供给时 conf-probe-* 事后清理纪律随迁）。
- **request 声明范式**：`"request": {"body": {"type":"object","required":[...],"properties":{...}}}`（仅写方法；schema 子集同 responses 面；缺声明=空体探测 + 缺省期望容纳 400/404/422，GET 面不容纳）。
- **probe_supplies 声明范式**：`"surface": {..., "probe_supplies": "module:attr"}`（形态 `hook(task_id, repository) -> {"params":{名→值}, "bodies":{路径模板→体}, "cleanup":callable}`，signet 示例 `aidev.probes_signet:signet_probe_supplies`）。
- **编写纪律**：外部项目模板/请求体一律走声明，禁止依赖检查器内置路径知识；契约无需再为迁就检查器自证 404/422。

## 4. 失效面盘点（四要素逐面）

1. **signet 自家契约在飞面**：46 条去重端点声明全列（legacy-signet-endpoints.json，含 placeholder_names/legacy_substituted 标记）。零回归论证：①18 条 task_id 族替换语义逐字保留；②三字面外的 8 条未知占位符声明现行必假 404（修复=转绿方向，无「原绿今红」面）；③无声明 POST 空体 4xx 容纳只消红不造红；④白名单四路经 bodies 供给等价喂入（AC-04③ 六路仍绿活体钉）；⑤活体基线恒等对面（AC-04①）。在飞=零：账本上无 Ready/In Progress 携 interfaces 的任务（盘点时点 Draft×3 均无冻结 contract），历史已 close 契约复跑面由 parity 资产钉住。
2. **client zip 成员一致性**：以 distribution 内存构建为准（CLIENT_ENTRY_FILES+CLIENT_PACKAGE_MEMBERS 七件+AIDEV_ENGINE_MEMBERS+manifest+目录项）；仓根 `signet-client-v1.0.0.zip` 与 `generate_client_zip.py` 为 v1.0.0 旧杂散件（git status 未跟踪），**不碰不删不入钉名面**；AC-07③ 成员集合恰好性机检。
3. **计数钉逐一盘点**：25/12 双 CLI 动词集（operator 25/agent 12，`--help` 实测本轮复核）**不触改**——本任务零动词面变更；quick collect 38→47（九案入层，AC-06⑤ 承载）；集成层 41 案不触改（不新增 integration 案）；RELEASE_NOTES 旧版 0.3.0 保留、增 0.3.1。
4. **双载体同步**：c2 schema（specs.py，代码载体）与 §2.1（文档载体）同批修订（AC-05①②），T39 冻结案 case-surface-schema-c2 的 §2.1 八锚由本卡 case-4 探针⑤ 反向守护（零擦除）——避免文档修订打红历史冻结案。
5. **skill 文本面**（REQ-5「skill 同步」）：起草轮全库 grep 取证（`/api/users|conf-probe|探测账号|写端点探测`），探测方法学文本**不住** skills/aidev-agent 或 aidev-operator（命中均为 hints 流程语义，非探测口径）→ 同步面=零命中即达成；operator skill §7 对账清单涉 §2.1 部分由 test_operator_skill 漂移核对在实现轮随动（若 §2.1 权威文本与 skill 引用漂移则点名处置）。api-catalog.json 无涉（零端点变更）。

## 5. 裁决请求（等 operator，不自扩范围）

- **D-1 降级留痕通道形态**：建议=`check_contract` 增 `skips=None` list 出参（bootstrap JSON 随 findings 并列输出，verify 日志可见），不新增 c8 族 finding 码（降级非漂移，入 findings 会污染「findings 非空即失败」语义）。备选：finding 级 note 码 c8.conformance_probe_skipped（需动 verify 失败判定面=范围外）。九案文本已按建议口径落笔。
- **D-2 零特判守卫豁免面**：守卫 must-not=执行态业务路径字面（/ 开头长度>1、/api/ 子串）+ signet 资源名供给字面（users.json/conf-probe/hints.md）；豁免=探测协议运载面（signet_session cookie 名、sigt/Bearer 前缀、占位值 "conformance-probe" 字面、"hints.md" 于 docstring）。理由：运载面是 conformance 四凭据族的协议本体，非「对具体项目先验」；若要连 cookie 名一并通用化=独立需求（可登 §15）。case-6 文本按建议口径。
- **D-3 signet 供给面载体**：建议=新文件 `aidev/probes_signet.py`（signet_probe_supplies + re-export signet_probe_credentials 保 T39 import 钉）+ **AIDEV_ENGINE_MEMBERS 不增**（probes_signet import aidev.authn=平台侧模块，client zip 维持 0.3.0 同引擎子集；外部项目的 probe_supplies 指向外部自己的供给模块，经被测 worktree PYTHONPATH 装载——参考修复实证）+ **LEGACY_DEFAULT_SURFACE 不补 probe_supplies 键**（存量 verify 语义经容纳/降级已等价，补键=旧契约路径行为变更面扩大；novel 侧新契约按需显式声明）。备选 a：全留 conformance.py 内（守卫②需豁免面扩大，不利 #105 终局）；备选 b：LEGACY 补键（AC-04①恒等面需重生成基线）。三案九案文本已按建议口径落笔；改裁即 refreeze。

## 6. 纪律与环境

- 不 freeze、不宣布完成、不 commit、不 push（冻结与签署归 operator）；不碰仓根 v1.0.0 杂散件、不碰共享平台仓工作副本（参考修订走 worktree）、不碰 8000。
- 回归口径（§2.3）：快速层全绿 + 集成层影响面关联子集（conformance/specs/local_verify/distribution 相关集成案实现轮按 delta 点名）。
- allowed_env=Windows 标准 9 项 + SIGNET_PLATFORM_REPO；Linux 宿主 verify 以标准 6 项重声明（REQ-8 通道）。
- submit --evidence 逐件展开（U-03 已知）：draft/cases/*、evidence/*（red-smoke.log、green-smoke.log、run-smoke.py、probe-quick-list.py、extract-legacy-endpoints.py、gen-legacy-inventory.py）。
- 收尾：本起草会话因**票缺失**无法走 claim/submit——产出就绪后回报 operator 重铸 sigt（dispatch_t40_sigt.py 可直接重跑：先核 client.json base_url 指向本地 8000 再 login 铸票）；重铸+权威 claim 后返场即 submit + evidence，等 operator 对账。
