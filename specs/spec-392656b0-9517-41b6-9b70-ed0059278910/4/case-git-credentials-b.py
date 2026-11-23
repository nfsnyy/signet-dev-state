"""case-git-credentials-b：AC-19 服务端 Git 凭据·B 案（v4 候选拆分案，探针全集保持）。

v4 自原 case-git-credentials 拆分：B 案锚点=更新/事件/扫描/删除面——原探针 5~9：
更新秘密双不回显、git_credential.configured 三键事件落项目仓、秘密不进 state 仓、
秘密存服务端数据目录、EP-13 删除≠吊销且零事件副作用可恢复。A 案锚供给/配置/ssh
形态（原探针 1~4、12），C 案锚恢复/携凭据注册/任务包
日志（原探针 10、11、13）；三案探针合并=原案全集，断言逐字保持。
本案自带独立夹具（独立项目、独立秘密常量、unique 前缀 t17-gcb），与他案零依赖。
"""
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t17_common import (  # noqa: E402
    BareRepos, api_configure_git_cred, api_project_credentials, api_project_detail,
    api_register, api_remove_git_cred, Checker, clone_remote, login, require_pid,
    request, unique,
)

SECRET_B_V1 = "t17-gitpat-b1-" + "x" * 24
SECRET_B_V2 = "t17-gitpat-b2-" + "y" * 24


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
        state = repos.make_bare("gcb-state.git")
        code = repos.make_bare("gcb-code.git")
        status, payload = api_register(bearer, unique("t17-gcb"),
                                       BareRepos.url(state), BareRepos.url(code))
        pid = (payload.get("result") or {}).get("project", {}).get("project_id")
        checker.expect(bool(pid), "注册应成功", actual=payload)
        if not require_pid(checker, pid, "凭据事件/删除/形态"):
            return checker.emit()
        # 前置 configure：state+code 各一笔 + 更新一笔 —— 共三笔 configured 事件
        # （原探针 6「应至少三笔」的计数前提，拆分后由本案自给）
        api_configure_git_cred(bearer, pid, "state", "https_pat", secret=SECRET_B_V1)
        api_configure_git_cred(bearer, pid, "code", "https_pat", secret=SECRET_B_V1)

        # 5) 更新秘密（新值）→ 响应与列表对新旧秘密均不回显
        status, payload = api_configure_git_cred(bearer, pid, "state", "https_pat", secret=SECRET_B_V2)
        checker.expect(status == 200, "更新 state 凭据应 200", actual=payload)
        checker.expect(not values_contain(payload, SECRET_B_V2) and not values_contain(payload, SECRET_B_V1),
                       "更新响应不得回显新/旧秘密",
                       actual=values_contain(payload, SECRET_B_V2) + values_contain(payload, SECRET_B_V1))
        status, payload = api_project_credentials(bearer, pid)
        creds = (payload.get("result") or {}).get("credentials") or []
        checker.expect(not values_contain(creds, SECRET_B_V2) and not values_contain(creds, SECRET_B_V1),
                       "更新后列表不得含新/旧秘密",
                       actual=values_contain(creds, SECRET_B_V2) + values_contain(creds, SECRET_B_V1))

        # 6) 事件落项目仓：payload 恰元数据键、无秘密（本案累计三笔 configured）
        with tempfile.TemporaryDirectory(prefix="aidev-t17-gcb-") as tmp:
            work = clone_remote(state, "probe", tmp)
            events_path = work / "events" / "events.jsonl"
            checker.expect(events_path.is_file(), "项目远端应有 events.jsonl", actual=None)
            if events_path.is_file():
                events = [json.loads(ln) for ln in events_path.read_text(encoding="utf-8").splitlines()
                          if ln.strip()]
                configured = [e for e in events if e.get("event_type") == "git_credential.configured"]
                checker.expect(len(configured) >= 3, "应至少三笔 git_credential.configured",
                               actual=len(configured))
                for event in configured:
                    payload_keys = set((event.get("payload") or {}).keys())
                    checker.expect(payload_keys == {"project_id", "repo", "method"},
                                   "configured 事件 payload 应恰三键（元数据，无秘密）",
                                   actual=sorted(payload_keys))
                    checker.expect((event.get("payload") or {}).get("project_id") == pid,
                                   "configured 事件 project_id 应正确", actual=event.get("payload"))
                    checker.expect(not values_contain(event.get("payload"), SECRET_B_V2),
                                   "configured 事件不得含秘密", actual=event.get("payload"))
            # 7) 秘密不进 state 仓：远端全文件字节扫
            hits = scan_dir_for(work, SECRET_B_V1) + scan_dir_for(work, SECRET_B_V2)
            checker.expect(not hits, "state 仓全文件不得含秘密", actual=hits)

        # 8) 秘密存服务端数据目录（且事件文件不含）
        data_dir = Path(os.environ["USERPROFILE"]) / ".signet"
        stored = scan_dir_for(data_dir, SECRET_B_V2)
        checker.expect(bool(stored), "秘密应存于服务端数据目录（只写落证）", actual=stored)

        # 9) 删除平台侧凭据记录（EP-13）：记录删除 ≠ 托管平台吊销（卡面钉名）
        status, payload = api_remove_git_cred(bearer, pid, "state")
        checker.expect(status == 200 and payload.get("ok") is True,
                       "删除凭据记录应 200", actual=payload)
        checker.expect(not values_contain(payload, SECRET_B_V1) and not values_contain(payload, SECRET_B_V2),
                       "删除响应不得回显秘密", actual=values_contain(payload, SECRET_B_V2))
        status, payload = api_project_credentials(bearer, pid)
        creds = (payload.get("result") or {}).get("credentials") or []
        checker.expect(not values_contain(creds, SECRET_B_V1) and not values_contain(creds, SECRET_B_V2),
                       "删除后列表不得含秘密", actual=values_contain(creds, SECRET_B_V2))
        methods = {c.get("repo"): c.get("method") for c in creds if isinstance(c, dict)}
        checker.expect(methods.get("state") in (None, "none"),
                       "删除后 state 凭据应不再供出（平台侧记录删除，平台侧使用即失败）", actual=methods)
        with tempfile.TemporaryDirectory(prefix="aidev-t17-gcb-rm-") as tmp:
            work = clone_remote(state, "probe-rm", tmp)
            events_path = work / "events" / "events.jsonl"
            if events_path.is_file():
                events = [json.loads(ln) for ln in events_path.read_text(encoding="utf-8").splitlines()
                          if ln.strip()]
                removed = [e for e in events if e.get("event_type") == "git_credential.removed"]
                checker.expect(bool(removed), "应有 git_credential.removed 事件", actual=len(removed))
                for event in removed:
                    payload_keys = set((event.get("payload") or {}).keys())
                    checker.expect(payload_keys == {"project_id", "repo"},
                                   "removed 事件 payload 应恰两键（元数据）", actual=sorted(payload_keys))
        # 9b) 零事件副作用：删除后平台读写一轮，项目远端不得新增凭据事件
        status, payload = api_project_detail(bearer, pid)
        checker.expect(status == 200, "删除后平台读应正常（file:// 项目不受影响）", actual={"status": status})
        with tempfile.TemporaryDirectory(prefix="aidev-t17-gcb-zs-") as tmp:
            work = clone_remote(state, "probe-zs", tmp)
            events_before = (work / "events" / "events.jsonl")
            before = events_before.read_bytes() if events_before.is_file() else b""
        request("GET", f"/api/projects/{pid}", bearer=bearer)
        with tempfile.TemporaryDirectory(prefix="aidev-t17-gcb-zs2-") as tmp:
            work = clone_remote(state, "probe-zs2", tmp)
            events_after_path = work / "events" / "events.jsonl"
            after = events_after_path.read_bytes() if events_after_path.is_file() else b""
        checker.expect(after == before,
                       "删除凭据后平台读写应零凭据事件副作用（远端 events 字节不变）",
                       actual={"before": len(before), "after": len(after)})

    finally:
        repos.cleanup()
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
