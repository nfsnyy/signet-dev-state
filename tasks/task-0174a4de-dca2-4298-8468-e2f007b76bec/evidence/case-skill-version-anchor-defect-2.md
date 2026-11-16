# 冻结案缺陷报告：case-skill-version「anchor 部」格式断言结构性不可满足

日期：2026-11-16 / agent（sigt 委托流，task-0174a4de）

## 缺陷定位

`contract/case-skill-version.py`（哈希与 contract.json assets 钉值一致，已核验）：

- 第 31 行：`MARKER = re.compile(r"^<!-- signet-skill v([^@]+)@([0-9a-f]{7,40}) -->\n?$")`
- 第 70-73 行：

```python
simulated = f"<!-- signet-skill v{aidev.__version__}@{short} -->\n" + raw
match = MARKER.match(simulated)
if not bool(match and match.group(1) == aidev.__version__ and match.group(2) == short):
    failures.append(f"注入模拟标识行格式应匹配 signet-skill v{aidev.__version__}@{short}")
```

## 不可满足证明（与实现无关）

`simulated` = 标识行 + "\n" + raw（raw=真仓 SKILL.md 131 行全文），标识行位于**全文首行**。
正则尾段 `\n?$` 中，`$`（非 MULTILINE）只匹配「串尾」或「串尾换行前」：

1. `\n?` 吃掉标识行后的 `\n` → 游标落在 raw 首字符（`---`），既非串尾也非串尾换行前 → `$` 失败；
2. `\n?` 回溯为空 → 游标落在标识行后的 `\n`，该换行不是串尾换行 → `$` 失败。

`re.match` 又受 `^` 锚定只能从 0 位尝试。故对任何非空 raw 永远返回 None。
该断言的输入（aidev.__version__、平台仓 HEAD 短哈希、真仓 SKILL.md 原文）全部
与实现无关——**任何实现下该断言都红**。复现见
`evidence/case-skill-version-anchor-repro.log`。

对照：同文件 guard 部用 `with_marker()` 构造的文本经纯函数校验（断言的是
**函数行为**，可满足）；case-skill-source.py 的 MARKER（无 `\n?`）对
`partition("\n")[0]` 后的单行匹配（用法正确）。缺陷仅此一处。

## 起草意图与最小修复建议

意图（docstring）：标识行格式 `^<!-- signet-skill v{version}@{commit} -->$` 锚定
（对全文首行）。最小修复二选一（均不动其它断言）：

1. `MARKER` 编译加 `re.MULTILINE`：`re.compile(pattern, re.MULTILINE)`；
2. 第 71 行改为对首行匹配：`match = MARKER.match(simulated.partition("\n")[0])`。

## 影响面

- 映射：AC-04 ↔ case-skill-anchor。其余 10 案 + 本案 guard/anchor 其余断言均可绿
  （已实现并验证，见 implementation-cases.log）。
- 处置请求：请 operator 按上述最小修复 refreeze（spec v2）；本任务平台代码零改动
  需求。refreeze 后我重 claim 复跑 case-skill-version 即可。
