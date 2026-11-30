---
{
  "created_at": "2026-11-30T05:56:35.619Z",
  "lease": {
    "claimed_at": "2026-11-30T06:52:33.230Z",
    "claimed_by": "nfsnyy",
    "expires_at": "2026-12-01T06:52:33.230Z",
    "proposal_id": "proposal-a55b8c64-4d90-409e-8805-04cb614b1dc7"
  },
  "owner": "nfsnyy",
  "req_items": [],
  "requirement": "remote-platform-usage",
  "spec_id": "spec-ecba6dd6-cc3b-40fc-a849-81491f6fac3c",
  "spec_pin": {
    "acceptance_card": {
      "sha256": "189a313cbec5ac9652973c787f4a50a990cd026bf0d3e1ef7e16b23d6b4eb047",
      "version": "1"
    },
    "contract": {
      "sha256": "c1481b057db6d6a2a7db4862fe922d27dc2f85440fafa5b3924feff3520b0cf6",
      "version": "1"
    },
    "mapping": {
      "sha256": "c77732e8ae90794a2fe42d00459301282b5b0becc0226fe19a2af0152bb504b4",
      "version": "1"
    },
    "spec_id": "spec-ecba6dd6-cc3b-40fc-a849-81491f6fac3c"
  },
  "state": "In Progress",
  "task_id": "task-8c60ee9d-c485-4cbd-a1fb-f21c0aeaac43",
  "title": "T29 req8-guide-portability：接入指南 Windows 路径示例修复（REQ-8 字面，T25 AC-09 前置）",
  "updated_at": "2026-11-30T06:52:33.230Z"
}
---
# T29 req8-guide-portability（接入指南 Windows 路径示例修复，REQ-8 字面，T25 AC-09 前置）任务草稿

> 本文档经 `contract.environment.dependency_files` 声明为 `task-draft.md` 资产，freeze 时并入权威 task.md 正文。
> 范围 = remote-platform-usage 的 **REQ-8 字面**（「示例不写死 localhost、Windows 路径或 Git Bash」）在平台接入指南 /guide 的一页修订；缺陷由 T25 起草轮 case-portability-hygiene 真红抓出（T25 task-draft §8-9 裁决项①，owner 裁定走本平台侧小微修订通道、另立本案）。
> 本案为**语义变更类（内容证伪类）小微任务**：修复后现存违例文本被证伪，失效面盘点见 §7（硬闸三项已枚举）。

## 1. 背景与债务口径

- **缺陷字节证据**：`iteration-1/workspaces/t25-draft/evidence/portability-guide-red.md`——T25 起草轮 run2 真红（ok:false+stage=assert）：`aidev/web/pages.py:305-308` render_guide 的 skill 放置示例含 Windows 盘符字面「C:\Users\<你>\.kimi-code\skills\aidev-agent\」，经 /guide 匿名下载面分发，违 REQ-8 字面。
- **验收目标形态**：T25 冻结 AC-09 断言（`signet-dev-state/specs/spec-36f07fb7-f0d8-48b8-b662-2da03d7087cf/1/` contract.json case-portability-hygiene + acceptance-card AC-09 文本）——本案修复须令该案转绿，**断言口径不得弱于 T25 冻结面**（本案 AC-02 直接原样复跑冻结件并钉 sha256，程序化保证不弱化）。
- **排期约束（卡面钉名）**：本案须 **T25 verify/close 前 close**——T25 workspace_fingerprint 钉平台仓 ls-files，本修复 commit 若落在 T25 verify 之后会造成 ship 漂移 409；实现轮求快。
- **改动面**：aidev/web/pages.py render_guide 示例段（305-308 行，2 行量级）——示例改写为 OS 中性形态（如 `~/.kimi-code/skills/...`，可附各 OS 一句说明但不得出现盘符形态）；其余分发内容零触碰。

## 2. 交付（验收资产）

### 交付①：三件套（task-draft.md + acceptance-card.json + contract.json + mapping.json）

- 3 条 AC（AC-01/AC-02 机测 + AC-03【人工】渲染走查）；REQ-8 可移植性条款固化进 AC-01/AC-02 与 verify_notes。
- 机测 2 案（case_t29_common.py 公共净室夹具 + 2 个案文件），mapping 一案一行；interfaces 显式 null、operation_set=null。

