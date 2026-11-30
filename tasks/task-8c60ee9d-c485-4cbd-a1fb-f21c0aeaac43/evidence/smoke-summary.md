# T29 起草轮冒烟汇总（红态两态记录 + 失效面盘点证据）

日期：2026-11-30（UTC 时间戳见各日志首行）｜执行者：agent-t29｜基线：平台仓 HEAD=66285dd（T28 ship 后）

## 1. 红态两态冒烟表（卡面硬条款：修复前必红 / 修复后绿，两态均记录）

| 轮次 | SIGNET_PLATFORM_REPO | case-guide-portability | case-t25-ac09-rerun |
|---|---|---|---|
| run1（修复前） | 平台仓工作副本原样（pages.py 未修） | **红** 7.0s，stage=assert（guide 盘符命中） | **红** 11.8s，stage=assert（T25 案 guide 断言红，exit=1） |
| run2（修复后） | 临时 git worktree @66285dd + 参考修订 | **绿** 22.9s，ok:true+stage=assert | **绿** 17.2s，ok:true+stage=assert |

- 日志：`case-smoke-run1-red.log` / `case-smoke-run2-green.log`（末行 verdict 均可机读；两案两态均无 stage=fixture 型假绿，§2.4 合规）。
- run1 红理由逐条（对账免重跑）：
  1. case-guide-portability：「guide: 无Windows 盘符路径」——/guide HTML 单行全文命中盘符正则（pages.py:307 `C:\Users\<你>\...` 字面经匿名下载面分发）。
  2. case-t25-ac09-rerun：「T25 案复跑转绿」——子进程复跑 T25 冻结件（sha256 对账一致）末行 verdict ok:false+stage=assert，failures=['guide: 无Windows 盘符路径']；「T25 案退出码 0」actual=1。T25 案内 skill/CLI zip 扫描与凭据卫生探针均通过，唯一红=guide 盘符（与 T25 起草轮 run2 证据一致）。
- run2 参考修订（实现轮参考形态，task-draft §6 同文；`git diff --stat`=1 file changed, 2 insertions(+), 3 deletions(-)）：

  ```diff
  -"<p>kimi-code：将下载的 SKILL.md 存至本机 <code>.kimi-code/skills/aidev-agent/SKILL.md</code>"
  -"（Windows 下即 <code>C:\\Users\\&lt;你&gt;\\.kimi-code\\skills\\aidev-agent\\</code>，"
  -"目录不存在就新建）；其它 coder agent 放入其各自的 skills 目录即可。</p></div>"
  +"<p>kimi-code：将下载的 SKILL.md 存至本机 <code>~/.kimi-code/skills/aidev-agent/SKILL.md</code>"
  +"（<code>~</code> 为用户主目录，目录不存在就新建）；其它 coder agent 放入其各自的 skills 目录即可。</p></div>"
  ```

- run2 录得方式（裁决项 §8-4）：`git worktree add --detach <tmp> HEAD` 建临时副本应用参考修订，SIGNET_PLATFORM_REPO 指临时副本跑案；跑毕 `git worktree remove`。**平台仓工作副本全程零改动**——冒烟后 `git status --porcelain` 空、`git diff -- aidev/web/pages.py` 空（2026-11-30T06:10Z 实测）。

## 2. 失效面盘点证据（卡面硬闸三项）

1. **tests/ 钉名断言排查**：`grep -rn "C:\\\\Users\|\.kimi-code\|skills/aidev-agent" tests/` 零命中；`grep -rn "guide|render_guide|接入指南" tests/` 零命中——无钉名断言旧示例文本的既有断言，无裁决项。
2. **/guide 分发面**：全仓 grep 违例字面仅 `aidev/web/pages.py:306-307` 一处；/api/skill、CLI zip、/api/norms 零触碰（AC-02 复跑 T25 案全量探针守护）。
3. **快速层计数**：`python -m tests.run quick --collect-only` → `{"count": 34, "layer": "quick", "ok": true}`（起草轮实测）；`python -m tests.run integration --collect-only` → 41。无任何测试 import pages/断言 guide——计数不回退，无受影响裁决项。

## 3. 环境与清理

- 冒烟环境：SIGNET_STATE_REPO=可弃置克隆（/tmp/t29-smoke-*/state，git clone 自 signet-dev-state）；两案净室自建被测实例（8124+ 端口段、案级临时 HOME），不消费 SIGNET_BASE_URL、未占 8000。
- 进程清理：冒烟后无 t29 前缀服务端进程残留（Win32_Process 命令行匹配 t29 零命中）；端口 8124 上观察到的 LISTEN 实例命令行为 `t25-case05-*`（agent-t25 在飞 session 的案级实例，非本案产物，未动）。
- T25 冻结件钉值对账：`case-portability-hygiene.py` 工作副本 sha256=250ddfca…f53548，与 T25 冻结 contract assets 钉值逐字一致（LF 字节口径安全）。
