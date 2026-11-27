# case-layer-classification 冻结案缺陷分析（T26 实现轮自验发现）

## 现象

实现轮按钉扎清单完成 75 案打标（19 个 TestCase 类全部显式携带 layer 类属性，
快速层 34 / 集成层 41，与 AC-01 清单逐文件一致）后，冻结案
case-layer-classification 仍全红：19 个类逐一报
`layer=<quick|integration> 与钉扎清单 <整数> 不符`，层计数结算 0/0/0。
证据：evidence/impl-case-layer-classification.log（rc=1, stage=assert）。

## 根因（冻结案代码缺陷，非实现偏差）

冻结资产 case-layer-classification.py（contract.json assets 钉扎
sha256=1fb381f1343714fd783f5c62e5f9333aed4ca4267d3b15c1401a5dfc7e3d3b90）：

- 第 24-45 行（case_t26_common.py）：QUICK_FILES / INTEGRATION_FILES 的
  **值是各文件用例计数**（4/7/13/10 与 4/2/5/3/3/6/3/2/2/4/2/1/4），不是层名。
- 第 50-51 行：`expected = dict(QUICK_FILES); expected.update(INTEGRATION_FILES)`
  —— expected[name] 因此是整数计数。
- 第 80 行：`if layer != expected[name]` —— 把层名字符串（"quick"/"integration"）
  与整数计数比较，**任何正确打标恒不相等** → 每个正确打标的类都落入失败分支，
  layer_counts 永远 0 → 计数钉扎（34/41/75）也随之全红。

结论：该案在现行冻结形态下**对任何正确实现都不可通过**。

## 潜伏原因（为何起草轮未发现）

基线红态冒烟时 19 个类全部缺 layer 属性，在第 76-78 行（缺属性分支）即
continue，第 80 行的比较**从未被执行**——红态交付掩盖代码路径
（hints.md T9 批次同族教训：冻结用例缺陷因分支不可达未暴露）。
spec 轮证据 smoke-case-layer-classification.log 的红理由仅为
"缺显式 layer 属性 + 计数 0!=34/41/75"，未覆盖比较行。

## 修复方向（建议；冻结件变更权属 operator，需 refreeze）

构造层名映射替代计数映射，例如：

    expected_layer = {name: "quick" for name in QUICK_FILES}
    expected_layer.update({name: "integration" for name in INTEGRATION_FILES})
    ...
    if layer != expected_layer[name]:

计数钉扎逻辑（QUICK_COUNT/INTEGRATION_COUNT/TOTAL_COUNT 与
loader.getTestCaseNames 计数）不受影响，无需改动。

## 同轮其余自验结果

- 其余 5 机测案全绿：impl-case-layer-entrypoints.log（34/41/75）、
  impl-case-full-run-unchanged.log（discover 75 ≡ run all 75）、
  impl-case-quick-layer-green.log（绿，墙钟 96.1s ≤ 300s 预算）、
  impl-case-layer-wording-norms.log、impl-case-layer-wording-skills.log。
- 全量回归 `python -m unittest discover -s tests`（75 案）已起跑，
  结果落 evidence/impl-discover-full.log（若本文件先于其结果落盘，
  以该日志为准）。
- 改动文件 py_compile 全过（tests/run.py + 17 个 test_*.py）。
