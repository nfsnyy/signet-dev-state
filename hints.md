# signet 项目建议区（hints）

本文件承载**环境/项目级经验**（区别于平台级协议——那些归 skill）。agent 入场必读（T5 起随任务包注入工作区）；任何人可直接编辑本文件，变更走 git 留痕。

## 如何反哺（分通道，勿混）

- **改进点**（平台/项目该怎么改）→ 用 `enhancement` 动词登记，进 backlog 容器，operator 分拣。
- **经验教训**（后辈该怎么干活）→ 写你工作区里的 `hints-proposal.md`（随手记，一条一行即可），submit 后由 operator 验收时评审合入本文件。

## 环境（Windows + Git Bash）

- **环境变量路径必须用 `C:/...` 形态**：Git Bash 只对命令行参数做 `/c/...`→`C:\...` 转换，环境变量赋值不转换。服务端 env（SIGNET_STATE_REPO / SIGNET_PLATFORM_REPO 等）写 `/c/...` 会静默失效（绑定不存在、编排用例批量误挂）。CLI 的 `--repo` 参数则两种形态都行。
- 起服务前先 `netstat -ano | grep 127.0.0.1:<port>` 确认端口空闲；收尾必须关闭自己起的全部实例（含后台任务）。
- 杀进程按端口定位 PID 再 `taskkill //PID <pid> //F`；杀簿记/包装 shell 的子进程时注意 kill 可能只杀到包装进程。
- **服务进程只在启动时加载代码**：改完平台仓代码必须重启被测/簿记实例，否则验的是旧代码（白跑一整轮 verify 的教训）。
- **验收/编排用的状态仓克隆，origin 必须挂 bare 汇仓**（如 `git init --bare t6-sink.git` 再 clone）：直接 clone 带检出分支的工作副本，push 回 origin 会被拒。

## 环境（Linux）

- **环境变量路径直用 POSIX 绝对路径**（`/...` 形态）：Linux 无 Git Bash `C:/` ↔ `/c/...` 转换陷阱（该铁律为 Windows-only）；CLI 命令行参数与环境变量同形态，无两态之分。
- **allowed_env 按宿主 OS 取标准集**：Linux 标准 6 项 `PATH/HOME/USER/LANG/LC_ALL/TMPDIR`。Windows 9 项中 6 项（SYSTEMROOT/SYSTEMDRIVE/WINDIR/USERPROFILE/HOMEDRIVE/HOMEPATH）在 Linux 不存在——声明了也被净室 `if name in os.environ` 过滤，徒增误读；TEMP/TMP 在 Linux 惯例为 TMPDIR。
- **杀进程**：按端口定位 PID 后 `kill <pid>`（顽固时 `kill -9 <pid>`）；`taskkill //PID <pid> //F` 为 Windows-only 处置，Linux 无此命令。
- **私有 HOME 隔离**：覆盖 `HOME` 即够（Linux 下 `Path.home()` 读 HOME）；Windows 需覆盖 USERPROFILE 的手法为 Windows-only（`Path.home()` 不读 HOME）。
- **服务启动 env 形态**：`SIGNET_STATE_REPO=/path/to/state SIGNET_PLATFORM_REPO=/path/to/platform python -m aidev.web.server --port 8000`——值直用 POSIX 路径，无 `C:/` 形态要求；平台仓代码变更后同样必须重启才生效。
- **临时目录**：`tempfile` 遵循 `TMPDIR`（Linux 惯例）；Windows 的 TEMP/TMP 变量在 Linux 不存在。
- **locale 与中文输出**：净室/子进程链路缺省 POSIX/C locale 时中文 JSON 结算可能乱码——合同 allowed_env 声明 LANG/LC_ALL（标准集已含），Python 解释器自身另有 PYTHONUTF8 兜底。

## 本机部署坐标（2026-11-13 补录——session 无关的自举信息，新 session 照此定位）

- 平台仓（signet）：`C:/myFolder/dsh/ai-registry/辅助开发平台/iteration-1`——CLI 在仓根（aidev-operator.py / aidev-agent.py / aidev-admin.py），operator/agent skill 在仓内 `skills/`。
- 状态仓（权威账本）：`C:/myFolder/dsh/ai-registry/辅助开发平台/signet-dev-state`——operator CLI 多数动词要 `--repo` 指它；设计稿在 `design/`，经验在根 `hints.md`。
- 工作区根：`C:/myFolder/dsh/ai-registry/辅助开发平台/workspaces/`——派活 sigt 存 `workspaces/<名>.sigt`，任务工作区为 `workspaces/<名>/`。
- 8000 常驻服务启动：`SIGNET_STATE_REPO=<状态仓> SIGNET_PLATFORM_REPO=<平台仓> python -m aidev.web.server --port 8000`（env 用 `C:/` 形态；平台仓代码变更后必须重启才生效）。**（2026-12-02 T33 v2 后口径）**`--repo`/`SIGNET_STATE_REPO`=**默认项目指针**（可选便利项，无类型语义）：请求省略 repo 落绑定存储（日常推荐，免疫远端断连）；显式 `--repo <pid>` 走注册表克隆路由（state_repo 须可达，GitHub 断连即拒 `project.state_repo_unreachable`，§15 #85）。活动项目粘在远端项目时：项目详情页「同步项目」强一致对齐，或顶栏「清除活动项目」回中立。

## 端口惯例（本项目单机现状）

- `8000`：开发/验收默认端口；**验收类用例断言它不可达时必须是空闲的**，不要留实例。
- `8124+`：operator 簿记/被测服务临时实例用段，用完即关。
- 验收字面环境三件套：`SIGNET_BASE_URL`=被测服务自引用、`SIGNET_STATE_REPO`=可弃置的状态仓克隆（编排会真实写入）、`SIGNET_PLATFORM_REPO`=平台仓工作副本根。

## 账号与凭据（本项目约定）

- 人在本机的验收账号：`nfsnyy`（operator 持有，密码本地留存）。
- 清理账号用 `aidev-admin.py` 时**不要用临时 HOME**（CLI 读本机 `~/.signet/users.json`，临时 HOME 下会落空）。
- **operator 多会话须防 client.json 串身份**：`~/.signet/client.json` 全机一份、后登录覆盖先登录（T28 起 agent 面凭票零登录不再 login，本风险收敛为 operator 多会话场景）——账本动作前重 login 校正身份，或会话级私有 HOME（`USERPROFILE=<私有目录>`）隔离。（2026-11-30 改写：原 agent 面三事故语境随零登录落地退役。）
- **服务 token 按进程实例发放**：服务重启或换端口后旧 token 全部失效，CLI 操作前必须重新 login（簿记跨服务 token 不通用）。

## 工作习惯

- 自验证据统一落工作区 `evidence/`（用例日志、回归日志、变更清单），submit 的 `--evidence` 从这里取。
- 验收人的人工核查记录惯例：`manual-review-<卡项>.md` + `manual-results.json`（含 sha256）。
- **状态机硬规则**：`reject --category input` 落 **Void 终态**，claim/freeze/refreeze/verify/close 全部无出路；input 类返场的唯一路径是**新建任务实体**（init-task → 原三件套 freeze），旧实体保留作审计，不要试图在 Void 实体上重开。
- **verify 前对平台仓先 `git add -A`**：`workspace_fingerprint` 只钉跟踪文件（`git ls-files`），新增文件漏 add 会导致 verify 与 ship 之间指纹漂移（ship 比对 409）。
- **close --ship 客户端超时 ≠ 失败**：CLI 默认 60s 超时可能小于服务端 commit+push 耗时；超时后先查账本（task 状态 + task.shipped 事件 + 远端提交）再决定是否补救，状态机本身保证幂等。

## 起草与验收经验（T9 批次，agent-t9 上报 operator 合入）

