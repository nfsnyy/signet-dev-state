# T40 施工面 vs 参考实现（t40-draft/evidence/reference-implementation.diff）对账

比对口径：逐文件 `git diff --no-index`（参考件 = workspaces/t40-draft/tmp-ref-wt/<file>，
施工件 = workspaces/t40-impl/tmp-impl-wt/<file>）。参考实现仅供对照、非判据；判据=冻结三件套。

| 文件 | 结果 |
|---|---|
| aidev/conformance.py | 逐字节一致（引擎通用化：占位符合成/声明体/容纳/降级留痕/白名单退役） |
| aidev/specs.py | 逐字节一致（request 键 + probe_supplies 键 c2 校验） |
| signet_client/local_verify.py | 逐字节一致（bootstrap 装载 probe_supplies + skips 透传） |
| aidev/__init__.py | 逐字节一致（0.3.0 → 0.3.1） |
| RELEASE_NOTES_0.3.1.md | 逐字节一致 |
| doc/三件套编写规范.md | 逐字节一致（§2.1 改写，T39 八锚零擦除） |
| aidev/probes_signet.py | **仅注释差异（+4 行）**：模块 docstring 增「平台侧模块、不入 client zip、AIDEV_ENGINE_MEMBERS 零改动（D-3 裁决）」自述段；可执行代码逐字节一致 |
| tests/test_t40_*.py ×9 | 逐字节一致（案体定位 workspaces/t40-draft/draft/cases = 冻结 case-6 docstring 钉名口径） |

改动统计：16 文件 732 insertions / 131 deletions
（参考面 7 文件 431/131 + 九 wrapper 305 行入库；§1.4 清单全覆盖，
aidev/distribution.py 零改动实证——不在 diff 面）。
