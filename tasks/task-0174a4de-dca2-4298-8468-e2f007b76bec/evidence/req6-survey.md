# T15 起草期 REQ-6 现状勘察（平台可获取性："材料经本地路径获取"现状清单）

勘察人：spec-t15（T15 起草 session，2026-11-16）。勘察方式：本 session 入场过程自身体验（一手证据）——需求经 `GET /api/requirements/skill-distribution` 拉取成功；skill/规范/原型经平台仓本地路径读取；任务包经 claims 响应与 `build_task_package` 源码确认。线上服务：127.0.0.1:8000 常驻实例（预 T15 代码）。

| 材料 | 事实源 | 现状通道 | 已通 API？ |
|---|---|---|---|
| skill（aidev-agent） | 平台仓 `skills/aidev-agent/SKILL.md` | 本地路径 + 同机 skill 注册直指 | 否：`GET /api/skill` 不存在（匿名 401 门拦截） |
| 三件套编写规范 | 平台仓 `doc/三件套编写规范.md` | 仅本地路径 | 否 |
| 页面呈现规范 | 平台仓 `doc/页面呈现规范.md` | 仅本地路径 | 否 |
| operator 手册 | 平台仓 `doc/operator手册.md` | 仅本地路径 | 否 |
| 原型（12 个 html） | 平台仓 `doc/prototype/*.html` | 仅本地路径（style.css 已挂 /static） | 否 |
| 派活卡模板 | operator skill §5 五段模板（债务 #36 无独立文件） | 仅 operator session 本地 skill | 否 |
| hints | 状态仓根 `hints.md` | 任务包注入 workspace_files（既有通道） | 半通：随任务包走，无读端点 |
| 需求正文 | 状态仓 `requirements/<id>/requirement.md` | `GET /api/requirements/<id>` | **是（实测 200）** |
| 任务/事件/证据/冻结资产 | 状态仓 | tasks/events/evidence/assets 端点 | **是** |
| 任务包（skill 字段） | — | claims 响应 package | 否：现行 package 无 skill/materials 字段（源码 + 实测双确认） |

结论：REQ-6 要根治的是前七行"仅本地路径"。本卡（T15）落地后：skill 经 /api/skill + 任务包双通道；doc/ 四规范+原型经 /api/norms/<name>；材料清单随任务包声明。hints 维持任务包注入（本期不新增读端点）；派活卡模板随债务 #36 另行平台化。