- **机测用例「红态交付」会掩盖代码路径**：冻结用例 case-settings-pat.py 第 204 行对 3 元组按 2 值解包的缺陷，因 else 分支不可达而未暴露。起草三件套后应做一次「直调冒烟」让每条断言路径至少被执行一次（哪怕以红预期）——与 #12g「refreeze 前 fixture 冒烟」同族。
- **给 freeze 加全局限门前，先 grep 既有测试的 fixture 走向**：本平台基线测试的任务 requirement 全是自由文本（"test"/"y"），硬门禁会全灭。T9 解法=门禁挂交互会话面（cookie），operator CLI（Bearer）保留自由引用。
- **需求 requirement.md 重写时务先剥旧「判据条目」节再随参数重建**：否则提交/确认会把条目节重复追加，confirm 全量比对直接 entries_mismatch。
- **full 层回归（>10 分钟）仅 verify/总验按需触发**：尽早后台起跑并给足超时（SIGNET_REQUEST_TIMEOUT≥600），别放交付前才跑；agent 自验不跑全量（quick 层+卡面机测案，口径见规范 §2.3）。（2026-11-27 改写：T26 分层后语境收窄，原"交付前全量"前提已退役。）
- **常驻 8000 服务实例的代码版本会漂移**：平台仓工作副本在任务执行期间持续被改，常驻实例不重载——执行 session 的写动词经 HTTP 命中的是旧码（T11 首交证据未入库事故：实例为 15:14 启动的 pre-T11 旧码，submit 走了无入库的旧路径）。operator 处置验收前：① 确认被测/常驻实例启动时间晚于本轮首个代码改动；② 探针翻转实证（T11 用例：匿名打证据端点，旧码 401 / 新码 404）；③ 根治候选=api  verb-ready 的服务编排纪律（单实例守护+版本自省端点，入设计稿 #25④）。

## 起草与验收经验（T12 批次，agent-t12/spec-t12 上报 operator 合入）

- **实现入场先全量读完冻结用例再动手**——用例注释就是精确规格（auth_mismatch 与 status_mismatch 的区分方向、非 2xx 拒绝体宽松 diff、findings 按 code+declaration_id+field 去重），比卡面自然语言更细。
- **改平台代码前先跑基线并等其进程结束再动 aidev/ 既有文件**——否则后启动的用例进程 import 到半成品，基线被静默污染（T12 实证）。
- **verify 挂新阶段的位置=既有所有门之后**（self_review 之后、materialize 之前），旧门语义零扰动是不回归护栏过关的关键。
- **页面会话只认 cookie**：conformance 探测表单页优先用会话 cookie 而非 Bearer，否则 /tasks/new 匿名 302 会被误判删字段。
- **dogfood 自验用可弃置克隆 + 进程内 create_session/mint_sigt 合成凭据**——不碰开发主状态仓、不碰真实 HOME。
- **起草 interfaces 范式须逐字段与活体面代码对齐后再落笔**（/api/health 非 ok() 包装、input 无 type 默认 text、sigt 正向探针须签发给在验任务都翻过车）——声明写错会在本任务验收时被 conformance 对自身打红。
- **门族探针 fixture 两坑**：safety-veto manual 探针必须另配一行 must 挂用例（否则先撞 c1.orphan_case）；资产探针文件必须与 contract.json 同目录（校验按 contract 所在目录解析相对路径），放错目录 c3 对缺失 fixture 静默跳过、探针永远绿不了也红不了。
- **红态用例冒烟后逐条抄红理由进 submit 报告**（"应拒 X 实际冻结成功"式），operator 对账不必重跑即可核对每条断言路径被执行到。
- **改任何资产后当场重算 assets 清单哈希再冒烟**——漏改即 freeze/refreeze 撞 c3.asset_hash_mismatch（#12f 运行时版）。
- **fixture 任务要加 init_task 尚不认识的 metadata**（如 interface_class）时，init_task 后 read_task/write_task 补写 task.md，不要猜 init_task 参数。

## 起草与验收经验（T13 批次，agent-t13 上报 operator 合入）

- **冻结用例的 PLATFORM 路径硬编码**（`C:\myFolder\...\iteration-1`）：实现会话必须在这个路径的工作副本改代码——改任何同名克隆用例看不到；in-proc 直调用例的改动生效面=被测文件本身，无需重启服务。
- **handoff-inspect 的 sigt 是位置参数不是 stdin**：正解 `handoff-inspect "$(cat <sigt文件>)"`（单行勿折行）——派活卡写 `< 文件` 重定向是错的，执行 session 已两次自行勘误。
- **Edit 类工具"在函数定义行插入新函数"会吃掉定义行换行**（函数体被挤进定义行，py_compile 立刻暴露）——结构性改动后先 py_compile 再跑用例。
- **全量回归（>10 分钟）与冻结用例（~8 分钟）后台并行起跑**，收尾前等两者都结束再 submit，别等不及先交。

## 起草与验收经验（T14 批次，operator 自记 + agent-t14 上报合入）

- **卡面"钉名"条款缺失不接受解释性放行**：operator 对实现自揭偏差按"解释分歧"放行，被异源评审依卡面钉名条款推翻（AC-01"verify_task 与 build_executed_document 链路新增可选参数"，实现只加其一）——#26 三分法从严口径：卡面点名了名字/路径的，缺一个就是实现侧违约。
- **卡面"全部入冻结用例"条款要逐条点名核对**：AC-04 写"门槛与降级规则的机器断言全部入冻结用例"，实际用例漏了 doubt 空引用拒收探针——起草验收时把条款拆成枚举清单逐条对用例，别用"覆盖了"这种整体感觉。
- **异源评审 headless 可行做法**：`kimi -m <模型别名> -p "<提示词>"`（不能配 --auto/-y），`--skills-dir <空目录>` 隔离 skill 防角色串台，材料全给绝对路径只读、唯一写文件指名 output 路径；评审报告 subject 钉 spec_pin 防串题，7 条判据一轮约 7 分钟。
- **refreeze 内建 Implemented→Ready 效果**：合同一变，refreeze 直接把已实现任务打回就绪（等于内建 reject），此时 reject verb 不可用（reject.invalid_state）——整改记录落 refreeze reason + 返场派活卡。
- **收官 `git add -A` 前先 `git status` 看脏面**：verify 跑过的 spec 目录会留 `__pycache__/`，一揽子 add 直接入库（T14 末班车 operator 自己违反 §7-6，事后补清理提交 + .gitignore）；状态仓已加 .gitignore，其它仓照此办理。
- **修冻结用例只改工作区副本，绝不直改 `specs/<spec_id>/<v>/` 冻结目录**：refreeze 被门拦住时尤其容易手滑改错对象（T15 operator 自踩：修复混入无关提交并推远端，事后恢复钉扎原状+撤回重提案，代价=冷静期重计 25 分钟）；提交前 `git show --stat HEAD` 核对文件清单是最后防线。
- **复用派活/返场卡模板时，账号、任务号、归因别名必须逐任务核对**：operator 把 T14 返场卡的 agent-t14 / on_behalf_of=agent-t14 抄进 T15 返场卡（用户当场抓到）；模板复用省力，但身份行抄错=归因污染指令。
- **8000 常驻服务的孤儿进程形态（11-16 起）**：经 PowerShell Start-Process 拉起的实例与任何 session 无父子关系（关 session 不杀服务）；日志在 `workspaces/signet-8000.log` / `.err.log`；若服务没了，按本节启动命令重启即可（重启=全量 token 失效，CLI 重新 login）。

## 起草与验收经验（T15 范围闸复盘，2026-11-17）

