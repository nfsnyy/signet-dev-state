# -*- coding: utf-8 -*-
"""case-command-templates-lease：command-templates.md 补 release-lease/renew-lease 模板节（§15 #101 搭车）。

断言锚：skills/aidev-operator/references/command-templates.md 含租约救济双动词
模板节（release-lease / renew-lease）+ 拒止面说明（409 lease.not_active、
403 仅本人交互登录）。
"""
import sys
from pathlib import Path

from t37_probe import PLATFORM, settle

ANCHORS = ("release-lease", "renew-lease", "lease.not_active", "409", "403")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    target = Path(PLATFORM) / "skills" / "aidev-operator" / "references" / "command-templates.md"
    if not target.is_file():
        print('{"ok": false, "stage": "fixture", "failures": ["command-templates.md 缺失"]}')
        sys.exit(1)
    text = target.read_text(encoding="utf-8")
    for anchor in ANCHORS:
        if anchor not in text:
            failures.append(f"command-templates.md 锚缺席 {anchor!r}（#101 租约双动词模板节未落地）")
    # 模板节形态：至少一节标题同时覆盖租约语义（防只在正文顺带提及）
    if not any("lease" in line and line.startswith("## ") for line in text.splitlines()):
        failures.append("缺独立「## …lease…」模板节标题（应与其他动词模板节同构）")
    settle(failures)


if __name__ == "__main__":
    main()
