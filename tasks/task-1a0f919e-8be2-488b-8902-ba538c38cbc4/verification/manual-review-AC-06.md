# manual-review-AC-06：T18 关闭证据效力复核（T27 验收人工判据）

- 任务：task-1a0f919e-8be2-488b-8902-ba538c38cbc4（T27，spec-fbdfbc03 v2）
- 验收人：nfsnyy（operator 会话对账呈报，验收人逐项复核后裁定）
- 日期：2026-11-27

## 复核对象

T27 复活五部 runner 批次模式全量日志（v2 冻结夹具原样、契约序 A→E、共享资产目录）：
状态仓 tasks/task-1a0f919e-8be2-488b-8902-ba538c38cbc4/evidence/v2-case-revival-*.log。

## 复核要点与结论

1. 逃逸集恰 16 案（submit 3 + submit-remote 3 + verify 3 + advanced 3 + close 4），
   与验收卡 AC-03 钉扎清单逐一相符，无增删。
2. 16/16 末行 verdict 均为 assert_pass、rc=0、stage=assert；零 stage=fixture 型假绿
   （§2.4 口径），超时/级联形态在 v2 runner（SIGNET_CASE_TIMEOUT 默认 180）下未再出现。
3. T18 v2 冻结夹具字节未改（状态仓 tracked 文件零改动，runner 自可弃置克隆原样读取）。
4. operator 独立抽验：AC-05 安全案与 case-claims-package v2 案亲跑转绿，
   quick 34 护栏亲跑 OK；复活批次日志与报告陈述一致。

裁定：**维持**——T18 关闭证据在现行代码（含 T27 三交付）上效力维持，16 案复活全绿
可作为 T18 关闭结论的持续有效见证。

验收人授权：对话「通过」（2026-11-27）。