- **范围分类是人（走查人/需求 owner）的职责，agent 与 operator 只提供证据和分类建议**：验收只能以冻结三件套为判据；operator 自创的走查步骤、预装工具假设或理想用户旅程不得升格为额外 AC。走查发现不违反冻结 must 的新能力缺口，一律登记 enhancement/新需求且不挡 close；确需改变当前范围，必须由人明确决定后另走起草/refreeze。T15 实证：下载链接不触发下载违反 AC-03，属实现缺陷；CLI 客户端本体如何分发未被冻结卡要求，应登记 `cli-client-distribution`，不能据此扩大 T15 或拒验。
- **skill 修订避开在飞任务指纹**：T15 交付面包含 `skills/aidev-agent/SKILL.md`，范围闸条款先落本文件与设计稿；T15 ship 后再对 operator/agent skill 做独立提交，避免混入任务交付与异源评审钉值。

## 起草与验收经验（T20 模块化返场，2026-11-24）

- **函数整段搬运后必须与基线逐函数对照完整函数体**：编译通过和现有测试全绿不代表返回值、尾部语句或隐性事件契约没有丢失。T20 丢失 `return marker` 导致 `specification.invalidated` payload 变为 null，75 项 unittest 与 31 案首轮均未覆盖，最终由人工 diff 走查抓出。
- **服务层返回值若被调用方用于事件 payload 或落账内容，就是隐性契约**：拆分时逐调用点核对返回值的消费方式，不能只核函数名和签名。
- **端点仓库解析助手不得按端点类别套模板**：`resolve_repo`、`operator_repo`、`task_repository` 必须逐端点与基线核对；`operator_repo` 额外结算过期 veto，误替换会引入新的状态/Git 副作用。
- **证明某副作用消失必须带正控**：先 shim 记录调用，再直接触发一次证明 shim 有效；否则零计数可能只是探针没有接到目标路径。

## 起草与验收经验（T21 项目与客户端模块化，2026-11-25）

- **冻结资产钉值必须与 Git 净室字节一致**：状态仓 `.gitattributes * text=auto eol=lf` 会把 blob 与新鲜克隆归一为 LF；含 CRLF 的工作树钉值在净室必红。冻结前按 LF 字节计算哈希，并在新鲜克隆中实测；不得靠复制 CRLF 文件绕过。
- **自验案定位自身规格时必须处理多版本共存**：同一 contract_id 的 v1/v2/v3 会同时存在，返回首个候选会误验旧版；应选择在验的最新版本，并在 refreeze 后做真实多版本净室验证。
- **逐步门禁必须从开始就可达成**：目标形态案的规格红要明确允许到哪个步骤、何时必须转绿；最终全绿与每步当前应绿项全绿分开写，不能要求第一步就满足最终形态。
- **钉名数量与签名用 inspect/AST 实机提取并机器对账**，不要手数；函数搬运同时检查函数级全局引用可解析，避免过渡模块漏 import 直到行为用例才暴露 NameError。
- **每步都保留 moved-line/函数体对照证据**：生成式整段搬运能降低转写误差，但每步仍需检查非移动行只含模块文档与必要 import 调整。

## operator 冷启动教训（首个新 operator session 错误集，11-17 用户裁定）

- **用户的话 ≠ 流程授权**：讨论只记录、方向认可只记倾向、"登记"只进 backlog、"立项"才建任务、"签"只冻摘要对象——词表在 operator skill §1.1，行动前对不上词表就问，别用"应该是这个意思"补齐。
- **confirm 没有代办通道**：判据条目确认只能人在页面逐条打勾，operator 用任何通道（CLI/管理员）代办都是越界；"赞同架构"≠"确认全部条目"。
- **"修复/补缺口"不是实现的通行证**：平台代码、测试、分支、worktree——没有 enhancement 登记 + 需求/任务流程覆盖，一律不碰；技术准备也算越界。

## operator 流程教训（T22 返场状态机三连，2026-11-25 用户问责）

- **发返场指令前必须过状态机前置检查**：任务当前状态 → 返场动作需要的状态 → 状态门由谁触发。任务在 Implemented 时 agent 无法 claim，需重 claim 的返场必须 operator 先 reject 回 Ready，且要在指令里写明"若状态卡住等 operator reject"或直接先驳回再发指令。T17、T20、T22 同一坑踩三次，根因是前两次补完 reject 没有把检查固化进协议。
- **对账发现身份归因错误时，连同"重操作的状态门"一起设计处置**，不要只设计修正动作本身。

## operator 流程教训（T24 sigt 转写截断，2026-11-25）

- **派活卡中的 sigt 必须 cat 文件全文原样复制，禁止从验证输出的截断打印手抄**：验证命令常用 [:16] 打印签名段，手抄即得半枚令牌，agent 端报 auth.required 且难定位。出卡前核对签名段长度=32。
- **共享 HOME client.json 串身份实害（operator 面注记）**：`~/.signet/client.json` 只有一份，多 session 登录即互相覆盖身份——账本动作前重 login 不是仪式，是止血（T23 实害：发卡后他 session 登录覆盖，签出 actor 错误的 sigt）。（2026-11-30 改写收窄：agent 面凭票零登录后不再 login。）

## operator 流程教训（T26 sigt 聊天转录再犯，2026-11-26）

- **sigt 聊天粘贴传输第三次出事（T9 全段垃圾、T24 截断、T26 单字符 R→J 致 actor→acror + HMAC 失效），根因是 skill 派活卡模板自身写着"sigt 代码块"（references/dispatch-card.md 入场段），与 T9 hints「严禁经聊天粘贴传输」正面冲突**——照模板出卡即犯规。禁令升级：**派活卡只写 sigt 文件路径（workspaces/<任务>/.sigt-<执行者>.txt），卡面禁止出现令牌本体**；operator 落盘 sigt 必须二进制写、无尾换行（文本模式 \r\n 会被 $(cat) 带入令牌），并以 `handoff-inspect "$(cat <文件>)"` 端到端实测后再发卡。**（2026-12-01 T31 偿还注记）**：dispatch-card 模板已统一 $(cat) 形态（#75 模板侧 ship，平台仓 bb94e72）；CLI @file 侧随 CLI 平台小修批。
- **agent 端只读探针可定界转录损坏**：handoff-inspect 显示 actor=null + 负载解码键名畸形 + 服务端签发代码写死四键，三条互证即可判定损坏在传输段而非签发侧，无需重签，改文件接力即可（本次实证）。

## operator 流程教训（init-task 幂等自查，2026-11-25）

- **init-task 执行前/后必须查任务列表确认幂等现状**：重建类操作（void 后重立）尤其要先列出现存任务再决定是否需要新建，避免重试/双发产生不可清理的重复 Draft（task-9d641492 教训；Draft 无作废通道的债务本体与同需求提示/聚合视图建议已迁设计稿 §15 #60）。

## 平台债务观察（T18 v2 冻结案假绿与回归方法学，2026-11-26）

- **{"ok": true, "stage": "fixture"} 是假绿形态，逐案解析 verdict 时必须先剔除**：fixture-bail 型输出意味着该案什么都没测就收场（T18 v2 的 12/19 案因此空跑到 T23 验收才被发现）。债务本体已归位设计稿 §15 #53（含 owner 裁定的偿还方向与排期）；此处只记识别方法——看到 stage 标记的终态 verdict 一律回溯 fixture 前置是否真建立。
- **起草规范增补（已立项 T27，冻结前此处仅为提示）**：机测案不得把 fixture 失败呈现为 ok:true——终态 verdict 必须区分 stage（fixture bail 应 ok:false 或显式 skipped 标记），冻结前自验须检查"全绿"清单中无 stage=fixture 型 verdict。该规范修订已并入 T27 范围（spec-fbdfbc03 AC-04 / 三件套编写规范 §2.4），ship 后以规范文档为准、本条退役。
- **回归 runner 方法学**：历史冻结案（T18/T22 系）依赖每案新鲜 USERPROFILE 的可弃置环境（编排账号预置、薄客户端案每分部独立存储）；裸 for 循环直跑会产生 401/429/重复建号等环境性假红或假绿。operator 复跑历史冻结案必须自建 runner：每案隔离 USERPROFILE + 按需预置编排账号 + 逐案解析 verdict（拒绝 stage=fixture 型假绿入账）。

