---
{
  "created_at": "2026-11-13T09:42:11.040Z",
  "lease": {
    "claimed_at": "2026-11-16T01:02:33.349Z",
    "claimed_by": "nfsnyy",
    "expires_at": "2026-11-17T01:02:33.349Z",
    "proposal_id": "proposal-5f474b2e-5091-4cee-a046-0afd8e611097"
  },
  "owner": "nfsnyy",
  "req_items": [
    "REQ-1",
    "REQ-2",
    "REQ-3"
  ],
  "requirement": "cross-review",
  "spec_id": "spec-9c7da8a3-f4f9-4987-850d-5c7d039af08b",
  "spec_pin": {
    "acceptance_card": {
      "sha256": "b61ecdfc2f525577327105971c1f369dc8d95ed93041e8dae192bbd009533436",
      "version": "2"
    },
    "contract": {
      "sha256": "be0b4b949963dbf207ed504f9207b03f13fe13fe809fb725dbc8ac22a85d666e",
      "version": "2"
    },
    "mapping": {
      "sha256": "1e87ee49cae3f97fa035bf1e836ef784791a06aad6a53cbb0e027a7f803e9a26",
      "version": "2"
    },
    "spec_id": "spec-9c7da8a3-f4f9-4987-850d-5c7d039af08b"
  },
  "state": "In Progress",
  "task_id": "task-be1fc635-dac6-49e0-b11c-70d434f94f85",
  "title": "T14 异源 AI 评审阶段：verify 流水线的独立第二意见（cross-review）",
  "updated_at": "2026-11-16T01:02:33.349Z",
  "void_reason": null
}
---
# T14 异源 AI 评审阶段：verify 流水线的独立第二意见（cross-review）

## 背景

起草与实现同源（同模型同时代）时，用例与代码可能共同窄化卡面条款，两处同窄则 verify 全绿（#35 漏洞模式分析）。11-13 调研 SoduWork（github.com/mdiri-ai/SoduWork）验证"一个 harness 干活、另一个 harness 换模型对照判据评审，失败带理由打回"为成熟产品标配工序。本需求将其升格为验收流水线的一等阶段：verify 增加 ai_review 阶段，由与起草/实现不同源的模型对照冻结判据卡，独立评审实现差异与证据链，产出结构化逐条判定。人审与机测的位置不变，本阶段专杀"同源窄化+橡皮图章"。

## 目标

- verify --execute 在冻结机测与 conformance 之后、Verified 状态流转之前执行 ai_review 阶段（REQ-1）。
- 评审报告结构化逐条判定：per-AC verdict（pass/fail/doubt=存疑）+ 理由 + 证据引用；结论落 verification 证据链（带 sha256）（REQ-1）。
- 异源标识进报告头并落账；同源评审无效、operator 重派（REQ-2）。
- fail/存疑必引用具体证据，无引用 pass 一律降级存疑；门槛与降级规则机器断言入冻结用例（REQ-3）。

## 谁触发

- operator 在实现交付（Implemented）后签发异源评审会话（独立 session、不同模型），评审 session 只产出报告、不直写账本。
- operator 执行 verify --execute 时用 --review-report <path> 随附评审报告，ai_review 阶段随之触发；未附则阶段零输出跳过（对齐 conformance null-interfaces 先例）。
- close 人签前，operator/人审核对报告头 model_identity 是否同源、fail/doubt 引用是否具体（REQ-2 重派与 REQ-3 格式纪律为人工职责）。

## 怎么发生

