"""case-entry-trace：条目反查与 AC↔条目对应展示（REQ-3 / AC-02）。

in-proc 直调（临时 git 仓 + 临时 HOME）：init_task 造承载任务（一冻结一未钉扎），
freeze_task 钉一张带 reqs 锚点的最小三件套卡，然后断言——
  requirement_detail 负载每条目给出承载任务与 AC 编号对应（metadata.req_items
  与钉扎卡 reqs 两来源并集、task_id 升序、未钉扎任务 AC 列表为空）；
  无承载任务的条目反查为空列表；
  详情页每行渲染 /tasks/{id} 链接与 AC 编号文本。
被测能力尚未实现：负载无条目反查字段（KeyError）/ 页面无 entry-trace 渲染即红态。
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

REQ_MD = """---
requirement_id: req-trace-main
title: 反查探针
status: confirmed
priority: P1
owner: nfsnyy
created_at: 2026-11-12T00:00:00.000Z
updated_at: 2026-11-12T00:00:00.000Z
---

# 反查探针

## 判据条目

- REQ-1：条目一。
- REQ-2：条目二。
- REQ-3：条目三。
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


def init_with_items(repo, temporary, name, requirement_id, items):
    """设定桩：优先走 init_task(req_items=…)（实现后）；现行代码不支持则
    退回 plain init_task + 直写 metadata.req_items（setup 不替目标断言挡路）。"""
    from aidev.service import init_task
    from aidev.taskfile import read_task, write_task
    workspace = Path(temporary) / ("ws-setup-" + name)
    try:
        return init_task(str(repo), str(workspace), name, requirement_id, USER, USER,
                         req_items=items)["task_id"]
    except TypeError:
        task_id = init_task(str(repo), str(workspace), name, requirement_id, USER, USER)["task_id"]
        path = Path(repo) / "tasks" / task_id / "task.md"
        metadata, body = read_task(path)
        metadata["req_items"] = items
        write_task(path, metadata, body)
        return task_id


def build_three_piece(anchor_pairs):
    criteria = [{"criterion_id": cid, "strength": "must", "reqs": reqs, "text": f"判据 {cid}"}
                for cid, reqs in anchor_pairs]
    cases = [{"case_id": f"case-{i}", "title": f"用例 {i}",
              "command": ["python", "-c", "print(1)"], "fixtures": [],
              "expect": {"exit_code": 0}} for i in range(1, len(criteria) + 1)]
    card = {"card_id": "trace-card", "title": "反查卡", "criteria": criteria}
    contract = {"contract_id": "trace-contract", "contract_type": "target", "operation_set": None,
                "environment": {"runner": "python",
                                "allowed_env": ["PATH", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR",
                                                "USERPROFILE", "HOMEDRIVE", "HOMEPATH", "TEMP", "TMP"],
                                "dependency_files": [], "endpoints": {}},
                "assets": {}, "cases": cases}
    mapping = {"mapping_id": "trace-mapping", "rows": [
        {"criterion_id": cid, "manual": False, "case_ids": [f"case-{i}"]}
        for i, (cid, _reqs) in enumerate(anchor_pairs, start=1)]}
    return card, contract, mapping


def freeze_with(repo, task_id, anchor_pairs, directory):
    card, contract, mapping = build_three_piece(anchor_pairs)
    paths = {}
    for name, document in (("acceptance-card.json", card), ("contract.json", contract), ("mapping.json", mapping)):
        path = Path(directory) / f"{task_id}-{name}"
        path.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")
        paths[name] = path
    from aidev.specs import freeze_task
    return freeze_task(str(repo), task_id, None, str(paths["acceptance-card.json"]),
                       str(paths["contract.json"]), str(paths["mapping.json"]), None, USER, USER)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t10-trace-") as temporary:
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
        from aidev.service import init_task
        from aidev.web import pages

        write_requirement(repo, "req-trace-main", REQ_MD)
        git_commit_all(repo, "requirements")

        task_a = init_with_items(str(repo), temporary, "反查探针A", "req-trace-main", ["REQ-1", "REQ-2"])
        task_b = init_with_items(str(repo), temporary, "反查探针B", "req-trace-main", ["REQ-2"])
        freeze_with(str(repo), task_a, [("AC-01", ["REQ-1"]), ("AC-02", ["REQ-2", "REQ-3"])], temporary)

        detail = requirement_detail(str(repo), "req-trace-main")
        if detail is None:
            failures.append("readmodel.requirement_detail 读不到 req-trace-main")
        else:
            trace = None
            try:
                trace = detail["entries_trace"]
            except KeyError:
                failures.append("requirement_detail 负载缺 entries_trace（条目反查未实现）")
            if trace is not None:
                by_id = {item["id"]: item for item in trace}
                if not bool(set(by_id) == {"REQ-1", "REQ-2", "REQ-3"}):
                    failures.append(f"entries_trace 条目全集错误: {sorted(by_id)}")
                for entry_id in ("REQ-1", "REQ-2", "REQ-3"):
                    item = by_id.get(entry_id) or {}
                    tasks = item.get("tasks")
                    if not isinstance(tasks, list):
                        failures.append(f"entries_trace[{entry_id}].tasks 缺失或不是列表: {tasks!r}")
                if isinstance((by_id.get("REQ-1") or {}).get("tasks"), list):
                    expected = [{"task_id": task_a, "ac_ids": ["AC-01"]}]
                    if not bool((by_id["REQ-1"]).get("tasks") == expected):
                        failures.append(
                            f"REQ-1 反查应 {expected}，实际 {by_id['REQ-1'].get('tasks')}")
                if isinstance((by_id.get("REQ-2") or {}).get("tasks"), list):
                    expected = [{"task_id": task_a, "ac_ids": ["AC-02"]},
                                {"task_id": task_b, "ac_ids": []}]
                    if not bool((by_id["REQ-2"]).get("tasks") == expected):
                        failures.append(
                            f"REQ-2 反查应 {expected}，实际 {by_id['REQ-2'].get('tasks')}")
                if isinstance((by_id.get("REQ-3") or {}).get("tasks"), list):
                    expected = [{"task_id": task_a, "ac_ids": ["AC-02"]}]
                    if not bool((by_id["REQ-3"]).get("tasks") == expected):
                        failures.append(
                            f"REQ-3 反查应 {expected}（卡锚点并集），实际 {by_id['REQ-3'].get('tasks')}")
            try:
                html = pages.render_requirement_detail(USER, detail)
            except Exception as error:  # noqa: BLE001 —— 渲染不抛异常是底线
                failures.append(f"需求详情页渲染抛异常 {type(error).__name__}: {error}")
                html = ""
            if 'class="entry-trace"' not in html:
                failures.append("详情页条目区缺 entry-trace 反查渲染")
            if f"/tasks/{task_a}" not in html:
                failures.append("详情页条目区缺承载任务链接")
            if "AC-01" not in html or "AC-02" not in html:
                failures.append("详情页条目区缺 AC 编号对应文本")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
