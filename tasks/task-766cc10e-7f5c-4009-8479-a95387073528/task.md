---
{
  "created_at": "2026-12-04T01:33:32.593Z",
  "lease": {
    "claimed_at": "2026-12-04T04:42:33.650Z",
    "claimed_by": "nfsnyy",
    "expires_at": "2026-12-05T04:42:33.650Z",
    "proposal_id": "proposal-2d02f7cc-6f5d-4a6e-bf19-accd30a10aae"
  },
  "owner": "nfsnyy",
  "req_items": [],
  "requirement": "iteration-3-platform",
  "spec_id": "spec-1d5032be-134e-4913-aa5b-0c923af35adb",
  "spec_pin": {
    "acceptance_card": {
      "sha256": "376e6a2b487e7c7c7255fa2ba14f8e5482a02e8e59d347b0b6f23ac69a4ba7c5",
      "version": "2"
    },
    "contract": {
      "sha256": "9d1acfd88c8e24ce9f88583d0b71aa84714abd18edef748e729a22bfb2941b0e",
      "version": "2"
    },
    "mapping": {
      "sha256": "cec6324706195311f0eb4cece49282e55a77571b32bb70728370c8c817dd6834",
      "version": "2"
    },
    "spec_id": "spec-1d5032be-134e-4913-aa5b-0c923af35adb"
  },
  "state": "In Progress",
  "task_id": "task-766cc10e-7f5c-4009-8479-a95387073528",
  "title": "conformance 被测面适配外部项目（REQ-14：F-12 bootstrap 解耦 aidev 本体 + interfaces surface 声明 + 外部 SUT 凭据注入 + c2 schema/编写规范同步 + client zip 重发行，P0 阻断外部项目 verify）",
  "updated_at": "2026-12-04T04:42:33.650Z",
  "void_reason": null
}
---
# conformance 被测面适配外部项目（REQ-14：F-12 bootstrap 解耦 aidev 本体 + interfaces surface 声明 + 外部 SUT 凭据注入 + c2 schema/编写规范同步 + client zip 重发行，P0 阻断外部项目 verify）

## 任务说明

# T39 task-draft — conformance 被测面适配外部项目（REQ-14，P0）

- 任务：task-766cc10e-7f5c-4009-8479-a95387073528（spec-1d5032be-134e-4913-aa5b-0c923af35adb，Draft 未冻结）
- 需求锚：iteration-3-platform REQ-14（P0，dogfood F-12，novel foundation verify 整体阻断）
- 起草：agent-t39（2026-12-04，返场第二轮）；verifier=operator、confirmed_by=nfsnyy（三身份互异）
- 交付物：`draft/acceptance-card.json` + `draft/contract.json` + `draft/mapping.json` + 四红案用例（`case-conformance-external-sut.py` / `case-conformance-signet-guard.py` / `case-conformance-override.py` / `case-surface-schema-c2.py`）+ 公共夹具 `t39_probe.py` + 红态证据 `evidence/red-smoke.log`。
- 历史件：`evidence/dispatch-card-v2.md`（起草轮一设计文档，内容已并入本文，作废保留勿删）。

## 0. owner 裁决（已定论，烘焙进三件套，勿再列裁决项）

- **A**：surface 两 kind 全做（asgi + http）。
- **B**：无 surface 声明且无 CLI/env 覆盖、缺省分支不适用时硬失败人话化，新错误码 `verify.conformance_surface_undeclared`（消息指引补覆盖通道或 refreeze 声明 surface）。
- **C**：工厂 `factory(repository: str) -> ASGI 可调用`（位置单参，外部项目可忽略实参）；凭据钩子 `hook(task_id: str, repository: str) -> dict`，返回键恰好 `{user_token, sigt, session_cookie}`，值 None=该族占位；`credentials` 省略合法=全族占位。
- **D**：client zip `0.2.0→0.3.0` minor，走既有 `/api/client-package` 分发面，不新增通道。
- **搭车**：#38①「interfaces 写端点探测口径」成文入 §2.1（T23 方法学：{user}/{name} 模板、最小合法请求体合成、探测账号事后清理）；operator skill 条款不搭（本批不动 skill 文本）。

## 1. 背景与根因（已核实，非假设）

`verify --execute` 的 conformance 本机探测对被测对象做了 signet 平台本体假设：

