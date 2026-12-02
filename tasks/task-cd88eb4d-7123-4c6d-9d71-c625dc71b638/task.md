---
{
  "code_class": true,
  "created_at": "2026-12-02T04:57:46.202Z",
  "lease": {
    "claimed_at": "2026-12-02T05:37:05.390Z",
    "claimed_by": "nfsnyy",
    "expires_at": "2026-12-03T05:40:14.987Z",
    "proposal_id": "proposal-9ef3f3aa-52af-46ed-b897-a8cafa219a60"
  },
  "owner": "nfsnyy",
  "req_items": [],
  "requirement": "iteration-3-platform",
  "spec_id": "spec-97e57817-863e-40d9-affe-824183e9acf8",
  "spec_pin": {
    "acceptance_card": {
      "sha256": "c8695b3e6f22bfbe606e11cc46761b871fa096d633fb61496819c3f496237e04",
      "version": "1"
    },
    "contract": {
      "sha256": "a3fb609e94dee72e6b66f94bf4316fe853459c3478369b79025b78218e74ce1e",
      "version": "1"
    },
    "mapping": {
      "sha256": "b9c0edebd1789f01e5d76a2a16419b525022ecc5faf2d5b13ae93e0e461922c5",
      "version": "1"
    },
    "spec_id": "spec-97e57817-863e-40d9-affe-824183e9acf8"
  },
  "state": "In Progress",
  "task_id": "task-cd88eb4d-7123-4c6d-9d71-c625dc71b638",
  "title": "T34 Linux 可移植性环境面（§15 #87）：allowed_env OS 双集 + local_verify env 装配条件化 + skills/hints 环境文本双 OS 口径",
  "updated_at": "2026-12-02T05:40:15.051Z"
}
---
# T34 Linux 可移植性环境面（§15 #87）任务草稿

> 本文档经 `contract.environment.dependency_files` 声明为 `task-draft.md` 资产，freeze 时并入权威 task.md 正文。
> 范围 = 设计稿 §15 #87 四面中 a/b/c 三面（派活卡钉名）：a) allowed_env OS 双集、b) local_verify env 装配条件化、c) 环境文本双 OS 口径；d)（skill-distribution / cli-client-distribution 衔接）仅作遗留说明（§8），非本案交付。
> 本案为**环境约定/文本面任务**（净室白名单约定 + CLI 本机执行器装配 + 双 skill/规范文本）——行为锚与文本锚并举，语义变更类硬闸失效面盘点见 §7。

## 1. 背景与债务口径（§15 #87 原文锚 + 材料锚只读核对）

**#87 原文（状态仓 design/迭代3-平台产品化设计.md :348，2026-12-02 owner 提出+operator 逐面核实）**：Linux 部署缺口——服务/CLI 代码面 OS 干净（aidev/+signet_client/ 无 msvcrt/winreg/ctypes/creationflags），耦合全在环境约定与经验文本：②contract `environment.allowed_env` 标准 9 项为 Windows 语义（6 项 Linux 不存在，local_verify.py:226 按 `if name in os.environ` 过滤后环境饥饿，TEMP/TMP 在 Linux 惯例为 TMPDIR），且 9 项被 operator SKILL §147 钉名、tests/test_operator_skill.py:10 锚断言钉死、每份冻结 contract.json 环境节沿行；③local_verify.py:443 HOMEDRIVE 盘符截断为 Windows 专属；④skills 双件+hints.md 沉淀 Windows/Git Bash 经验（C:/ 路径形态、taskkill //PID、env C:/ 形态铁律等），Linux worker 照单抓药会踩空。偿还方向 a/b/c/d 与派活卡范围一致。

**材料锚只读核对结论（起草轮逐锚实证）**：