## 队列（remote-platform-usage 链）

- **remote-platform-usage 链当前队列（2026-11-30 T28 关闭后更新）**：T24 已 Done（beb3367）→ T26 已 Done（0bf62df）→ T27 已 Done（5f6202a）→ T28 已 Done（REQ-10 claim/sigt 安全模型，平台仓 66285dd：人本人门禁+无租约拒收+身份派生+凭票零登录，首个无账号派活实证；过程产物：返场修 CLI 两处归因、§15 #64 登记、AC-07 退役 7 条已执行）→ REQ-10 后续（t18-orch 前缀外残留洞随 operator-session-credentials 评估；tester 权限语义随 independent-tester-role 裁定）→ **T29 已 Done**（req8-guide-portability，平台仓 9e488e4：/guide 示例改 OS 中性形态；verify 175aaaaa，close b73951aa——AC-09 前置已清账）→ **T25 已 Done**（REQ-9 端到端净室总验收官：13/13 机测绿（AC-09 随 T29 修复码转绿=裁决链闭环）+AC-12 safety-veto 双绿（机测 151.1s+operator 亲跑复跑 206.5s，复跑外壳 480s 宽松化已披露）+AC-14 owner 会话签署；confirmed_by=nfsnyy-c 按 #72 过渡纪律首次实战（§15 #72 已注记执行记录）；verify 941c33fa / close 80cd9449 pushed+shipped；起草轮 4 项 enhancement 因无 In Progress 窗口被拒，转登 T30 窗口处置）→ **T30 已 Done**（#72 self_review 修门偿还：latest_claim_implementer 优先 submit 归因 obo，平台仓 b339721；5/5 冻结案绿+AC-02 safety-veto 双跑；**verify owner 同身份直过门=鸡生蛋点闭环，nfsnyy-c 过渡纪律自此降级历史参照**；§15 #72 已标偿还退役，#73/#74/#75 新登记；verify 704d21d3/close adeb73b6；**github 链路中断两提交+平台仓 b339721 本地在账延后补推，披露**）→ **T31 已 Done**（六合一触改批：#65/#67/#68/#70/#71+#73/#75-模板侧全偿还，平台仓 bb94e72——command-templates 三节+退役注记/dispatch-card 人审账号面+$(cat)/agent §1.1 归因改写/operator §3+§6/guide 第零步 zip 指引线上实证；#64 按 owner 裁拆出归口 CLI 批；#77 新登记=guide login 文案漂移；hints 漂移族 :120 移除、:124 改写；verify 71d3b8c3/close 36dd585b/ship 双仓已推）→ **T32 已 Done**（CLI 平台小修批：#64 SHARED_VERBS 合并注册+#74 sync 时序门形态 A'（第六次撞门提案 c025873e 修门后 A' 补收实证）+#75-CLI @file+#76 requirement-closeout 动词与 skill 收官检查+#77 guide 双角色分述线上实证；§15 #64/#74/#75-CLI/#76/#77 全退役；hints :164 移除；verify 08e75dba/close e8fb576b/平台仓 9049dd2 已推）。**remote-platform-usage 已关账**（2026-12-01 closeout e01897bb，REQ-1~10 全清单，账本第 13 个 closed 需求——平台远程化主链收官；链尾残留评估项：operator-session-credentials/independent-tester-role 为 draft 需求随用随裁；§15 #78/#79 待下个平台小修批）。hints-review 修正案仍待 owner 页面重 confirm。

## 起草对账经验（T26 测试分层，2026-11-26，spec-t26 提案 operator 评审合入）

- **起草分层/归类类任务先数清用例再动笔**：文件数≠用例数——grep `def test_` 逐文件计数求和，并以 `python -m unittest <模块>` 实跑 Ran 计数为最终口径（本案 17 文件 75 案，手工初数两处都错）。
- **动 tests/ 布局前先 grep 冻结件钉名路径**：在 signet-dev-state/specs 里 grep `tests/test_\w+\.py` 核历史卡面钉名（本案 spec-0a2a49a9/spec-cf06bbd5/spec-e63f984a 三处钉名模块路径），有钉则选打标弃分目录。
- **起草期基线实测要快准狠**：只跑未来快速层的 4 个文件（102s）即拿到分钟级证据与既有基线红，不必等 50 分钟全量。
- **净室冒烟驱动显式删 SIGNET_STATE_REPO/SIGNET_BASE_URL**：证明新用例零服务依赖；#53 纪律程序化——逐案解析末行 verdict，ok:true 且 stage=fixture 即判假绿。
- **整层执行类用例的拆案口径**：整层执行=单探针不可按案拆（拆案纪律保护探针全集不变），按 T24 先例声明 cases[].timeout_seconds 并写进 verify_notes 对账条款；45s 拆案线对其余可拆案继续有效。

## 平台操作要点（code_class 旗标落盘，2026-11-26 T26 首次）

- **T24 机制 ship 前 code_class 无正式写入通道**：任务 frontmatter 缺省无该字段（缺省 false）；签署摘要裁定 code_class=true 的任务，freeze 后由 operator 簿记直改 frontmatter 补旗标 + 披露 commit（范式 a2e8de4，注明裁决来源）。T24 ship 后改用其正式通道。code_class=true 任务 verify results 必携 code attest 段（T24 AC-04），实现派活卡须写明。**（2026-11-27 T27 起）**：attest required ≡ 显式 code_class=true ∧ 闭环（code_task_context 非空）——builtin 无 code_repo 任务豁免 attest（#55 修复已 ship 5f6202a），但携 code 段仍 verify.code_attestation_unexpected。

## 实现与回归经验（T24 实现期，agent-t24 提案 + operator 评审合入，2026-11-26）

- **codeflow 镜像 fetch 系 refspec 必须带 `+`**（fetch_branch/fetch_main/close_push_state）：镜像语义=跟随远端；AC-07「恢复后重试」会 force 回卷远端 main，非 + refspec 被 non-fast-forward 误拒 ship.push_failed（case-ship-failure-no-done 探针 3 抓出）。
- **基线回归起跑后再动 aidev/ 既有文件 = 基线污染**（T12 教训复犯）：边改边跑导致基线作废，只信改后全量；要么等基线跑完再动手，要么一开始就别跑。
- **历史冻结案钉名面随新任务退役是常态**：评估「保留 vs 删除」时先 grep 后续任务冻结案的函数级 import（legacy_ship.py 因 T23 case-code-repo 函数级消费而保留仓内、仅出 zip）。
- **zip 成员出包必须同查包内 import 一致性（T24 返场根因，operator 补）**：成员移出 zip 时，__init__/cli 等包内模块对它的 import 必须同步处置（容忍缺席或保留入包）——T24 移 legacy_ship 出包但 __init__.py:54 仍无条件 import，真 zip 解压即崩，T22 bootstrap 案兜住。出包类改动自验必做「真 zip 构建→解压→import→health」一探。
- **平台仓有两个 workspaces 根**：外层 `辅助开发平台/workspaces/`（现行任务工作区）与 `iteration-1/workspaces/`（T18~T23 历史工作区）——找历史冻结案草稿去后者。
- **CLI 本机执行器（local_verify）的净室 env 从 CLI 进程环境按 allowed_env 取值**：operator 验收平台任务时 SIGNET_PLATFORM_REPO/STATE_REPO/BASE_URL 三件套必须在 CLI 进程环境里；缺 SIGNET_PLATFORM_REPO 时 interfaces 非空的 conformance 阶段 fail-closed。
- **历史案复跑环境两类需求勿混（operator 补）**：T24 系自包含案要求 8000 空闲（自建实例）；T18 系编排案要求 SIGNET_BASE_URL 在线服务 + 可弃置状态仓（裸跑=connection refused 环境假红，非案红）。

## operator 流程教训与收官登记（T26 测试分层关闭，2026-11-27）

