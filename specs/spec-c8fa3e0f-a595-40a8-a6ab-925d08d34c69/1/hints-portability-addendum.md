# OS 移植核查清单（hints.md 增补草案，T35/REQ-9 ④，close 时 operator 评审落笔）

> 用途：凡移植类工作（新 OS 部署、跨 OS 执行面变更、凭证/权限/路径语义改动）**照单执行**，不再靠人肉发现（§15 #89 教训：T34 只 grep Windows 专有 API，漏 POSIX 权限位语义，askpass 执行位缺口流到部署现场才爆）。
> 用法：对目标改动面逐维 grep + 人工判读；命中按「本案修 / §15 登记 / 无需动+理由」分流，审计表入 task-draft 失效面节（T35 §7 为范式）。

## 六维核查清单

1. **专有 API**：`msvcrt`/`winreg`/`ctypes`/`creationflags`/`startupinfo`/`os.startfile`/`signal.SIG*`（Unix 专属信号）——应零命中；平台判定单点 `os.name=="nt"`（与 signet_client/http.py user_home 同型），禁第三面（platform.system() 等）。
2. **环境变量**：Windows 专有变量（USERPROFILE/HOMEDRIVE/HOMEPATH/SYSTEMROOT/SYSTEMDRIVE/WINDIR/TEMP/TMP）不得无条件注入子进程——按宿主 OS 取标准集（Windows 9 项 / Linux 6 项 `PATH/HOME/USER/LANG/LC_ALL/TMPDIR`，T34/#87）；`Path.home()` 语义双 OS（Windows 读 USERPROFILE、Linux 读 HOME）——私有 HOME 隔离按 OS 覆盖对应变量。
3. **权限位**：①可执行脚本生成点（askpass 族/shebang 文件）write 后必须 `os.chmod(path, 0o700)`——Windows 无执行位语义不报错，POSIX 缺位即 EACCES（#89）；②秘密文件（server-secret/users.json/pats.json/git-credentials.json 族）0600 语义——显式 chmod 或钉住 atomic_write_bytes（mkstemp POSIX 0o600）通道；③Windows 只读处置——git 对象恒只读，rmtree 需 onerror=make_writable（specs.py:515 先例），shutil.move/rename 对新鲜克隆有杀毒瞬时锁竞争（WinError 5，重试容忍）。
4. **路径大小写**：路径规范化/判等函数不得无差别 lower()+分隔符转换——Windows 语义（lower+`\`）与 POSIX 语义（保大小写+`/`）分行；子路径判定分隔符随行（`"\\" if os.name=="nt" else "/"`）；Linux 大小写相异路径判等=误拒（可用性损）。
5. **分隔符/行尾**：`\` 字面量（路径拼接/子路径判定）逐处核对 OS 语义；行尾——git 面向写盘必须 `newline="\n"` 显式 LF；读入容忍 CRLF→LF 归一方向正确；`\r\n` 字面仅限协议面（HTTP multipart 等）；`os.pathsep`（非 `;`/`:` 字面）拼 PYTHONPATH 类变量。
6. **可执行解析**：`shutil.which`（双 OS 正确）优先于字面名假设；禁 `.exe`/`PATHEXT`/`cmd /c` 字面；合同 cases argv[0] 用 `"python"` 在仅 python3 的 Linux 宿主解析失败——新合同注记跨 OS 可执行名（历史合同不动）；shebang 脚本经 `sh <script>` 调用无执行位要求、经 exec 调用必须有执行位（与维 3 联动）。

## 执行纪律

- 移植类派活卡「失效面盘点」节必须附本清单逐维结论（命中表+分流），缺表不接受解释性放行（与 #26 钉名从严同口径）。
- 环境经验文本（skills/hints/规范）改动按维 2/5 复核双 OS 口径——Windows-only 条目标注，Linux 对应补全。
- 本清单随平台演进增补（新维度/新先例），增补走 hints-proposal/enhancement 通道。
