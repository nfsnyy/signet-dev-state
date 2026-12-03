"""AC-06（must，基线红=F-01 链阻断 submit）：远程纯令牌端到端写路径（防回归主案）。

v2（refreeze：AC-06 夹具补 code 通道，T25 先例 spec-36f07fb7 v2 范式）——
注册表项目携 code_repo（注册必填语义不动），被验链 submit 前向 code_bare 推
task/<task_id> 分支，报告携 code 段恰三键（code_repo_id/branch/commit_hash），
④⑤ 断言保持端到端强度（submit 受理 + task.submitted 落账 + code_submission 钉扎）。

净室编排（T25 范式，声明 timeout_seconds=300）：
- 被测服务=子进程真实实例（aidev.web.server，8124+ 段自起端口，**无 --repo 绑定、
  无 SIGNET_STATE_REPO**——纯令牌远程部署形态；临时 HOME 隔离 server-secret/账号）；
- 注册表项目（file:// bare 远端）+ owner 交互会话；
- 编排前缀：init-task → 最小三件套 freeze → operator 权威 claim 铸票（sigt.repo=pid）；
- 被验链（agent 干净客户端：独立临时 HOME、凭票零登录、sigt 文件接力）：
  claim --handoff（接管+落地）→ status → enhancement → submit 全链退出 0，
  终态任务 Implemented（权威账本事件链核对）。

编排副作用限可弃置临时目录/临时 HOME/自起实例（收尾 terminate + 端口复核杀净）。
基线红面：claim --handoff 接管步 repo.no_active_project（F-01 同根，§7-N2 落地步
同族），后续 status/enhancement/submit 链断。
"""
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t36_common import (  # noqa: E402
    Checker, REPORT_FIXTURE, allocate_port, error_code, file_url, fixture_fail, git,
    git_global, http_json, jout, make_bare, platform_root, report, robust_rmtree,
    run_cli, write_minimal_triple, GIT_IDENTITY_ENV,
)
import os
import json
import tempfile

EXECUTOR = "agent-t36e2e"
OWNER = "owner-t36e2e"
OWNER_PASS = "t36-pass-e2e"


class UnboundServer:
    """无绑定被测服务实例（子进程，8124+ 段，临时 HOME，env 零状态仓变量）。"""

    def __init__(self, root: Path):
        self.home = root / "server-home"
        self.home.mkdir(parents=True)
        self.port = allocate_port()
        self.base_url = f"http://127.0.0.1:{self.port}"
        self.process = None
        self.log_file = root / "server.log"

    def start(self):
        env = {name: value for name, value in os.environ.items()
               if name not in ("SIGNET_STATE_REPO", "SIGNET_BASE_URL")}
        env.update({"HOME": str(self.home), "USERPROFILE": str(self.home),
                    "SIGNET_PLATFORM_REPO": str(platform_root()), "PYTHONUTF8": "1"})
        env.update(GIT_IDENTITY_ENV)
        self.log_handle = open(self.log_file, "w", encoding="utf-8", errors="replace")
        self.process = subprocess.Popen(
            [sys.executable, "-m", "aidev.web.server", "--port", str(self.port)],
            cwd=str(platform_root()), env=env,
            stdout=self.log_handle, stderr=subprocess.STDOUT)
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            if self.process.poll() is not None:
                raise RuntimeError(f"服务端进程早退（exit={self.process.returncode}）："
                                   f"{self.log_file.read_text(encoding='utf-8', errors='replace')[-300:]}")
            status, _ = http_json("GET", self.base_url + "/api/health", timeout=5)
            if status == 200:
                return
            time.sleep(0.3)
        raise RuntimeError("服务端健康探针超时")

    def stop(self):
        if self.process and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=10)
        handle = getattr(self, "log_handle", None)
        if handle:
            handle.close()
        # 端口复核杀净（净室纪律：8124+ 段收尾零残留）。
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            probe = __import__("socket").socket()
            try:
                probe.bind(("127.0.0.1", self.port))
                probe.close()
                return
            except OSError:
                probe.close()
                time.sleep(0.3)
        raise RuntimeError(f"端口 {self.port} 收尾未释放")


