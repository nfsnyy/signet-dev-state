"""case-materials-remote：AC-10 must-not——任务包材料分发不依赖本机教材或源码路径（现行即绿）。

in-proc（私有 HOME + 临时绑定仓）：build_task_package 活面取包（不经 HTTP，
材料清单为服务端投影内聚字段）。探针全集：
  1. materials[] 每条 via 只能是 "package" 或 "/api/..." 绝对 API 路径
     （不得出现盘符、反斜杠、..、C:/ 等本机路径形态）；
  2. /api/norms/ 条目 via 以 "/api/norms/" 前缀且路径段不穿越；
  3. workspace_files 键为安全相对名（无绝对路径、无 .. 段）；
  4. requirement_body 为字符串（需求正文随包下发，不引用本机文件）。

基线全绿（材料远程分发为 api-remote-ready 既有行为，本案钉住防回归）。
"""

import os
import re
import sys
import tempfile
import time
from pathlib import Path

_PRIVATE_HOME = tempfile.mkdtemp(prefix="t22-mat-home-")
os.environ["USERPROFILE"] = _PRIVATE_HOME
os.environ["HOME"] = _PRIVATE_HOME
os.environ["HOMEDRIVE"] = "C:"
os.environ["HOMEPATH"] = _PRIVATE_HOME

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t22_common import make_bound_repo, make_ready_task, load_aidev, report  # noqa: E402

LOCAL_PATH_HINT = re.compile(r"^[A-Za-z]:[\\/]|^\\\\|\\\\|\.\.")


def main():
    started = time.monotonic()
    failures = []
    aidev = load_aidev()
    from aidev.service import build_task_package
    from aidev.taskfile import read_task

    temporary = tempfile.TemporaryDirectory(prefix="t22-mat-")
    bound = make_bound_repo(Path(temporary.name))
    task_id = make_ready_task(bound, aidev, "t22-materials-task")
    metadata, body = read_task(bound / "tasks" / task_id / "task.md")
    package = build_task_package(str(bound), metadata, body)

    materials = package.get("materials") or []
    if not bool(isinstance(materials, list) and materials):
        failures.append("任务包材料清单为空或形态非法")
        materials = []
    for item in materials:
        if not bool(isinstance(item, dict) and isinstance(item.get("name"), str) and isinstance(item.get("via"), str)):
            failures.append(f"材料条目形态非法: {item!r}")
            continue
        via = item["via"]
        if via == "package":
            continue
        if not bool(via.startswith("/api/")):
            failures.append(f"材料 {item['name']!r} via 非 package 非 /api/ 路径: {via!r}")
            continue
        if not bool(LOCAL_PATH_HINT.match(via) is None):
            failures.append(f"材料 {item['name']!r} via 含本机路径形态: {via!r}")
        if via.startswith("/api/norms/") and not bool(".." not in via):
            failures.append(f"规范材料 via 含穿越段: {via!r}")

    workspace_files = package.get("workspace_files") or {}
    for name in workspace_files:
        candidate = Path(name)
        if not bool(name.strip()) or candidate.is_absolute() or ".." in candidate.parts:
            failures.append(f"workspace_files 键非安全相对名: {name!r}")

    if not bool(isinstance(package.get("requirement_body"), str) and "REQ-1：夹具需求正文行" in package["requirement_body"]):
        failures.append("requirement_body 未随包携带需求正文（夹具判据条目行缺失）")

    temporary.cleanup()
    return report(True, failures, started)


if __name__ == "__main__":
    sys.exit(main())