- `signet_client/local_verify.py:392-413` CONFORMANCE_BOOTSTRAP 硬编码 `from aidev import authn` / `from aidev.web.app import create_app` / `create_app(repository)` / `create_session` / `mint_sigt`；
- `:449` PYTHONPATH 仅注入 code_root（被测 worktree），外部项目 worktree 无 aidev → `ModuleNotFoundError`（verify.conformance_failed）；
- `:525` 无条件调用、无 skip/覆盖通道——凡 interfaces 非空的外部任务 verify 必炸。

举一反三（operator 已核，起草方复核属实）：耦合仅此一处。`aidev/conformance.py:144-153` 探测传输本已支持 str surface（base URL HTTP 探测）；`:84-99` check_contract 引擎项目无关；execute_cases_locally / build_code_worktree / results 装配均项目无关（novel 36 机测全绿实证）；服务端无平行 conformance 实现。

owner 裁定（零特判）：项目代码不得针对 signet 特化；signet 要管理也只是普通项目，走同一 surface 声明范式。

## 2. 实现范围（实现轮按此施工）

### 2.1 interfaces 增可选 surface 声明（bootstrap 全通用化）

contract.interfaces 增可选键 `surface`：

```json
"surface": {"kind": "asgi", "app": "novel_platform.web:build_app", "credentials": "novel_platform.testing:conformance_credentials"}
"surface": {"kind": "http", "base_url": "http://127.0.0.1:8100"}
```

- kind=asgi：`app`=ASGI 工厂 dotted path（`module:attr`），`credentials`=凭据钩子 dotted path（可省略，省略=全族占位），均由 bootstrap 用 importlib 自被测 worktree（code_root）装载；签名按裁决 C。
- kind=http：对 base_url 活实例 HTTP 探测，复用 conformance.py:144-153 既有 str surface 通道，引擎零改动。
- CONFORMANCE_BOOTSTRAP 重写为纯通用装载器：接收 surface 声明（数据）→ importlib 装载工厂/钩子 → configure_probes → check_contract。bootstrap 字符串内不得残留 `from aidev import authn` / `aidev.web` / `create_app(` / `mint_sigt` 字面量（AC-01 探针②机测钉死）。
- **signet 缺省 = 数据态 legacy surface 常量**（非代码分支）：local_verify 内 `LEGACY_DEFAULT_SURFACE = {"kind":"asgi","app":"aidev.web.app:create_app","credentials":"aidev.conformance:signet_probe_credentials"}`，契约无 surface 键且无覆盖时取用——bootstrap 代码路径因此零 signet 特化，signet 特殊性只存在于这份数据里。
- `aidev/conformance.py` 新增公开钩子 `signet_probe_credentials(task_id, repository)`：打包现 create_session/mint_sigt 逻辑，返回 `{user_token, sigt, session_cookie}`（裁决 C 签名）。

### 2.2 向后兼容缺省（退役口径 §15 #105）

无 surface 键且无覆盖时：若 code_root 含 `aidev` 包（signet 平台 checkout）→ 取 LEGACY_DEFAULT_SURFACE；否则 → `verify.conformance_surface_undeclared` 硬失败人话化（裁决 B）。缺省常量的代码注释标注 #105 退役口径（活跃契约全部显式声明之日删除）；本批不得新增任何依赖缺省路径的内容。

### 2.3 verify 时 CLI/env 覆盖通道（P0 解锁键）

- CLI：`verify --execute --conformance-surface '<json>'` + `--conformance-user-token <token>`；env 等价 `SIGNET_CONFORMANCE_SURFACE` / `SIGNET_CONFORMANCE_USER_TOKEN`；CLI 显式参数优先于 env。
- 落点：`run_conformance_locally(..., surface_override=None, user_token=None)` 新注入面；env 在函数内读取（kwarg 缺席时）。
- 语义：覆盖通道运行时替换契约 surface 声明 / 注入 user_token 探测凭据——在飞无声明契约（novel v3，21 端点 user_token 期 200/201）免 refreeze 直接复跑 verify。
- 凭据注入仅此通道；user_token 族为唯一需真实凭据族（sigt/session_cookie 占位值探 401 本已通用，conformance.py:156-163）。
- 覆盖来源留痕（contract | cli | env），供验收对账。

### 2.4 harness PYTHONPATH 修正

`local_verify.py:449` 改为 `code_root + os.pathsep + bundle_root + os.pathsep + 原 PYTHONPATH`：code_root 优先（保 signet 任务探测被测 worktree 代码，worktree 的 aidev 覆盖 bundle 副本）；bundle 根（signet_client 包的上级=client zip 解压根）兜底（外部 worktree 无 aidev 时 aidev.conformance 引擎自 bundle 可导入）。AC-01 主探针即此修正的红态证明。

