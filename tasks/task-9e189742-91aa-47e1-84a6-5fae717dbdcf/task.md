---
{
  "code_class": true,
  "created_at": "2026-12-02T07:09:51.500Z",
  "lease": {
    "claimed_at": "2026-12-02T07:47:00.289Z",
    "claimed_by": "nfsnyy",
    "expires_at": "2026-12-03T07:47:00.289Z",
    "proposal_id": "proposal-df990536-ce43-4b0f-a1c0-68fcd1ed0fd7"
  },
  "owner": "nfsnyy",
  "req_items": [],
  "requirement": "iteration-3-platform",
  "spec_id": "spec-c8fa3e0f-a595-40a8-a6ab-925d08d34c69",
  "spec_pin": {
    "acceptance_card": {
      "sha256": "79f429dbeb6c7dec98d399edbed5db8e67e16dd912afb14f869c778817f1fbb3",
      "version": "1"
    },
    "contract": {
      "sha256": "2308fad1621cb5c107d68f38de5ed974d0182864444c5fe07fbee971454c3e42",
      "version": "1"
    },
    "mapping": {
      "sha256": "740cdf3e0e210f97d3d108914a03caf02623507152f5513fc3a1b7ceefea7339",
      "version": "1"
    },
    "spec_id": "spec-c8fa3e0f-a595-40a8-a6ab-925d08d34c69"
  },
  "state": "In Progress",
  "task_id": "task-9e189742-91aa-47e1-84a6-5fae717dbdcf",
  "title": "T35 部署验证缺陷修复与同类全扫（§15 #89/#90 + OS 移植审计）：askpass 执行位 + 注册既有账本拒止 + 权限/路径语义全仓审计 + 核查清单制度化",
  "updated_at": "2026-12-02T07:47:00.289Z"
}
---
# T35 部署验证缺陷修复与同类全扫（§15 #89/#90 + OS 移植审计）任务草稿

> 本文档经 `contract.environment.dependency_files` 声明为 `task-draft.md` 资产，freeze 时并入权威 task.md 正文。
> 范围 = 设计稿 §15 #89/#90 两条目 + owner 举一反三硬要求（REQ-9 四面）：①#89 askpass 执行位、②#90 注册既有账本拒止、③同类缺陷全仓 OS 移植审计（审计表入档）、④OS 移植核查清单制度化素材。
> 本案为**缺陷修复 + 审计类任务**——行为锚（两态红绿）与事实锚（审计表与代码现状对账）并举；语义变更类硬闸失效面盘点见 §7（含 OS 移植审计表全表）。

## 1. 背景与债务口径（§15 #89/#90 原文锚 + 材料锚只读核对）

**#89 原文（状态仓 design/迭代3-平台产品化设计.md :350，2026-12-02 新机器部署实证）**：askpass 脚本缺执行位——bootstrap.py:181（_probe_clone 临时 askpass）与 credentials.py:148（项目常驻 askpass）均 write_text 后未 chmod +x——Windows 无执行位语义故全绿，Linux 下 git exec askpass 直接 EACCES（"cannot exec ... Permission denied"），凡 https_pat 凭证的注册探测克隆/项目 fetch/push 一律 project.state_repo_unreachable。T34 代码面核查只 grep 了 Windows 专有 API，未覆盖 POSIX 权限位语义。偿还=两处 write_text 后 os.chmod(script, 0o700)（Windows 无害）+ 机测锚（in-proc 断言脚本 mode）。

**#90 原文（同文件 :351，2026-12-02 部署验证仿真铁证 c2cd4c3）**：register_project 对含既有项目账本的仓会推 "Bootstrap project skeleton" 提交：project.json 身份改写、events.jsonl 全量清成骨架（35 行→1 行）、既有 requirements/specs 整目录删除、hints.md 模板覆盖。owner 真实仓仅因 #89 阻塞推送而幸免。偿还方向：①探测克隆后检查 project.json——存在且 project_id 不同即拒（project.existing_ledger，指引"迁移场景走专门通道"）；②骨架只补缺席文件（skip-if-exists），git add 改显式路径清单替代 -A；③既有仓引入（迁移）另立需求设计。**修复前禁止对既有账本仓走注册表单。**

**材料锚只读核对结论（起草轮逐锚实证）**：

