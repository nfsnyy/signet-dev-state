# AC-05 同族隐患全扫结论表（「不可哈希对象进 set/dict 成员测试」逐行扫描）

扫描范围：`aidev/specs.py` `_validate_schema_subset`（含递归）与 `validate_interfaces`
全函数体（含其直接调用的 `_validate_auth_matrix` / `_required_interfaces_string`），
行号为修复后（平台仓工作副本，基线 e767fe6 + 本修复）。

| # | 位置（修复后行号） | 成员测试表达式 | 结论 | 理由 |
|---|---|---|---|---|
| 1 | specs.py:295 | `set(schema) - SCHEMA_SUBSET_KEYWORDS` | 安全 | schema 经 :293 isinstance(dict) 门；dict 键天然可哈希 |
| 2 | specs.py:304（修复前 :299） | `schema_type not in SCHEMA_SUBSET_TYPES` | **修复前唯一命中（F-07）**；修复后安全 | 修复前 list 型 type 直接进 set 成员测试 → TypeError 逃逸；修复后 :300 先 isinstance(str) 判别，非字符串（含 list/可空写法）干净拒 c2.interfaces_invalid，成员测试只对 str 执行 |
| 3 | specs.py:314 | `item not in properties` | 安全 | item 经 :309 列表推导先验 isinstance(str)，非字符串列表在 :310 已拒 |
| 4 | specs.py:330 | `set(auth) != set(CREDENTIAL_FAMILIES)` | 安全 | auth 经 :328 isinstance(dict) 门；dict 键天然可哈希 |
| 5 | specs.py:374 | `method not in VALID_ENDPOINT_METHODS` | 安全 | 同一条件 `not isinstance(method, str) or ...` 短路，非 str 不进入成员测试 |
| 6 | specs.py:381 | `"success" not in responses` / `"rejection" not in responses` | 安全 | 成员为 str 字面量（恒可哈希），容器 responses 经 isinstance(dict) 门 |
| 7 | specs.py:385 | `endpoint_id in endpoint_ids`（set） | 安全 | endpoint_id 出自 `_required_interfaces_string`（:341 非 str 即拒），恒为 str |
| 8 | specs.py:389 | `(method, path) in method_paths`（set） | 安全 | method/path 分别经 :374/:377 验为 str，str 二元组可哈希 |
| 9 | specs.py:414 | `page in pages`（set） | 安全 | page 经 :402 验为 str |
| 10 | specs.py:428 | `"type" not in payload` | 安全 | 成员为 str 字面量，payload 经 isinstance(dict) 门 |
| 11 | specs.py:432 | `event_type in event_types`（set） | 安全 | event_type 经 `_required_interfaces_string`（:426）验为 str |
| 12 | specs.py:359-362（F-08 新增） | `interfaces.get(key) is None` | 安全 | 新增三键在场性门为 None 判等，非成员测试；随后 :363/:392/:417 取值均经 isinstance(list) 门 |

递归面：`_validate_schema_subset` 递归入口（:321 properties 子模式、:324 items）在函数
首行 :293 统一 isinstance(dict) 门，非 dict 子模式在递归入口即干净拒，无成员测试风险。

**结论**：修复前唯一命中 = specs.py:299（type-as-list，F-07 本体），与起草轮初扫结论一致；
其余 11 处成员测试均有前置类型门或操作数恒可哈希，无同族残留。
