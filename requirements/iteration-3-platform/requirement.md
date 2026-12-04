---
requirement_id: iteration-3-platform
title: 迭代 3：平台产品化（API-first 平台 + 能力令牌 + 页面）
status: submitted
priority: P0
owner: nfsnyy
created_at: 2026-11-06T00:00:00.000Z
updated_at: 2026-12-04T01:23:29.124Z
---

# 迭代 3：平台产品化

把已验证的 MVP 工具链做成完整平台：平台服务（FastAPI）+ 全动词 API 为唯一逻辑所在；CLI（双入口）薄壳化为 API 客户端；handoff ID 升级为 HMAC 签名能力令牌，服务端按凭据类型隔离 agent/operator/页面三类访问；登录只给身份（无角色）；project 与需求只读（需求录=直写本仓）；任务管理全流程（建任务、领取签发令牌、agent 凭令牌经 API 干活、状态页面回流）。

设计文档：`doc/迭代3-平台产品化设计.md`（v0.8）。验收以各任务钉扎的三件套为准。

## 任务清单

- T0 平台 README 与启动脚本（全流程试点）
- T1 服务骨架、测试基建与全动词 API 化（CLI 薄壳化）
- T2 登录、授权与能力令牌
- T3 project 与需求只读面（API + 页面）
- T4 任务看板、详情与页面建任务
- T5 handoff 令牌全流程与 skill 更新
- T6 迭代 3 收尾验收与债务登记

## 判据条目