| 锚 | 核对结论 |
|---|---|
| signet_client/local_verify.py:225-226 | `clean_environment` 字面 honoring（`{name: os.environ[name] for name in allowed_env if name in os.environ}`）——本案 must-not：不得改自动并集，净室纪律 |
| signet_client/local_verify.py:276 | `execute_cases_locally` 净室逐案执行（allowed_env→子进程 env 唯一来源） |
| signet_client/local_verify.py:440-444 | conformance bootstrap env 装配：USERPROFILE/HOME/HOMEDRIVE/HOMEPATH 无条件注入 + HOMEDRIVE 盘符截断（`str(home)[:2] if str(home)[1:2]==":"`）——b 面债务本体 |
| skills/aidev-operator/SKILL.md:147 | §7 对账清单第 5 条「`allowed_env` 含标准 9 项 `PATH/SYSTEMROOT/...`（债务 #21）」——a 面钉名行 |
| tests/test_operator_skill.py:9-12,84-86 | `STANDARD_ENV` 9 项定义 + `test_standard_allowed_env_documented` 逐名断言——锚断言同步面（改断言不加方法，计数钉 13 不破） |
| tests/test_verify_async_wiring.py:50-51 | 集成层冻结合同内联 Windows 9 项 allowed_env——使用面随行 |
| 状态仓 design §15 #87（:348） | 四面核实结论原文（上行） |
| hints.md（状态仓根，与工作区注入件 diff 一致） | Windows 经验 grep 实测：`C:/`×5 + `taskkill`×1 = 6 命中（:12 env C:/ 形态铁律、:14 taskkill //PID、:20-23 本机部署坐标 C:/ 路径与 8000 启动行）；**cygwin 字面零命中**（见偏差-1） |
| 需求 iteration-3-platform | status=confirmed，REQ-8 判据条目在场（#87 全三面语义）——c6 前置已就位（§5-12） |
| 平台仓 HEAD | 44bc49e（T33 v2 已落地），工作副本仅既有未跟踪 zip |

**既有双 OS 安全面（无需动，核实留证）**：signet_client/http.py:52-57 `user_home()` 已 `os.name=="nt"` 条件化（本案 b 面参考修订与其同型）；tests/helpers.py:90-95,114-117 已 HOME+USERPROFILE 双注。

## 2. 交付（验收资产）

### 交付①：三件套（task-draft.md + acceptance-card.json + contract.json + mapping.json）

- 6 条 AC（AC-01~AC-05 机测 + AC-06【人工】）；#87 a/b/c 三面逐条入 AC 文本与行为锚。
- 5 机测案（case_t34_common.py 公共夹具 + 5 个案文件），interfaces 显式 null、operation_set=null。

### 交付②：净室冻结用例

- `case_t34_common.py`：平台仓定位（SIGNET_PLATFORM_REPO，禁硬编码）、双 OS 标准集自有钉值（与被测面独立）、静态锚/CLI 动词集/方法计数探针、§2.4 stage 纪律。
- 5 个案文件：见 §4 表。

### 交付③：hints-linux-addendum.md（hints.md Linux 节草案）

- hints 为状态仓文本，agent 不直接改——本草案为随案冻结资产，close 时 operator 评审落笔（落笔形态=并列新节，裁决项-11）。

### 交付④：裁决项清单（§9，等 operator/owner）

### 配套：两态冒烟记录（evidence/）

- run1 基线态（平台仓工作副本原样 HEAD 44bc49e）：目标红案红（AC-01 静态锚 24 枚缺席/在场、AC-02 L 分支三变量注入）、守护案绿（AC-03/AC-04/AC-05）——逐案日志 evidence/case-smoke-run1-*.log。
- run2 修后绿态：临时 git worktree 应用 §6 参考修订形态（apply_reference_edits.py，13 对 old→new 唯一匹配断言）录得，5 案全绿（快速层首跑红一次、案脚本修诊断面后复跑 5/5 绿——一次性抖动，偏差-8），平台仓工作副本全程零改动（git status 仅既有未跟踪 zip，证据随附）。