### 2.5 c2 + 编写规范 §2.1 同步（F-08 教训：一次到位）

- `aidev/specs.py validate_interfaces` 增 surface 校验（并入既有 c2 门链）：surface 可选；在场必须 object；`kind` 必备 ∈ {asgi, http}；未知 kind/未知键拒；asgi 的 `app` 必备、`credentials` 可选，均 `module:attr` 形态；http 的 `base_url` 必备 http(s) URL 形态；一律 `c2.interfaces_invalid`，消息指向 `interfaces.surface.<键>`。
- `doc/三件套编写规范.md §2.1` 增：surface 键 schema 与两 kind 范式、CLI/env 覆盖通道、缺省退役口径（#105）警示、signet 新契约显式声明示例；signet 后续新契约按新范式强制显式声明。
- **搭车 #38①**：T23 写端点探测方法学成文入 §2.1（{user}/{name} 模板替换、POST 最小合法请求体合成、探测账号事后清理、写探测副作用纪律）——conformance.py 模块 docstring T23 段为事实源。

### 2.6 机测锚与计数钉

四红案见 §3 用例表；实现轮四案同型入 `tests/` quick 层，计数钉 34→38 随动（AC-02 探针④承载，与 T37 AC-08 计数钉同构）。

### 2.7 client zip 重发行

- `aidev.__version__` 0.2.0→0.3.0（minor：新增 surface 适配+覆盖通道，向后兼容在飞契约；api_version 不动，服务端 API 面无变）；
- 经 `aidev/distribution.py build_client_package` 出 zip（七件钉名成员+manifest 逐文件 sha256，既有机制零改动），走 `/api/client-package` 分发面；
- 发行说明含 novel operator 复跑指引：换 zip 后 `verify --execute --task-id task-fb97a80a... --conformance-surface '{"kind":"http","base_url":"http://127.0.0.1:<port>"}' --conformance-user-token <token>` 一条命令收尾（现场备妥：36 机测+人审+safety 复跑全绿、manual-results 就位）。

## 3. 用例表（红即规格目标；起草轮实测）

| case_id | 覆盖 | 红态（基线 HEAD=946e26e，evidence/red-smoke.log） | 实测时长 | timeout |
|---|---|---|---|---|
| case-conformance-external-sut | AC-01 | 红：外部 worktree 探测 ModuleNotFoundError（verify.conformance_failed）+ bootstrap 四处 signet 特化字面量 | <10s | 120 |
| case-conformance-signet-guard | AC-02 | 红：signet_probe_credentials 钩子缺席 + #105 注释缺席 + 计数钉 34≠38；**缺省分支守护子探针现行即绿**（零回退面） | ≈11s | 300 |
| case-conformance-override | AC-03 | 红：env 覆盖被无视（ModuleNotFoundError）+ surface_override/user_token kwarg 缺席 TypeError + undeclared 错误码缺席 | <10s | 120 |
| case-surface-schema-c2 | AC-04 | 红：非法 surface 八形态全不拒 + 规范文档八锚全缺席 | <5s | 120 |

- 四案均 <45s，无需拆案（§2.2 纪律对账过）。
- mapping 一案一行；AC-05 人工（文档质量 + zip 发行件人审）。
- fixture 纪律（§2.4）：四案 fixture 前置失败一律 ok:false+stage=fixture；ok:true 仅 stage=assert。
- allowed_env 按 Windows 宿主标准集（SIGNET_PLATFORM_REPO+9 项）；Linux 宿主 verify 时按 REQ-8 口径重声明。

## 4. 明确不做（范围闸 #47）

- §15 #105 缺省分支**删除**（偿还口径=活跃契约全部显式声明之日，本批仅保留+退役注释）；
- 服务端任何 API 面变更（api_version 不动）；skills/ 文本改动（operator skill 条款不搭车）；
- F-11 建议③ veto 冷却豁免等 §15 挂账项；#102② 活动项目持久化。

## 5. 纪律与环境

- 不 freeze、不宣布完成、不 push、不动 8000；人审账号面：verifier=operator、confirmed_by=nfsnyy、执行者=agent-t39（三身份互异）。
- 回归口径：快速层全绿 + 集成层影响面关联子集（signet_client/local_verify.py、signet_client/cli.py、aidev/conformance.py、aidev/specs.py、doc/三件套编写规范.md）；不自行扩全量。
- 基线 HEAD=946e26e；code_class=true（attest 口径 #55）；interface_class=false（零端点面变更，contract interfaces=null，surface schema 由 c2 案直调承载）。
