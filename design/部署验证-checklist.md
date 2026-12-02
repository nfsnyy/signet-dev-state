# signet 新机器部署验证 Checklist（v1，2026-12-02 T34 close 后固化）

> 目标：在一台全新机器（Linux 为目标形态，Windows 亦可走 A/B 线）从零部署 signet 平台并跑通完整开发闭环。
> 本清单合并 T34 AC-06③ 挂起项（Linux 真机走查）。每步有判定标准，逐项打勾；踩坑回填到 hints.md。
> 执行人：owner（页面/判定）+ operator/agent session（CLI）。预计全程 1~2 小时。

## A. 部署线（新机器）

| # | 步骤 | 判定标准 |
|---|---|---|
| A1 | 装前置：`git` + `python3.11+` + `pip install -r requirements.txt`（fastapi/uvicorn） | `python -c "import fastapi, uvicorn"` 无错 |
| A2 | `git clone <平台仓 GitHub URL> && cd iteration-1`（private 仓需新机器配 GitHub 凭证：PAT 或 SSH key） | HEAD = 最新 main（≥ 9c5dce9） |
| A3 | 起服务（**未绑定新旅程**）：`SIGNET_PLATFORM_REPO=<平台仓绝对路径> python -m aidev.web.server --host 0.0.0.0 --port 8000`（Linux 直用 POSIX 路径，无 C:/ 形态要求） | 启动日志无 traceback；`curl http://127.0.0.1:8000/api/health` → `{"status":"ok"}` |
| A4 | 建首号：`python aidev-admin.py create-user --user <名> --password <密>` | 返回 ok；README :58 有该通道说明 |
| A5 | 本机浏览器访问 `http://<新机器IP>:8000`（防火墙放行 8000） | 登录页可达、signet 品牌在场 |
| A6 | 新用户旅程抽看：匿名 `GET /api/tasks` → 401；登录后无活动项目 `GET /api/tasks` → 400 `repo.no_active_project` 中文人话含 /projects 指引 | 两错误均人话可读，**不是** git.not_repository |
| A7 | `/guide` 首跑指引走查：注册项目并切换活动项目/同步项目/清除活动项目/本地路径注册/老部署可选绑定说明 | 五类指引在场、链接可达 |

## B. 项目开发线（在部署好的实例上跑完整闭环）

| # | 步骤 | 判定标准 |
|---|---|---|
| B1 | GitHub 预建双仓：`<proj>-state` + `<proj>-code`（private，可空仓） | 两仓可访问 |
| B2 | 页面 `/projects` 注册项目（state_repo=GitHub URL；code_repo=code 仓 URL）；或本地路径形态注册既有仓 | 注册 200，项目入列表 |
| B3 | 切换活动项目 → 建需求（含判据条目）→ 页面逐条确认 → 需求状态 confirmed | c6 闸前提就绪 |
| B4 | 建任务（页面或 operator CLI `init-task`）→ operator 铸 sigt（无租约通道：`POST /api/tasks/<id>/claims` body `{"on_behalf_of":"agent-tN"}`，取 result.handoff_token **编程写文件禁手抄**） | handoff-inspect 本地解析 actor 正确 |
| B5 | agent 入场：agent session 以 `SIGNET_BASE_URL=http://<新机器IP>:8000` 指向远程平台（agent 可在 owner Windows 本机跑——sigt repo=project_id 机器无关）；`claim --handoff @票文件 --workspace <ws> --on-behalf-of agent-tN` | claim ok:true authoritative，租约落账 |
| B6 | agent 起草三件套 → submit → operator 对账 → owner 签 → freeze → 实现轮 → submit | 全链事件归因 actor/obo 正确 |
| B7 | operator 复跑冻结案 → owner 走查人工项 → verify（verifier≠confirmed_by≠agent）→ close --accept --push --ship | close ok:true pushed:true |
| B8 | 平台特性抽看：读路径零网络体感（远端项目页面秒开）/ 项目详情「同步项目」+「上次同步」/ 顶栏「清除活动项目」/ 概况页 H1 跟随项目名 | 四项与 T33 走查口径一致 |

## C. T34 挂起项：Linux 真机走查（AC-06③ 合并于此）