## 3. 接口

contract.interfaces 显式 null——本案无新增/变更端点、表单、事件负载：a 面为合同环境节约定与文档钉名（JSON 内容约定，非 schema 变更）；b 面为 CLI 本机执行器内部 env 装配（子进程环境变量集，非 API 面）；c 面为文本。若裁决项裁定须入声明面，按裁定 refreeze 补。

## 4. 机测规划（5 案 + task-draft.md + hints addendum）

| case_id | AC | 性质 | 探针要点 | 起草轮实测（run1 基线 / run2 修后） |
|---|---|---|---|---|
| case-allowed-env-dual-os-anchors | AC-01 | 目标红/修后绿（含随案资产在场守护） | 静态锚 7 面：①operator SKILL §7-5（按执行宿主 OS+Linux 集字面量+Windows 9 名在场；「含标准 9 项」旧措辞缺席）②tests/test_operator_skill.py 双集定义（STANDARD_ENV_WINDOWS/LINUX 在场、旧单集定义缺席）③wiring 使用面（双集名+os.name 在场、内联 "SYSTEMDRIVE" 字面量缺席）④troubleshooting 三条（Linux 6 项/Linux 覆盖 HOME/Windows-only/kill -9 在场；旧净室红措辞缺席）⑤agent SKILL §6.1（Windows-only+Linux POSIX 在场；旧铁律行缺席）⑥operator SKILL §3 两行（OS 标注在场；旧行缺席）⑥b doc/三件套编写规范 allowed_env 节（按宿主 OS+TMPDIR 在场）⑦hints addendum 在场守护（## 环境（Linux）/Linux 集字面量/kill -9/POSIX） | 红（24 锚，stage=assert）0.0s / 绿 0.0s，缺省 60s 口径内 |
| case-local-verify-env-conditional | AC-02 | 目标红/修后绿（含 W 分支守护） | in-proc mock：L 分支（委托对象钉 os.name=posix/sys.platform=linux + patch.dict Linux 形 environ）断言装配产物无 USERPROFILE/HOMEDRIVE/HOMEPATH、有 HOME、PYTHONPATH 以被测根开头、PYTHONUTF8=1、SIGNET_STATE_REPO 摘除〔基线红=三变量注入〕；W 分支（os.name=nt）守护 USERPROFILE/HOMEPATH=str(home)、HOMEDRIVE=盘符截断、SIGNET_STATE_REPO 摘除 | 红（L 分支 3 断言）0.1s / 绿 0.2s，缺省 60s 口径内 |
| case-windows-set-guard | AC-03 | 现行即绿（must-not 守护） | ①Windows 9 项零回退（SKILL 文本 9 名 + tests 锚 Windows 集定义集合恰为 9 项，getattr 双名回落）②clean_environment 字面语义（in-proc：缺席跳过/不并集）+ 源码锚 `if name in os.environ` ③计数钉 tests 10/13 + 快速层 collect 34 ④CLI 动词集 23/12 + sigt-reissue 硬拒 --actor | 绿 3.0s / 绿 4.2s，缺省 60s 口径内 |
| case-wiring-usage-follows | AC-04 | 现行即绿（使用面行为承载） | 子进程 python -m unittest tests.test_verify_async_wiring -v（cwd=平台仓）rc=0 + OK 结算——冻结合同 allowed_env 按宿主 OS 取集后 T16 全链路（本机执行→上传→Verified）零回退；Linux 宿主执行自动走 Linux 集 | 绿 57.2s / 绿 85.9s，声明 timeout 300 |
| case-quick-layer-green | AC-05 | 现行即绿（回归守护） | 子进程 python -m tests.run quick（cwd=平台仓）整层绿，末行 ok:true+count=34——双集锚断言对改写后 SKILL 文本转绿（drift 锚真实红绿承载） | 绿 71.2s / 绿 75.0s，整层执行类声明 timeout 600 |