| 锚 | 核对结论 |
|---|---|
| aidev/projects/bootstrap.py:181 | `_probe_clone` 内 `askpass.write_text(...)` 后**零 chmod**——#89 病灶①在场 |
| aidev/projects/credentials.py:148-152 | `write_askpass_script` write_text 后 `os.chmod(script, 0o600)`——chmod 在场但**无执行位**（0o600=rw-------）——#89 病灶②在场（与派活卡「两处补 chmod」字面略异：实为**一处补、一处 0o600→0o700**，偏差-1） |
| aidev/projects/bootstrap.py:199-269 | `register_project` 全程无 project.json 检查；:247 `run_git(target, ["add", "-A"])`；:243 skeleton_tree 落盘后提交推送——#90 病灶在场 |
| aidev/projects/bootstrap.py:75-121 | `skeleton_tree` 六件 write_text **无条件覆盖** + `append_jsonl(events.jsonl)`——skip-if-exists 修复面 |
| aidev/projects/registry.py:178-180,199-213 | `normalize_path_value`=lower+`/`→`\`+去尾（Windows 语义）；`is_platform_derived` 子路径判定 `platform_norm + "\\"` 字面反斜杠——审计维度 b 命中（消费方全仓唯一=validate_repo_url，A4 锚实证） |
| 部署现场 stderr（派活卡转述） | `fatal: cannot exec '...askpass.sh': Permission denied` + `could not read Username ... terminal prompts disabled`——与 #89 机理互证（askpass 不可 exec → git 回落终端提示 → GIT_TERMINAL_PROMPT=0 fail-closed） |
| 仿真毁账 diff（c2cd4c3） | 起草轮 Windows 侧同机理复现：骨架提交 `D README.md / D requirements/existing-req.md / D specs/existing-spec/spec.json / M events.jsonl(3→1) / M project.json(身份改写) / M hints.md`，远端树只剩六件骨架——与 c2cd4c3「events 35→1、身份改写、requirements/specs 删除、hints 覆盖」逐项同型（机理注记见偏差-2） |
| T34 冻结件（spec-97e57817/1） | allowed_env 双集先例（Windows 9 项声明+Linux 6 项重声明通道）、task-draft/hints-addendum 随案资产范式、两态冒烟 run1/run2 范式、计数钉 13/10/34+23/12——本案沿用 |
| 需求 iteration-3-platform | status=confirmed，REQ-9 判据条目在场（#89/#90+同类全扫+核查清单四面语义）——c6 前置已就位（§5-12）；派活卡注记「REQ-9 owner 页面确认进行中，freeze 前完成」 |
| 平台仓 HEAD | 9c5dce9（T34 已 ship），工作副本仅既有未跟踪 zip |

**既有双 OS 安全面（无需动，核实留证——防实现轮误改）**：signet_client/http.py:53 与 signet_client/local_verify.py:445 `os.name=="nt"` 条件化（T34 落地）；aidev/gitrepo.py run_git `encoding="utf-8", errors="replace"`（locale 免疫）；aidev/jsonio.py atomic_write_bytes=mkstemp+os.replace（POSIX 0o600 隐式落实）；aidev/specs.py:515 rmtree onerror=make_writable（Windows 只读处置先例）；aidev/distribution.py:162 zip 条目 0o755/0o644 属性；local_verify.py:233/237 与 runner.py:64/68 `shutil.which` 可执行解析（PATHEXT/PATH 双 OS 正确）。

## 2. 交付（验收资产）

### 交付①：三件套（task-draft.md + acceptance-card.json + contract.json + mapping.json）

- 6 条 AC（AC-01~AC-05 机测 + AC-06【人工】）；#89/#90/同类全扫/零回退四面逐条入 AC 文本与行为锚。
- 5 机测案（case_t35_common.py 公共夹具 + 5 个案文件），interfaces 显式 null、operation_set=null。

### 交付②：净室冻结用例

- `case_t35_common.py`：平台仓定位（SIGNET_PLATFORM_REPO，禁硬编码）、git 夹具（bare 远端/异账本仓/远端直读）、HOME 隔离（HOME+USERPROFILE 双注）、Windows 瞬时锁重试（register_with_retry）、§2.4 stage 纪律。
- 5 个案文件：见 §4 表。

### 交付③：OS 移植审计表（§7，举一反三硬要求载体）

- 四维（权限位/路径大小写/分隔符行尾/可执行解析）+复核维（专有 API/环境变量）全仓扫描，命中→本案修/§15 登记/无需动+理由，逐项落表；机测事实锚=case-os-port-audit-anchors A1~A5（表与代码现状对账，防表漂移）。

### 交付④：hints-portability-addendum.md（OS 移植核查清单草案）

- 六维核查清单（专有 API/环境变量/权限位/路径大小写/分隔符行尾/可执行解析）——hints.md 增补与 operator skill/troubleshooting 制度化素材；hints 为状态仓文本，agent 不直接改——本草案为随案冻结资产，close 时 operator 评审落笔（落笔形态=并列新节 + skill 增补去向，裁决项-6）。

### 交付⑤：参考修订形态（apply_reference_edits.py，实现轮参照）

- 9 对 old→new 唯一匹配断言（3 文件：bootstrap.py×5、credentials.py×1、registry.py×3），run2 绿态即由其应用于临时 git worktree 录得（平台仓工作副本零改动）。

### 配套：两态冒烟记录（evidence/）

- run1 基线态（平台仓工作副本原样 HEAD 9c5dce9）：目标红案红（AC-01 两处 chmod 缺席/0o600、AC-02 F1 应拒未拒+毁账实证+残留、AC-03 P1 normalize POSIX 语义 2 断言）、守护案绿（AC-02 F2/F3 回归面——F3 本轮呈回填变体绿（偏差-7）、AC-03 A1~A5/P2、AC-04、AC-05）——逐案日志 evidence/case-smoke-run1-*.log。
- run2 修后绿态：临时 git worktree 应用 §6 参考修订（apply_reference_edits.py 9 对唯一匹配断言）录得——首跑 AC-02 F1 红（参考修订首版闸读工作树缺陷，偏差-8），修正后复跑 5 案全绿（留证为修正后录制），平台仓工作副本全程零改动（git status 证据 evidence/run2-platform-repo-git-status.log）。

## 3. 接口

contract.interfaces 显式 null——本案无新增/变更端点、表单、事件负载：#89 为服务端内部脚本落盘权限位；#90 拒止复用既有注册端点的错误面（新错误码 project.existing_ledger 经既有 PlatformError→4xx 通道呈现，非 schema 变更——与 T17 族 project.* 错误码同型）；审计/清单为文本。若裁决项裁定错误码须入声明面，按裁定 refreeze 补。

## 4. 机测规划（5 案 + task-draft.md + hints-portability-addendum.md）

| case_id | AC | 性质 | 探针要点 | 起草轮实测（run1 基线 / run2 修后） |
|---|---|---|---|---|
| case-askpass-exec-bit | AC-01 | 目标红/修后绿 | P1 write_askpass_script：chmod 间谍（wraps 真 chmod）断言 0o700〔基线=0o600（十进制 384）〕+ POSIX st_mode&0o111；P2 _probe_clone（file:// 空 bare+https_pat 触发写盘分支）：同钉〔基线=零 chmod 调用〕；Windows 分支跳过 mode 断言（无执行位语义） | 红（2 断言）0.8s / 绿 0.9s，缺省 60s 口径内 |
| case-register-existing-ledger | AC-02 | 目标红/修后绿（含回归探针） | F1 异账本夹具仓→拒 project.existing_ledger+零 push（远端 sha 不变）+零残留（注册表/克隆空）〔基线红=应拒未拒+毁账实证：sha 推进、events 3→1、身份改写、注册表/克隆残留〕；F2 全新空仓→成功（record/克隆/单笔骨架提交/六件路径/新 id/单笔 registered）两态均绿；F3 非账本既有内容仓→骨架提交只触六件+README 在史原样〔基线=变体相关色（偏差-7），run1 本轮呈回填变体绿〕 | 红（F1 三组）20.4s / 绿 17.9s，声明 timeout 180（Windows 瞬时锁重试冗余，偏差-3） |
| case-os-port-audit-anchors | AC-03 | 事实锚现行即绿 + 目标红/修后绿 | A1 askpass 写盘点恰 2 处+shebang；A2 专有 API/shell=True 零命中；A3 秘密文件写盘通道（server-secret 显式 0600+users/pats/git-credentials atomic_write_bytes+mkstemp/replace 语义）；A4 normalize 消费方唯一面；A5 task-draft 审计表六维在档；P1 normalize POSIX 语义（mock registry.os 委托：不 lower/仅去尾斜杠/子路径分隔符随行）〔基线红=前 2 断言（第 3 断言子路径基线对称变换下巧合成立，修后为真语义承载）〕；P2 Windows 语义零回退守护 | 红（P1 2 断言）0.2s / 绿 0.9s，缺省 60s 口径内 |
| case-regression-guard | AC-04 | 现行即绿（must-not 守护） | ①计数钉 tests 10/13+快速层 collect 34+CLI 23/12+sigt-reissue 硬拒 --actor；②askpass 模板四锚/_shquote/git_auth_env 三件套/remote_auth_args/server-secret 0600 守护；③注册校验序五门（name/state/code 必填→嵌凭据拒→凭据供给先于可达性）in-proc 零 git 副作用；④骨架文件集六件/四目录/内容锚 | 绿 3.7s / 绿 4.4s，缺省 60s 口径内 |
| case-quick-layer-green | AC-05 | 现行即绿（回归守护） | 子进程 python -m tests.run quick（cwd=平台仓）整层绿，末行 ok:true+count=34——两 register 消费面（test_git_credential_hygiene/test_clone_maintenance 空 bare 夹具）与 askpass sh 直跑案零回退 | 绿 49.3s / 绿 47.9s，整层执行类声明 timeout 600 |

时长口径（§2.2）：AC-01/03/04 缺省 60s 口径内；AC-02 声明 timeout_seconds=180（三注册探针+Windows 瞬时锁重试冗余，run1 实测 19.5s/run2 21.3s，上限宽松化=T33/T34 先例）；AC-05 整层执行类（单探针不可按案拆）声明 timeout_seconds=600。最终声明值以 freeze 前复测为准（裁决项-8）。

## 5. 验收字面环境与红态说明

1. SIGNET_BASE_URL=被测服务自引用（字面环境钉名；本案五案全部 in-proc/子进程/本地 git 夹具，不占用 8000、不需常驻活体服务——与 T27~T34 in-proc 口径同）。
2. SIGNET_STATE_REPO=可弃置状态仓克隆（字面环境钉名；本案五案均不读状态仓内容——注册探针夹具自建临时 bare 远端与临时 HOME）。
3. SIGNET_PLATFORM_REPO=平台仓工作副本（夹具 sys.path + 子进程 cwd + 静态锚/扫描读取面），禁硬编码绝对路径；run2 指向临时 git worktree（应用 §6 参考修订），平台仓工作副本全程零改动（git status 证据随附）。
4. **allowed_env=Windows 标准 9 项 + SIGNET 三件套 + PYTHONUTF8——本 contract 按执行宿主 OS=Windows 声明（T34 口径沿用）**；Linux 宿主执行 verify 时须以 Linux 标准 6 项重声明（refreeze 通道，裁决项-9）。全部 Python 资产 py_compile。
5. 红态声明（§2.4 纪律）：AC-01/AC-02(F1,F3)/AC-03(P1) 目标红=现行行为即债务本体（stage=assert 真红非 fixture 假绿；起草轮 run1 逐案留证 evidence/case-smoke-run1-*.log）；AC-02(F2)/AC-03(A1~A5,P2)/AC-04/AC-05 现行即绿守护面；run2 绿态同口径留证 evidence/case-smoke-run2-*.log。
6. 终态 verdict 纪律：ok:true 必带 stage=assert；fixture 前置失败 ok:false+stage=fixture；验收对账先剔除 stage=fixture 型。（起草轮实证一次：审计案 A5 在 task-draft.md 未落盘时预跑呈 fixture 红——stage 纪律有效拦截假绿，偏差-5。）
7. 分层归类（T26 口径）：AC-01/03/04 为静态/in-proc 面、AC-02 为本地 git 编排面（临时 HOME+bare 夹具自含）、AC-05 为快速层整层执行；回归口径=快速层全绿（AC-05 承载）+ 集成层影响面关联子集——影响面=aidev/projects/{bootstrap.py,credentials.py,registry.py}，关联测试面=test_git_credential_hygiene+test_clone_maintenance（快速层承载，AC-05 内）；禁无差别"全量回归"。
8. **ship 形态（2026-12-02 owner 改裁 b 后口径）**：交付面=aidev/projects/{bootstrap.py,credentials.py,registry.py} 三跟踪文件；平台仓改动由 operator 带外直推 main（ruleset bypass 通路，hints「平台仓工作流」节 12-02 改裁）；verify 指纹与 close --ship 衔接沿用 T33/T34 裁定口径。实现轮期间平台仓工作副本须保持仅本任务改动（在飞互斥）。
9. 编排副作用声明：AC-01 P2/AC-02 夹具临时 HOME 与 bare 远端随案即弃（isolated_home/临时目录自清理，不碰真实 HOME 与开发主状态仓）；AC-04 ③ in-proc 触发校验门零 git 副作用；AC-05 子进程跑快速层（tests 自含夹具）；无跨案残留。
10. code_class：本案含平台仓代码面改动（projects 三文件）——code_class=true，attest 口径=#55（builtin 无 code_repo 豁免 attest，verify results 不携 code 段），freeze 后由 operator 簿记补旗标（裁决项-10）。
11. 基线 HEAD=9c5dce9（T34 已 ship）；8000 常驻实例若运行须为本案 ship 后重启方可使注册拒止人话经页面呈现（AC-06 人工⑦前置）。
12. **c6 追溯闸前置（已就位，freeze 前对账确认）**：本案任务挂 iteration-3-platform——需求 status=confirmed 且 REQ-9 判据条目在场（#89/#90+同类全扫+核查清单四面），本案 AC 锚全部预挂 REQ-9；派活卡 c6 注记「REQ-9 条目 owner 页面确认进行中，freeze 前完成」——freeze 前由 operator 对账确认页面确认状态（裁决项-11）。
13. 计数钉（AC-04）：tests/test_skill.py=10、tests/test_operator_skill.py=13 方法计数、快速层 34 案、双 CLI 动词集 operator 23/agent 12——沿用 T34 钉值（本案零增删动词/测试方法），起草轮实测，freeze 前复测钉入（裁决项-7）。
14. 裁决项（等 operator/owner，§9）：#90 拒止语义边界；审计命中处置分流（本案修/登记逐项）；normalize 修复面；Windows 瞬时锁平台侧健壮性登记；登记项落 §15 编号；hints addendum 落笔形态与 skill 增补去向；计数钉；timeout 声明值；contract allowed_env 声明口径；code_class/attest；c6 对账；ship 形态；人审账号面。

## 6. 参考修订形态与偏差节

> 实现轮参照，非冻结钉名——AC 只钉行为锚，不钉实现措辞全文。apply_reference_edits.py（工作区工具，非冻结资产）含 9 对 old→new 唯一匹配断言（3 文件），run2 绿态即由其应用于临时 git worktree 录得（平台仓工作副本零改动）。

### 参考修订形态（逐文件）

**① aidev/projects/bootstrap.py（#89① + #90 三面，5 对）**：
- import 面补 `import os`（chmod 需要）；
- `_probe_clone`：askpass write_text 后补 `os.chmod(askpass, 0o700)`（try/except OSError，与 credentials 同型——POSIX 执行位，Windows 无害）；
- `register_project` try 首句插既有账本闸：探测克隆为 --no-checkout（工作树未填充），闸读 **git 树** `run_git(probed, ["show", "HEAD:project.json"])`——在场且（不可解析 或 project_id 相异）→ `PlatformError("project.existing_ledger", 人话+迁移指引, details={state_repo, existing_project_id})`——拒止在 move/骨架/push 前，零副作用零残留（首版读工作树被 run2 红捕获，偏差-8）；
- `skeleton_tree`：六件写盘改 skip-if-exists（`if target.exists(): continue`）；
- `register_project`：`run_git(target, ["add", "-A"])` → `run_git(target, ["add", "--", *SKELETON_FILES])`（显式路径清单；六件在 skeleton_tree 后恒在场，pathspec 不空配）。

**② aidev/projects/credentials.py（#89②，1 对）**：`write_askpass_script` chmod `0o600`→`0o700`（try/except 壳不动）。

**③ aidev/projects/registry.py（审计维度 b 小修，3 对，裁决项-3 若裁「登记」则整组摘除）**：import 面补 `import os`；`normalize_path_value` OS 条件化（nt=lower+反斜杠+去尾原样；posix=仅去尾 `/`，不 lower 不转换）；`is_platform_derived` 子路径判定分隔符随行（`sep = "\\" if os.name == "nt" else "/"`）。

### 偏差节（核实校正与处置）

1. **#89 修复面字面校正**：派活卡「两处 write_text 后补 os.chmod(script, 0o700)」——现状 credentials.py:150 已有 chmod 0o600（无执行位），实为「bootstrap 补 chmod + credentials 0o600→0o700」；按实落锚（AC-01 钉 0o700 调用与 POSIX 执行位，不钉补/改形态）。
2. **c2cd4c3「requirements/specs 删除」机理注记**：起草轮实证骨架提交毁账面分两变体——M 组（events 清骨架/project.json 身份改写/hints 覆盖）两态恒在；D 组（requirements/specs/README 整批删除）取决于 `checkout main` 后工作树是否回填（index 状态相关，起草轮两变体均实证）——D 组机理=`git add -A` 把「HEAD 已跟踪但工作树缺席」路径暂存为删除。F1 诊断锚取两变体恒在面（sha 推进/events 3→1/身份改写），F3 钉 D 组面修后恒绿（显式 add 后无论工作树变体，提交只触六件）。
3. **Windows 瞬时锁（WinError 5）环境容忍**：起草轮实证 register_project 的 `shutil.move(探测克隆→clone_dir)` 在本机 4 跑 3 败——rename 与杀毒/索引器扫描新鲜 git 对象竞争（#56 同族），copytree 回落撞只读 pack/松散对象（git 对象恒只读），`rmtree(ignore_errors=True)` 清不动只读对象留残留。净室案以 register_with_retry（重试+robust_rmtree 清残留，specs.py:515 make_writable 同型）做环境容忍，POSIX 空转；**平台侧健壮性（move 重试/rmtree onerror 统一）非本案契约，登记 §15（裁决项-4）**。
4. **normalize 修复面超派活卡字面**：派活卡点「小写化在 Linux 语义错误嫌疑」——同函数 `is_platform_derived` 子路径判定 `platform_norm + "\\"` 字面反斜杠在 POSIX 永不匹配（子路径回退禁失效），属同一行炸弹半径，并入参考修订③（A4 锚钉消费方唯一=validate_repo_url，爆炸半径可控）；裁决项-3 确认。
5. **A5 资产锚预跑呈 fixture 红一次**：task-draft.md 未落盘时审计案 A5 按 fixture 呈报（§2.4 纪律有效）——资产落盘后转事实锚绿；冻结对账时 A5 恒绿（资产随案冻结）。
6. **秘密文件 0600=隐式落实**：users.json/pats.json/git-credentials.json 无显式 chmod，经 atomic_write_bytes（mkstemp POSIX 0o600 创建+os.replace 保留）隐式落实；README:38 仅声称 server-secret 0600（属实，authn.py:87 显式在位）。显式化（四文件统一显式 chmod）为零行为差小修——建议 §15 登记不并入本案（裁决项-2），A3 锚钉写盘通道防隐式面漂移。
7. **F3 基线色注记**：F3（非账本既有内容仓）在基线呈**变体相关色**——删除变体红（README 被 add -A 暂存删除）、回填变体绿；修后恒绿。目标红主锚=F1（两变体恒红），F3 价值在修后守护（skip-if-exists+显式 add 语义钉）。run1 本轮 F3 呈回填变体绿（§4 表注记）。
8. **参考修订首版 #90① 闸读工作树被 run2 红捕获（两态冒烟有效性实证）**：首版账本闸读探测克隆**工作树** `probed/"project.json"`——探测克隆为 --no-checkout（工作树未填充），闸恒不触发，run2 F1 全组红（应拒未拒+毁账实证+残留，与基线同形）——「红态交付会掩盖代码路径」（T9 hints）同族：若只跑 run1 红、不跑 run2 绿，该缺陷直接流入实现轮。修正=闸读 git 树 `HEAD:project.json`（工作树变体免疫），run2 复跑 5/5 绿（首跑红→修正→复跑全绿全程留证 evidence/case-smoke-run2-*.log 为修正后录制）。

## 7. 失效面盘点（硬闸：语义变更类必附）+ OS 移植审计表

### 失效面盘点（#89/#90 修复的现存文本/行为失效面）

- **① 注册语义变化（静默毁账→硬拒）**：README.md:90 项目注册行未述账本闸——实现轮补半句「state_repo 须为无账本仓（含 project.json 的既有账本仓硬拒 project.existing_ledger，迁移走专门通道）」（文本小修随本案 c 面，裁决项-2 一并确认）；页面错误呈现复用既有 `<p class="error">` 通道（#88 已登记错误可见性弱，本案不新增页面改动）。
- **② 新错误码 project.existing_ledger**：项目域错误码族新增——双 skill/规范无逐码清单面（错误码经 API 文档/页面呈现），无需同步文本；T17 族 project.* 同型先例。
- **③ tests/ 两 register 消费面**（test_git_credential_hygiene.py:40 / test_clone_maintenance.py:38）：空 bare 远端夹具（无 project.json）——不受拒止影响；AC-05 快速层承载回归。
- **④ ensure_bound_project 绑定仓自举**：signet-dev-state 含 project.json（project-e26e57cf）——自举经 `ensure_bound_project` 直写注册表**不经 register_project**，不受拒止影响（防误改留证：实现轮不得把账本闸移入 ensure_bound_project）。
- **⑤ skeleton_tree 语义变化（覆盖→skip-if-exists）**：唯一调用方=register_project（全仓 grep 实证）；`append_jsonl(events.jsonl)` 追加语义不动（events 只增不毁）。
- **⑥ hints.md 本机部署坐标节（T33 v2 口径行）**：注册/克隆路由描述与本案无冲突——无需动。
- **⑦ 历史已冻结合同**：allowed_env/计数钉沿行——不动（spec_pin 钉死）；新合同按执行宿主 OS 声明（T34 口径沿用）。
- **⑧ 设计稿 §15 #89/#90 退役注记**：随 close 由 owner 确认（AC-06 人工④）；#90③「既有仓引入（迁移）另立需求」维持登记态（本案不做迁移通道）。
- **⑨ 既有双 OS 安全面**（§1 表末段）：无需动，核实留证——防实现轮误改。
- **⑩ 平台侧 Windows 健壮性（move 重试/rmtree onerror）**：登记 §15（偏差-3，裁决项-4）——非本案契约。

### OS 移植审计表（举一反三硬要求：aidev/ + signet_client/ 全仓四维+复核维扫描）

| # | 维度 | 位置 | 命中 | 处置 | 理由/落点 |
|---|---|---|---|---|---|
| 1 | 权限位（可执行脚本） | bootstrap.py:181 `_probe_clone` askpass | **命中** | **本案修**（#89①） | write_text 后零 chmod，POSIX git exec EACCES；补 0o700 |
| 2 | 权限位（可执行脚本） | credentials.py:150 `write_askpass_script` | **命中** | **本案修**（#89②） | chmod 0o600 无执行位→0o700 |
| 3 | 权限位（秘密文件） | authn.py:87 server-secret | 无需动 | 留证 | 显式 chmod 0o600 在位，README:38 声称属实 |
| 4 | 权限位（秘密文件） | users.json/pats.json/git-credentials.json | 嫌疑（隐式落实） | **§15 登记**（显式化） | atomic_write_bytes=mkstemp(POSIX 0o600)+os.replace 隐式落实，零行为差；显式化防通道漂移，A3 锚钉通道 |
| 5 | 权限位（Windows 只读处置） | specs.py:517 rmtree onerror=S_IWRITE | 无需动 | 留证 | Windows 专属处置；POSIX unlink 依赖目录权限不依赖文件位，无害 |
| 6 | 权限位（zip 条目） | distribution.py:162 external_attr 0o755/0o644 | 无需动 | 留证 | zip 条目属性跨 OS 正确 |
| 7 | 权限位（Windows 瞬时锁/只读对象） | bootstrap.py:231 shutil.move + 各 rmtree(ignore_errors) | **命中**（起草轮新发现） | **§15 登记**（平台健壮性） | WinError 5 瞬时锁 3/4 实证+只读 git 对象清不动留残留；move 重试/rmtree onerror=make_writable 统一（specs.py 先例）；POSIX 无此面 |
| 8 | 路径大小写 | registry.py:180 normalize_path_value | **命中** | **本案修**（小修并入，裁决项-3） | lower+反斜杠转换为 Windows 语义；POSIX 误拒大小写相异路径（可用性损，安全方向）；消费方唯一（A4 锚）爆炸半径=validate_repo_url |
| 9 | 路径大小写 | registry.py:205 is_platform_derived 子路径 `"\\"` 字面 | **命中** | **本案修**（随 #8 同组） | POSIX 下子路径回退禁永不匹配（分隔符随行） |
| 10 | 分隔符/行尾 | http.py:89-98 multipart `\r\n` | 无需动 | 留证 | HTTP multipart 协议要求 CRLF（RFC 2046） |
| 11 | 分隔符/行尾 | projection.py:34 / taskfile.py:19 CRLF→LF 归一 | 无需动 | 留证 | 读入容忍方向正确（债务 #11c） |
| 12 | 分隔符/行尾 | registry.py:188 / context.py:46 path-form `("/", "\\")` 判定 | 无需动 | 留证 | 超集判定无害（分类宽松，后续 git 操作自裁决） |
| 13 | 分隔符/行尾 | signet_client/credentials.py:49 client.json 无 newline="\n" | 无需动 | 留证 | Windows 落 CRLF，JSON 消费不敏感（零行为差） |
| 14 | 分隔符/行尾 | git 面向写盘（bootstrap:111/181、credentials:148/209、registry:252、requirements:179/213/243/290/337、projection:133/137/212/226/242） | 无需动 | 留证 | newline="\n" 显式 LF 全在位（grep 全列） |
| 15 | 分隔符/行尾 | evidence.py:148 / eventcaption.py:216,229 / routes_core.py:158 | 无需动 | 留证 | 校验/展示面 `\` 处理正确 |
| 16 | 可执行解析 | local_verify.py:233/237 / runner.py:64/68 shutil.which | 无需动 | 留证 | which 双 OS 正确（PATHEXT/PATH） |
| 17 | 可执行解析 | 冻结 contract cases argv[0]="python" | 嫌疑（合同内容面） | **§15 登记**（起草规范/核查清单注记） | Linux 仅 python3 宿主解析失败；历史合同不动，新合同注记「argv[0] 跨 OS 可执行名」；本案 contract 沿用 "python"（verify 宿主=Windows） |
| 18 | 可执行解析 | .exe/PATHEXT/cmd /c/shell=True 字面 | 零命中 | 留证 | 全仓 grep 零命中（A2 锚） |
| 19 | 专有 API（复核维） | msvcrt/winreg/ctypes/creationflags | 零命中 | 留证 | #87 核实结论复核一致（A2 锚）；os.name=="nt" 仅 http.py:53/local_verify.py:445（T34 已条件化） |
| 20 | 环境变量（复核维） | Path.home()/HOME/USERPROFILE 面 | 无需动 | 留证 | authn.py:49/http.py:57 双 OS 语义正确（Linux 读 HOME）；allowed_env 双集=T34 已偿还 |

**审计方法学留证**：全仓扫描=grep 四维模式族（chmod/0o600/0o700/S_IXUSR/st_mode；normalize/lower/斜杠字面；`\r\n`/`\` 字面/shell=True/os.sep；.exe/PATHEXT/shutil.which）+ 逐命中人工判读 + 写盘面全列（write_text 无 newline 者逐个人工核对）；A1~A5 事实锚把「枚举完备性/零命中/通道/消费方/表在档」钉进净室案，表与代码现状漂移即红。

## 8. 遗留说明（非本案交付）

- **#90③ 既有仓引入（迁移）通道**：另立需求设计（设计稿原文）；本案拒止人话已指引「迁移走专门通道」，通道本体不在本案。
- **skill-distribution / cli-client-distribution**：Linux 自举说明衔接（T34 §8 同口径）——本案核查清单（交付④）为其安装/自举节的 OS 移植核查输入。
- **AC-06③ 新机器 Linux 部署实走查**（T34 裁决项-2 挂起合并项）：本案 #89/#90 修复后，Linux 部署验证的凭证链路（https_pat 注册/fetch/push）与注册表单安全面具备复走条件——随 owner 部署验证节奏合并走查，不挡本案 close。

## 9. 裁决请求（必列，等 operator/owner）

1. **#90 拒止语义边界**：推荐——探测克隆后 `project.json` **在场即拒**（可解析且 project_id 相异=设计原文语义；不可解析/缺 project_id 按既有账本嫌疑同拒——新注册语义下 project.json 出现即非空仓，放行会注册出身份不一致项目）；错误码 `project.existing_ledger`，人话+「迁移走专门通道（§15 #90③）」指引。备选=严格按原文「可解析且相异才拒」（不可解析放行，skip-if-exists 兜底不毁文件但留身份不一致）——不推荐。请示裁定。
2. **审计命中处置分流**：本案修=#89 两处 + #90 三件 + normalize 两件（#8/#9）+ README:90 注册行补半句（失效面①）；§15 登记=审计表 #4（秘密文件显式化）/#7（Windows 瞬时锁平台健壮性）/#17（argv[0] 跨 OS 注记）；其余「无需动+理由」留证。请示逐项确认。
3. **normalize 修复面并入**：维度 b 两件（normalize_path_value OS 条件化 + is_platform_derived 分隔符随行）并入本案（小修，消费方唯一 A4 锚，Windows 语义零回退 P2 守护）——若裁「§15 登记」，参考修订③整组摘除 + AC-03 P1 探针 refreeze 摘除。请示裁定。
4. **Windows 瞬时锁平台侧健壮性**：shutil.move 重试 + rmtree onerror=make_writable 全仓统一（specs.py:515 先例）——登记 §15（推荐，随下个平台小修批）还是并入本案？起草轮建议登记（缺陷独立于 #89/#90，Windows-only 面，本案净室案已环境容忍）。请示裁定。
5. **登记项落 §15 编号与措辞**：#4/#7/#17（及裁决项-4 若裁登记）由 operator 落设计稿 §15（本案 close 摘要附逐项路由表，#59 硬闸）。请示确认。
6. **hints addendum 落笔形态与 skill 增补去向**：推荐——hints.md 并列新节「## OS 移植核查清单」（六维照单，现节不动）+ operator skill troubleshooting 增补一条（移植类工作先照六维清单 grep 再动手）+ 派活卡模板「失效面盘点」节对移植类任务引用清单（文档级）；落笔=close 时 operator。备选=并入既有「## 环境（Linux）」节（面小但清单属性被稀释，不推荐）。请示裁定。
7. **计数钉口径**：13/10/34 + operator 23/agent 12 沿用 T34 钉值（本案零增删动词/测试方法）——确认；若实现轮新增快速层测试方法，freeze 前复测改钉并披露。
8. **timeout_seconds 声明值**：AC-02=180 / AC-05=600（§4 实测依据）；其余缺省 60s 口径内——确认。
9. **本 contract allowed_env 声明口径**：Windows 9 项+SIGNET 三件套+PYTHONUTF8（执行宿主=Windows）；Linux 宿主 verify 时以 Linux 6 项重声明（refreeze，T34 裁决项-5 同口径）。请示确认。
10. **code_class 旗标与 attest 口径**：code_class=true；builtin 豁免 attest、verify results 不携 code 段（#55）——确认。
11. **c6 对账**：需求 iteration-3-platform confirmed + REQ-9 条目在场（派活卡注记「owner 页面确认进行中，freeze 前完成」）——freeze 前 operator 对账页面确认状态，确认本案 AC 锚 REQ-9 命中。
12. **ship 形态**：2026-12-02 owner 改裁 b 口径（operator 带外直推 main，ruleset bypass 通路；verify 指纹对平台仓工作副本；close --ship 衔接同 T33/T34）——确认。
13. **人审账号面规划（#73）**：本任务执行者=agent-t35；verify 时 verifier ≠ confirmed_by ≠ agent-t35，confirmed_by 由 owner 本人（nfsnyy）担任——按派活卡执行，确认。
14. 本案歧义一律 refreeze 通道，不口头裁定（#24 合规）。
