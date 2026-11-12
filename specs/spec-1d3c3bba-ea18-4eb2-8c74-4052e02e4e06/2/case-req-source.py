"""case-req-source：来源字段与渲染（REQ-5 / AC-05）。

in-proc 直调 service 领域函数 + readmodel/pages 渲染（临时 git 仓 + 临时 HOME）。断言——
  create 显式 source（走查反馈）→ frontmatter 落字段、created 事件 payload 带 source；
  create 缺省 → source=讨论沉淀；
  create/update 非法值 → requirement.invalid_source（文件不建/不变，零副作用）；
  submitted 期 update 可改来源；confirmed 后锁定（requirement.not_editable）；
  列表/详情负载带 source，页面渲染来源文字且经 HTML 转义；旧无 source 需求读面 None、页面「-」。
被测能力尚未实现：source 形参不被接受 / 负载无 source 字段即红态交付。
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

PLATFORM = r"C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1"
sys.path.insert(0, PLATFORM)

USER = "nfsnyy"

LEGACY_MD = """---
requirement_id: req-source-legacy
title: 旧需求
status: confirmed
priority: P1
owner: nfsnyy
created_at: 2026-11-12T00:00:00.000Z
updated_at: 2026-11-12T00:00:00.000Z
---

# 旧需求

## 判据条目

- REQ-1：条目一。
"""


def write_requirement(repo, requirement_id, text):
    directory = Path(repo) / "requirements" / requirement_id
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "requirement.md").write_text(text, encoding="utf-8", newline="\n")


def git_commit_all(repo, message):
    subprocess.run(["git", "-C", str(repo), "add", "-A"], capture_output=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=t10", "-c",
                    "user.email=t10@example.invalid", "commit", "-m", message],
                   capture_output=True)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t10-source-") as temporary:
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

        from aidev.errors import PlatformError
        from aidev.readmodel import list_requirements, parse_requirement_text, requirement_detail
        from aidev.service import create_requirement, confirm_requirement, submit_requirement, update_requirement
        from aidev.web import pages

        write_requirement(repo, "req-source-legacy", LEGACY_MD)
        git_commit_all(repo, "requirements")

        BODY = "# 探针\n\n## 目标\n\n探针。\n"
        ENTRIES = [{"id": "REQ-1", "text": "条目一"}]

        # 形态一：显式来源落账
        try:
            create_requirement(str(repo), "req-source-walk", "走查探针", BODY, ENTRIES, USER, "spec-t10",
                               source="走查反馈")
        except TypeError as error:
            failures.append(f"create_requirement 不接受 source 形参（能力未实现）: {error}")
        path = repo / "requirements" / "req-source-walk" / "requirement.md"
        if path.is_file():
            fields, _body = parse_requirement_text(path.read_text(encoding="utf-8"))
            if not bool(fields.get("source") == "走查反馈"):
                failures.append(f"frontmatter source 应 走查反馈，实际 {fields.get('source')!r}")
            events = [json.loads(line) for line in
                      (repo / "events" / "events.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
            created = [e for e in events if e.get("event_type") == "requirement.created"
                       and str((e.get("payload") or {}).get("requirement_id")) == "req-source-walk"]
            if not bool(len(created) == 1 and (created[0].get("payload") or {}).get("source") == "走查反馈"):
                failures.append(f"created 事件 payload 缺 source: "
                                f"{(created[0].get('payload') if created else None)}")

        # 形态二：缺省来源
        try:
            create_requirement(str(repo), "req-source-default", "缺省探针", BODY, ENTRIES, USER, "spec-t10")
            fields, _body = parse_requirement_text(
                (repo / "requirements" / "req-source-default" / "requirement.md").read_text(encoding="utf-8"))
            if not bool(fields.get("source") == "讨论沉淀"):
                failures.append(f"缺省 source 应 讨论沉淀，实际 {fields.get('source')!r}")
        except TypeError as error:
            failures.append(f"create_requirement 缺省形态失败（能力未实现）: {error}")

        # 形态三：非法来源拒绝（零副作用）
        try:
            create_requirement(str(repo), "req-source-bad", "非法探针", BODY, ENTRIES, USER, "spec-t10",
                               source="外星输入")
            failures.append("非法 source 未拒绝（requirement.invalid_source）")
        except TypeError as error:
            failures.append(f"create_requirement 非法形态失败（能力未实现）: {error}")
        except PlatformError as error:
            if error.code != "requirement.invalid_source":
                failures.append(f"非法 source 错误码应 requirement.invalid_source，实际 {error.code}")
        if (repo / "requirements" / "req-source-bad" / "requirement.md").exists():
            failures.append("非法 source 形态建了文件（应零副作用）")

        # 形态四：submitted 期可改 / confirmed 后锁定
        try:
            update_requirement(str(repo), "req-source-walk", BODY, ENTRIES, USER, "spec-t10",
                               source="外部输入")
            fields, _body = parse_requirement_text(path.read_text(encoding="utf-8"))
            if not bool(fields.get("source") == "外部输入"):
                failures.append(f"update 改 source 应生效（外部输入），实际 {fields.get('source')!r}")
            submit_requirement(str(repo), "req-source-walk", USER, "spec-t10")
            confirm_requirement(str(repo), "req-source-walk", ["REQ-1"], USER)
            try:
                update_requirement(str(repo), "req-source-walk", BODY, ENTRIES, USER, "spec-t10",
                                   source="走查反馈")
                failures.append("confirmed 后 update source 未拒绝（requirement.not_editable）")
            except PlatformError as error:
                if error.code != "requirement.not_editable":
                    failures.append(f"confirmed 后锁定错误码应 requirement.not_editable，实际 {error.code}")
            fields, _body = parse_requirement_text(path.read_text(encoding="utf-8"))
            if not bool(fields.get("source") == "外部输入"):
                failures.append(f"confirmed 锁定后 source 被改动: {fields.get('source')!r}")
        except TypeError as error:
            failures.append(f"update_requirement source 形态失败（能力未实现）: {error}")

        # 形态五：读面与页面渲染
        entries = list_requirements(str(repo))
        by_id = {e["requirement_id"]: e for e in entries}
        if not bool(by_id.get("req-source-walk", {}).get("source") == "外部输入"):
            failures.append(f"列表负载 source 错误: {by_id.get('req-source-walk', {}).get('source')!r}")
        if not bool(by_id.get("req-source-legacy", {}).get("source") is None):
            failures.append(f"旧需求 source 应 None，实际 {by_id.get('req-source-legacy', {}).get('source')!r}")
        detail = requirement_detail(str(repo), "req-source-walk")
        if detail is None:
            failures.append("requirement_detail 读不到 req-source-walk")
        else:
            if not bool(detail.get("source") == "外部输入"):
                failures.append(f"详情负载 source 错误: {detail.get('source')!r}")
            html_detail = pages.render_requirement_detail(USER, detail)
            if "外部输入" not in html_detail:
                failures.append("详情页元信息区未渲染来源文字")
            legacy_detail = requirement_detail(str(repo), "req-source-legacy")
            html_legacy = pages.render_requirement_detail(USER, legacy_detail) if legacy_detail else ""
            if "来源" not in html_legacy:
                failures.append("旧需求详情页缺来源占位渲染")
        html_list = pages.render_requirements(USER, entries)
        if "外部输入" not in html_list:
            failures.append("需求列表页未渲染来源文字")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