时长口径（§2.2）：AC-01/02/03 缺省 60s 口径内；AC-04 声明 timeout_seconds=300（standalone 探针 98.0s/run1 案内 57.2s 抖动面按上限声明，T33 先例）；AC-05 整层执行类（T24/T26/T33 先例，单探针不可按案拆）声明 timeout_seconds=600。最终声明值以 freeze 前复测为准（裁决项-7）。

## 5. 验收字面环境与红态说明

1. SIGNET_BASE_URL=被测服务自引用（字面环境钉名；本案五案全部 in-proc/子进程，不占用 8000、不需常驻活体服务——AC-04 wiring 单测自起 in-proc 服务实例，与 T27/T28/T30/T32/T33 in-proc 口径同）。
2. SIGNET_STATE_REPO=可弃置状态仓克隆（字面环境钉名；本案五案均不读状态仓内容——AC-04 单测夹具自建临时状态仓）。
3. SIGNET_PLATFORM_REPO=平台仓工作副本（夹具 sys.path + 子进程 cwd + 静态锚读取面），禁硬编码绝对路径；run2 指向临时 git worktree（应用 §6 参考修订），平台仓工作副本全程零改动（git status 证据随附）。
4. **allowed_env=Windows 标准 9 项 + SIGNET 三件套 + PYTHONUTF8——本 contract 按执行宿主 OS=Windows 声明（#87 新口径首例）**；Linux 宿主执行 verify 时须以 Linux 标准 6 项重声明（refreeze 通道，裁决项-5）。全部 Python 资产 py_compile。
5. 红态声明（§2.4 纪律）：AC-01/AC-02 目标红=现行文本/行为即债务本体（stage=assert 真红非 fixture 假绿；起草轮 run1 逐案留证 evidence/case-smoke-run1-*.log）；AC-03/AC-04/AC-05 现行即绿守护案；run2 绿态同口径留证 evidence/case-smoke-run2-*.log。
6. 终态 verdict 纪律：ok:true 必带 stage=assert；fixture 前置失败 ok:false+stage=fixture；验收对账先剔除 stage=fixture 型。（起草轮实证一次：env 条件案首跑因 patch.dict 窗口内取 SIGNET_PLATFORM_REPO 致 KeyError，按 fixture 呈报、修案后复跑——stage 纪律有效拦截假绿。）
7. 分层归类（T26 口径）：AC-01~AC-03 为静态/in-proc 面、AC-04 为集成层单案、AC-05 为快速层整层执行；回归口径=快速层全绿（AC-05 承载）+ 集成层影响面关联子集——影响面=signet_client/local_verify.py + skills/aidev-operator/SKILL.md + skills/aidev-operator/references/troubleshooting.md + skills/aidev-agent/SKILL.md + doc/三件套编写规范.md + tests/{test_operator_skill.py,test_verify_async_wiring.py}，关联集成案=test_verify_async_wiring（AC-04 承载）；禁无差别"全量回归"。
8. **ship 形态（main 禁直推新规）**：交付面=signet_client/local_verify.py + skills 双件 + troubleshooting.md + doc/三件套编写规范.md + tests 两件，全部平台仓跟踪文件；平台仓改动走 feature/<名> 分支 → push → PR → 合并（2026-12-01 owner 裁定，hints :202）；verify 指纹与 close --ship 衔接按 T33 先例口径（裁决项-8 随 T33 裁定沿用）。实现轮期间平台仓工作副本须保持仅本任务改动（在飞互斥）。平台仓文本变更后 8000 常驻实例须重启，/api/skill 与 /api/norms/ 分发面才供新文本（norms 事实源=平台仓 doc/，distribution.py:5）。
9. 编排副作用声明：AC-02 夹具临时目录随案即弃（mock 截获，不真起子进程不真建 git 仓）；AC-04 单测自含临时状态仓/工作区（helpers WorkflowTestCase 自清理）；AC-05 子进程跑快速层（tests 自含夹具）；无跨案残留、不碰开发主状态仓与真实 HOME。
10. code_class：本案含平台仓代码面改动（local_verify.py 装配逻辑 + tests 断言锚）——code_class=true，attest 口径=#55（builtin 无 code_repo 豁免 attest，verify results 不携 code 段），freeze 后由 operator 簿记补旗标（裁决项-9）。
11. 基线 HEAD=44bc49e（T33 v2 已落地）；8000 常驻实例若运行须为本案 ship 后重启方可在 /guide、/api/skill、/api/norms/ 见到新文本（AC-06 人工走查前置）。
12. **c6 追溯闸前置（已就位，freeze 前对账确认）**：本案任务挂 iteration-3-platform——需求 status=confirmed 且 REQ-8 判据条目在场（#87 全三面：allowed_env 双集/local_verify 装配条件化/skills+hints 双 OS 口径），本案 AC 锚全部预挂 REQ-8；派活卡 c6 注记「REQ-8 条目 owner 页面确认、freeze 前完成」——freeze 前由 operator 对账确认页面确认状态（裁决项-8）。
13. 计数钉（AC-03）：tests/test_skill.py=10、tests/test_operator_skill.py=13 方法计数、快速层 34 案、双 CLI 动词集 operator 23/agent 12——沿用 T33 钉值（本案零增删动词/测试方法，drift 新锚并入既有方法），起草轮实测，freeze 前复测钉入（裁决项-6）。
14. 裁决项（等 operator/owner，§9）：Linux 标准集构成；人工走查项形态（新机器部署实走查可挂起合并）；历史合同不动口径；平台判定面；本 contract allowed_env 声明口径；计数钉；timeout 声明值；c6 对账；code_class/attest；ship 形态沿用；hints addendum 落笔形态；人审账号面。

