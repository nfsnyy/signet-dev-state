# T37 起草轮 task-draft —— operator 上岗自举批（REQ-12）

- task_id: task-7458d280-f69b-449e-9de0-4d71b425deeb ｜ 需求锚: iteration-3-platform / REQ-12（confirmed）
- 起草基线: 平台仓 HEAD=**321c4c3**（派活卡写 e767fe6，实测已漂移，以实测入档）；工作树干净（仅一枚非本批产物未跟踪 zip：signet-client-v1.0.0.zip，未触碰）
- 交付物: draft/ 三件套草案 + 9 机测案 + 公共夹具；evidence/red-smoke.log 红态冒烟全记录

## 1. 现状核实表（派活卡「已知锚点」逐条验证，2026-12-03 实测）

| # | 卡面锚点 | 核实结果 | 实测坐标 |
|---|---|---|---|
| 1 | distribution.py:27 SKILL_RELATIVE 单数钉死 agent | ✅ 属实 | `aidev/distribution.py:27` `SKILL_RELATIVE = skills/aidev-agent/SKILL.md`；`read_skill()` :67 无角色参数 |
| 2 | skill 端点 routes_core.py:52（app.get :31） | ✅ 属实 | `aidev/web/routes_core.py:31` 注册、`:52` `skill_endpoint` 无参数面 |
| 3 | NORM_DOC_NAMES 含 operator手册.md | ✅ 属实 | `aidev/distribution.py:28`（norms 通道现行，与 skill 分发面是两条通道） |
| 4 | /guide 页 pages.py:307 一带 | ✅ 属实（函数起于 :298） | `render_guide()` `aidev/web/pages.py:298-334`；T32 双角色分述在「第二步：按角色取得凭据」:325-328；agent 四节=第零步~第三步 |
| 5 | 手册 #95 三处漂移 | ✅ 三处全在场 | ①`doc/operator手册.md:37`「建 agent-tN 账号」+`:42`「disable agent-tN 账号」；②`:57-59` mint_sigt 本地重铸段（且第三参仍为状态仓路径形态，与 command-templates 逻辑 id 口径双重漂移）；③`:19` 硬编码 `C:/myFolder/...` 平台仓路径 |
| 6 | T22 client zip 匿名先例 | ✅ 属实 | `routes_core.py:77-85` client_download 匿名；skill 端点现行亦匿名（中间件公开面） |
| 7 | veto 门 | ✅ 属实 | `aidev/vetoes.py:14` `VETO_DELAY_HOURS = 24` 硬编码；`:234-235` `veto.self_approve` 拒同人；`decide_veto` 无 self_approve_ack 参数；API 面 `routes_lifecycle.py:299-358` POST /api/vetoes 无该字段；CLI veto 无 `--self-approve-ack` |
| 8 | 注册动线（#102①） | ✅ 属实 | `routes_pages.py:180-206` 页面注册 303 直跳详情页，**不设** session 活动项目；API 面 `routes_projects.py:34-47` 同；切换仅 `/projects/{pid}/switch`（:267）手动 |
| 9 | repo.no_active_project 文案（#102③） | ✅ 属实 | `aidev/web/context.py:76-80`：「未配置默认项目：请先在 /projects 注册或切换活动项目，或服务端以 --repo/SIGNET_STATE_REPO 绑定默认项目」——两概念混在一句、以「默认项目」为总框架（owner「莫名其妙」体感根因） |
| 10 | #101 command-templates 缺口 | ✅ 属实 | `skills/aidev-operator/references/command-templates.md` 现行 5 节（签发/重铸/freeze/verify-close/requirement-closeout），无 release-lease/renew-lease |
| 11 | 计数钉 25/12/34 | ✅ 实测全中 | `--help` 动词枚举 operator=25 / agent=12；`python -m tests.run quick` Ran 34 OK（90.7s）；注：25/12 为 CLI 动词集计数、34 为快速层案数（hints :232 口径） |
| 12 | veto 授权面现状（补充核实） | ✅ 意外收获 | POST /api/vetoes 现行 sigt/PAT 凭据已被拒（authz 探针①②现行即绿 403）、匿名 401——自批通道的凭据面收紧已有既有门承载，本批只需在「本人交互登录」面内开 ack 通道 |

## 2. 裁决项（报 owner；草案已按建议裁决落笔，翻案断言翻转点在 docstring 注明）

1. **端点形态**：建议 `GET /api/skill?role=operator`（缺省=agent 零回退，向后兼容最简）；备选 `/api/skill/operator`。
2. **operator skill 匿名可读**：建议匿名（与 agent skill 同口径，skill 非机密——skill-distribution REQ-3）。
3. **手册重同步详略**：建议全文重写（以 skill 为源重生成；#95 漂移三处但滞后是整体性的，三节手术治标）。
4. **/guide operator 节位置**：建议并列节（页面零新路由）。
5. **注册后引导形态**：建议注册成功自动设为活动项目 + 详情页「已设为活动项目」提示一句；备选=成功页显式「切换到该项目」按钮（用例 case-register-guidance docstring 注明翻转断言）。
6. **interface_class 判型**：建议 **true**——/api/skill 增 role 参数面 + /api/vetoes 增 self_approve_ack 字段面 + veto.approved 事件 payload 增 self_approved，contract 已携 interfaces 草案（EP-01/EP-02/EVT-01）；注意 EP-01 success 为 text/plain（schema 子集 only `{"type":"string"}`），conformance 对非 JSON 响应的 diff 行为实现轮须先直调冒烟，若不兼容则翻案=false（interfaces 置 null，端点面由机测案承载）。
7. **env 命名与非法值处置**：建议 `SIGNET_VETO_DELAY_HOURS`（与 SIGNET_* 族一致），非法值回落 24；备选=非法值干净拒。

