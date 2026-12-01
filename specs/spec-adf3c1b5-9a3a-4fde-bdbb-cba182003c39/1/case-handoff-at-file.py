"""AC-03（#75-CLI）：claim --handoff / handoff-inspect 增 @文件间接读取。

§15 #75：派活卡写 `--handoff <sigt 文件路径>` 致入场 sigt.invalid（T30 两轮实证），
agent 以 $(cat ...) 绕过；模板侧已由 T31 统一 $(cat) 形态偿还，CLI 侧（本案）
增 @文件 间接读取——`--handoff @<文件>` / `handoff-inspect @<文件>` 与传令牌本体
完全等价（剥首尾空白，含无尾换行与带尾换行两种落盘形态）。

探针（真服务端子进程 + CLI 子进程；基线红=@形态撞 sigt.invalid）：
P1 handoff-inspect @文件 ≡ 本体（rc 0 + ok:true + task/actor 回显一致，输出逐字一致）。
P2 handoff-inspect @带尾换行文件 → 剥尾空白后等价（派活卡 $(cat) 形态含尾换行）。
P3 claim --handoff @文件 端到端：幂等接管 ok:true + 任务包落地（.signet-token/task.md）。
P4 @缺失文件 → rc 2 + error.code=sigt.file_missing（清晰客户端错误，不得当令牌解析）。
P5 守护：handoff-inspect 本体直传仍绿（现行行为零回退）。
"""
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t32_common import (  # noqa: E402
    AGENT_LABEL, OPERATOR_PASSWORD, OPERATOR_USER, bearer, cli_run, fixture_fail,
    load_aidev, make_account, make_bound_repo, make_task, platform_root,
    rehome_private_home, report,
)


def _free_port():
    probe = socket.socket()
    probe.bind(("127.0.0.1", 0))
    port = probe.getsockname()[1]
    probe.close()
    return port


def _wait_health(port, timeout=40):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=2) as resp:
                if resp.status == 200:
                    return True
        except OSError:
            time.sleep(0.4)
    return False


def _last_json(stdout):
    last = ""
    for line in (stdout or "").splitlines():
        if line.strip():
            last = line.strip()
    try:
        return json.loads(last)
    except ValueError:
        return None