## 6. 参考修订形态与偏差节

> 实现轮参照，非冻结钉名——AC 只钉行为锚，不钉实现措辞全文。apply_reference_edits.py（工作区工具，非冻结资产）含 13 对 old→new 唯一匹配断言（7 文件），run2 绿态即由其应用于临时 git worktree 录得（平台仓工作副本零改动）。

### 参考修订形态（逐文件）

**① skills/aidev-operator/SKILL.md §7-5（a 面主修）**：「含标准 9 项」单集钉名 → 「按执行宿主 OS 取标准集（#87/T34）——Windows 标准 9 项 …（债务 #21）不回退，Linux 标准 6 项 `PATH/HOME/USER/LANG/LC_ALL/TMPDIR`；历史已冻结合同不动，新合同按执行宿主 OS 声明对应集」。

**② skills/aidev-operator/SKILL.md §3 两行（c 面）**：:102 C:/ 示例补（Windows/Git Bash 形态示例；Linux 宿主用 POSIX 绝对路径）；:106 Git Bash 铁律改「环境变量路径形态按宿主 OS」双 OS 口径（Windows-only 铁律标注 + Linux 直用 POSIX 绝对路径）。

**③ skills/aidev-operator/references/troubleshooting.md 三条（c 面）**：净室红条目改双 OS 标准集口径；私有 HOME 条目补 Linux 覆盖 HOME；taskkill 条目 Windows-only 标注 + Linux `kill`/`kill -9` 对应。

**④ skills/aidev-agent/SKILL.md §6.1（c 面）**：Git Bash C:/ 铁律改双 OS 口径（同②措辞族）。

**⑤ tests/test_operator_skill.py（a 面锚同步）**：`STANDARD_ENV` → `STANDARD_ENV_WINDOWS`（9 项原值不动）+ `STANDARD_ENV_LINUX`（6 项新钉）；`test_standard_allowed_env_documented` 断言改双集逐名 + Linux 集字面量 +「按执行宿主 OS」——并入既有方法，计数钉 13 不破。

