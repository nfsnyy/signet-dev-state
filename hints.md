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

## 端口惯例（本项目单机现状）

- `8000`：开发/验收默认端口；**验收类用例断言它不可达时必须是空闲的**，不要留实例。
- `8124+`：operator 簿记/被测服务临时实例用段，用完即关。
- 验收字面环境三件套：`SIGNET_BASE_URL`=被测服务自引用、`SIGNET_STATE_REPO`=可弃置的状态仓克隆（编排会真实写入）、`SIGNET_PLATFORM_REPO`=平台仓工作副本根。

## 账号与凭据（本项目约定）

- 人在本机的验收账号：`nfsnyy`（operator 持有，密码本地留存）。
- 编排用例自建账号一律 `<任务前缀>*` 随机后缀（t2*/t3*…），验收人 close 后在 users.json 批量 disable。
- 清理账号用 `aidev-admin.py` 时**不要用临时 HOME**（CLI 读本机 `~/.signet/users.json`，临时 HOME 下会落空）。
- **单机多角色必须为每个工作区会话设私有 HOME**（`USERPROFILE=<工作区>\.home` 后再 login）：`~/.signet/client.json` 只有一份，operator 与 agent 共用默认 HOME 时后登录者覆盖先登录者——本轮连环事故三次：token 串台、agent 误用 operator 令牌占了 8124/8125、agent 提案的 `on_behalf_of` 被污染成 nfsnyy。
- **服务 token 按进程实例发放**：服务重启或换端口后旧 token 全部失效，CLI 操作前必须重新 login（簿记跨服务 token 不通用）。

## 工作习惯

- 自验证据统一落工作区 `evidence/`（用例日志、回归日志、变更清单），submit 的 `--evidence` 从这里取。
- 验收人的人工核查记录惯例：`manual-review-<卡项>.md` + `manual-results.json`（含 sha256）。
- **状态机硬规则**：`reject --category input` 落 **Void 终态**，claim/freeze/refreeze/verify/close 全部无出路；input 类返场的唯一路径是**新建任务实体**（init-task → 原三件套 freeze），旧实体保留作审计，不要试图在 Void 实体上重开。
- **verify 前对平台仓先 `git add -A`**：`workspace_fingerprint` 只钉跟踪文件（`git ls-files`），新增文件漏 add 会导致 verify 与 ship 之间指纹漂移（ship 比对 409）。
- **close --ship 客户端超时 ≠ 失败**：CLI 默认 60s 超时可能小于服务端 commit+push 耗时；超时后先查账本（task 状态 + task.shipped 事件 + 远端提交）再决定是否补救，状态机本身保证幂等。