def main():
    started = time.monotonic()
    case = "case-remote-sigt-e2e-writepath"
    checker = Checker()
    scratch = Path(tempfile.mkdtemp(prefix="t36-e2e-"))
    server = None
    try:
        try:
            server = UnboundServer(scratch)
            server.start()
        except Exception as error:  # noqa: BLE001
            return fixture_fail(f"净室服务起实例失败：{error!r}", started, case)

        # 编排前缀：owner 账号 + 注册表项目 + init-task + freeze + 权威 claim 铸票。
        try:
            admin_env = dict(os.environ)
            admin_env.update({"HOME": str(server.home), "USERPROFILE": str(server.home),
                              "PYTHONUTF8": "1"})
            created = subprocess.run(
                [sys.executable, str(platform_root() / "aidev-admin.py"),
                 "create-user", "--user", OWNER, "--password", OWNER_PASS],
                capture_output=True, text=True, encoding="utf-8", errors="replace",
                env=admin_env, timeout=60, check=False)
            if created.returncode != 0:
                raise RuntimeError(f"create-user 失败：{(created.stdout or created.stderr)[-200:]}")
            status, payload = http_json("POST", server.base_url + "/api/login",
                                        {"user": OWNER, "password": OWNER_PASS})
            if status != 200 or not payload.get("ok"):
                raise RuntimeError(f"owner 登录失败：{status} {payload}")
            token = payload["result"]["token"]

            state_bare = make_bare(scratch, "e2e-state.git")
            code_bare = make_bare(scratch, "e2e-code.git")
            status, payload = http_json("POST", server.base_url + "/api/projects",
                                        {"name": "t36-e2e", "state_repo": file_url(state_bare),
                                         "code_repo": file_url(code_bare)},
                                        bearer=token, timeout=150)
            if status != 200 or not payload.get("ok"):
                raise RuntimeError(f"项目注册失败：{status} {payload}")
            pid = payload["result"]["project"]["project_id"]

            op_home = scratch / "op-home"
            op_home.mkdir()
            (op_home / ".signet").mkdir()
            (op_home / ".signet" / "client.json").write_text(
                json.dumps({"base_url": server.base_url, "token": token}) + "\n", encoding="utf-8")
            ws_op = scratch / "ws-op"
            rc, out, err = run_cli("operator", [
                "init-task", "--repo", pid, "--workspace", str(ws_op),
                "--title", "t36 e2e 写路径任务", "--requirement", "req-t36",
                "--owner", OWNER, "--actor", OWNER,
            ], home=op_home, base_url=server.base_url)
            if rc != 0:
                raise RuntimeError(f"init-task 失败：{(err or out)[-200:]}")
            task_id = jout(out)["result"]["task_id"]
            write_minimal_triple(ws_op, OWNER)
            rc, out, err = run_cli("operator", [
                "freeze", "--repo", pid, "--task-id", task_id, "--workspace", str(ws_op),
                "--acceptance-card", str(ws_op / "acceptance-card.json"),
                "--contract", str(ws_op / "contract.json"),
                "--mapping", str(ws_op / "mapping.json"),
                "--h1-actor", OWNER, "--h2-actor", OWNER,
            ], home=op_home, base_url=server.base_url, timeout=120)
            if rc != 0:
                raise RuntimeError(f"freeze 失败：{(err or out)[-300:]}")
            status, payload = http_json("POST", f"{server.base_url}/api/tasks/{task_id}/claims",
                                        {"on_behalf_of": EXECUTOR, "repo": pid},
                                        bearer=token, timeout=90)
            if status != 200 or not payload.get("ok"):
                raise RuntimeError(f"权威 claim 失败：{status} {payload}")
            sigt = payload["result"]["handoff_token"]
        except Exception as error:  # noqa: BLE001
            return fixture_fail(f"编排前缀失败：{error!r}", started, case)

        # 被验链：agent 干净客户端（独立 HOME、零登录、sigt 文件接力）。
        agent_home = scratch / "agent-home"
        agent_home.mkdir()
        sigt_file = scratch / "dispatch.sigt"
        sigt_file.write_bytes(sigt.encode("utf-8"))
        ws_agent = scratch / "ws-agent"

        rc, out, err = run_cli("agent", [
            "claim", "--handoff", f"@{sigt_file}", "--workspace", str(ws_agent),
            "--on-behalf-of", EXECUTOR,
        ], home=agent_home, base_url=server.base_url, timeout=120)
        checker.expect(rc == 0 and jout(out).get("ok") is True,
                       "e2e ① claim --handoff（接管+落地）应退出 0",
                       actual=(rc, jout(out).get("error") or (err or out)[-200:]))
        checker.expect((ws_agent / "task.md").is_file() and (ws_agent / ".signet-token").is_file(),
                       "e2e ① 落地步应落 task.md + .signet-token", actual=str(ws_agent))

        rc, out, err = run_cli("agent", ["status", "--workspace", str(ws_agent)],
                               home=agent_home, base_url=server.base_url)
        status_doc = jout(out)
        state = ((status_doc.get("result") or {}).get("task") or {}).get("state")
        checker.expect(rc == 0 and status_doc.get("ok") is True and state == "In Progress",
                       "e2e ② status 应退出 0 且任务 In Progress",
                       actual=(rc, state, status_doc.get("error")))

        rc, out, err = run_cli("agent", [
            "enhancement", "--workspace", str(ws_agent),
            "--title", "t36 e2e 改进点", "--details", "纯令牌写路径 e2e 探针",
            "--on-behalf-of", EXECUTOR,
        ], home=agent_home, base_url=server.base_url)
        checker.expect(rc == 0 and jout(out).get("ok") is True,
                       "e2e ③ enhancement 应退出 0（sigt 权威通道）",
                       actual=(rc, jout(out).get("error") or (err or out)[-200:]))

        # ④ 前置（v2，T25 先例）：向 code_bare 推 task/<task_id> 分支，报告携 code 段三键。
        try:
            checkout = scratch / "code"
            git_global("clone", str(code_bare), str(checkout))
            git(checkout, "config", "user.name", "t36-exec")
            git(checkout, "config", "user.email", "t36-exec@local.invalid")
            (checkout / "README.md").write_text("# t36 e2e code\n", encoding="utf-8")
            git(checkout, "add", "-A")
            git(checkout, "commit", "-m", "seed main")
            git(checkout, "push", "-u", "origin", "main")
            git(checkout, "checkout", "-b", f"task/{task_id}")
            (checkout / "hello.txt").write_text("t36 e2e implement\n", encoding="utf-8")
            git(checkout, "add", "-A")
            git(checkout, "commit", "-m", "implement hello")
            git(checkout, "push", "-u", "origin", f"task/{task_id}")
            commit_hash = git(checkout, "rev-parse", "HEAD").stdout.strip()
        except Exception as error:  # noqa: BLE001
            return fixture_fail(f"推 task 分支夹具失败：{error!r}", started, case)

        report_doc = dict(REPORT_FIXTURE)
        report_doc["implemented"] = "t36 e2e 夹具实现：hello.txt 已推 task 分支"
        report_doc["code"] = {"code_repo_id": pid, "branch": f"task/{task_id}",
                              "commit_hash": commit_hash}
        report_file = scratch / "report-e2e.json"
        report_file.write_text(json.dumps(report_doc, ensure_ascii=False) + "\n", encoding="utf-8")
        evidence_file = scratch / "evidence-e2e.txt"
        evidence_file.write_text("t36 e2e 证据\n", encoding="utf-8")
        rc, out, err = run_cli("agent", [
            "submit", "--workspace", str(ws_agent),
            "--report", str(report_file), "--evidence", str(evidence_file),
            "--on-behalf-of", EXECUTOR,
        ], home=agent_home, base_url=server.base_url, timeout=120)
        checker.expect(rc == 0 and jout(out).get("ok") is True,
                       "e2e ④ submit 应退出 0（F-01 链修复后主出口）",
                       actual=(rc, jout(out).get("error") or (err or out)[-200:]))

        try:
            status, payload = http_json(
                "GET", f"{server.base_url}/api/tasks/{task_id}/events?repo={pid}",
                bearer=token, timeout=60)
            events = (payload.get("result") or {}).get("events") or []
            types = [event.get("event_type") for event in events]
            checker.expect(status == 200 and "task.submitted" in types,
                           "e2e ⑤ 权威账本应落 task.submitted（终态 Implemented）",
                           actual=(status, types))
            submitted = [event for event in events if event.get("event_type") == "task.submitted"]
            if submitted:
                checker.expect(submitted[-1].get("on_behalf_of") == EXECUTOR,
                               "e2e ⑤ task.submitted 执行者归因应=派活执行者",
                               actual=submitted[-1].get("on_behalf_of"))
            status, payload = http_json(
                "GET", f"{server.base_url}/api/tasks/{task_id}/status?repo={pid}",
                bearer=token, timeout=60)
            task_doc = (payload.get("result") or {}).get("task") or {}
            pinned = task_doc.get("code_submission") or {}
            checker.expect(status == 200 and task_doc.get("state") == "Implemented",
                           "e2e ⑤ submit 后任务终态应 Implemented",
                           actual=(status, task_doc.get("state")))
            checker.expect(pinned.get("commit_hash") == commit_hash
                           and pinned.get("branch") == f"task/{task_id}"
                           and pinned.get("code_repo_id") == pid,
                           "e2e ⑤ code_submission 钉扎应=远端推送三键",
                           actual=pinned)
        except Exception as error:  # noqa: BLE001
            checker.expect(False, f"e2e ⑤ 事件核对探针异常：{error!r}")
    finally:
        if server is not None:
            try:
                server.stop()
            except Exception:  # noqa: BLE001
                pass
        robust_rmtree(scratch)
    return report(not checker.failures, checker.failures, started, case=case)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:  # noqa: BLE001
        print(json.dumps({"ok": False, "failures": [f"意外异常：{error!r}"], "stage": "fixture"},
                         ensure_ascii=False))
        sys.exit(1)
