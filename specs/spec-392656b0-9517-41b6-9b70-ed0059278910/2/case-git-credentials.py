"""case-git-credentials：AC-19 服务端 Git 凭据（must，目标形态，起草红/实现绿）。

凭据模型：state/code 两仓各自独立配置服务端 Git 凭据（file:// 免密 / HTTPS Git PAT /
既有 SSH agent；不支持上传 SSH 私钥），不复用平台 API PAT，本期不做 agent 分发。

探针：
  1. 拒绝凭据嵌入 URL：注册携 https://user:pass@host/x.git → 400
     project.repo_url_with_credentials 且零副作用（无注册残留）；
  2. 首克隆凭据供给顺序：scp-like/ssh 形态 state_repo 未供给凭据 → 400
     project.credential_required（先于可达性，不得先注册成功再克隆失败）；
  3. configure 携 credentials upsert（state= https_pat + secret；code= https_pat + secret）
     → 200；响应体任何字符串值均不含秘密；
  4. EP-07 项目凭据元数据列表 → 含 repo/method 元数据、任何值均不含秘密；
  5. 更新 secret（新值）→ 200；响应与列表对新旧秘密均不回显；
  6. git_credential.configured / git_credential.removed 事件落项目状态仓——payload
     恰为 project_id/repo(/method) 元数据键、任何值均不含秘密；
  7. 秘密不进 state 仓：直克隆项目远端，全文件字节扫不得含秘密；
  8. 秘密存服务端数据目录：服务端 ~/.signet 至少一个文件含秘密（写入路径落证），
     且事件文件不得含秘密；
  9. 删除平台侧凭据记录（EP-13）→ 200 且响应不含秘密；列表不再供出该仓凭据；
     删除平台侧记录 ≠ 吊销 Git 托管平台 PAT（托管平台吊销需人自行处理——卡面钉名，
     平台无法代吊销，本案断言平台侧语义：记录删除、事件元数据落证、零秘密回显）；
     删除后平台读写零新增凭据事件（零事件副作用）、生命周期可恢复（重配 method=file → 200）；
 10. file:// 免密：configure method=file 应 200（首版三形态锚点之一）；
 11. 注册携带凭据成功首克隆：POST /api/projects 携 credentials → 200，且远端已落引导骨架
     （首克隆 + 骨架首笔 push 成功），响应不回显秘密；
 12. ssh_agent 正向（configure method=ssh_agent → 200、列表/事件元数据锚定）与 SSH 私钥上传
     拒绝（method=ssh_key 或私钥形态秘密 → 400 project.credential_method_unsupported）；
 13. 任务包与日志零秘密：项目内任务 GET /api/tasks/{id}/package 字节无秘密；服务端数据目录的
     pats.json / service-audit.jsonl / users.json 各文件字节无秘密（写入路径仅限凭据存储）。
"""
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t17_common import (  # noqa: E402
    BareRepos, api_configure_git_cred, api_project_credentials, api_project_detail,
    api_register, api_remove_git_cred, Checker, clone_remote, login, request, unique,
)

