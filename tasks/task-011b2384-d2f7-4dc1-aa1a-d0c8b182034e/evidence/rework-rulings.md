# T36 起草轮返场指令（裁决落地修订，owner 2026-12-03「按建议」全裁）

任务 task-8aeaa574-c56a-4871-a013-2cb7fb3cd1ab（Implemented）。owner 已对 §9 十项裁决项全裁，按下列裁定修订三件套草案（acceptance-card.json / contract.json / mapping.json / task-draft.md），修订后 resubmit（同一报告可复用，deviations 增补本次修订说明）。不改实现代码、不 freeze。

## 裁定落地清单

1. **workspace 通道**：未绑定部署保留双轨（老部署兼容），绑定/注册表部署一律权威通道；B7 sync workspace_paths 远程化**另立**（已登记 §15 #100，不进本任务范围）。AC-02 措辞按「绑定/注册表部署下服务端不读客户端路径」收口。
2. **解析优先级定稿**：显式 repo 参数 > sigt.repo > 会话活动项目 > 绑定默认。AC-01 按此断言。
3. **页面 routes_pages.py 全族 None 硬编码豁免**（页面有活动项目切换器）——卡面明确豁免，不入修复面。
4. **operator 租约动词**：CLI 双动词 `release-lease` / `renew-lease` + 服务端单端点动作体 `POST /api/tasks/{id}/lease`。AC-04 按此形态断言（释放落 lease.released、续期落 lease.renewed、无租约/越权拒止）。
5. **docs 端点凭据面**：doc-get/doc-put 放开到 user 凭据族（交互 Bearer + PAT），doc-put 不给 sigt；norms 端点同族核对入实现轮。AC-05 按此断言。
6. **interfaces 声明**：interface_class=true 确认；interfaces 段实现轮端点定稿后补齐，freeze 前对账（c2 门）——task-draft §3 按此定稿。
7. **N1（log --repo 显式 pid 与省略口径分裂）并入 AC-01 守护面**同根修，不另立 enhancement。
8. **计数钉修订**：operator CLI 动词集 23→25（release-lease/renew-lease），AC-07 钉值改为 25/12/34（operator/agent/quick），其余不动。
9. **人审账号面**：confirmed_by=owner 本人（nfsnyy），verifier=operator——AC-09 人工项按此写。
10. **基线口径**：集成层 41 案仅参考记录，写入 task-draft §5 备注即可。

## 纪律

- 修订仅限三件套草案与 task-draft（工作区 + evidence 重传），平台仓零改动。
- resubmit 显式 `--on-behalf-of agent-t36`。
- 修订点与裁定逐条对应列入报告 deviations（对账用）。
