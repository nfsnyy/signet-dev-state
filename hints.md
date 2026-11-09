# signet 项目建议区（hints）

本文件承载**环境/项目级经验**（区别于平台级协议——那些归 skill）。agent 入场必读（T5 起随任务包注入工作区）；任何人可直接编辑本文件，变更走 git 留痕。

## 如何反哺（分通道，勿混）

- **改进点**（平台/项目该怎么改）→ 用 `enhancement` 动词登记，进 backlog 容器，operator 分拣。
- **经验教训**（后辈该怎么干活）→ 写你工作区里的 `hints-proposal.md`（随手记，一条一行即可），submit 后由 operator 验收时评审合入本文件。

## 环境（Windows + Git Bash）

- **环境变量路径必须用 `C:/...` 形态**：Git Bash 只对命令行参数做 `/c/...`→`C:\...` 转换，环境变量赋值不转换。服务端 env（SIGNET_STATE_REPO / SIGNET_PLATFORM_REPO 等）写 `/c/...` 会静默失效（绑定不存在、编排用例批量误挂）。CLI 的 `--repo` 参数则两种形态都行。
- 起服务前先 `netstat -ano | grep 127.0.0.1:<port>` 确认端口空闲；收尾必须关闭自己起的全部实例（含后台任务）。
- 杀进程按端口定位 PID 再 `taskkill //PID <pid> //F`；杀簿记/包装 shell 的子进程时注意 kill 可能只杀到包装进程。

## 端口惯例（本项目单机现状）

- `8000`：开发/验收默认端口；**验收类用例断言它不可达时必须是空闲的**，不要留实例。
- `8124+`：operator 簿记/被测服务临时实例用段，用完即关。
- 验收字面环境三件套：`SIGNET_BASE_URL`=被测服务自引用、`SIGNET_STATE_REPO`=可弃置的状态仓克隆（编排会真实写入）、`SIGNET_PLATFORM_REPO`=平台仓工作副本根。

## 账号与凭据（本项目约定）

- 人在本机的验收账号：`nfsnyy`（operator 持有，密码本地留存）。
- 编排用例自建账号一律 `<任务前缀>*` 随机后缀（t2*/t3*…），验收人 close 后在 users.json 批量 disable。
- 清理账号用 `aidev-admin.py` 时**不要用临时 HOME**（CLI 读本机 `~/.signet/users.json`，临时 HOME 下会落空）。

## 工作习惯

- 自验证据统一落工作区 `evidence/`（用例日志、回归日志、变更清单），submit 的 `--evidence` 从这里取。
- 验收人的人工核查记录惯例：`manual-review-<卡项>.md` + `manual-results.json`（含 sha256）。
