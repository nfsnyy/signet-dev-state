# hints.md Linux 节 addendum（T34 / §15 #87 起草件）

> 本文件为状态仓根 `hints.md` 的增补草案，由 operator 在 T34 close 时评审落笔（hints 是状态仓文本，agent 不直接改）。
> 落笔形态建议（裁决项-11）：现「## 环境（Windows + Git Bash）」节原样保留，本节作为并列新节插入其后——双 OS 口径 = 分节并列，不互相改写既有 Windows 条目。

## 环境（Linux）

- **环境变量路径直用 POSIX 绝对路径**（`/...` 形态）：Linux 无 Git Bash `C:/` ↔ `/c/...` 转换陷阱（该铁律为 Windows-only）；CLI 命令行参数与环境变量同形态，无两态之分。
- **allowed_env 按宿主 OS 取标准集**：Linux 标准 6 项 `PATH/HOME/USER/LANG/LC_ALL/TMPDIR`。Windows 9 项中 6 项（SYSTEMROOT/SYSTEMDRIVE/WINDIR/USERPROFILE/HOMEDRIVE/HOMEPATH）在 Linux 不存在——声明了也被净室 `if name in os.environ` 过滤，徒增误读；TEMP/TMP 在 Linux 惯例为 TMPDIR。
- **杀进程**：按端口定位 PID 后 `kill <pid>`（顽固时 `kill -9 <pid>`）；`taskkill //PID <pid> //F` 为 Windows-only 处置，Linux 无此命令。
- **私有 HOME 隔离**：覆盖 `HOME` 即够（Linux 下 `Path.home()` 读 HOME）；Windows 需覆盖 USERPROFILE 的手法为 Windows-only（`Path.home()` 不读 HOME）。
- **服务启动 env 形态**：`SIGNET_STATE_REPO=/path/to/state SIGNET_PLATFORM_REPO=/path/to/platform python -m aidev.web.server --port 8000`——值直用 POSIX 路径，无 `C:/` 形态要求；平台仓代码变更后同样必须重启才生效。
- **临时目录**：`tempfile` 遵循 `TMPDIR`（Linux 惯例）；Windows 的 TEMP/TMP 变量在 Linux 不存在。
- **locale 与中文输出**：净室/子进程链路缺省 POSIX/C locale 时中文 JSON 结算可能乱码——合同 allowed_env 声明 LANG/LC_ALL（标准集已含），Python 解释器自身另有 PYTHONUTF8 兜底。
