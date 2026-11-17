# case-frozen-integrity 冻结案断言形式不可满足分析报告

日期：2026-11-17（agent-t16 实现会话）
被测服务：http://127.0.0.1:8124（SIGNET_STATE_REPO=可弃置克隆 t16-state，origin 挂 bare 汇仓）

## 结论

`case-frozen-integrity.py` 第 45–47 行：

```python
keys = sorted((events[-1].get("payload") or {}).keys())
checker.expect(keys == ["expected", "actual", "file", "spec_id", "version"], ...)
```

`keys` 是 `sorted(...)` 的返回值。Python `sorted()` 对字符串列表按码点升序，
对集合 {spec_id, version, file, expected, actual} 的输出恒为：

```python
['actual', 'expected', 'file', 'spec_id', 'version']
```

与冻结字面量 `['expected', 'actual', 'file', 'spec_id', 'version']`（前两个元素
顺序不同）**在任何服务端实现下都不可能相等**。已用 Python 实测复核
（见 evidence/frozen-integrity-keys-proof.txt）。

服务端 payload 键名由冻结 interfaces EVT-01 钉死（恰 spec_id/version/file/expected/
actual 五键，小写），服务端对这五个键的任何排列都不影响 sorted() 的输出顺序。

## 判定

该断言为起草期笔误（字面量未排序；意图显然是"payload 恰含五键"——与卡面
AC-03"payload 恰含五键：spec_id、version、file、expected、actual"一致）。
按平台纪律：**冻结件不可由实现会话修改**，处置 = 报告 operator，由人裁定
（refreeze 修订该资产，或以集合语义放行）。范围分类由人裁定（#47）。

## 该案其余断言的实现侧验证（全部通过，见 evidence/case-frozen-integrity.log）

- [claim] 篡改 mapping.json 一字节 → 编排 POST claims 400，error.code 恰为
  `c7.spec_tampered` ✓
- [claim] 落 `specification.tamper_detected` 事件 ✓
- [verify] 篡改 → verify --execute（JSON 表单通道）400 `c7.spec_tampered` ✓
  （verify 端点已改为 repo 先行解析，先于字段校验拒绝）
- [verify] 落 `specification.tamper_detected` 事件 ✓
- 事件 payload 恰含五键 spec_id/version/file/expected/actual ✓
  （唯 sorted 顺序字面量一条形式不可满足）
- git 还原字节后同一 Ready 任务编排 claim 恢复 200（无误报）✓

证据文件：
- evidence/case-frozen-integrity.log（案执行输出：仅两条 sorted 序 FAIL）
- evidence/frozen-integrity-keys-proof.txt（Python 数学证明）