1. **阶段接线（REQ-1/AC-01）**：verify CLI 新增 --review-report；服务端 verify_task / build_executed_document 链路新增可选参数 review_report_file（钉名）。阶段序：机测用例 → 既有门（状态/角色/self_review）→ conformance → **ai_review** → 落证 → Verified。未附报告零输出跳过；附全 pass 有效报告则照常通过，verification.initial payload 增 ai_review 键，报告原文落 tasks/{task_id}/verification/ai-review-report.json（sha256 对账）。
2. **报告 schema（REQ-1/AC-02，起草钉名）**：JSON 对象，顶层必含 model_identity（含非空字符串键 model/harness）、subject（task_id + spec_pin，均须与在验任务一致，深比较）、verdicts（对象列表，元素含 criterion_id/verdict/rationale/evidence_refs；verdict ∈ pass/fail/doubt；rationale 非空字符串；evidence_refs 字符串列表）。结构或 subject 不符 → verify.ai_review_invalid_report。
3. **覆盖对账（REQ-1/AC-03）**：verdicts 的 criterion_id 集合恰等于冻结卡全集且不重：全集外 → verify.ai_review_unknown_criterion；缺失或重复 → verify.ai_review_incomplete。顺序在结构校验后、权重裁定前。
4. **质量门槛（REQ-3/AC-04）**：fail/doubt 而 evidence_refs 为空 → verify.ai_review_invalid_report（拒收报告）；pass 且无引用 → 降级为 doubt，记入 payload ai_review.degraded（{criterion_id, from:"pass"}），summary 按降级后口径。fail/doubt 引用机器只断非空，文件:行/事件 id 格式为评审侧纪律。
5. **异源标识（REQ-2/AC-05）**：model_identity 原样落入 payload ai_review.model_identity 随事件落账；平台不建模型登记、不强制同源校验，同源无效判定与重派为 operator 人裁。
6. **权重分档（AC-06，起草提案 B，operator 可裁）**：fail → verify.ai_review_failed 阻断（任务保持 Implemented，details 含 fail 清单）；doubt（含降级）不阻断，仅经 payload 报告 operator。未附报告不产生判定。
7. **红绿交付**：六个新能力案起草期红并逐条抄录 failures；T12/T13 抽样案（verify-flow 三部、conformance-diff、current-semantics）当场绿。

| case_id | 净室预估 | 分部/理由 |
|---|---:|---|
| case-ai-review-wiring | 33s | 一次完整 fixture 链（init→freeze→claim→sync→submit→sync ≈28s，T12/T13 实测口径）+1 次成功 verify（机测 trivial 子进程+落证 ≈4s）+事件/文件断言 <1s；<45s 不拆 |
| case-ai-review-schema | 39s | 链 ≈28s +2 次拒签 verify ≈8s（缺 model_identity / spec_pin 不符 → invalid_report）；<45s 不拆 |
| case-ai-review-coverage | 39s | 链 ≈28s +2 次拒签 verify ≈8s（全集外 id → unknown_criterion；缺且重 → incomplete）；<45s 不拆 |
| case-ai-review-threshold | 39s | 链 ≈28s +2 次 verify ≈8s（fail 无引用 → invalid_report；pass 无引用降级+doubt 混合 → 成功并核 payload）；<45s 不拆 |
| case-ai-review-provenance | 33s | 链 ≈28s +1 次成功 verify ≈4s（model_identity 忠实落账+sha256+统计）；<45s 不拆 |
| case-ai-review-block | 37s | 链 ≈28s +2 次 verify ≈8s（fail 阻断 → ai_review_failed 且状态不变；全 pass 恢复 → Verified）；<45s 不拆 |
| case-verify-flow-main | 33s | T12 argv main 部（T13 实测 33s）；<45s 不拆 |
| case-verify-flow-self-review | 30s | T12 argv self-review 部（T13 实测 30s）；<45s 不拆 |
| case-verify-flow-manual | 22s | T12 argv manual 部（T13 实测 22s）；<45s 不拆 |
| case-conformance-diff | 10s | T12 in-proc stub（T13 实测 6s）；<45s 不拆 |
| case-current-semantics | 35s | T13 freeze/refreeze/runner 护栏；<45s 不拆 |

## 边界（本期不做）

- 不替代人审：close 人签不变；评审权重裁为"仅报告"或"全阻断"属 operator 裁决，本草案按分档（fail 阻断/doubt 报告）落 AC-06 与用例。
- 不替代机测用例：cases/conformance 照旧，ai_review 为增量层；未附报告的 verify 行为与现行完全一致。
- 评审 session 不直写账本：无新事件类型、无新端点/表单；verify 既有端点仅增可选 review_report 上传字段（输入侧，响应形貌与状态码不变）。
- 平台不做模型登记/同源强制校验（轻机制：报告头声明+机测锚+payload 落账）；证据引用格式（文件:行/事件 id）机器只断非空。
- 评审会话的派活凭证形态（评审 sigt 或材料直传）为 operator 仪仗细节，不入机测面。