| # | 步骤 | 判定标准 |
|---|---|---|
| C1 | 新合同按 Linux 宿主声明 allowed_env=Linux 6 项（PATH/HOME/USER/LANG/LC_ALL/TMPDIR）——B6 的冻结合同即首例实战 | contract.json environment 节为 Linux 集（非 Windows 9 项） |
| C2 | operator 在 Linux 上复跑该项目冻结案（execute_cases_locally 净室） | 全绿；子进程无环境饥饿（python/git 可达、中文 JSON 不乱码=LANG/LC_ALL 生效） |
| C3 | hints「## 环境（Linux）」节逐条实证：kill 替 taskkill / HOME 单变量私有隔离 / TMPDIR 惯例 / POSIX 路径直用 | 逐条与 hints 文本一致，出入即回填 hints |
| C4 | （可选进阶）agent worker 跑在 Linux 本机：claim→submit 全链 | skill Linux 口径实证通过 |
| C5 | **禁则验证**：历史 Windows 9 项合同**不要**在 Linux 直接复跑（裁决项-3：须 refreeze 换集）——若误跑，预期环境饥饿红，不是平台 bug | 知悉即可 |

## 已知坑位提醒（带过去）

- **GitHub 链路间歇断**（企业代理）：push/clone 失败先重试；平台读路径已零网络不受影响，写前对齐失败会拒写（git.fetch_failed 人话）
- **服务重启=全部 token 失效**：CLI 重新 login；agent sigt 不受影响（HMAC 与 token 无关）
- **显式 `--repo <pid>` 走注册表克隆路由**（state_repo 须可达）；日常 operator 动词**省略 --repo** 落绑定存储/活动项目，免疫远端断连（§15 #85）
- **首次切到远端项目**会触发首次克隆（一次性），之后读毫秒级
- Linux 部署若需 systemd/开机自启：本案未覆盖，自行包装 `python -m aidev.web.server` 即可（无 Windows 专有依赖）

## 走查结论回填

- 执行日期 / 机器形态：
- A 线结果：
- B 线结果：
- C 线结果（T34 AC-06③ 关闭依据）：
- 踩坑回填 hints 清单：

---

## 附录：命令版（按执行位置分块，尖括号为占位符）

### A 线 · Linux 新机器（ssh 进去执行）

```bash
# A1 前置（Debian/Ubuntu 系；其它发行版换包管理器）
sudo apt update && sudo apt install -y git python3 python3-pip python3-venv
python3 --version          # 建议 ≥3.11（与开发机一致；3.10 未实测）

# A2 拉平台仓（private：用 PAT 当密码，或配 SSH key）
git clone https://github.com/nfsnyy/signet.git signet-platform
cd signet-platform
git log --oneline -1       # 应 ≥ 9c5dce9（T34 ship）

# A1b 依赖（venv 规避 PEP 668 externally-managed 报错）
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt   # fastapi + uvicorn

# A3 起服务（未绑定新旅程；POSIX 路径直用）
export SIGNET_PLATFORM_REPO=$PWD
nohup .venv/bin/python -m aidev.web.server --host 0.0.0.0 --port 8000 > signet-8000.log 2>&1 &
sleep 3 && curl -s http://127.0.0.1:8000/api/health    # → {"status":"ok"}

# A4 建首号
.venv/bin/python aidev-admin.py create-user --user nfsnyy --password '<强密码>'

# A5 防火墙/安全组放行 8000（如启用）
sudo ufw allow 8000/tcp 2>/dev/null || true

# A6 旅程抽看
curl -s http://127.0.0.1:8000/api/tasks                # 匿名 → 401 auth.required
TOKEN=$(curl -s -X POST http://127.0.0.1:8000/api/login -H 'Content-Type: application/json' \
  -d '{"user":"nfsnyy","password":"<强密码>"}' | python3 -c "import sys,json;print(json.load(sys.stdin)['result']['token'])")
curl -s http://127.0.0.1:8000/api/tasks -H "Authorization: Bearer $TOKEN"
# → 400 repo.no_active_project（中文人话含 /projects 指引，不是 git.not_repository）

# 服务管理（重启=全部 token 失效）
ss -ltnp | grep 8000       # 找 PID
kill <pid>                 # 重启用 A3 命令
```