- **T24 attest 门与五段门对 builtin code_class=true 互相矛盾（平台缺陷，设计稿 #55）**：submit 门（AC-05）builtin 禁携 code 段且不留 code_submission 钉扎；verify 门（AC-04，codeflow.explicit_code_class 不看 builtin）显式 code_class=true 必携 code 段并对账钉扎——builtin code_class=true 任务逻辑上永不可验收（T26 实证：6 机测案全绿仅卡此门；T24 自身未命中因验收时 8000 跑旧码、门未生效）。**（2026-11-27）#55 已由 T27 修复并 ship（5f6202a，required 与 code_task_context 对齐），过渡纪律"builtin 一律 false"同期退役。**
- **单线程 HTTPServer 替身桩负载抖动（设计稿 #56）**：test_git_credential_hygiene 的 git ls-remote 30s 超时在 T26 验收日 3/5 失败率（agent v2 首跑、operator verify 首轮、单案复跑各中一次），绿轮 96-98s 正常。快速层成为验收门后此类抖动直接挡闸，修桩（ThreadingHTTPServer/连接管理）随 #53 族测试基建排期。
- **改进点与经验分通道（#13 裁定再实证，owner 纠正）**：T26 收官 4 项改进点（手册旧语义/zip 探针/commit_hash 通道/projection 健壮性）初误登本文件，已按分通道迁移设计稿 §15 #58（enhancement 池）——hints 只留经验（教下次怎么不上当），backlog 一律进 §15 池。
- **登记路由三次失效的机理与硬闸（T23 原始、T24 close 146c240 复发未发现、T26 close 再复发，owner 三问引出）**：§1.3 路由表一直在 skill 里且每 session 加载，仍三连犯——①收官"批次"框架把 N 条分类决策压成一次落账；②近期错误先例（146c240）的拉力大于 prose 规则；③"转登保全"框架下条目自带的 enhancement 标签被当内容描述而非路由指令；④drift 护栏只查 skill 文本管不到登记行为。**硬闸（自此执行）**：凡收官/登记批次，close 摘要必须附**逐项路由表**（条目→性质[经验/债务/改进点/判据]→去向），owner 审摘要时一眼可查；摘要无路由表即视为未完成的登记。模板固化已登记 §15 #59。
- **存疑即问人（owner 建议入闸，2026-11-27）**：分类拿不准的条目**不得自行落笔**——按 §1.3"先问要不要还"仍不清的，连同分类建议报 owner 裁定（与 #47 范围分类由人裁定同原则）；路由表允许第四值「存疑→owner」。宁可多问一次，不可猜着入库。
- **hints 退役仪式（2026-11-27 owner 修正案过渡期，hints-review REQ-6 页面化前）**：hints 不再是只增不销——operator 在 close 摘要附**退役候选**（理由四分类：已晋升 skill/规范、对应债务已偿还、一次性事件已蒸馏他处、误判噪音），owner 对话确认后移除；git 历史即审计，移除不丢账。首批候选触发点：:142 规范条（T27 ship 后）、builtin code_class 过渡纪律（#55 修门后）、dispatch-card 模板修复后的 sigt 传输条目。**（2026-11-27 执行记录）**：前两项已经 owner 确认移除/改写（队列行刷新、:53 改写、:155/:170 过渡纪律退役）；余 sigt 传输条目待 dispatch-card 模板修复。

## operator 流程教训（T27 关闭，2026-11-27）

- **8000 重启必须显式绑仓**：`python -m aidev.web.server --port 8000 --repo <状态仓>`（或 SIGNET_STATE_REPO）——漏绑时 health/login 正常（账号在 HOME 不在仓），但 verify 等 repo 依赖动词在 ensure_repository 炸 NotADirectoryError（T27 verify 首传实证）。重启后探针除 health 外须加一个 repo 依赖动词（如 log）。**（2026-11-30 补强）**：stale 铁证形态=新码必拒的行为被旧码放行（T28 实证：旧实例对无租约 sigt claim 返回 200，新码必 403 claim.not_claimed）——见 200 而非预期 4xx 即查实例启动时间。
- **verify --execute 与活体服务案的 SIGNET_BASE_URL 冲突（§15 #63 修复前绕行）**：CLI API 基地址与案件被测服务共用同一变量——results 模式手工通道：官方 `execute_cases_locally` 驱动跑案（进程内携 SIGNET_BASE_URL=被测实例）→ `assemble_results_document` 装配 → CLI `verify --results --evidence ...`（不携 SIGNET_BASE_URL，走 client.json 8000）。驱动范式存 `iteration-1/workspaces/t27-verify/run_cases.py`。
- **外层案超时默认 60s 会杀复活部级案**：local_verify 外层 per-case 超时取 CLI 进程 SIGNET_CASE_TIMEOUT（默认 60）——verify 复活五部（单部 110-320s）必须显式 `SIGNET_CASE_TIMEOUT=900`；该变量不在 allowed_env，内层 runner 仍走冻结默认（v2=180），两层互不干扰。
- **safety-veto 判据 verify 必须随附 manual_rerun（T28 首跑实证）**：卡面 strength=safety-veto 的判据，results 随件必须含 manual_rerun 段（command 非空字符串数组 + evidence 列表），否则装配即拒 verify.safety_rerun_required——人审复跑=operator 亲跑该案并留日志证据（T28 AC-01/02 亲跑留证 manual-rerun-ac01/02.log 入账）。
- **语义变更类派活卡必附「失效面盘点」（T28 组卡漏项，owner 一问引出）**："范围=需求已确认条目"的线性映射会漏掉需求的二阶失效面——新语义落地后哪些**现存文本**变成假话（双 skill、规范、模板、hints、本卡自身流程）。T28 实证：REQ-10 正文只写服务端语义，组卡照文本映射，漏列"双 skill 建号纪律修订"（模板 dispatch-card.md 本身就是被改对象，套用即复制旧框架——与 :173 登记路由三连败同机理：现存制品拉力 > 抽象规则）。**硬闸（自此执行）**：凡安全模型/协议语义/流程变更类任务，派活卡"范围+纪律"节必须含失效面盘点条目——枚举将被新语义证伪的现存文本清单（skill/规范/hints/模板），列入三件套合同面与验收锚；拿不准是否语义变更类，按「存疑→owner」报裁。

## 派活铸票教训（T28 入场 block，2026-11-27）

- **派活 sigt 身份口径（T28/REQ-10 已固化）**：sigt-reissue 由服务端按最近一次 task.claimed 记录确定性派生 actor（签发人）/obo（执行者），自由 --actor 已移除；CLI 双处归因（requests.py sigt_attribution / projection.py handoff_claim）显式 `--on-behalf-of` 优先、cli_user 回落、皆无省略——零登录时不得回落共享 HOME 缓存身份。（2026-11-30 由"铸票教训"改写为固化注记，原错票机理见 git 历史。）
- **派活铸票两径不可混（2026-12-02 T33 实现轮 operator 自误、agent 健康 block 兜住）**：**无活跃租约的任务（Draft/Ready/freeze 后）派活=operator 权威 claim**——本人 Bearer 直打 `POST /api/tasks/<id>/claims`（body `{"on_behalf_of":"<执行者>"}`），claim 受理建 24h 租约、响应 `handoff_token` 即派活 sigt；**sigt-reissue 仅用于活跃租约存续期的重发/返场铸票**（只按最近 claim 记录重铸、不建租约）。freeze 会清租约，故冻结后首派实现轮走 reissue 必撞 `claim.not_claimed`（REQ-10 无租约拒收语义）——T33 实证。判断口诀：派活前先查任务租约——lease 活跃→reissue 重发；无租约→权威 claim 铸票。
- **入场 block 是健康信号**：spec-t28 拒越权接管他人租约、拒无租约开工、列三选一处置项等 operator——硬性入场顺序被正确执行，block 通道按设计工作。

## operator 流程经验（T28 后首个凭票零登录派活实操，2026-11-30 T25 首派）