**⑥ tests/test_verify_async_wiring.py（a 面使用面随行）**：import 双集（包/直跑两形态回落）；合同 allowed_env 改 `["SIGNET_BASE_URL"] + (STANDARD_ENV_WINDOWS if os.name == "nt" else STANDARD_ENV_LINUX)`。

**⑦ signet_client/local_verify.py（b 面主修）**：conformance env 装配——HOME 双 OS 注入；USERPROFILE/HOMEDRIVE/HOMEPATH 收进 `if os.name == "nt":` 分支（HOMEDRIVE 盘符截断随行）；与 signet_client/http.py user_home 同型。

**⑧ doc/三件套编写规范.md §2（c 面，起草轮补获）**：allowed_env 系统变量示例「（PATH/SYSTEMROOT/USERPROFILE…）按需加」→「按宿主 OS 标准集按需加（#87：Windows 9 项 / Linux 6 项 …）」。

### 偏差节（核实校正与处置）

1. **cygwin 条目核实偏差**：派活卡与设计稿 #87 ④「cygwin 崩溃处置」在 hints.md 无字面命中（grep -i cygwin=0，状态仓全仓仅设计稿 #87 条目自身出现该词）——实际对应物=troubleshooting.md:20 MSYS/taskkill 条目（Git Bash 里 kill 对非 MSYS 进程无效）；本案按实有文本落锚（③），hints addendum 补 Linux kill 对应。
2. **「8 处」口径核实**：hints.md 实测 6 命中（`C:/`×5、`taskkill`×1；行 :12/:14/:20/:21/:22/:23）——「8 处」为 skills 双件+hints 合并口径约数；本案按逐文件精确清单落锚（§7），双 skill 侧另有 operator SKILL :102/:106、agent SKILL :114、troubleshooting :12/:17/:20 六行。
3. **AC-02 不钉实现形态**：净室案经 mock subprocess.run 截获真实装配产物断言，不钉是否抽 helper/函数名；平台判定 mock 面=os.name+sys.platform 双钉（委托对象手法，不污染全局 os.name——pathlib 按宿主真实 os.name 实例化，文件系统操作不受影响）；实现轮判定面若超出 os.name/sys.platform，本案即红、走 refreeze 对账（裁决项-4）。
4. **USERPROFILE 断言须控 os.environ**：宿主为 Windows，dict(os.environ) 自带 USERPROFILE——L 分支以 patch.dict(clear=True) 构造 Linux 形环境，否则假红/假绿（起草轮首跑另实证 patch.dict 窗口内取 SIGNET_PLATFORM_REPO 致 KeyError，按 fixture 呈报修案——§5-6）。
5. **wiring 案时长抖动 → 声明 300**：起草轮 standalone 探针 98.0s、run1 案内 57.2s（负载面抖动）——按上限宽松化声明（T33 先例），不拆案（T16 全链路单测不可按探针拆）。
6. **本 contract allowed_env 按 Windows 宿主声明**（新口径首例）：verify 若跨 Linux 宿主执行须 refreeze 换 Linux 集（裁决项-5）；历史已冻结合同不动（裁决项-3）。
7. **doc/三件套编写规范.md 纳入 c 面**（派活卡「双 skill 环境相关行」字面外补获）：allowed_env 编写规范的系统变量示例为 Windows 口径，同属 #87 ④「环境文本」失效面——按 #47 口径记录证据+建议，范围裁定归人（裁决项-10 随 c 面一并确认）。
8. **run2 快速层首跑红（一次性，复跑 5/5 绿）**：run2 快速层首跑 verdict ok:false（count=34）——unittest TextTestRunner 失败明细走 stderr，而案脚本旧版只扫 stdout（诊断弱点），失败明细未捕获、当次原因未定；案脚本已修（stdout+stderr 双流扫描），此后同 worktree 直跑 2 轮 + 三连探针 + 修后案体重录 run2 全绿（5/5）。按一次性抖动披露；verify 若复现，新案脚本将捕获 FAIL/ERROR 明细行（stderr）供对账。

