# T39 派活卡 v2（草案，待 owner 裁决 + operator 定稿冻结）

- 任务：task-766cc10e-7f5c-4009-8479-a95387073528（spec-1d5032be-134e-4913-aa5b-0c923af35adb，Draft 未冻结）
- 需求锚：iteration-3-platform REQ-14（P0，dogfood F-12，novel foundation verify 整体阻断）
- 起草：agent-t39（2026-12-04）；verifier=operator、confirmed_by=nfsnyy（三身份互异）
- v1→v2 变更：并入 REQ-13 已落地事实（F-07/F-08 c2 校验已加固）、owner 零特判裁定、§15 #105 退役口径；裁决项 A–D 附起草方建议。

## 1. 背景与根因（已核实，非假设）

`verify --execute` 的 conformance 本机探测对被测对象做了 signet 平台本体假设：

- `signet_client/local_verify.py:392-413` CONFORMANCE_BOOTSTRAP 硬编码 `from aidev import authn` / `from aidev.web.app import create_app` / `create_app(repository)` / `create_session` / `mint_sigt`；
- `:449` PYTHONPATH 仅注入 code_root（被测 worktree），外部项目 worktree 无 aidev → `ModuleNotFoundError`（verify.conformance_failed）；
- `:525` 无条件调用、无 skip/覆盖通道——凡 interfaces 非空的外部任务 verify 必炸。

举一反三（operator 已核，起草方复核属实）：耦合仅此一处。`aidev/conformance.py:144-153` 探测传输本已支持 str surface（base URL HTTP 探测），`:84-99` check_contract 引擎项目无关；execute_cases_locally / build_code_worktree / results 装配均项目无关（novel 36 机测全绿实证）；服务端无平行 conformance 实现。

owner 裁定（零特判）：项目代码不得针对 signet 特化；signet 要管理也只是普通项目，走同一 surface 声明范式。

## 2. 范围（实现项 1–7）

### 2.1 interfaces 增可选 surface 声明（bootstrap 全通用化）

contract.interfaces 增可选键 `surface`（缺省语义见 2.2）：

```json
"surface": {"kind": "asgi", "app": "novel_platform.web:build_app", "credentials": "novel_platform.testing:conformance_credentials"}
"surface": {"kind": "http", "base_url": "http://127.0.0.1:8100"}
```

- kind=asgi：`app` = ASGI 应用工厂 dotted path（`module:attr`），`credentials` = 凭据钩子 dotted path（签名见裁决项 C 建议），两者均由 bootstrap 用 importlib 自被测 worktree（code_root）装载。
- kind=http：对 base_url 活实例 HTTP 探测，复用 conformance.py:144-153 既有 str surface 通道，零引擎改动。
- CONFORMANCE_BOOTSTRAP 重写为纯通用装载器：读 surface 声明 → importlib 装载工厂/钩子 → configure_probes → check_contract。**bootstrap 内不得残留任何 `import aidev.web` / `authn` 字面路径**（aidev.conformance 引擎导入除外——它是测量仪器不是被测特化，经 2.4 PYTHONPATH 兜底可导入）。
- signet 自己的新契约按同一范式显式声明：`{"kind":"asgi","app":"aidev.web.app:create_app","credentials":"aidev.conformance:signet_probe_credentials"}`——把现有 create_session/mint_sigt 打包为公开钩子函数 `signet_probe_credentials(task_id, repository)` 落 aidev/conformance.py。这是"signet=普通项目"裁定的直接体现。

### 2.2 向后兼容缺省（退役口径 §15 #105）

契约无 `surface` 键时保留现行为（aidev 本体 in-proc + 进程内铸凭据），**仅服务在飞旧契约**；缺省分支代码注释标注 #105 退役口径（活跃契约全部显式声明之日删除）。本批不得新增任何依赖缺省路径的内容（新契约一律显式声明）。

### 2.3 verify 时 CLI/env 覆盖通道（P0 解锁键）

- CLI：`verify --execute --conformance-surface '<json 或 kind=.../base_url=...>'` + `--conformance-user-token <token>`；env 等价：`SIGNET_CONFORMANCE_SURFACE` / `SIGNET_CONFORMANCE_USER_TOKEN`。CLI 显式参数优先于 env。
- 语义：覆盖通道在运行时替换/补充契约 surface 声明与 user_token 探测凭据，**在飞无声明契约（novel v3，21 端点 user_token 期 200/201）免 refreeze 直接复跑 verify**。
- 凭据注入仅此通道；user_token 族为唯一需真实凭据族（sigt/session_cookie 占位值探 401 本已通用，conformance.py:156-163）。
- 覆盖来源须留痕：results/输出中标注 surface 来源（contract | cli | env），供验收对账。

### 2.4 harness PYTHONPATH 修正

`local_verify.py:449` 改为 `code_root + os.pathsep + bundle_root + os.pathsep + 原 PYTHONPATH`：

- code_root 优先——保 signet 任务探测被测 worktree 代码（worktree 里的 aidev 覆盖 bundle 内副本）；
- bundle 根（signet_client 包的上级目录，即 client zip 解压根）兜底——外部项目 worktree 无 aidev 时，aidev.conformance 引擎自 bundle 可导入。

### 2.5 c2 + 编写规范 §2.1 同步 surface schema（F-08 教训：一次到位）

`aidev/specs.py validate_interfaces` 增 surface 校验（并入既有 c2 门链）：

