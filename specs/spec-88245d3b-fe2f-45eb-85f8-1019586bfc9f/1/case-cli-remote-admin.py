"""case-cli-remote-admin：AC-07——operator CLI 远程动词面（规格目标红）。

真实服务案：被测服务自建 8124+ 随机端口实例（私有 HOME + 可弃置绑定仓）；
客户端 zip 经 EP-01 下载并解压（钉"zip 同步携带新动词面"），全部动词从解压
目录以干净 HOME 子进程执行。探针全集（每动词一次 happy path + 关键断言）：
  1. login → 退出 0 且 ok:true；
  2. user-create --user cli-t23a --password ... → 0 ok；
  3. user-list → 0 且输出含 cli-t23a；
  4. user-disable --user cli-t23a → 0 ok；
  5. user-reset-password --user cli-t23a --password ... → 0 ok；
  6. sigt-reissue --task-id <id> --actor agent-t23 → 0，输出可解出 sigt 且负载
     task 与本任务一致；
  7. doc-get --name hints.md → 0，输出 JSON 含 result.sha256；
  8. doc-put --name hints.md --file <f> --base-sha256 <get 值> → 0 ok；
     同 base 再 put（已 stale）→ 非零退出（409 → 退出码 3）。
基线红：七动词不存在（argparse invalid choice，退出 2），探针 2-8 失败理由即
缺失能力本身。
"""

import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

_PRIVATE_HOME = tempfile.mkdtemp(prefix="t23-cliadmin-home-")
os.environ["USERPROFILE"] = _PRIVATE_HOME
os.environ["HOME"] = _PRIVATE_HOME
os.environ["HOMEDRIVE"] = "C:"
os.environ["HOMEPATH"] = _PRIVATE_HOME

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t23_common import (  # noqa: E402
    OPERATOR_PASSWORD, OPERATOR_USER, ServerSession, decode_sigt_payload, load_aidev,
    make_bound_repo, make_ready_task, platform_root, report, run_cli, http_raw,
)

_SIGT_RE = re.compile(r"sigt-[A-Za-z0-9_\-]+-[0-9a-f]{32}")


def parse_cli_json(text):
    for line in reversed(text.splitlines()):
        line = line.strip()
        if line.startswith("{"):
            try:
                return json.loads(line)
            except ValueError:
                continue
    return None


def main():
    started = time.monotonic()
    failures = []
    aidev = load_aidev()

    temporary = tempfile.TemporaryDirectory(prefix="t23-cliadmin-")
    root = Path(temporary.name)
    bound = make_bound_repo(root)
    task_id = make_ready_task(bound, aidev)
    server_home = root / "home-srv"
    server_home.mkdir()
    env = dict(os.environ)
    env["USERPROFILE"] = str(server_home)
    env["HOME"] = str(server_home)
    env["HOMEDRIVE"] = "C:"
    env["HOMEPATH"] = str(server_home)
    created = subprocess.run(
        [sys.executable, str(platform_root() / "aidev-admin.py"), "create-user",
         "--user", OPERATOR_USER, "--password", OPERATOR_PASSWORD],
        capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    if created.returncode != 0:
        failures.append(f"夹具建 operator 账号失败：{created.stdout[:160]} {created.stderr[:160]}")
        return report(False, failures, started)

    session = ServerSession(bound, server_home)
    try:
        status, package_bytes = http_raw(session.base_url, "/api/client/download")
        if not bool(status == 200 and package_bytes[:2] == b"PK"):
            failures.append(f"客户端 zip 下载失败（HTTP {status}）")
            return report(False, failures, started)
        client_dir = root / "client"
        client_dir.mkdir()
        with zipfile.ZipFile(io.BytesIO(package_bytes)) as archive:
            archive.extractall(client_dir)
        client_home = root / "home-cli"
        client_home.mkdir()

        def cli(label, arguments, expect_exit=0):
            code, text = run_cli(client_dir, client_home, session.base_url, arguments)
            if not bool(code == expect_exit):
                failures.append(f"{label} 退出码应 {expect_exit}，实际 {code}：{text[-240:]}")
                return None, text
            return parse_cli_json(text), text

        # 1. login
        document, _ = cli("login", ["aidev-operator.py", "login",
                                    "--user", OPERATOR_USER, "--password", OPERATOR_PASSWORD])
        if document is not None and not bool(document.get("ok") is True):
            failures.append(f"login 输出应 ok:true，实际 {str(document)[:200]}")

        # 2. user-create
        document, _ = cli("user-create", ["aidev-operator.py", "user-create",
                                          "--user", "cli-t23a", "--password", "pw-one"])
        if document is not None and not bool(document.get("ok") is True):
            failures.append(f"user-create 输出应 ok:true，实际 {str(document)[:200]}")

        # 3. user-list
        document, text = cli("user-list", ["aidev-operator.py", "user-list"])
        if not bool("cli-t23a" in text):
            failures.append(f"user-list 输出应含 cli-t23a：{text[-200:]}")

        # 4. user-disable
        document, _ = cli("user-disable", ["aidev-operator.py", "user-disable", "--user", "cli-t23a"])
        if document is not None and not bool(document.get("ok") is True):
            failures.append(f"user-disable 输出应 ok:true，实际 {str(document)[:200]}")

        # 5. user-reset-password
        document, _ = cli("user-reset-password", ["aidev-operator.py", "user-reset-password",
                                                  "--user", "cli-t23a", "--password", "pw-two"])
        if document is not None and not bool(document.get("ok") is True):
            failures.append(f"user-reset-password 输出应 ok:true，实际 {str(document)[:200]}")

        # 6. sigt-reissue
        document, text = cli("sigt-reissue", ["aidev-operator.py", "sigt-reissue",
                                              "--task-id", task_id, "--actor", "agent-t23"])
        match = _SIGT_RE.search(text)
        if not match:
            failures.append(f"sigt-reissue 输出未含 sigt 令牌：{text[-240:]}")
        else:
            payload = decode_sigt_payload(match.group(0))
            if not bool(isinstance(payload, dict) and payload.get("task") == task_id
                        and payload.get("actor") == "agent-t23"):
                failures.append(f"sigt-reissue 令牌负载不符：{payload}")

        # 7. doc-get
        document, _ = cli("doc-get", ["aidev-operator.py", "doc-get", "--name", "hints.md"])
        base_sha = None
        if document is not None:
            base_sha = ((document.get("result") or {}).get("sha256"))
            if not bool(isinstance(base_sha, str) and base_sha):
                failures.append(f"doc-get 输出缺 result.sha256：{str(document)[:200]}")

        # 8. doc-put（base 匹配 → 0；stale → 退出 3）
        put_file = root / "hints-new.md"
        put_file.write_text("# t23 CLI 远程更新\n", encoding="utf-8")
        if base_sha:
            document, _ = cli("doc-put", ["aidev-operator.py", "doc-put", "--name", "hints.md",
                                          "--file", str(put_file), "--base-sha256", base_sha])
            if document is not None and not bool(document.get("ok") is True):
                failures.append(f"doc-put 输出应 ok:true，实际 {str(document)[:200]}")
            code, text = run_cli(client_dir, client_home, session.base_url,
                                 ["aidev-operator.py", "doc-put", "--name", "hints.md",
                                  "--file", str(put_file), "--base-sha256", base_sha])
            if not bool(code == 3):
                failures.append(f"stale base doc-put 退出码应 3（409 冲突），实际 {code}：{text[-200:]}")
    finally:
        session.close()

    temporary.cleanup()
    return report(True, failures, started)


if __name__ == "__main__":
    sys.exit(main())