## 3. 用例表（9 机测 + 1 人工；红态冒烟逐条红理由见 evidence/red-smoke.log）

| case | AC | 起草轮结局 | 红理由（stage=assert 真红）/ 守护面 | 实测时长 | timeout |
|---|---|---|---|---|---|
| case-skill-dual-role | AC-01 | 红 5 条 | role=operator 未落地（缺省响应冒充，章节锚三缺）+ bogus 未拒 400；缺省/agent 逐字节守护绿 | ~8s | 120 |
| case-operator-manual-resync | AC-02 | 红 4 条 | agent-tN 旧纪律/mint_sigt 旧指引/sigt-reissue 缺席/硬编码路径 | <1s | 120 |
| case-guide-operator-journey | AC-03 | 红 4 条 | operator 节四锚缺席（login/验收两词现行文本已有，守护性通过）；agent 四节锚绿 | ~5s | 120 |
| case-register-guidance | AC-04 | 红 4 条 | 注册不设活动项目/无成功提示锚/文案缺「会话」概念/旧混称句在场 | ~9s | 120 |
| case-command-templates-lease | AC-05 | 红 5 条 | 双动词/lease.not_active/409 锚缺席 + 无独立节标题 | <1s | 120 |
| case-veto-self-approve | AC-06 | 红 2 条 | decide_veto 无 self_approve_ack（TypeError 兜获）+ CLI 无选项；无 ack 拒/他人 approve 守护绿 | ~20s | 120 |
| case-veto-delay-env | AC-07 | 红 2 条 | env=1/env=0 不生效（恒 24h）；缺省 24/非法值回落守护绿 | ~18s | 120 |
| case-zero-regression-guard | AC-08 | **绿**（守护面） | agent skill 逐字节 + guide 锚 + 25/12/34 全中 | ~15s | 300（含 collect 子进程） |
| case-veto-self-approve-authz | AC-09 | 红 1 条 | 仅探针⑥（携 ack 应 200）红；sigt/PAT/匿名/无 ack/伪造字段 ①~⑤ 现行即绿 | ~17s | 120 |
| 【人工】手册全文走查 | AC-10 | — | owner 走查重同步后手册全文并签署 | — | — |

九案全部 <45s 拆案线，无需拆案；fixture 失败一律 ok:false+stage=fixture（公共夹具 t37_probe.settle 收口），冒烟日志无 stage=fixture 型 verdict。

## 4. 失效面盘点（语义变更类硬闸，hints :187）

新语义落地后将被证伪的现存文本清单（实现轮交付面必须同步处置）：

| 现存文本 | 被什么证伪 | 处置 |
|---|---|---|
| `doc/operator手册.md` 全文 | AC-02 重同步 | 本批重写（交付面本体） |
| `aidev/web/pages.py` render_guide | AC-03 operator 节 | 本批增节 |
| `aidev/web/context.py:76-80` 错误文案 | AC-04② | 本批改写 |
| `skills/aidev-operator/references/command-templates.md` | AC-05 | 本批补节 |
| `aidev/distribution.py` SKILL_RELATIVE 单数机制 | AC-01 双角色化 | 本批泛化（read_skill 角色参数） |
| `aidev/vetoes.py:14` 硬编码 + `decide_veto` 签名 | AC-06/AC-07 | 本批改造 |
| agent skill（skills/aidev-agent/SKILL.md） | 无证伪——agent 面零回退（AC-08 守护） | 不动 |
| operator skill SKILL.md 动词表 | veto 新选项是参数不是动词，动词表不变；但 §5 指向的 command-templates 补节后 skill 文本无需改（引用制） | 不动（漂移护栏 test_operator_skill.py 13 方法计数钉不破） |
| hints.md 本机部署坐标/队列节 | 无证伪（T37 队列行由 operator close 时刷新） | 不动 |

## 5. 范围闸声明（#47）

明确不做：#102② 活动项目持久化 per-user（涉存储面，§15 单独评估）；F-11 建议③「判据零变更仅修用例缺陷」冷却豁免（缓行另立）。起草中未发现需当场登记的合约外缺口；如实现轮发现，走 enhancement 通道。

## 6. 起草轮环境备注（给 operator/接续者）

- **双服务器陷阱实害一次**：本机 127.0.0.1:8000 与 client.json 指向的 172.31.7.106:8000 并存；sigt 由本机 secret 签发，走 106 必 auth.required。全程以 `SIGNET_BASE_URL=http://127.0.0.1:8000` 显式覆盖执行（hints :234 已载此坑，本批再实证一次）。
- 起草轮零实现改动：平台仓工作树除既有未跟踪 zip 外零变更；用例红态均为被测面未实现所致（stage=assert），非用例自身缺陷。
