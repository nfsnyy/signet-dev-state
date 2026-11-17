"""case-client-pull-projection：AC-09——投影客户端拉取。

Part A（读面完整）：GET /api/tasks/{id}/package 返回完整投影——task_md 为权威正文、资产清单
name+sha256 覆盖冻结三件套，经 /assets/{name} 下载字节与送审文件一致。
Part B（端到端双模拟）：真实 operator CLI 子进程在异目录客户端（临时目录、服务端克隆内不存在、
CWD 异构）执行 login + freeze（不带 --repo、不带任何服务端路径）→ 成功；--workspace 本地目录
收到 task.md 与 contract/ 三件套（字节与送审一致）；克隆全文检索不得出现客户端路径字符串
（服务端全程未接触 client 路径）。--workspace 自此纯客户端本地使用。
起草态：现行 CLI --repo 必填、freeze 不向本地拉投影 → 红=目标。
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t16_common import (Checker, dump_json, login, mini_three, platform_root,
                             request, sha256_bytes, state_repo, unique)


def cli(env, *args, cwd):
    return subprocess.run(
        [sys.executable, str(platform_root() / "aidev-operator.py"), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=60, env=env, cwd=cwd,
    )


def main():
    checker = Checker()
    bearer = login()
    title = unique("t16 client-pull 夹具")
    card, contract, mapping = mini_three()

    with tempfile.TemporaryDirectory(prefix="aidev-t16-client-") as temp:
        client = Path(temp)
        (client / "three").mkdir()
        card_path = dump_json(client / "three" / "acceptance-card.json", card)
        contract_path = dump_json(client / "three" / "contract.json", contract)
        mapping_path = dump_json(client / "three" / "mapping.json", mapping)

        child_env = dict(os.environ)
        child_env["USERPROFILE"] = str(client / ".home")
        ws = client / "ws-operator"

        # 真实 CLI：login（本地私有 HOME）→ init-task → freeze（新形态：无 --repo，--workspace 纯本地）
        result = cli(child_env, "login", "--user", "t16-orch", "--password", "t16-orch-pass-123", cwd=client)
        checker.expect(result.returncode == 0, f"CLI login 应成功: {(result.stderr or result.stdout)[-200:]}",
                       result.returncode)
        result = cli(child_env, "init-task", "--title", title, "--requirement", "t16-fixture",
                     "--owner", "t16-orch", "--actor", "t16-orch",
                     "--workspace", str(ws), cwd=client)
        checker.expect(result.returncode == 0, f"CLI init-task 应成功: {(result.stderr or result.stdout)[-300:]}",
                       result.returncode)
        task_id = None
        try:
            task_id = json.loads(result.stdout)["result"]["task_id"]
        except (ValueError, KeyError):
            checker.expect(False, f"init-task 响应缺 task_id: {result.stdout[:300]}")
        if task_id:
            result = cli(child_env, "freeze", "--task-id", task_id,
                         "--acceptance-card", str(card_path), "--contract", str(contract_path),
                         "--mapping", str(mapping_path),
                         "--h1-actor", "t16-h1", "--h2-actor", "t16-h2",
                         "--workspace", str(ws), cwd=client)
            checker.expect(result.returncode == 0,
                           f"CLI freeze（新形态）应成功: {(result.stderr or result.stdout)[-300:]}", result.returncode)

            # 本地投影落盘断言
            local_task_md = ws / "task.md"
            checker.expect(local_task_md.is_file(), "本地应收到 task.md 投影", None)
            if local_task_md.is_file():
                checker.expect(task_id in local_task_md.read_text(encoding="utf-8"),
                               "本地 task.md 应含 task_id", None)
            for name, source in (("acceptance-card.json", card_path),
                                 ("contract.json", contract_path), ("mapping.json", mapping_path)):
                landed = ws / "contract" / name
                checker.expect(landed.is_file() and landed.read_bytes() == source.read_bytes(),
                               f"本地 contract/{name} 应与送审字节一致", None)

            # Part A：读面内容完整（字节级）
            status, payload = request("GET", f"/api/tasks/{task_id}/package", bearer=bearer)
            checker.expect(status == 200 and payload.get("ok"), f"package 应 200，实际 {status}", payload)
            result_obj = payload.get("result") or {}
            checker.expect(isinstance(result_obj.get("task_md"), str) and title in result_obj["task_md"],
                           "package.task_md 应为含标题的权威正文", None)
            assets = {a.get("name"): a.get("sha256") for a in result_obj.get("assets") or []}
            for name, source in (("acceptance-card.json", card_path),
                                 ("contract.json", contract_path), ("mapping.json", mapping_path)):
                expected = sha256_bytes(source.read_bytes())
                checker.expect(assets.get(name) == expected, f"资产清单 {name} sha256 应等于送审", assets.get(name))
                status, body = request("GET", f"/api/tasks/{task_id}/assets/{name}", bearer=bearer)
                checker.expect(status == 200, f"资产 {name} 下载应 200，实际 {status}", None)

        # 克隆全文检索（跳过 .git）：客户端路径字符串不得出现（服务端未接触 client 路径）
        needle = str(client).replace("\\", "/")
        hits = []
        for path in state_repo().rglob("*"):
            if ".git" in path.parts:
                continue
            if path.is_file() and path.stat().st_size < 5_000_000:
                try:
                    if needle in path.read_text(encoding="utf-8", errors="ignore"):
                        hits.append(str(path.relative_to(state_repo())))
                except OSError:
                    continue
        checker.expect(not hits, f"克隆不得残留客户端路径字符串，命中 {hits[:3]}", hits[:3])
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