## 7. 失效面盘点（硬闸：语义变更类必附）

- **① operator SKILL §7-5（:147）**：「含标准 9 项」单集钉名——#87 落地后为假话；AC-01 锚①承载改写。
- **② operator SKILL §3 环境约定（:102/:106）**：C:/ 示例与 Git Bash 铁律未标 OS——Linux worker 照单抓药踩空；AC-01 锚⑥承载。
- **③ operator references/troubleshooting.md（:12/:17/:20）**：净室红条目单集口径、私有 HOME 条目 Windows 单口径、taskkill 条目缺 Linux 对应；AC-01 锚④承载。
- **④ agent SKILL §6.1（:114）**：Git Bash C:/ 铁律未标 OS；AC-01 锚⑤承载。
- **⑤ tests/test_operator_skill.py（:9-12/:84-86）**：STANDARD_ENV 单集锚——a 面锚同步本体；AC-01 锚② + AC-03 守护①承载。
- **⑥ tests/test_verify_async_wiring.py（:50-51）**：内联 Windows 9 项——Linux 宿主跑集成层即环境饥饿；AC-01 锚③ + AC-04 行为承载。
- **⑦ signet_client/local_verify.py（:440-444）**：conformance env 装配 Windows 无条件注入——b 面本体；AC-02 行为承载。
- **⑧ hints.md Windows 经验 6 命中行**（:12/:14/:20-23，状态仓文本）：不入机测面——hints-linux-addendum.md 草案承载，close 时 operator 落笔（AC-06 人工①）。
- **⑨ doc/三件套编写规范.md §2 allowed_env 节**（补获）：系统变量示例 Windows 口径；AC-01 锚⑥b 承载。
- **⑩ 历史已冻结合同（状态仓 specs/ 各版 contract.json 环境节）**：allowed_env 9 项沿行——**不动**（spec_pin 钉死，改即 hash 漂移；裁决项-3 口径确认）；新合同按执行宿主 OS 声明（本案 contract 为首例）。
- **⑪ 设计稿 §15 #87 退役注记**：随 close 由 owner 确认（AC-06 人工②）。
- **⑫ 既有双 OS 安全面（http.py user_home / tests/helpers.py 双注）**：无需动，核实留证（§1 表末行）——防实现轮误改。
- **⑬ skill-distribution / cli-client-distribution 两需求**：Linux 自举衔接点——非本案契约，遗留说明 §8（#47 范围闸）。

## 8. 遗留说明（d 面衔接，非本案交付）

§15 #87-d 原文：「与既有需求 skill-distribution / cli-client-distribution（分发到别的环境）衔接——分发包的安装/自举说明须含 Linux 路径」。衔接点登记（两需求立项时以本案冻结件为输入锚）：

- **skill-distribution**：skill 分发包的安装/自举说明（落盘位置、CLI 相对定位、环境变量示例）须双 OS——本案 c 面改写的双 skill 环境行与 hints addendum 为其文本面输入；operator/agent skill 经 /api/skill 分发（事实源=平台仓 skills/），新文本随本案 ship+服务重启即对分发面生效。
- **cli-client-distribution**：CLI 客户端分发到 Linux worker 的自举（包安装、python 入口、sigt 文件 @文件 读取、env 形态）——本案 b 面（local_verify env 装配条件化）保证 CLI verify --execute 在 Linux 宿主可用（conformance bootstrap 不再注入 Windows 专有变量）；a 面 Linux 标准集为其 contract 模板提供钉名；AC-04 wiring 案在 Linux 宿主执行时自动走 Linux 集（同一断言面）。
- **挂起合并建议**：owner 新机器（Linux）部署实走查可与上述需求的部署验证合并（裁决项-2 形态）。