### 交付②：冻结用例

- `case-guide-portability.py`（AC-01）：净室自建被测实例，匿名 GET /guide 静态扫描（口径与 T25 冻结案逐字一致：零盘符/零 localhost/零 Git Bash 形态）+ 正向锚定（示例段保留且 OS 中性，防"删示例凑绿"）。
- `case-t25-ac09-rerun.py`（AC-02）：经 SIGNET_STATE_REPO 定位 T25 冻结件，sha256 对账 T25 冻结 assets 钉值后子进程原样复跑，要求末行 verdict ok:true 且 stage=assert。
- `case_t29_common.py`：净室纪律程序化最小集（被测实例=临时 HOME+绑定可弃置克隆+8124+ 端口段；§2.4 stage 纪律）。

### 交付③：裁决项清单（§8，等 operator/owner）

### 配套：红态两态冒烟记录（evidence/）

- run1（修复前，平台仓工作副本原样）：两案必红（stage=assert 真红）——红态即规格目标。
- run2（修复后，临时 git worktree 应用 §6 修订形态录得）：两案转绿；平台仓工作副本零改动，实现轮正式修订后 verify 复跑覆盖。

## 3. 接口

contract.interfaces 显式 null——本案无新增/变更端点、表单、事件负载（/guide 为既有匿名下载面的内容修订，行为符合性由 2 案探针守护）。operation_set=null。

## 4. 机测规划（2 案 + task-draft.md，全部净室自建被测实例）

| case_id | AC | 性质 | 探针要点 | 起草轮实测 |
|---|---|---|---|---|
| case-guide-portability | AC-01 | 修复前红/修复后绿 | /guide 匿名 200；零盘符/零 localhost/零 Git Bash 形态（与 T25 案同口径正则）；示例段在场且示例行无盘符字面 | run1 红 7.0s / run2 绿 22.9s |
| case-t25-ac09-rerun | AC-02 | 修复前红/修复后绿 | T25 冻结件在场+sha256 钉值对账；子进程原样复跑；末行 verdict ok:true+stage=assert；退出码 0 | run1 红 11.8s / run2 绿 17.2s |

时长口径（§2.2）：起草轮两态实测（evidence/case-smoke-run1-red.log / case-smoke-run2-green.log）——case-guide-portability 7.0s（红）/22.9s（绿，含服务端实例启动抖动）；case-t25-ac09-rerun 11.8s（红）/17.2s（绿，T25 案 need_project=False 无注册探针，远快于 T25 起草轮含注册世界的 36.9s）——两案两态均远低于 45s 拆案线，缺省 60s 口径达标，**无需声明 timeout_seconds**。两案均可单案独立执行（案级临时目录即弃）。

## 5. 验收字面环境与红态说明

- 三件套 env：SIGNET_STATE_REPO=可弃置状态仓克隆（编排基准仓；两案仅读其 project.json/hints.md 合成案级绑定仓、并只读定位 T25 冻结件，不回写）；SIGNET_PLATFORM_REPO=平台仓工作副本（被测代码定位；实现轮修订后须指向含修订的工作副本）。两案净室自建被测实例（8124+ 端口段、案级临时服务端 HOME），不消费 SIGNET_BASE_URL、不占用 8000。
- 红态两态声明（卡面硬条款）：修复前 case-guide-portability 与 case-t25-ac09-rerun **必红**（stage=assert 真断言红，非 fixture 假绿）；修复后两案转绿。起草轮两态冒烟记录随证据（evidence/case-smoke-run1-red.log / case-smoke-run2-green.log）；run2 绿态在临时 git worktree（应用 §6 修订形态）录得，平台仓工作副本全程零改动（git status 证据随附）。
- stage 纪律（§2.4）：ok:true 必带 stage=assert；fixture 前置失败 ok:false+stage=fixture；验收对账先剔除 stage=fixture 型。
- 分层归类（§2.3）：2 案全部集成层；既有快速层 34 案零新增/改动、tests/ 零改动；回归口径=快速层全绿+集成层影响面关联子集（禁无差别"全量回归"）。
- 编排副作用声明：各案真实启动服务端实例、写案级临时目录（绑定仓/bare 汇仓/服务端 HOME），全部落案级临时目录即弃；无建号（本案不创建任何平台账号）、无跨案残留。
- code_class：本案为平台代码改动任务（pages.py 2 行量级）——freeze 后由 operator 簿记补 code_class 旗标（T24 机制），起草轮不碰 frontmatter；实现轮 verify results 须携 code attest 段（T24 AC-04 口径）。