def main():
    started = time.monotonic()
    case = "case-handoff-at-file"
    failures = []
    home = rehome_private_home("t32-at-file-home-")
    root = Path(tempfile.mkdtemp(prefix="t32-at-file-"))
    server = None
    try:
        bound = make_bound_repo(root)
        aidev = load_aidev()
        from aidev.web.app import create_app
        from starlette.testclient import TestClient
        make_account(OPERATOR_USER, OPERATOR_PASSWORD)
        app = create_app(str(bound))
        client = TestClient(app)
        from case_t32_common import login_token
        token = login_token(client, OPERATOR_USER, OPERATOR_PASSWORD)
        if not token:
            return fixture_fail("夹具 operator 登录失败（环境异常）", started, case)
        headers = bearer(token)
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"夹具建立失败：{error!r}", started, case)

    try:
        # 真服务端（供 CLI 端到端 claim 命中）。
        port = _free_port()
        env = dict(os.environ)
        env["SIGNET_STATE_REPO"] = str(bound)
        env["SIGNET_PLATFORM_REPO"] = str(platform_root())
        env["PYTHONUTF8"] = "1"
        server = subprocess.Popen(
            [sys.executable, "-m", "aidev.web.server", "--port", str(port), "--repo", str(bound)],
            cwd=str(platform_root()), env=env,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if not bool(_wait_health(port)):
            return fixture_fail("夹具服务端健康探针超时", started, case)

        # 任务 + 权威 claim 取 handoff_token（sigt 本体）。
        task_id = make_task(bound, aidev, "t32-at-file-task")
        response = client.post(f"/api/tasks/{task_id}/claims", headers=headers,
                               json={"on_behalf_of": AGENT_LABEL})
        if not bool(response.status_code == 200 and response.json().get("ok") is True):
            return fixture_fail(f"夹具 claim 失败：{response.status_code} {response.text[:200]}", started, case)
        sigt = response.json()["result"]["handoff_token"]
        if not bool(isinstance(sigt, str) and sigt.startswith("sigt-")):
            return fixture_fail("夹具 handoff_token 形态异常", started, case)

        sigt_file = root / ".sigt-agent-t32.txt"
        sigt_file.write_text(sigt, encoding="utf-8", newline="")  # 无尾换行（派活卡纪律形态）
        sigt_file_nl = root / ".sigt-agent-t32-nl.txt"
        sigt_file_nl.write_text(sigt + "\n", encoding="utf-8")  # 带尾换行（$(cat) 常见形态）

        cli_env = {"HOME": str(home), "USERPROFILE": str(home), "HOMEDRIVE": "C:", "HOMEPATH": str(home)}

        # P1：handoff-inspect @文件 ≡ 本体。
        rc_body, out_body, _err = cli_run(["aidev-agent.py", "handoff-inspect", sigt], env_extra=cli_env)
        rc_at, out_at, _err = cli_run(["aidev-agent.py", "handoff-inspect", "@" + str(sigt_file)],
                                      env_extra=cli_env)
        body_doc = _last_json(out_body)
        at_doc = _last_json(out_at)
        if not bool(rc_body == 0 and body_doc and body_doc.get("ok") is True):
            failures.append(f"P1 守护基准失败：本体直传 rc={rc_body} out={out_body[-200:]}")
        if not bool(rc_at == 0 and at_doc and at_doc.get("ok") is True):
            failures.append(f"P1 @文件应等价本体（rc 0 ok:true），实际 rc={rc_at} out={out_at[-200:]}")
        elif body_doc:
            if not bool(at_doc["result"].get("task") == body_doc["result"].get("task")):
                failures.append("P1 @文件解析 task 与本体不一致")
            if not bool(at_doc["result"].get("actor") == body_doc["result"].get("actor")):
                failures.append("P1 @文件解析 actor 与本体不一致")
            if not bool(out_at.strip() == out_body.strip()):
                failures.append("P1 @文件输出与本体输出非逐字一致")

        # P2：带尾换行文件剥尾空白。
        rc_nl, out_nl, _err = cli_run(["aidev-agent.py", "handoff-inspect", "@" + str(sigt_file_nl)],
                                      env_extra=cli_env)
        nl_doc = _last_json(out_nl)
        if not bool(rc_nl == 0 and nl_doc and nl_doc.get("ok") is True
                    and nl_doc["result"].get("task") == task_id):
            failures.append(f"P2 带尾换行 @文件应剥尾后等价，实际 rc={rc_nl} out={out_nl[-200:]}")

        # P3：claim --handoff @文件端到端（幂等接管）。
        ws = root / "ws-claim"
        ws.mkdir()
        claim_env = dict(cli_env)
        claim_env["SIGNET_BASE_URL"] = f"http://127.0.0.1:{port}"
        rc_claim, out_claim, err_claim = cli_run(
            ["aidev-agent.py", "claim", "--handoff", "@" + str(sigt_file),
             "--workspace", str(ws), "--on-behalf-of", AGENT_LABEL],
            env_extra=claim_env, timeout=120)
        claim_doc = _last_json(out_claim)
        if not bool(rc_claim == 0 and claim_doc and claim_doc.get("ok") is True):
            failures.append(f"P3 claim --handoff @文件应幂等接管成功，实际 rc={rc_claim} "
                            f"out={out_claim[-200:]} err={err_claim[-200:]}")
        else:
            if not bool((ws / ".signet-token").is_file()):
                failures.append("P3 任务包落地缺 .signet-token")
            if not bool((ws / "task.md").is_file()):
                failures.append("P3 任务包落地缺 task.md")

        # P4：@缺失文件 → sigt.file_missing（rc 2，清晰客户端错误）。
        rc_missing, out_missing, _err = cli_run(
            ["aidev-agent.py", "handoff-inspect", "@" + str(root / "no-such-sigt.txt")],
            env_extra=cli_env)
        missing_doc = _last_json(out_missing)
        if not bool(rc_missing == 2 and missing_doc and missing_doc.get("ok") is False
                    and (missing_doc.get("error") or {}).get("code") == "sigt.file_missing"):
            failures.append(f"P4 @缺失文件应 rc 2 + sigt.file_missing，实际 rc={rc_missing} "
                            f"out={out_missing[-200:]}")

        # P5：守护——本体直传已在上文基准验证（rc_body==0）。
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"夹具执行异常：{error!r}", started, case)
    finally:
        if server is not None:
            server.terminate()
            try:
                server.wait(timeout=15)
            except subprocess.TimeoutExpired:
                server.kill()

    return report(not failures, failures, started, case=case)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:  # noqa: BLE001
        print(json.dumps({"ok": False, "failures": [f"意外异常：{error!r}"], "stage": "fixture"},
                         ensure_ascii=False))
        sys.exit(1)