- REQ-1：#80 新用户零障碍启动——多项目宿主未绑定默认状态仓可启动；注册/切换活动项目后省略 repo 走注册表路由；无活动项目时返回引导性错误（repo.no_active_project）；--repo 降级为可选便利项（老部署兼容）。
- REQ-2：#78 sync duplicate 守卫收窄——拒绝事件（proposal.rejected）不占 processed；窗口恢复后被拒提案可补收；已受理提案幂等语义不回退。
- REQ-3：#79 平台仓补 .gitattributes（* text=auto eol=lf）根治工作树 EOL 漂移。
- REQ-4：#81 注册表克隆读路径零网络——读请求直接服务本地克隆现状（不触发 git fetch，容忍短暂滞后）；写路径保持写前 fetch+整合强一致；配显式"同步项目"动作与上次同步时间可见性。
- REQ-5：#82 活动项目生命周期完备——"清除活动项目"通道；切换可用性恢复（切走切回自由）。
- REQ-6：#83 项目作用域页面文案跟随活动项目——概况页标题/写死文案取活动项目名；平台级页面保留 signet 品牌。
- REQ-7：#84 内置项目概念退役——内置记录迁移为普通项目（注册放开本地路径）；builtin 特判代码清零；--repo 降级为无类型语义默认项目指针。
- REQ-8：#87 Linux 可移植性环境面——验收/执行环境约定跨 OS 可移植：allowed_env 白名单按宿主 OS 取标准集（Windows 9 项现行不回退、Linux 标准集新钉）；local_verify env 装配 OS 条件化（Windows 专有变量仅 Windows 注入、HOME 双 OS）；skills/hints 环境经验文本双 OS 口径（Windows-only 条目标注、Linux 节新增）。
- REQ-9：#89/#90 部署验证缺陷修复与同类全扫（Linux 凭证与注册安全，owner 要求举一反三）——①askpass 凭证脚本 POSIX 下带执行位（凭证类远端 git 操作 Linux 可用）；②注册既有账本仓硬拒（project.existing_ledger，防骨架提交毁账），骨架写盘不覆盖既有文件；③同类缺陷全仓审计（POSIX 权限位语义〔可执行脚本/秘密文件 0600〕、路径大小写敏感性、分隔符/行尾、可执行解析等 OS 移植维度逐项扫描），命中项当场修或 §15 登记，审计表入档；④OS 移植核查清单制度化（入 skill/hints，后续移植类工作照单执行，不再靠人肉发现）。
- REQ-10：注册页错误/通知可见性 + 双语同步 tiny 批（#88② 部分偿还 + proposal-fac62fc8 路由，owner 2026-12-02 页面实证「这行字应该是红色的」）——①`<p class="error">`（pages.py:890 注册失败呈现面）与 `<p class="notice">`（pages.py:959 成功通知面）**零 CSS 类定义**实证（aidev/web/static/style.css 与 doc/prototype/style.css 双双缺席，错误黑字混排不可见，owner 三次「没反应」体感根因）：style.css 补 .error 红色醒目样式 + .notice 可区分样式（举一反三，同类缺口同批修）；②README.en.md:90 英文孪生行同步账本闸半句（T35 裁决项-2 范围外缺口，与 README.md:90 语义对齐）。
- REQ-11：远程纯令牌部署写路径端到端修复（dogfood 反馈 F-06 总纲，**P0 最高优先级**，owner 2026-12-03 裁定「拒绝全部绕行方案，这是平台漏点应修平台」；F-01~F-05/E-01/E-03 同根因族——api-remote-ready 声明落地后写动词链路从未在纯令牌远程部署下端到端验证：读路径全正常，写路径 submit/status/enhancement/续租整体不可用，首个真实业务任务 task-fb97a80a 在 In Progress 死锁无合法出口）——①写端点项目解析统一：submission/status/enhancement 等从 sigt 的 repo 声明或显式 repo 参数解析项目，禁止只回退「会话活动项目」单通道（F-01：POST /api/tasks/{id}/submission 报 repo.no_active_project 阻断 submit，与 claims 端点接受 body.repo 行为对齐）；②服务端不得读取客户端文件系统路径：--workspace / claims workspace 字段纯客户端本地、不出网（F-02：status/enhancement 服务端读 C:/ 客户端路径 FileNotFoundError；F-03：claims 请求体 workspace 同族）；③claim --handoff 落地步与接管步项目解析口径一致（F-04：服务端接管成功但 CLI 落地步报 repo.no_active_project 假失败），同 actor 持 sigt 重 claim 幂等续期并落 lease.renewed 事件（F-05：续租语义缺失，expires_at 不顺延与 skill 承诺不符）；④operator 面租约救济动词（释放/续期，与 §15 #22 release-lease 候选合流，E-03：Bearer 会话对 In Progress 任务 claim.not_ready 无法续租、无租约管理动词）；⑤docs 端点（doc-get/doc-put/norms）支持显式 repo 参数，Bearer 令牌会话可用（E-01：仅认会话活动项目且 switch 表单路由不收令牌，远程纯令牌部署下整体不可用）；⑥新增远程纯令牌部署端到端写路径验收用例（claim → submit → freeze 全链），防回归。解除条件=①②修复并部署后 agent 重跑 submit（报告与证据原样备妥），任务流即可继续。
- REQ-12：operator 上岗自举 tiny 批（§15 #99+#95 合并偿还，dogfood E-04/E-02，owner 2026-12-03 接受排期建议=独立 tiny 批；skill-distribution REQ-6 平台可获取性原则的 operator 面未竟边缘——已关闭需求不重开，新条目承接）——①operator skill 入分发面：`/api/skill` 双角色化（参数或 `/api/skill/operator` 端点，同标识行 v{version}@{commit} 版本机制，事实源=skills/aidev-operator/SKILL.md 禁第二份拷贝）；②operator手册.md 从新版 operator skill 重新同步（#95：删 agent-tN 建号旧纪律、mint_sigt 本地重铸改指 sigt-reissue、去硬编码平台仓路径）；③/guide 补 operator 入场旅程节（与 agent 三步并列：拿 operator skill → login/PAT → 建任务/派活/验收动线）；④机测锚：分发端点双角色存在性+关键章节锚（drift 护栏族同构），计数钉随动；⑤注册动线引导与错误消息人话化（#102①③ 并入，owner 2026-12-03 裁定搭车）：注册成功后自动设为活动项目（或成功页显式「切换到该项目」引导），repo.no_active_project 错误消息区分「会话活动项目」与「绑定默认」两概念、文案人话化（#102② 活动项目持久化涉存储面不入本批，维持 §15 单独评估）；⑥veto 门部署形态感知（F-11/#46 合流，owner 2026-12-03 裁「B 然后合并开发掉」——单用户部署 veto approve 无合法路径实证：别名不逃逸、系统单用户、冷却不可豁免）：a) veto approve 增显式自批通道（CLI --self-approve-ack "<理由>"，事件与 veto 记录留痕 self_approved:true+理由，仅本人交互登录可用）；b) VETO_DELAY_HOURS env 化（#46 原方向：随部署信任模型声明取值，单人可声明 0/短冷却，缺省 24 不回退）；c) 「判据零变更仅修用例缺陷」类 refreeze 冷却豁免（F-11 建议③）**缓行**——边界设计防绕过安全门，另立评估不入本批；机测锚=自批通道留痕案+env 化取值案+双人语义零回退守护（多人部署四眼不回退）。
- REQ-13：freeze/refreeze interfaces 校验健壮性 tiny 批（dogfood F-07/F-08，P0——novel-assistant foundation 任务 freeze 阻断，owner 2026-12-03 报障）——①F-07：完整 endpoints[] 契约 freeze 崩 internal.error TypeError: unhashable type 'list'（高置信锚=specs.py:299 `schema_type not in SCHEMA_SUBSET_TYPES`，JSON Schema 可空写法 "type":["string","null"] 的 list 撞 set 成员测试；门序实测=c1→c3→actor→c2(endpoints 处理)→TypeError→账本写入前，零账本污染）；处置二选一列裁决项：按 §2.1 子集规范干净拒（c2.interfaces_invalid 人话）vs 支持 type 联合类型；②F-08：interfaces 缺 endpoints/forms/events 键（如 {"version":1}）通过 c2 并成功冻结——三键在场性校验补齐（interface_class=true 任务按 §2.1 拒冻）；③复现载荷=novel-platform-foundation 工作区 draft/ 六件（39 判据卡+21 端点 contract+39 行 mapping+38 资产），修复部署后 refreeze v2 盖掉探针事故误钉的 v1（spec-4962e351 v1=interfaces 抽空变体，非签署内容，不得作为实现依据）；④机测锚：完整 endpoints 契约 freeze 回归案 + type-as-list 处置案 + 缺键拒冻案。
- REQ-14：conformance 被测面适配外部项目（dogfood F-12，P0——novel foundation 任务 verify 整体阻断，owner 2026-12-04 转办）——①根因（operator 核实）：CONFORMANCE_BOOTSTRAP（signet_client/local_verify.py:392-413）硬编码 `from aidev import authn`/`from aidev.web.app import create_app`+`create_app(repository)`+`create_session`/`mint_sigt`，整套探测假定被测=signet 平台本体；外部项目 worktree 无 aidev → ModuleNotFoundError（verify.conformance_failed），且 `_run_local_verify`:525 无条件调用、无 skip 通道——凡 interfaces 非空的外部任务 verify 必炸，dogfood 验收环节整体阻断（signet 自身任务 SUT=平台本体从不踩此径，novel 为首个外部任务即中）；②修复方向（裁决项）：interfaces 增可选 surface 声明——缺省=平台本体 in-proc（signet 任务零回退）；kind=http+base_url 对活实例 HTTP 探测（check_contract 引擎本已支持 str surface，conformance.py:145）；kind=asgi+importlib 工厂路径自被测 worktree 装载；harness（aidev.conformance）自 client bundle 根入 PYTHONPATH（序：code_root 优先保 signet 任务探测被测 worktree 代码，bundle 根兜底）；外部 SUT 探测凭据注入通道（CLI/env——user_token 族为唯一需真实凭据族，novel 21 端点 user_token 期 200/201 必需；sigt/session_cookie 族占位值探 401 本已通用）；备选 B=无适配声明时跳过留痕 deviation 由人裁定（弱化闸门，慎）；③c2/三件套编写规范 §2.1 同步 surface 键 schema；④举一反三全扫（operator 已核）：耦合仅此一处——execute_cases_locally/build_code_worktree/results 装配均项目无关（novel 36 案机测全绿实证），服务端无平行 conformance 实现；⑤机测锚：外部 SUT conformance 案（测试内假 ASGI app）+ signet 本体零回退案 + 凭据注入案 + surface schema c2 案；⑥交付含 client zip 重发行（verify --execute 纯客户端执行，106 novel operator 需新 zip 复跑 verify；现场备妥：task-fb97a80a Implemented，36 机测+人审+safety 复跑全绿、manual-results 就位，修复后一条 verify 命令收尾）。
