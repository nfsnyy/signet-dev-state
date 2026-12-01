# T32 实现摘要（agent-t32 / nfsnyy 凭票零登录）

## 平台仓改动面（基线 bb94e72 → 工作副本，git status 仅以下 8 件）

- signet_client/cli.py：#64 SHARED_VERBS 声明 + _register_shared_verbs 合并注册（operator/agent 双分支删本地 login/sigt-reissue 定义，尾部 health/log 吸收进共享表）；#75-CLI _resolve_at_file helper（run() 的 handoff-inspect 与 claim --handoff 两入口经它，错误 emit_error exit 2）；#76 operator 分支增 requirement-closeout（--requirement 必填/--repo 可选）。
- signet_client/requests.py：#76 requirement-closeout 映射 POST /api/requirements/{quote(id)}/closeout[?repo=...]（present 无空 query）。
- aidev/domain.py：#74 修门形态 A'——受理条件 base.state=="In Progress" 且权威现态 ∈ {In Progress, Implemented}；拒收码保持 enhancement.invalid_state（语义注记更新）；删 base_is_current 现态对账；enhancement.recorded 事件 before/after 改受理时权威态记账。
- aidev/web/pages.py：#77 render_guide 第二步卡改「按角色取得凭据」双角色分述 + docstring 同步。
- skills/aidev-operator/SKILL.md：动词表增 requirement-closeout 行；§4 仪式增需求关账检查步；§6 组卡节增条目；§7 对账清单增第 11 条。
- skills/aidev-operator/references/command-templates.md：增 requirement-closeout 关账模板节。
- skills/aidev-agent/SKILL.md：§1.2 首 bullet 增 @<文件> 间接读取一句注记；§1 operator 面动词清单增 requirement-closeout。
- tests/test_operator_skill.py / tests/test_skill.py：各并入断言锚（关账动词/条目覆盖率/模板节/@<文件>/sigt.file_missing），方法计数钉 13/10 不回退。

落地方式：workspaces/t32-init/apply_reference_edits.py 全量 21 对 old→new 应用于平台仓工作副本（逐对唯一匹配断言通过，输出 pairs=21），零手工编辑。

## 计数钉对账

- operator CLI 动词集 = 23（22 + requirement-closeout）/ agent = 12（case-guard-counts 探针①）
- sigt-reissue 双 CLI 硬拒 --actor（exit 2 + unrecognized arguments）探针②绿
- tests/test_skill.py=10、tests/test_operator_skill.py=13 方法计数探针③绿
- 快速层 collect-only=34 探针④绿；整层执行 ok:true count=34（AC-07）

## 自验（8 冻结案全绿，stage=assert，日志见 case-run2-*.log）

| case | 结果 | 时长 |
|---|---|---|
| case-cli-shared-verbs（AC-01，含真 zip 构建→解压→import 探针 d） | ok:true | 3.3s |
| case-t28-sigt-reissue-rerun（AC-01 探针 c，T28 v1 冻结案 sha256 锁死复跑，含探针 6） | ok:true | 43.6s |
| case-enhancement-sync-window（AC-02，M2 债务全链 + M1/M3/M4/M5/M6 五守护） | ok:true | 82.8s |
| case-handoff-at-file（AC-03，P1-P5 全探针，真服务端子进程端到端） | ok:true | 33.2s |
| case-requirement-closeout-cli（AC-04，P1-P4 静态锚/映射/死端口/端点门矩阵） | ok:true | 28.2s |
| case-guide-login-dual-role（AC-05，分述锚在场/旧文案缺席/步骤序/OS 中性） | ok:true | 3.6s |
| case-guard-counts（AC-06 新钉） | ok:true | 3.0s |
| case-quick-layer-green（AC-07 整层，count=34） | ok:true | 71.8s |

## enhancement 当场登记（时序门窗口内）

- proposal-c025873e-cdbe-4f8c-9de1-cdd5fdb39a2f（platform-repo .gitattributes eol=lf），登记时 base.state=In Progress。
- 时序注记：8000 现跑旧码（bb94e72 起实例）；本提案若在本案 submit 后、#74 修门 ship+重启前 sync 将撞 enhancement.invalid_state（债务本体形态）——operator 可选择①现在当场 sync（In Progress 窗口，新旧码均受理）或②待 T32 ship+8000 重启后 sync（新码形态 A' 受理，旧码拒）——恰好构成本案 #74 修门的一条真实 dogfood 实证。

## 环境残留

- 未起任何 8000 实例；8000 常驻实例（PID 6644）为 operator 资产，未触碰。verify 前 operator 须重启 8000 至 ship 后代码（pages.py 为服务端渲染面）。
- 各案服务端子进程均案内 finally 终止；私有 HOME/绑定仓随案即弃于系统 temp。