### B 线 · 浏览器（owner）+ Windows 本机 CLI

```bash
# B1 GitHub 预建双仓（网页或 gh CLI）
gh repo create <proj>-state --private
gh repo create <proj>-code --private
```

浏览器：登录 `http://<linux-ip>:8000` → /projects 注册项目（state_repo=state 仓 URL，code_repo=code 仓 URL；**私仓凭证**：注册后在项目详情「凭证」入口挂 PAT，对应 `/api/projects/<pid>/credentials`）→ 切换活动项目 → 需求页建需求+判据并逐条确认 → 建任务。

```bash
# B4~B7 operator CLI（Windows 本机，指向远程平台）
set SIGNET_BASE_URL=http://<linux-ip>:8000        # Git Bash: export SIGNET_BASE_URL=...
cd C:/myFolder/dsh/ai-registry/辅助开发平台/iteration-1
python -X utf8 aidev-operator.py login --user nfsnyy --password '<强密码>'
python -X utf8 aidev-operator.py init-task --repo <pid> --workspace workspaces/<tN>-init \
  --title "<题>" --requirement <req-id> --owner nfsnyy --actor nfsnyy

# 铸 sigt（无租约通道；TOKEN 用 B 线 login 返回值或重新 curl /api/login）
curl -s -X POST http://<linux-ip>:8000/api/tasks/<task_id>/claims \
  -H "Authorization: Bearer <TOKEN>" -H 'Content-Type: application/json' \
  -d '{"on_behalf_of":"agent-tN"}' > claim.json
python -X utf8 -c "import json;open('workspaces/<tN>-init/.sigt-agent-tN.txt','wb').write(json.load(open('claim.json'))['result']['handoff_token'].encode())"
python -X utf8 aidev-agent.py handoff-inspect "$(cat workspaces/<tN>-init/.sigt-agent-tN.txt)"   # actor 应=nfsnyy

# agent session 入场（同一 SIGNET_BASE_URL；sigt 机器无关）
python -X utf8 aidev-agent.py claim --handoff @workspaces/<tN>-init/.sigt-agent-tN.txt \
  --workspace workspaces/<tN>-init --on-behalf-of agent-tN

# 后续仪仗同本机惯例：对账 → owner 签 → freeze → 实现轮 → operator 复跑 →
# verify --results ... --verifier operator --confirmed-by nfsnyy → close --accept --push --ship
# （远程未绑定场景 operator 动词带 --repo <pid>，走注册表克隆路由，state 仓须可达）
```

### C 线 · Linux 新机器（T34 挂起项实证）

```bash
# C1 该项目首个任务的冻结合同即 Linux 集首例：freeze 前检查 contract.json
python3 -c "import json;print(json.load(open('<状态仓>/specs/<spec_id>/1/contract.json'))['environment']['allowed_env'])"
# 应为 PATH/HOME/USER/LANG/LC_ALL/TMPDIR + SIGNET 三件套 + PYTHONUTF8

# C2 净室复跑（平台仓已在 A2 拉好；驱动范式拷自 workspaces/t34-verify/run_cases.py，改 SPEC_DIR/路径）
cd <平台仓>
SIGNET_PLATFORM_REPO=$PWD .venv/bin/python workspaces/<tN>-verify/run_cases.py
# 判定：全绿；子进程中文 JSON 不乱码（LANG/LC_ALL 生效）、python/git 可达（PATH 生效）

# C3 hints Linux 节实证（对照 hints.md「## 环境（Linux）」逐条）
kill <pid>                      # 替 taskkill
HOME=/tmp/probe-home python3 -c "from pathlib import Path;print(Path.home())"   # → /tmp/probe-home
python3 -c "import tempfile;print(tempfile.gettempdir())"                       # 遵循 TMPDIR
```

### 备选：零 GitHub 依赖冒烟（B 线降级形态）

```bash
# Linux 机器上本地路径注册（T33 #84 特性）：跳过 B1/凭证
git init --bare /srv/<proj>-state.git && git clone /srv/<proj>-state.git /srv/<proj>-state-work
# 页面注册时 state_repo 直填 /srv/<proj>-state-work（裸本地路径）
# 差异：close --push 无 origin 可推 → close 省略 --push（本地在账），其余全链不变
```