- surface 可选；在场必须为 object；
- `kind` 必备，∈ {asgi, http}；未知 kind / 未知键一律 c2.interfaces_invalid；
- kind=asgi：`app`/`credentials` 必备、非空字符串、dotted path 形态（`module:attr`，正则校验）；
- kind=http：`base_url` 必备、非空字符串、http(s) URL 形态；
- 校验错误消息人话化并指向 `interfaces.surface.<key>`。

`doc/三件套编写规范.md §2.1` 同步：surface 键 schema、两 kind 范式、CLI/env 覆盖通道说明、缺省分支退役口径（#105）警示、signet 新契约显式声明示例。§2.1 新范式自本批后 signet 后续新契约强制。

### 2.6 机测锚（红即规格目标；计数钉随动）

新增四案（quick 层，现值 34 → 38，tests 计数钉同步更新）：

1. **外部 SUT conformance 案**：测试内假 ASGI app（假工厂 dotted path）+ 假凭据钩子，走 kind=asgi surface 全程探测，验证 bootstrap 零 aidev 本体依赖（断言子进程内未 import aidev.web / aidev.authn）。
2. **signet 本体零回退案**：无 surface 键旧契约走缺省分支，探测行为与现状逐字节等价（守护在飞契约）。
3. **CLI/env 覆盖与凭据注入案**：无声明契约 + `--conformance-surface`/`--conformance-user-token`（及 env 等价、CLI 优先于 env）复跑 verify 走通；surface 来源留痕断言。
4. **surface schema c2 案**：良构两 kind 通过；缺 kind/未知 kind/未知键/asgi 缺 app/http 缺 base_url/形态非法各拒（c2.interfaces_invalid），错误消息指向声明键。

用例时长 lint：四案均进程内/短子进程，单案预估 <45s，无需拆案；若实现期实测超阈值按 §2.2 拆案范式拆。

### 2.7 client zip 重发行方案

verify --execute 为纯客户端执行，本批修复全在客户端 + c2 校验（服务端 freeze 门同步但非阻断面）——**106 novel operator 必须换新 zip 复跑 verify**。交付含：

- `aidev.__version__` 升版（建议见裁决项 D）；
- 经 `aidev/distribution.py build_client_package` 出 zip（七件钉名成员 + manifest 逐文件 sha256，既有机制零改动）；
- 发行说明：novel operator 换 zip 后一条命令收尾——`verify --execute --task-id task-fb97a80a... --conformance-surface '{"kind":"http","base_url":"http://127.0.0.1:<port>"}' --conformance-user-token <token>`（现场备妥：36 机测+人审+safety 复跑全绿、manual-results 就位）。

## 3. 裁决项（起草方建议，owner 裁）

- **A. surface 两 kind 全做 vs 只做 asgi**：**建议全做**。http kind 引擎侧零新码（conformance.py:144-153 已支持 str surface），增量只在 c2 校验几行 + bootstrap 分支几行；且 c2 schema 一次到位是 F-08 的直接教训，分两次做=两次 refreeze 语义漂移风险。
- **B. 无 surface 声明且无 CLI/env 覆盖时行为**：**建议硬失败人话化**（如 `verify.conformance_surface_undeclared`：「契约未声明 surface 且未提供 --conformance-surface/env 覆盖，conformance 无法确定被测面；旧契约请补覆盖通道或 refreeze 声明 surface」）。备选跳过留痕 deviation 弱化闸门，与 owner「零特判、不绕门」取向相悖，慎。
- **C. asgi 工厂/凭据钩子签名**：建议——
  - 工厂：`factory(repository: str) -> ASGI 可调用`。repository = 状态仓路径字符串（与现 create_app(repository) 实参对齐）；外部项目不需要状态仓可忽略实参。bootstrap 以位置实参单参调用。
  - 凭据钩子：`hook(task_id: str, repository: str) -> dict`，返回键恰好 `{"user_token","sigt","session_cookie"}`，值 = 凭据字符串或 None（None = 该族用占位值，conformance.py 既有行为）。缺钩子声明（credentials 省略）合法 = 全族占位值（纯 anonymous/占位探测场景）。
  - 备选（不推荐）：钩子返回含 task_id 的整包——task_id bootstrap 已知，无必要。
- **D. zip 版本号与发行通道**：建议 `0.2.0 → 0.3.0`（minor：新增 surface 适配 + 覆盖通道，向后兼容在飞契约；api_version 不动——服务端 API 面无变）；发行通道 = 既有 build_client_package zip + `/api/client-package` 分发面（T24 后唯一通道），不新增通道。

## 4. 搭车项（T37 close 路由表，owner 裁是否入批）

- operator skill 旅程自检条款候选：**仅当本批动 skill 文本才搭车**——本批范围 2.1–2.7 不触及 skills/ 文本，建议不搭，维持独立排期。
- #38①「interfaces 写端点探测口径」入编写规范候选：本批反正动 §2.1，**建议搭车**——同一节一次改完，避免文档二次开膛；内容=T23 已落地方法学（{user}/{name} 模板、最小合法请求体合成、探测账号事后清理）成文。

## 5. 纪律与环境

- 不 freeze、不宣布完成、不 push、不动 8000；歧义列裁决项等 operator。
- allowed_env 按宿主 OS 标准集（Windows 9 项现行不回退；Linux 标准集，REQ-8 口径）。
- 人审账号面：verifier=operator、confirmed_by=nfsnyy、执行者=agent-t39（三身份互异）。
- 回归口径：快速层全绿 + 集成层影响面关联子集（local_verify/conformance/specs 关联案）；不自行扩全量。
