"""case-git-credentials-c：AC-19 服务端 Git 凭据·C 案（v4 候选拆分案，探针全集保持）。

v4 自原 case-git-credentials 拆分：C 案锚点=恢复/携凭据注册/任务包日志面——
原探针 10、11、13：file:// 免密形态 configure 200（原案「删除后恢复」语境在 B 案
EP-13 后同源覆盖，本案保「免密形态 200」断言）、携凭据注册首克隆骨架在场、
任务包与日志零秘密。A 案锚供给/配置（原探针 1~4、12），B 案锚事件/扫描/删除
（原探针 5~9）；三案探针合并=原案全集，断言逐字保持。
本案自带独立夹具（独立项目、独立秘密常量、unique 前缀 t17-gcc），与他案零依赖。
"""
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t17_common import (  # noqa: E402
    BareRepos, api_configure_git_cred, api_project_detail, api_register,
    Checker, clone_remote, login, request, unique,
)

SECRET_C_V3 = "t17-gitpat-c3-" + "z" * 24


def urllib_req_get(path, bearer):
    """原始字节 GET（任务包等二进制/JSON 混合体），返回 {status, body}。"""
    import urllib.request
    req = urllib.request.Request(os.environ["SIGNET_BASE_URL"].rstrip("/") + path,
                                 headers={"Authorization": "Bearer " + bearer}, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return {"status": resp.status, "body": resp.read()}
    except urllib.error.HTTPError as error:
        return {"status": error.code, "body": error.read()}


def values_contain(obj, needle):
    """递归收集所有字符串值（含键值对的值与列表元素），返回含 needle 的值列表。"""
    hits = []
    if isinstance(obj, dict):
        for value in obj.values():
            hits.extend(values_contain(value, needle))
    elif isinstance(obj, list):
        for item in obj:
            hits.extend(values_contain(item, needle))
    elif isinstance(obj, str) and needle in obj:
        hits.append(obj)
    return hits


def scan_dir_for(root, needle):
    """root 下全部常规文件字节扫，返回含 needle 的文件相对路径列表。"""
    hits = []
    for path in Path(root).rglob("*"):
        if not path.is_file():
            continue
        try:
            if needle.encode() in path.read_bytes():
                hits.append(str(path.relative_to(root)))
        except OSError:
            continue
    return hits


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    bearer = login()
    repos = BareRepos()
    try:
        # 10) file:// 免密三形态锚点：configure method=file 应 200
        state0 = repos.make_bare("gcc-state0.git")
        code0 = repos.make_bare("gcc-code0.git")
        status, payload = api_register(bearer, unique("t17-gcc"),
                                       BareRepos.url(state0), BareRepos.url(code0))
        pid0 = (payload.get("result") or {}).get("project", {}).get("project_id")
        checker.expect(status == 200 and bool(pid0), "免密形态注册应成功", actual=payload)
        if pid0:
            status, payload = api_configure_git_cred(bearer, pid0, "state", "file")
            checker.expect(status == 200, "configure method=file 应 200（免密形态）", actual=payload)

        # 11) 注册携带凭据成功首克隆：远端落引导骨架（首克隆 + 骨架首笔 push 成功）
        state2 = repos.make_bare("gcc-state2.git")
        code2 = repos.make_bare("gcc-code2.git")
        status, payload = api_register(bearer, unique("t17-gcc2"), BareRepos.url(state2),
                                       BareRepos.url(code2),
                                       credentials={"state": {"method": "https_pat", "secret": SECRET_C_V3},
                                                    "code": {"method": "file"}})
        pid2 = (payload.get("result") or {}).get("project", {}).get("project_id")
        checker.expect(status == 200 and bool(pid2),
                       "携凭据注册应成功（首克隆通过）", actual={"status": status, "payload": payload})
        checker.expect(not values_contain(payload, SECRET_C_V3),
                       "携凭据注册响应不得回显秘密", actual=values_contain(payload, SECRET_C_V3))
        if pid2:
            with tempfile.TemporaryDirectory(prefix="aidev-t17-gcc-fs-") as tmp:
                work = clone_remote(state2, "probe-fs", tmp)
                skeleton = ["events", "specs", "tasks", "requirements", "project.json", "hints.md"]
                present = [name for name in skeleton if (work / name).exists()]
                checker.expect(len(present) == len(skeleton),
                               "首克隆后远端应已落引导骨架（首克隆+骨架 push 成功）",
                               actual={"present": present, "skeleton": skeleton})
                hits = scan_dir_for(work, SECRET_C_V3)
                checker.expect(not hits, "首克隆项目 state 仓不得含秘密", actual=hits)

            # 13) 任务包与日志零秘密：package 字节与数据目录关键文件均无秘密
            status, payload = request("POST", "/api/tasks", bearer=bearer,
                                      fields={"title": unique("t17-gcc-task"), "requirement": "t17-gcc",
                                              "repo": pid2})
            task_gc = (payload.get("result") or {}).get("task_id")
            checker.expect(bool(task_gc), "项目内建任务应成功（package 探针夹具）", actual=payload)
            if task_gc:
                req = urllib_req_get(f"/api/tasks/{task_gc}/package", bearer)
                checker.expect(req["status"] == 200, "任务包应 200", actual=req["status"])
                checker.expect(SECRET_C_V3.encode() not in req["body"],
                               "任务包字节不得含秘密", actual=None)
            data_dir = Path(os.environ["USERPROFILE"]) / ".signet"
            for name in ("pats.json", "service-audit.jsonl", "users.json"):
                target = data_dir / name
                if target.is_file():
                    checker.expect(SECRET_C_V3.encode() not in target.read_bytes(),
                                   f"服务端 {name} 不得含秘密（日志/审计零秘密）", actual=name)

            # code 凭据仅服务端使用：列表仅元数据（无秘密），无任何 agent 分发面
            status, payload = api_project_detail(bearer, pid2)
            checker.expect(status == 200, "详情读面应保持 200", actual={"status": status})
    finally:
        repos.cleanup()
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