SECRET_V1 = "t17-gitpat-v1-" + "x" * 24
SECRET_V2 = "t17-gitpat-v2-" + "y" * 24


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
    """ root 下全部常规文件字节扫，返回含 needle 的文件相对路径列表。"""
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


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    bearer = login()
    repos = BareRepos()
    try:
        state = repos.make_bare("gc-state.git")
        code = repos.make_bare("gc-code.git")
        state_url = BareRepos.url(state)
        code_url = BareRepos.url(code)

        # 1) 凭据嵌入 URL 拒绝（注册面与配置面同码）
        status, payload = api_register(bearer, unique("t17-gc"),
                                       "https://user:pass@git.example.invalid/x.git", code_url)
        checker.expect(status == 400
                       and (payload.get("error") or {}).get("code") == "project.repo_url_with_credentials",
                       "注册携 user:pass@ URL 应 400 project.repo_url_with_credentials",
                       actual={"status": status, "payload": payload})
        status, payload = api_register(bearer, unique("t17-gc"), state_url,
                                       "https://user:pass@git.example.invalid/x.git")
        checker.expect(status == 400
                       and (payload.get("error") or {}).get("code") == "project.repo_url_with_credentials",
                       "code_repo 携 user:pass@ URL 应 400 project.repo_url_with_credentials",
                       actual={"status": status, "payload": payload})

        # 2) 首克隆凭据供给顺序：ssh 形态未供给凭据 → credential_required（先于可达性）
        status, payload = api_register(bearer, unique("t17-gc"),
                                       "git@localhost:t17/no-such-repo.git", code_url)
        checker.expect(status == 400
                       and (payload.get("error") or {}).get("code") == "project.credential_required",
                       "ssh 形态未供给凭据应 400 project.credential_required（先于可达性）",
                       actual={"status": status, "payload": payload})

        # 3) 正常注册（file:// 免密）后配置 state/code 凭据
        status, payload = api_register(bearer, unique("t17-gc"), state_url, code_url)
        pid = (payload.get("result") or {}).get("project", {}).get("project_id")
        checker.expect(bool(pid), "注册应成功", actual=payload)
        if not pid:
            return checker.emit()

        status, payload = api_configure_git_cred(bearer, pid, "state", "https_pat", secret=SECRET_V1)
        checker.expect(status == 200 and payload.get("ok") is True,
                       "configure 配 state https_pat 应 200", actual=payload)
        checker.expect(not values_contain(payload, SECRET_V1),
                       "configure 响应不得回显秘密", actual=values_contain(payload, SECRET_V1))
        status, payload = api_configure_git_cred(bearer, pid, "code", "https_pat", secret=SECRET_V1)
        checker.expect(status == 200 and payload.get("ok") is True,
                       "configure 配 code https_pat 应 200", actual=payload)
        checker.expect(not values_contain(payload, SECRET_V1),
                       "code 凭据响应不得回显秘密", actual=values_contain(payload, SECRET_V1))

        # 4) EP-07 元数据列表：有 repo/method、无秘密
        status, payload = api_project_credentials(bearer, pid)
        creds = (payload.get("result") or {}).get("credentials") or []
        checker.expect(status == 200 and bool(creds), "凭据元数据列表应 200 非空", actual=payload)
        checker.expect(not values_contain(creds, SECRET_V1),
                       "凭据列表不得含秘密", actual=values_contain(creds, SECRET_V1))
        methods = {c.get("repo"): c.get("method") for c in creds if isinstance(c, dict)}
        checker.expect(methods.get("state") == "https_pat" and methods.get("code") == "https_pat",
                       "列表应回显 state/code 的 method 元数据", actual=methods)

        # 5) 更新秘密（新值）→ 响应与列表对新旧秘密均不回显
        status, payload = api_configure_git_cred(bearer, pid, "state", "https_pat", secret=SECRET_V2)
        checker.expect(status == 200, "更新 state 凭据应 200", actual=payload)
        checker.expect(not values_contain(payload, SECRET_V2) and not values_contain(payload, SECRET_V1),
                       "更新响应不得回显新/旧秘密",
                       actual=values_contain(payload, SECRET_V2) + values_contain(payload, SECRET_V1))
        status, payload = api_project_credentials(bearer, pid)
        creds = (payload.get("result") or {}).get("credentials") or []
        checker.expect(not values_contain(creds, SECRET_V2) and not values_contain(creds, SECRET_V1),
                       "更新后列表不得含新/旧秘密",
                       actual=values_contain(creds, SECRET_V2) + values_contain(creds, SECRET_V1))

        # 6) 事件落项目仓：payload 恰元数据键、无秘密
        with tempfile.TemporaryDirectory(prefix="aidev-t17-gc-") as tmp:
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
                    checker.expect(not values_contain(event.get("payload"), SECRET_V2),
                                   "configured 事件不得含秘密", actual=event.get("payload"))
            # 7) 秘密不进 state 仓：远端全文件字节扫
            hits = scan_dir_for(work, SECRET_V1) + scan_dir_for(work, SECRET_V2)
            checker.expect(not hits, "state 仓全文件不得含秘密", actual=hits)

        # 8) 秘密存服务端数据目录（且事件文件不含）
        data_dir = Path(os.environ["USERPROFILE"]) / ".signet"
        stored = scan_dir_for(data_dir, SECRET_V2)
        checker.expect(bool(stored), "秘密应存于服务端数据目录（只写落证）", actual=stored)

        # 9) 删除平台侧凭据记录（EP-13）：记录删除 ≠ 托管平台吊销（卡面钉名）
        status, payload = api_remove_git_cred(bearer, pid, "state")
        checker.expect(status == 200 and payload.get("ok") is True,
                       "删除凭据记录应 200", actual=payload)
        checker.expect(not values_contain(payload, SECRET_V1) and not values_contain(payload, SECRET_V2),
                       "删除响应不得回显秘密", actual=values_contain(payload, SECRET_V2))
        status, payload = api_project_credentials(bearer, pid)
        creds = (payload.get("result") or {}).get("credentials") or []
        checker.expect(not values_contain(creds, SECRET_V1) and not values_contain(creds, SECRET_V2),
                       "删除后列表不得含秘密", actual=values_contain(creds, SECRET_V2))
        methods = {c.get("repo"): c.get("method") for c in creds if isinstance(c, dict)}
        checker.expect(methods.get("state") in (None, "none"),
                       "删除后 state 凭据应不再供出（平台侧记录删除，平台侧使用即失败）", actual=methods)
        with tempfile.TemporaryDirectory(prefix="aidev-t17-gc-rm-") as tmp:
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
        with tempfile.TemporaryDirectory(prefix="aidev-t17-gc-zs-") as tmp:
            work = clone_remote(state, "probe-zs", tmp)
            events_before = (work / "events" / "events.jsonl")
            before = events_before.read_bytes() if events_before.is_file() else b""
        request("GET", f"/api/projects/{pid}", bearer=bearer)
        with tempfile.TemporaryDirectory(prefix="aidev-t17-gc-zs2-") as tmp:
            work = clone_remote(state, "probe-zs2", tmp)
            events_after_path = work / "events" / "events.jsonl"
            after = events_after_path.read_bytes() if events_after_path.is_file() else b""
        checker.expect(after == before,
                       "删除凭据后平台读写应零凭据事件副作用（远端 events 字节不变）",
                       actual={"before": len(before), "after": len(after)})

        # 10) file:// 免密三形态锚点：configure method=file 应 200（删除后生命周期恢复）
        status, payload = api_configure_git_cred(bearer, pid, "state", "file")
        checker.expect(status == 200, "configure method=file 应 200（免密形态/删除后恢复）", actual=payload)

        # 11) 注册携带凭据成功首克隆：远端落引导骨架（首克隆 + 骨架首笔 push 成功）
        state2 = repos.make_bare("gc-state2.git")
        code2 = repos.make_bare("gc-code2.git")
        SECRET_V3 = "t17-gitpat-v3-" + "z" * 24
        status, payload = api_register(bearer, unique("t17-gc2"), BareRepos.url(state2),
                                       BareRepos.url(code2),
                                       credentials={"state": {"method": "https_pat", "secret": SECRET_V3},
                                                    "code": {"method": "file"}})
        pid2 = (payload.get("result") or {}).get("project", {}).get("project_id")
        checker.expect(status == 200 and bool(pid2),
                       "携凭据注册应成功（首克隆通过）", actual={"status": status, "payload": payload})
        checker.expect(not values_contain(payload, SECRET_V3),
                       "携凭据注册响应不得回显秘密", actual=values_contain(payload, SECRET_V3))
        if pid2:
            with tempfile.TemporaryDirectory(prefix="aidev-t17-gc-fs-") as tmp:
                work = clone_remote(state2, "probe-fs", tmp)
                skeleton = ["events", "specs", "tasks", "requirements", "project.json", "hints.md"]
                present = [name for name in skeleton if (work / name).exists()]
                checker.expect(len(present) == len(skeleton),
                               "首克隆后远端应已落引导骨架（首克隆+骨架 push 成功）",
                               actual={"present": present, "skeleton": skeleton})
                hits = scan_dir_for(work, SECRET_V3)
                checker.expect(not hits, "首克隆项目 state 仓不得含秘密", actual=hits)

        # 12) ssh_agent 正向 + SSH 私钥上传拒绝
        status, payload = api_configure_git_cred(bearer, pid, "state", "ssh_agent")
        checker.expect(status == 200, "configure method=ssh_agent 应 200（正向）", actual=payload)
        status, payload = api_project_credentials(bearer, pid)
        creds = (payload.get("result") or {}).get("credentials") or []
        methods = {c.get("repo"): c.get("method") for c in creds if isinstance(c, dict)}
        checker.expect(methods.get("state") == "ssh_agent",
                       "ssh_agent 正向应在列表回显 method 元数据", actual=methods)
        ssh_key_pem = "-----BEGIN OPENSSH PRIVATE KEY-----\nt17-fake-key-material\n-----END OPENSSH PRIVATE KEY-----"
        status, payload = api_configure_git_cred(bearer, pid, "state", "ssh_key", secret=ssh_key_pem)
        checker.expect(status == 400
                       and (payload.get("error") or {}).get("code") == "project.credential_method_unsupported",
                       "上传 SSH 私钥（method=ssh_key）应 400 project.credential_method_unsupported",
                       actual={"status": status, "payload": payload})
        status, payload = api_configure_git_cred(bearer, pid, "state", "https_pat", secret=ssh_key_pem)
        checker.expect(status == 400
                       and (payload.get("error") or {}).get("code") == "project.credential_method_unsupported",
                       "私钥形态秘密（BEGIN OPENSSH PRIVATE KEY）应 400 project.credential_method_unsupported",
                       actual={"status": status, "payload": payload})
        checker.expect(not values_contain(payload, "t17-fake-key-material"),
                       "私钥拒绝响应不得回显私钥材料", actual=values_contain(payload, "t17-fake-key-material"))

        # 13) 任务包与日志零秘密：package 字节与数据目录关键文件均无秘密
        status, payload = request("POST", "/api/tasks", bearer=bearer,
                                  fields={"title": unique("t17-gc-task"), "requirement": "t17-gc", "repo": pid})
        task_gc = (payload.get("result") or {}).get("task_id")
        checker.expect(bool(task_gc), "项目内建任务应成功（package 探针夹具）", actual=payload)
        if task_gc:
            req = urllib_req_get(f"/api/tasks/{task_gc}/package", bearer)
            checker.expect(req["status"] == 200, "任务包应 200", actual=req["status"])
            checker.expect(SECRET_V2.encode() not in req["body"] and SECRET_V3.encode() not in req["body"],
                           "任务包字节不得含秘密", actual=None)
        data_dir = Path(os.environ["USERPROFILE"]) / ".signet"
        for name in ("pats.json", "service-audit.jsonl", "users.json"):
            target = data_dir / name
            if target.is_file():
                checker.expect(SECRET_V2.encode() not in target.read_bytes()
                               and SECRET_V3.encode() not in target.read_bytes(),
                               f"服务端 {name} 不得含秘密（日志/审计零秘密）", actual=name)

        # code 凭据仅服务端使用：列表仅元数据（4/5/6 已证无秘密），无任何 agent 分发面
        status, payload = api_project_detail(bearer, pid)
        checker.expect(status == 200, "详情读面应保持 200", actual={"status": status})
    finally:
        repos.cleanup()
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