- **全新 Draft 任务首派 sigt 的引导路径（零 claim 记录时 sigt-reissue 409，勿卡住）**：T28 后 sigt 一律服务端按最近一次 claim 记录派生，新任务无记录——首派=operator 以本人交互会话直打 `POST /api/tasks/<task_id>/claims`（Bearer 会话令牌，body `{"on_behalf_of":"<执行者标签>"}`，身份键不是 actor）；权威 claim 与铸票同一动作，响应 `handoff_token` 即派活 sigt（actor 恒=签发人 nfsnyy，obo 钉执行者）。落盘二进制无尾换行 → `handoff-inspect "$(cat <文件>)"` 实测 → 发卡只写文件路径。有 claim 记录后的重发/返场才走 `sigt-reissue --task-id`（CLI 无 --actor）。本次实测落账 task.claimed actor=nfsnyy obo=agent-t25（9f2a883）。
- **claim 响应即任务包（REQ-3/T27 起）**：同一响应含 package 七键（task_md/requirement_body/materials/workspace_files 等），operator 出卡前的材料核对可直接读响应，不必另拉。

## 起草与验收经验（T29 req8-guide-portability，2026-11-30，agent-t29 提案 operator 评审合入）

- **复跑历史冻结案的包装案范式**：经 SIGNET_STATE_REPO 定位 `specs/<spec_id>/<v>/` 冻结件 + 读该版冻结 contract assets 钉值做 sha256 对账锁死复跑对象（防漂移/防替换），子进程原样复跑后解析末行 verdict 要求 ok:true+stage=assert——断言口径不弱于冻结面的程序化保证。
- **起草轮要录「修复后绿」又不碰共享平台仓工作副本（有在飞任务时）**：`git worktree add --detach <tmp> HEAD` 应用参考修订，SIGNET_PLATFORM_REPO 指 worktree 跑案，跑完 `git worktree remove`——两态记录与在飞 session 零冲突，工作副本 git status 留零改动证据。
- **快速层计数口径必须走模块入口**：`python -m tests.run quick --collect-only`；直接 `python tests/run.py quick` 因 import 模式差异 collect 到 0 案（假绿形态）——计数与跑案都走 `-m`。
- **被测实例扫描类用例（need_project=False）实测 7-23s 远低于 45s 拆案线**；含注册世界 setup 的案 36.9s 属正常——复跑/新立案时不要照抄旧时长做 timeout 声明，以本轮实测为准。

## 走查/编排经验（T24-AC11 走查夹具 v1 返工，2026-11-26）

- **走查夹具设计两闸必过**：verify.self_review（implementer≠verifier/confirmed_by；**T30 修门后 implementer 判定=优先取 submit 事件归因 obo**〔§15 #72，2026-12-01〕，委托流按执行 agent 规划夹具身份）与 verify.invalid_roles（verifier≠confirmed_by）——夹具身份规划先过这两闸再冻结。
- **裸仓 HEAD 未指 main 的连锁坑**：git init --bare 默认 HEAD=master，clone 拿不到检出、任务分支易成无父根提交（服务端合并炸 unrelated histories）——bare 建好即 symbolic-ref HEAD refs/heads/main。
## 平台仓工作流（2026-12-01 owner 裁定 → **2026-12-02 owner 改裁〔裁定 b〕**）

- **main 直推恢复（改裁 b）**：12-01 裁定「main 禁直推、一律 feature→PR」基于 ruleset 无 bypass 的前提；12-01 当日为 close --ship 机器通道给 ruleset 加了 nfsnyy bypass（按身份放行）后，这套凭据的直推实际已通，feature+PR 退化为单人自我审查的纯仪式。**12-02 owner 裁定：取消 feature+PR，平台仓改动恢复 operator 带外直推 main**（verify 后 commit+push 走 bypass 通路）。ruleset 保留（禁 deletion+禁 force push+PR 要求对外部协作者仍生效）；状态仓 signet-dev-state 不设保护（服务端机器落账，直推）；将来出现外部协作者时再设计「机器 bypass + 人类 PR」分轨（候选=GitHub App 凭据做 ship）。**（12-01 原文：main 禁直推〔ruleset active〕，平台仓一切改动走 feature/<名> 分支 → push → PR → 合并——前提已不成立，留档备查）**
- v1.0.0 = 首个正式 release（tag+GitHub Release+zip 工件）；发布按 #52 本应全量回归，本次 owner 指令跳过（快速层 34 绿为最近实证）。
- git 凭据 = GCM 令牌（contents 可写，**administration 不可写**——分支保护/bypass 类操作走 owner 页面）。

## OS 移植核查清单（T35/REQ-9 ④ 制度化，2026-12-02 close 落笔）

> 用途：凡移植类工作（新 OS 部署、跨 OS 执行面变更、凭证/权限/路径语义改动）**照单执行**，不再靠人肉发现（§15 #89 教训：T34 只 grep Windows 专有 API，漏 POSIX 权限位语义，askpass 执行位缺口流到部署现场才爆）。
> 用法：对目标改动面逐维 grep + 人工判读；命中按「本案修 / §15 登记 / 无需动+理由」分流，审计表入 task-draft 失效面节（T35 §7 为范式）。

