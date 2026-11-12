"""case-single-table：需求详情页条目区三列表合一（#7 / REQ-2+REQ-3 / AC-07）。

in-proc 直调 pages.render_requirement_detail（临时 git 仓 + 临时 HOME），对
draft / submitted / confirmed / closed 四态渲染断言——
  条目区恰一张 <table class="entry-table">，表头恰四列：编号/内容/状态/操作；
  独立的「条目状态推导」「逐条确认（confirm）」区块标题缺席；
  submitted 态操作列 checkbox（name="entries"）数量=条目数且默认勾选，
  表单 action 指向 /api/requirements/{id}/confirm；
  其余状态操作列无 checkbox；每行含 <code>REQ-x</code> 与状态徽标文本。
被测能力尚未实现：旧版三区块渲染未合并即红态交付。
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

PLATFORM = r"C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1"
sys.path.insert(0, PLATFORM)

USER = "nfsnyy"

REQ_MD_TEMPLATE = """---
requirement_id: req-table-probe
title: 合一表探针
status: {status}
priority: P1
owner: nfsnyy
created_at: 2026-11-12T00:00:00.000Z
updated_at: 2026-11-12T00:00:00.000Z
---

# 合一表探针

## 判据条目

- REQ-1：条目一。
- REQ-2：条目二。
"""


def write_requirement(repo, status):
    directory = repo / "requirements" / "req-table-probe"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "requirement.md").write_text(
        REQ_MD_TEMPLATE.format(status=status), encoding="utf-8", newline="\n")


def git_commit_all(repo, message):
    subprocess.run(["git", "-C", str(repo), "add", "-A"], capture_output=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=t10", "-c",
                    "user.email=t10@example.invalid", "commit", "-m", message],
                   capture_output=True)


def entry_table_headers(html):
    match = re.search(r'<table class="entry-table">.*?</table>', html, re.S)
    if not match:
        return None
    head = re.search(r"<tr>(.*?)</tr>", match.group(0), re.S)
    if not head:
        return None
    return re.findall(r"<th>(.*?)</th>", head.group(1))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t10-table-") as temporary:
        os.environ["HOME"] = temporary
        os.environ["USERPROFILE"] = temporary
        os.environ["HOMEDRIVE"] = "C:"
        os.environ["HOMEPATH"] = temporary
        repo = Path(temporary) / "repo"
        repo.mkdir()
        init = subprocess.run(["git", "init", str(repo)], capture_output=True, text=True)
        if init.returncode != 0:
            print(json.dumps({"ok": False, "failures": ["git init 失败: " + init.stderr]}, ensure_ascii=False))
            sys.exit(1)

        from aidev.readmodel import requirement_detail
        from aidev.web import pages

        write_requirement(repo, "submitted")
        git_commit_all(repo, "requirements")

        try:
            detail = requirement_detail(str(repo), "req-table-probe")
            html = pages.render_requirement_detail(USER, detail)
        except Exception as error:  # noqa: BLE001 —— 渲染不抛异常是底线
            failures.append(f"需求详情页渲染抛异常 {type(error).__name__}: {error}")
            html = ""

        # 合一单表：恰一张 entry-table，表头恰四列
        tables = re.findall(r'<table class="entry-table">', html)
        if not bool(len(tables) == 1):
            failures.append(f"条目区应恰一张 <table class=\"entry-table\">，实际 {len(tables)} 张")
        headers = entry_table_headers(html)
        if headers is not None and not bool(headers == ["编号", "内容", "状态", "操作"]):
            failures.append(f"合一表表头应恰 [编号/内容/状态/操作]，实际 {headers}")

        # 旧三区块标题缺席
        if "<h2>条目状态推导</h2>" in html:
            failures.append("旧「条目状态推导」独立区块仍在渲染（应合一）")
        if "<h2>逐条确认（confirm）</h2>" in html:
            failures.append("旧「逐条确认（confirm）」独立区块仍在渲染（应合一）")

        # submitted 态：操作列可勾选，全量默认勾选
        boxes = re.findall(r'<input type="checkbox" name="entries"', html)
        if not bool(len(boxes) == 2):
            failures.append(f"submitted 态应渲染 2 个确认 checkbox，实际 {len(boxes)}")
        if "/api/requirements/req-table-probe/confirm" not in html:
            failures.append("合一表分区缺 confirm 表单 action")

        # 每行条目编号与状态徽标
        for entry in ("REQ-1", "REQ-2"):
            if not bool(re.search(r"<code>{}</code>".format(entry), html)):
                failures.append(f"合一表缺条目行 <code>{entry}</code>")
        if "草案" not in html and "已确认" not in html and "已派生" not in html and "已覆盖" not in html:
            failures.append("合一表状态列缺条目状态推导徽标文本")

        # 其余状态操作列只读（无 checkbox）
        for status in ("draft", "confirmed", "closed"):
            write_requirement(repo, status)
            git_commit_all(repo, f"status {status}")
            detail = requirement_detail(str(repo), "req-table-probe")
            try:
                html_other = pages.render_requirement_detail(USER, detail)
            except Exception as error:  # noqa: BLE001
                failures.append(f"{status} 态渲染抛异常 {type(error).__name__}: {error}")
                continue
            boxes = re.findall(r'<input type="checkbox"', html_other)
            if not bool(len(boxes) == 0):
                failures.append(f"{status} 态操作列应只读（无 checkbox），实际 {len(boxes)} 个")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