## 9. 裁决请求（必列，等 operator/owner）

1. **Linux 标准集构成**：推荐 6 项 `PATH/HOME/USER/LANG/LC_ALL/TMPDIR`——PATH（子进程可执行解析与案内再 spawn 必需）、HOME（Linux 用户态唯一 home 来源：Path.home()/git config/~/.signet）、USER（登录名，git 身份回落与工具链）、LANG/LC_ALL（locale——缺省 POSIX/C 下子进程链路中文 JSON 结算退化；PYTHONUTF8 只管解释器自身）、TMPDIR（tempfile 的 Linux 惯例变量，对应 Windows TEMP/TMP）。备选增补 SHELL/TERM/XDG_*/DISPLAY 不推荐（净室非交互最小够用，与 Windows 9 项「够用最小」同构）；数量不对齐（6 vs 9）属正常——集合按 OS 语义各自最小。请示确认。
2. **人工走查项形态（卡面给定候选）**：推荐——AC-06 人工项含「新机器 Linux 部署实走查」子项，允许 owner 裁定**挂起合并**（与 skill-distribution / cli-client-distribution 的部署验证合并走查，不挡本案 close）；其余子项（hints addendum 落笔确认/失效面处置/裁决落摘要）当场走查。请示裁定。
3. **历史合同不动口径**：已冻结合同 allowed_env 9 项不回改（spec_pin 钉死）；新口径只约束新冻结/refreeze 合同；历史合同须在 Linux 宿主复跑时走 refreeze 重声明。请示确认。
4. **平台判定面**：推荐 `os.name == "nt"` 单点判定（与 http.py user_home 同型）；净室案 mock 面=os.name+sys.platform 双钉——实现轮若选其它判定面（platform.system() 等），AC-02 即红，须 refreeze 对账。请示确认。
5. **本 contract allowed_env 声明口径**：Windows 9 项+SIGNET 三件套+PYTHONUTF8（执行宿主=Windows）；Linux 宿主 verify 时以 Linux 6 项重声明（refreeze）。请示确认。
6. **计数钉口径**：13/10/34 + operator 23/agent 12 沿用 T33 钉值（本案零增删动词/测试方法；drift 新锚并入既有方法）——确认；若实现轮新增快速层测试方法，freeze 前复测改钉并披露。
7. **timeout_seconds 声明值**：AC-04=300 / AC-05=600（§4 实测依据）；其余缺省 60s 口径内——确认。
8. **c6 对账**：需求 iteration-3-platform confirmed + REQ-8 条目在场（派活卡注记「owner 页面确认，freeze 前完成」）——freeze 前 operator 对账页面确认状态，确认本案 AC 锚 REQ-8 命中。
9. **code_class 旗标与 attest 口径**：code_class=true；builtin 豁免 attest、verify results 不携 code 段（#55）——确认。
10. **c 面文本改写范围**：含起草轮补获的 doc/三件套编写规范.md §2（偏差-7）——确认纳入；双 skill/troubleshooting 改写措辞以参考修订为推荐（AC 只钉 OS 标注/Linux 对应在场锚，不钉措辞全文）。
11. **hints addendum 落笔形态**：推荐并列新节「## 环境（Linux）」（现 Windows 节原样保留，最小面）；备选=按 OS 分节重构既有节（面大，不推荐）——close 时 operator 落笔前 owner 确认。
12. **ship 形态**：沿用 T33 裁定口径（feature 分支 → push → PR → 合并；verify 指纹对分支工作副本；close --ship 衔接同 T33）——确认。
13. **人审账号面规划（#73）**：本任务执行者=agent-t34；verify 时 verifier ≠ confirmed_by ≠ agent-t34，confirmed_by 由 owner 本人（nfsnyy）担任（T30 修门后同身份点确认不撞门）——按派活卡执行，确认。
14. 本案歧义一律 refreeze 通道，不口头裁定（#24 合规）。