1. **专有 API**：`msvcrt`/`winreg`/`ctypes`/`creationflags`/`startupinfo`/`os.startfile`/`signal.SIG*`（Unix 专属信号）——应零命中；平台判定单点 `os.name=="nt"`（与 signet_client/http.py user_home 同型），禁第三面（platform.system() 等）。
2. **环境变量**：Windows 专有变量（USERPROFILE/HOMEDRIVE/HOMEPATH/SYSTEMROOT/SYSTEMDRIVE/WINDIR/TEMP/TMP）不得无条件注入子进程——按宿主 OS 取标准集（Windows 9 项 / Linux 6 项 `PATH/HOME/USER/LANG/LC_ALL/TMPDIR`，T34/#87）；`Path.home()` 语义双 OS（Windows 读 USERPROFILE、Linux 读 HOME）——私有 HOME 隔离按 OS 覆盖对应变量。
3. **权限位**：①可执行脚本生成点（askpass 族/shebang 文件）write 后必须 `os.chmod(path, 0o700)`——Windows 无执行位语义不报错，POSIX 缺位即 EACCES（#89）；②秘密文件（server-secret/users.json/pats.json/git-credentials.json 族）0600 语义——显式 chmod 或钉住 atomic_write_bytes（mkstemp POSIX 0o600）通道；③Windows 只读处置——git 对象恒只读，rmtree 需 onerror=make_writable（specs.py:515 先例），shutil.move/rename 对新鲜克隆有杀毒瞬时锁竞争（WinError 5，重试容忍）。
4. **路径大小写**：路径规范化/判等函数不得无差别 lower()+分隔符转换——Windows 语义（lower+`\`）与 POSIX 语义（保大小写+`/`）分行；子路径判定分隔符随行（`"\\" if os.name=="nt" else "/"`）；Linux 大小写相异路径判等=误拒（可用性损）。
5. **分隔符/行尾**：`\` 字面量（路径拼接/子路径判定）逐处核对 OS 语义；行尾——git 面向写盘必须 `newline="\n"` 显式 LF；读入容忍 CRLF→LF 归一方向正确；`\r\n` 字面仅限协议面（HTTP multipart 等）；`os.pathsep`（非 `;`/`:` 字面）拼 PYTHONPATH 类变量。
6. **可执行解析**：`shutil.which`（双 OS 正确）优先于字面名假设；禁 `.exe`/`PATHEXT`/`cmd /c` 字面；合同 cases argv[0] 用 `"python"` 在仅 python3 的 Linux 宿主解析失败——新合同注记跨 OS 可执行名（历史合同不动）；shebang 脚本经 `sh <script>` 调用无执行位要求、经 exec 调用必须有执行位（与维 3 联动）。

执行纪律：移植类派活卡「失效面盘点」节必须附本清单逐维结论（命中表+分流），缺表不接受解释性放行；环境经验文本改动按维 2/5 复核双 OS 口径；本清单随平台演进增补（走 hints-proposal/enhancement 通道）。

- `aidev-agent.py log` 的 `--repo` 为必填（argparse 层），省略报用法错而非引导性错误——与 status/submit 自动附带口径不同，新 session 易踩（T36 登记）。
- 复核「计数钉」时 25/12=双 CLI 动词集（`--help` 动词枚举计数），不是集成层案数；集成层现行 41 案/13 模块（T36 登记，原 23/12 随 release-lease/renew-lease 落地更新为 25/12）。**（换轨注记 T41/#109：动词集与 tests 方法数是本规格自身集合钉，仍可用；被禁的是全仓 collect 等值钉。）**

- 双服务器共用 ~/.signet/client.json 必翻转（本地 127.0.0.1 与 106 两 operator 上下文互踩，T37/T38 期间四次实害、一次差点把任务建到错误服务器）：operator 动词前必核 client.json 的 base_url 指向预期服务器，不对则改回+重新 login；跨机操作高峰期待 CLI 多 profile 支持（随 operator-session-credentials 评估）。
- 第五/六次互踩实证（2026-12-04 T39 收官日）：本地 8000 上下文两度被 novel 侧 session 翻到 172.31.7.106（重启机器后仍再翻）。已验证的隔离通道：**双通道并用时不共享 client.json**——106 CLI 用 `USERPROFILE=<专用目录>` 环境变量重定向（PowerShell 会话内 `$env:USERPROFILE='C:\...\_signet106_home'` 后 login，token 落隔离目录 .signet/client.json）；HTTP 脚本通道自带 login 不读共享文件；每次动词前仍核 base_url。106 侧账号口令与本地不同（各自 users.json），凭据以 106 状态仓 design/operator-handover.md 为准。
- refreeze 后任务回 Ready，账本上必须有一次针对新 pin 的 submit 才能 verify——实现零改动也要走重 claim+resubmit 形式（「实现钉当前规格版本」不变量），返场指令别把这一步省掉。

- 需求切分/裁决项整理按端到端用户旅程自检，不按实现成本切分（T37 #102 教训：注册引导①③入批、持久化②以「涉存储面」推出，结果修了注册第一秒、没修每次登录的主路径，owner 二次被咬）：落笔前问「用户从入口到目标的全路径每一段都通吗」；owner 原始痛点句（「登入登出还是提示」）必须能在批次的 AC 里找到直接对应，找不到就是切错了。
- 「涉 X 面单独评估」的复杂度判断先核实再作拆分理由（同上教训：持久化听着动存储、实际可能是 users.json 加字段十行级）——未经验证的复杂度直觉不得作为把痛点主体推出批次的依据。

- 「概念退役」类工作的完成标准 = 语义假设全仓扫描，不止显式 if 特判（owner 2026-12-04 问责，F-12 返工实证）：REQ-7 内置项目退役清了身份分支，但漏扫「缺省=平台本体」式默认路径——conformance bootstrap（local_verify.py:392）假设被测对象必为 aidev 应用，首个外部项目 verify 即炸。退役类任务验收口径：除特判分支外，必扫默认路径/缺省行为/import 假设/文档口径四层；区分「客户端 import aidev 与 signet 服务端对话」（合法，服务端恒为 signet）与「执行/验收代码假设被测对象=平台本体」（非法，SUT 是任意项目）。
- 起草卡收尾节必须显式列交付物形态清单（draft/acceptance-card.json+contract.json+mapping.json+cases/ 红案+task-draft.md），不能只写"五段式 submit+evidence"（T39 返场实证：卡面范围写了七项实现内容但收尾节漏列交付物形态，agent 交付设计文档并期待"operator 定稿冻结三件套"——角色倒置；dispatch-card.md 模板"起草卡：产出三件套+用例"行必须落实到卡面文字）。返场指令四要素照 §7.9。
- 后台 Bash 任务（run_in_background）启动 cwd=会话 home 而非项目目录，`python -m aidev.web.server` 直接 ModuleNotFoundError（T39 部署三连失败实证）：起服务必须显式传工具 cwd 参数（或命令内 cd 前缀）；8000 重启后旧会话令牌即失效，任何动词前先重新 login（会话在内存，重启不保留）。
- **签发类动作：脚本落盘 ≠ 动作完成，必须核账本事件才算数**（T40 首派事故，2026-12-04 operator 自责、2026-12-07 对账时暴露）：operator 写好铸票脚本后向用户与派活卡宣称"首派完成、已端到端核验"，但脚本从未执行——账本只有 task.initialized 零 task.claimed，票文件不存在，起草会话三重取证后按纪律正确停手（不手抄不伪造），白跑一轮产出只能挂账等返场。纪律：任何 claim/freeze/sign/ship 类动词后，当场 `log` 读事件链确认新事件已落，票类还要核文件存在 + 字节前缀 + handoff-inspect 三件；汇报措辞区分"已备好待执行"与"已执行并核验"。
- **8000 重启后 login 401 先核 `~/.signet/users.json` 再怀疑口令**（2026-12-07 实证：文件被重建为 `{}`，3 字节，mtime=ctime 12-04 17:54，本机 nfsnyy 账号蒸发）：处置=admin CLI `python aidev-admin.py create-user --user <名> --password <密>`（直写服务端数据目录，零账本副作用）+ list-users 复核；同型风险=共享 HOME 下任何会话可清/翻凭据面，跨机双通道纪律（隔离 USERPROFILE）同样适用于 admin 面。
- **`POST /api/tasks/<id>/claims` 响应超时但服务端已落账**（2026-12-07 实证：urllib 30s TimeoutError，events.jsonl 已有 task.claimed + 租约落地）：先 `log` 核账再决定重试——重试会撞 lease_active 409；票未拿到时用 `sigt-reissue`（需已有 claim 记录派生身份，无 claim 时 409 走本条前置）。
- **"文件字节变了"先排除 EOL 归一化假红再断言越界**（2026-12-07 T40 对账自纠）：状态仓 `.gitattributes * text=auto eol=lf` 使工作副本 CRLF 件在 commit 时归一化——工作副本 46720 字节 vs blob 45946 字节差恰为 774 个 CR，一度被我误报为"提交后原件被改动"。判定式：`git status --porcelain -- <path>` 干净 + `git log -- <path>` 无新笔 = 内容零改动；核对漂移要比 blob（`git cat-file -s`/`git show`），不要比工作副本字节数。
- **同任务多轮 submit 的证据以 `-2`/`-3` 后缀并存入库**（2026-12-07 T40 三回合作首次实证）：evidence-store 同名冲突走后缀去重、非覆盖，故返场轮账本里会同时躺 N 轮全套证据（本单 44 件，其中 15 件与首轮逐字节相同）。对账口径：以**最新后缀组**为本轮提交面、并逐件哈希对照旧件判定"本轮真实改动面"（只有真改的件才异哈希），禁凭文件名猜；freeze 走 contract.assets 上传通道，与 evidence 目录无耦合（不受后缀影响）。
- **计数钉失效面盘点必须全扫历史冻结案体内嵌钉**（T40 实现轮实证，起草轮漏盘的返场根因）：新卡钉 `quick collect=N` 类全局计数时，盘点面不能只扫 tests/ 与账本——历史规格冻结案体（`specs/*/*/case-*.py`）内可能嵌同命令断言（`count != N`/`QUICK_PIN`），起草轮只跑九案冒烟暴露不出、参考实现同撞（红还被案体目录未跟踪的 error 掩盖）。根治归 §15 #109 自证锚换轨（**换轨注记 T41/#109：新范式下不再新增此类钉，本条转为历史件盘点纪律——盘点面仍须含 `specs/*/*/case-*.py` 内嵌钉，用于评估既有休眠钉随触发换轨的范围**）。落点候选：三件套编写规范失效面盘点清单加「同命令计数钉全历史扫描」一行（随 count-pin-mechanism 批并入）。
- **git grep 型零特判守卫会误伤测试方法名**（T40 实现轮实证）：守卫按 `git grep _probe_body|_probe_account` 扫跟踪件时，wrapper 测试方法名含被测私有符号字面即误伤（参考轮未暴露系因 wrapper 当时未跟踪）。写 wrapper 方法名避开被测符号字面；若守卫须精确到执行态，正则加 `def test_` 排除位。
- **Windows 净室子进程 shell folder 四件套**（T40 起草轮实证）：凡 spawn 子进程且 env 按白名单过滤，Windows 下必须显式钉 `USERPROFILE/APPDATA/LOCALAPPDATA/PROGRAMDATA` 指临时目录——缺 PROGRAMDATA 时 Known Folder 按 `%SystemDrive%\ProgramData` 字面**相对 cwd** 解析，会凭空生成 `%SystemDrive%` 假路径垃圾件（case-client-package-031 实测中招）。
- **PowerShell 取证日志编码坑两条**（T40 实现轮）：①`python … | Out-File -Encoding utf8` 在 PS5 系落 UTF-16LE/BOM，读回须转码——取证 log 统一由 Python 内直接写文件；②`git commit -m` 长中文带引号会被 PS 拆参/乱码，一律 `-F <msgfile>` 且 utf-8 无 BOM 写盘。另 `--snapshot` 类留证模式故意 exit≠0（settle 非空 failures），判读按 stage+failures 文本、勿以退出码误判案坏。
- **计数钉换轨完成（T41，§15 #109 偿还）**：回归守护案的计数口径自本批起为**自证锚**——钉本规格自身案集合（案数 + 案体 sha256 集合，声明于 contract.assets/自证锚索引件可机械对账）；`python -m tests.run quick --collect-only` 全仓聚合数作等值断言属**禁用反模式**（跨规格互斥必然性见 #109）。三处文本互洽：三件套编写规范 §2.5 / operator skill §7.12 / agent skill §6.2；历史已 close 任务不回填、随触发换轨。首例吃新范式的契约=T41 自身（case-self-anchoring-count 当场绿自证）。
- **quick 层不得再常驻绝对全局钉案**：需要长期守护某规格交付案集合时，写自证锚案（钉自身案数 + 案体哈希）；需要历史案体可追溯时用 `tests/_retired_<task>/` 归档目录（无 `__init__.py`，不入 discover 收集面）+ 退役注记，而非删除或直接钉全仓计数。**整层全绿口径须显式声明范围外红集**：卡面写「quick 全绿」时，若存在归属他任务/环境敏感的已知红，必须逐件点名并把红名单写成机检断言（红名单恰好性），不容静默扩大处置面或静默遗留（T41 D-1/D-2 教训）。
- **结果层（进 git 的测试）不得锚定出生层（workspaces 草稿）**（T41/REQ-6，owner 2026-12-08 裁定 D-1 全量入批）：`tests/` 里运行的每一个文件，其全部输入必须是 git 可跟踪面（平台仓自身、状态仓 specs/ 冻结件经 SIGNET_STATE_REPO 定位、或 tests/ 内自包含副本+同源台账）。锚 `iteration-1/workspaces/…` 草稿目录=把测试的生死押在被 .git/info/exclude 排除、clean checkout 必缺席的出生层目录上：本机绿、他机红、worktree/verify 沙箱红，且件数随宿主目录状态漂移（T41 实证：工作副本 9 件 vs 干净检出 13 件）。**过程层测试随便依赖工作区，但自己也只准活在工作区**。形态 A 的 wrapper 统一经 `tests/frozen_cases.py:case_dir(spec_id, filename)` 定位（最新版优先、逐旧版回退、缺席即 FileNotFoundError 人话报错）；禁各 wrapper 自行拼版本号路径（钉具体版本=又一种会漂移的静态锚）。
- **簿记直改 task.md frontmatter 必须用 `taskfile.dumps` 整件重写，且自校验要用权威 parser 读文件**（T41 实害，2026-12-07 operator 自误、agent-t41 正确停手）：拼接式改写 `raw[:i+3] + json.dumps(fm) + raw[j:]` 漏掉开栏换行落盘 `---{`，权威 `taskfile.loads` 严格要 `---\n{`，claim/status/package/submit/block/enhancement/collab **全端点 400 task.invalid_frontmatter**（连 block 上报通道同灭，agent 只剩 handoff.md 一条路）；而自校验脚本用 `raw.index('---')` 取 substring 再 `json.loads`——substring 解析会**吃掉缺换行**，"验证通过"照样损坏。硬纪律：①改 frontmatter 一律 `taskfile.loads` 现件 → 改 dict → `taskfile.dumps(meta, body)` 整件回写（禁手工拼接 `---` 行）；②写盘后校验必须是 `taskfile.loads(open(path,'rb').read())` 读**文件**（不是内存串、不是 substring）；③加服务端探针（status/package 200）作第三重；④提交前 `git diff` 逐行看开栏行。同类风险面：一切"文本级直改权威账本"的簿记动作（§7.7 回填、a0b4634 旗标先例）自今按①②③执行。
- **operator 复跑口径必须照抄平台装配函数，不得凭直觉收窄，且「我复跑红了」≠「agent 交付红了」**（T41 返场前 operator 自误，2026-12-08，当场向 owner 更正）：operator 自写独立复跑脚本时按「单案 fixtures」复制临时目录，而平台 `aidev/runner.py:copy_frozen_assets` 实为 `specs.contract_asset_paths()` = dependency_files ∪ **全部案** fixtures 并集、且**所有案共用同一临时目录**——窄复制使依赖邻案交付件（如 self-anchor.json 声明的其他案体）的案出现「声明件缺席」假红，operator 遂误判 agent 冒烟工具「复制面比执行器窄、把 AC-04 误报成红」并写进汇报。真相：agent 的 sandbox_smoke.py 用的正是平台同款口径，其 make_deliverables.py 内建 assert 已把关「索引件声明件 ⊆ 复制面」不变量，run1/run2 证据显示 AC-04 一直绿。硬纪律：①写独立复跑器前先读被复刻的执行器源码（grep 复制面/env 装配/cwd 三处），把「复刻口径 = 平台某函数」写进脚本头注释；②复跑出红，先归因自己（口径/环境/时序）再归因交付物——举证面要跑到 agent 的同款工具上对照（本案若先跑一次它的 sandbox_smoke.py 即不会误判）；③向 owner 汇报中的「质量注记」属事实断言，误判即撤回更正，不静默掩盖。
- **需求修正案（动 confirmed 需求）的完整通道与返场配套**（T41 首次实操，2026-12-08）：confirmed 需求经 API `update_requirement` 一律 `requirement.not_editable`（service/requirements.py:200 只放 draft/submitted）——唯一路径 = operator 簿记直改 + 披露（先例 8921fbd/债务 #44）：用 `requirements._compose_requirement_text` 合成（勿手拼 frontmatter），改后 status 回 **submitted**（confirm 门只认 submitted，requirements.py:269）+ 正文补裁定语境 + 落 `requirement.updated` 由 API 侧才有；簿记直改只 commit+push 文件本体，**不伪造 requirement.* 事件**（事件伪造=污染审计面）。配套返场四件：①`reject --category implementation`（Implemented→Ready，清租约）；②**旧 sigt 必作废**——REQ-10 无租约拒收，返场铸新票走 `POST /api/tasks/<id>/claims`（Ready 可权威 claim，service/claims.py:58）；③返场卡须写明两条状态前置（任务 Ready + REQ-n 已 confirm）与「未确认则只做既有面取证」的降级路径；④`req_items` frontmatter 旗标补齐归 operator 簿记（走 taskfile.loads→dumps 整件重写，见前条）。
