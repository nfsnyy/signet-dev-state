"""case-git-credentials-a：AC-19 服务端 Git 凭据·A 案（v4 候选拆分案，探针全集保持）。

v4 自原 case-git-credentials 拆分（原单案 13 探针在验收环境超 60s 单案门）：
  A 案锚点=供给/配置/ssh 形态面——原探针 1~4、12：URL 嵌凭据拒绝、凭据供给
  顺序、configure upsert 响应零回显、EP-07 元数据列表、ssh_agent 正向与 SSH 私钥
  上传 400 拒。B 案（case-git-credentials-b）锚更新/事件/扫描/删除（原探针 5~9），
  C 案（case-git-credentials-c）锚恢复/携凭据注册/任务包日志（原探针 10、11、13）；
  三案探针合并=原案全集，断言逐字保持。
  本案自带独立夹具（独立项目、独立秘密常量、unique 前缀 t17-gca），与他案零依赖。
"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t17_common import (  # noqa: E402
    BareRepos, api_configure_git_cred, api_project_credentials, api_register,
    Checker, login, require_pid, unique,
)

SECRET_A_V1 = "t17-gitpat-a1-" + "x" * 24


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


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    bearer = login()
    repos = BareRepos()
    try:
        state = repos.make_bare("gca-state.git")
        code = repos.make_bare("gca-code.git")
        state_url = BareRepos.url(state)
        code_url = BareRepos.url(code)

        # 1) 凭据嵌入 URL 拒绝（注册面与配置面同码）
        status, payload = api_register(bearer, unique("t17-gca"),
                                       "https://user:pass@git.example.invalid/x.git", code_url)
        checker.expect(status == 400
                       and (payload.get("error") or {}).get("code") == "project.repo_url_with_credentials",
                       "注册携 user:pass@ URL 应 400 project.repo_url_with_credentials",
                       actual={"status": status, "payload": payload})
        status, payload = api_register(bearer, unique("t17-gca"), state_url,
                                       "https://user:pass@git.example.invalid/x.git")
        checker.expect(status == 400
                       and (payload.get("error") or {}).get("code") == "project.repo_url_with_credentials",
                       "code_repo 携 user:pass@ URL 应 400 project.repo_url_with_credentials",
                       actual={"status": status, "payload": payload})

        # 2) 首克隆凭据供给顺序：scp-like/ssh 形态 state_repo 未供给凭据 → 400
        #    project.credential_required（先于可达性，不得先注册成功再克隆失败）
        status, payload = api_register(bearer, unique("t17-gca"),
                                       "git@localhost:t17/no-such-repo.git", code_url)
        checker.expect(status == 400
                       and (payload.get("error") or {}).get("code") == "project.credential_required",
                       "ssh 形态未供给凭据应 400 project.credential_required（先于可达性）",
                       actual={"status": status, "payload": payload})

        # 3) 正常注册（file:// 免密）后配置 state/code 凭据（响应零秘密回显）
        status, payload = api_register(bearer, unique("t17-gca"), state_url, code_url)
        pid = (payload.get("result") or {}).get("project", {}).get("project_id")
        checker.expect(bool(pid), "注册应成功", actual=payload)
        if not require_pid(checker, pid, "凭据供给与配置"):
            return checker.emit()

        status, payload = api_configure_git_cred(bearer, pid, "state", "https_pat", secret=SECRET_A_V1)
        checker.expect(status == 200 and payload.get("ok") is True,
                       "configure 配 state https_pat 应 200", actual=payload)
        checker.expect(not values_contain(payload, SECRET_A_V1),
                       "configure 响应不得回显秘密", actual=values_contain(payload, SECRET_A_V1))
        status, payload = api_configure_git_cred(bearer, pid, "code", "https_pat", secret=SECRET_A_V1)
        checker.expect(status == 200 and payload.get("ok") is True,
                       "configure 配 code https_pat 应 200", actual=payload)
        checker.expect(not values_contain(payload, SECRET_A_V1),
                       "code 凭据响应不得回显秘密", actual=values_contain(payload, SECRET_A_V1))

        # 4) EP-07 元数据列表：有 repo/method、无秘密
        status, payload = api_project_credentials(bearer, pid)
        creds = (payload.get("result") or {}).get("credentials") or []
        checker.expect(status == 200 and bool(creds), "凭据元数据列表应 200 非空", actual=payload)
        checker.expect(not values_contain(creds, SECRET_A_V1),
                       "凭据列表不得含秘密", actual=values_contain(creds, SECRET_A_V1))
        methods = {c.get("repo"): c.get("method") for c in creds if isinstance(c, dict)}
        checker.expect(methods.get("state") == "https_pat" and methods.get("code") == "https_pat",
                       "列表应回显 state/code 的 method 元数据", actual=methods)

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
    finally:
        repos.cleanup()
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