## 6. 边界

- 改动面唯一：`aidev/web/pages.py` render_guide 的 skill 放置示例段（305-308 行）。实现轮参考形态（OS 中性，2 行量级）：

  ```python
  "<p>kimi-code：将下载的 SKILL.md 存至本机 <code>~/.kimi-code/skills/aidev-agent/SKILL.md</code>"
  "（<code>~</code> 为用户主目录，目录不存在就新建）；其它 coder agent 放入其各自的 skills 目录即可。</p></div>"
  ```

  （`%USERPROFILE%` 等其它 OS 中性形态亦可——AC 只钉「零盘符+示例段在场」，不钉具体措辞。）
- 不动 /guide 其它分发内容（获取 skill/登录/领取任务段）、不动 /api/skill、CLI zip、/api/norms 任何字节；不动 tests/；不动 skills/、signet_client/。
- hints.md 等状态仓内部文档含本机路径字面，但非 REQ-8 分发面（skill/CLI/指南），不在本案范围（T25 案扫描面=skill/guide/zip，同口径）。
- 明确不做：不引入新复杂安全体系（REQ-8 边界）；不处理 HTTPS（生产反向代理承担，带外）。

## 7. 失效面盘点（硬闸：内容证伪类必附）

- **① tests/ 钉名断言排查**：grep `tests/` 全量——`C:\Users`、`.kimi-code`、`skills/aidev-agent`、`guide`/`render_guide`/`接入指南` 均**零命中**；无钉名断言旧示例文本的既有断言，无需裁决项。
- **② /guide 匿名下载面**：修订仅限 render_guide 示例段（pages.py:305-308）；/api/skill（.signet-skill.md 源）、CLI zip、/api/norms/* 等其它分发内容零触碰——AC-02 复跑 T25 案全量探针（skill/guide/zip 扫描+凭据卫生）即守护此面。
- **③ 快速层 34 计数**：`python -m tests.run quick --collect-only`=34（起草轮实测确认）；无任何测试文件 import pages 或断言 guide 内容，集成层 41 案亦无 guide 断言——本案改动不触碰 tests/，计数不回退，无受影响裁决项。
- 被证伪的现存文本：仅 pages.py:307 盘符示例字面本身；无 skill/规范/模板/hints 文本因本修复变成假话（hints 内本机路径为操作坐标记录、非分发示例，见 §6）。

## 8. 裁决请求（必列，等 operator/owner 裁定）

1. **case-t25-ac09-rerun 时长对账**：起草轮两态实测 11.8s（红）/17.2s（绿），远低于 45s 拆案线，缺省 60s 口径达标、无需 timeout_seconds 声明——请 operator 对账时以 freeze 前复测值确认（若复测越线按 T24 先例声明 timeout_seconds=90）。
2. **【人工】AC-03 走查签署人**：默认 owner 亲自走查签署（confirm≠实现者规则不破），或 owner 指定验收人。
3. **复跑对象锚定 v1 路径**：AC-02 经 `specs/spec-36f07fb7-.../1/` 定位 T25 冻结件并钉 sha256；若 T25 后续 refreeze 升版（v2），本案锚定路径须同步裁决——排期约束（本案先于 T25 close）下预期不撞，登记备查。
4. **run2 绿态录得方式**：起草轮绿态在临时 git worktree（应用 §6 参考形态）录得、平台仓工作副本零改动；实现轮正式修订后须以正式工作副本复跑两案转绿（verify 自然覆盖）——确认此两态记录口径满足卡面「冒烟须两态都记录」。
5. 本案歧义一律 refreeze 通道，不口头裁定（#24 合规）。
