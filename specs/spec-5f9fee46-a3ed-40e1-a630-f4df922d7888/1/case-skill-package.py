"""case-skill-package：任务包自举与材料清单（REQ-2/AC-02 + REQ-6/AC-08，规格目标红）。

in-proc 直调 + in-proc ASGI（临时 git 状态仓夹具 + 临时平台仓夹具 + 临时 HOME）。
fixture 任务经 freeze 至 Ready 后 mint_sigt → claim_with_sigt（= POST claims
服务端通路，REQ-2 的落地形态）。argv 分部（fixtures 共享本文件）：
  package（AC-02）：响应 package.skill 恰含 version/content；workspace_files 含
    \".signet-skill.md\" 且与 skill.content 逐字节一致；agent 落地例程
    land_handoff_workspace 把 .signet-skill.md 写入工作区根；只读端点
    GET /api/tasks/{task_id}/package 匿名 401、Bearer 会话/sig t/cookie 均 200
    且 result 含 skill 与 materials；
  materials（AC-08）：package.materials 为 [{name, via}] 列表——via 为绝对路径
    者逐项 in-proc GET 断言 200；via=\"package\" 者断言对应包键存在
    （skill→skill / requirement→requirement_body / acceptance_card→acceptance_card
    / hints→workspace_files.hints.md / assets→assets）。
现行平台任务包无 skill/materials、无 package 端点：本案起草期红。
"""
import asyncio
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PLATFORM = r"C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1"
sys.path.insert(0, PLATFORM)

SKILL_REL = Path("skills") / "aidev-agent" / "SKILL.md"
PACKAGE_KEY_BY_NAME = {
    "skill": ("skill",),
    "requirement": ("requirement_body",),
    "acceptance_card": ("acceptance_card",),
    "hints": ("workspace_files", "hints.md"),
    "assets": ("assets",),
}

REQUIREMENT_MD = """---
requirement_id: skill-distribution
title: t15 任务包探针
status: confirmed
priority: P1
owner: nfsnyy
created_at: 2026-11-16T00:00:00.000Z
updated_at: 2026-11-16T00:00:00.000Z
---

# 任务包探针

## 判据条目

- REQ-1：探针条目一。
"""

CARD_ONE = {
    "card_id": "t15-pkg-probe-card",
    "title": "任务包探针卡",
    "verify_notes": "fixture：in-proc 直调，临时 git 仓 + 临时 HOME。",
    "criteria": [
        {"criterion_id": "AC-F1", "strength": "must", "reqs": ["REQ-1"],
         "text": "任务包探针判据一。"},
    ],
}

CONTRACT_ONE = {
    "contract_id": "t15-pkg-probe-contract",
    "contract_type": "target",
    "operation_set": None,
    "environment": {
        "runner": "python",
        "allowed_env": ["PATH", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "USERPROFILE",
                        "HOMEDRIVE", "HOMEPATH", "TEMP", "TMP"],
        "dependency_files": [],
        "endpoints": {},
    },
    "interfaces": None,
    "assets": {},
    "cases": [
        {"case_id": "case-probe", "title": "任务包探针用例",
         "command": ["python", "-c", "print('{\"ok\": true}')"],
         "fixtures": [],
         "expect": {"exit_code": 0, "stdout_contains": "\"ok\": true"}},
    ],
}

MAPPING_ONE = {
    "mapping_id": "t15-pkg-probe-mapping",
    "rows": [
        {"criterion_id": "AC-F1", "manual": False, "reqs": ["REQ-1"],
         "case_ids": ["case-probe"]},
    ],
}


def git(repo, *arguments, check=True):
    return subprocess.run(["git", "-C", str(repo), *arguments],
                          capture_output=True, text=True, check=check)


def write_json(path, document):
    Path(path).write_text(json.dumps(document, ensure_ascii=False, indent=1),
                          encoding="utf-8", newline="\n")


async def asgi_request(app, method, path, headers=None):
    captured = {"status": None, "headers": {}, "body": b""}

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        if message["type"] == "http.response.start":
            captured["status"] = message["status"]
            captured["headers"] = {
                key.decode("latin-1").lower(): value.decode("latin-1")
                for key, value in message.get("headers", [])
            }
        elif message["type"] == "http.response.body":
            captured["body"] += message.get("body", b"")

    scope = {
        "type": "http", "http_version": "1.1", "method": method, "scheme": "http",
        "path": path, "raw_path": path.encode("utf-8"), "query_string": b"",
        "root_path": "", "headers": [
            (key.lower().encode("latin-1"), value.encode("latin-1"))
            for key, value in (headers or {}).items()],
        "client": ("127.0.0.1", 0), "server": ("127.0.0.1", 80),
    }
    await app(scope, receive, send)
    return captured["status"], captured["headers"], captured["body"]


def probe(app, method, path, headers=None):
    return asyncio.run(asgi_request(app, method, path, headers))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    part = sys.argv[1] if len(sys.argv) > 1 else "all"
    if part not in ("all", "package", "materials"):
        print(json.dumps({"ok": False, "failures": [f"未知分部: {part}"]}, ensure_ascii=False))
        sys.exit(1)
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t15-pkg-") as temporary:
        os.environ["HOME"] = temporary
        os.environ["USERPROFILE"] = temporary
        os.environ["HOMEDRIVE"] = "C:"
        os.environ["HOMEPATH"] = temporary

        platform_root = Path(temporary) / "platform"
        (platform_root / SKILL_REL.parent).mkdir(parents=True)
        shutil.copyfile(Path(PLATFORM) / SKILL_REL, platform_root / SKILL_REL)
        shutil.copytree(Path(PLATFORM) / "doc", platform_root / "doc")
        os.environ["SIGNET_PLATFORM_REPO"] = str(platform_root)

        repo = Path(temporary) / "repo"
        repo.mkdir()
        init = subprocess.run(["git", "init", str(repo)], capture_output=True, text=True)
        if init.returncode != 0:
            print(json.dumps({"ok": False, "failures": ["git init 失败: " + init.stderr]}, ensure_ascii=False))
            sys.exit(1)
        git(repo, "config", "user.name", "t15-probe")
        git(repo, "config", "user.email", "t15-probe@example.invalid")
        req_dir = repo / "requirements" / "skill-distribution"
        req_dir.mkdir(parents=True)
        (req_dir / "requirement.md").write_text(REQUIREMENT_MD, encoding="utf-8", newline="\n")
        (repo / "hints.md").write_text("t15 probe hints\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "fixture")

        from aidev import authn
        from aidev.service import claim_with_sigt, init_task
        from aidev.specs import freeze_task
        from aidev.web.app import create_app

        workspace = Path(temporary) / "ws"
        created = init_task(str(repo), str(workspace), "任务包探针", "skill-distribution",
                            "nfsnyy", "spec-t15")
        task_id = created["task_id"]
        three = Path(temporary) / "three"
        three.mkdir(exist_ok=True)
        card_file, contract_file, mapping_file = three / "card.json", three / "contract.json", three / "mapping.json"
        write_json(card_file, CARD_ONE)
        write_json(contract_file, CONTRACT_ONE)
        write_json(mapping_file, MAPPING_ONE)
        freeze_task(str(repo), task_id, str(workspace), str(card_file), str(contract_file),
                    str(mapping_file), None, "nfsnyy", "nfsnyy")

        sigt = authn.mint_sigt(task_id, "spec-t15", str(repo))
        outcome = claim_with_sigt(str(repo), task_id, "spec-t15", "spec-t15")
        package = outcome.get("package") or {}
        skill = package.get("skill")
        app = create_app(str(repo))

        if part in ("all", "package"):
            if not bool(isinstance(skill, dict) and set(skill) == {"version", "content"}):
                failures.append(f"claims 响应 package.skill 应恰含 version/content，实际 {skill!r:.200}")
            elif not bool(skill["content"].startswith("<!-- signet-skill v")):
                failures.append("package.skill.content 应含首行标识（AC-04 锚点）")
            landed_text = (package.get("workspace_files") or {}).get(".signet-skill.md")
            if not bool(isinstance(landed_text, str) and landed_text):
                failures.append("package.workspace_files 应含非空 \".signet-skill.md\"")
            elif bool(isinstance(skill, dict)) and not bool(landed_text == skill["content"]):
                failures.append(".signet-skill.md 应与 skill.content 逐字节一致")

            import signet_client
            agent_ws = Path(temporary) / "agent-ws"
            landing_package = dict(package, assets=[])  # 资产下载走网络，落地语义仅验 workspace_files
            try:
                signet_client.land_handoff_workspace(str(agent_ws), sigt, landing_package)
            except Exception as error:  # noqa: BLE001
                failures.append(f"land_handoff_workspace 落地失败: {type(error).__name__}: {error}")
            else:
                skill_path = agent_ws / ".signet-skill.md"
                if not bool(skill_path.is_file()):
                    failures.append("落地工作区应含 .signet-skill.md")
                elif bool(isinstance(skill, dict)) and not bool(
                        skill_path.read_text(encoding="utf-8") == skill["content"]):
                    failures.append("落地 .signet-skill.md 内容应与 skill.content 一致")

            status, _h, _b = probe(app, "GET", f"/api/tasks/{task_id}/package")
            if not bool(status == 401):
                failures.append(f"package 端点匿名应 401，实际 {status}")
            session = authn.create_session("t15-probe")
            for label, headers in (
                    ("user_token", {"Authorization": "Bearer " + session}),
                    ("sigt", {"Authorization": "sigt " + sigt}),
                    ("session_cookie", {"Cookie": "signet_session=" + session})):
                status, _h, body = probe(app, "GET", f"/api/tasks/{task_id}/package", headers)
                if not bool(status == 200):
                    failures.append(f"package 端点 {label} 应 200，实际 {status}")
                    continue
                document = json.loads(body.decode("utf-8"))
                result = document.get("result") or {}
                if not bool(isinstance(result.get("skill"), dict) and isinstance(result.get("materials"), list)):
                    failures.append(f"package 端点 {label} 响应应含 skill/materials，实际键 {sorted(result)[:12]}")

        if part in ("all", "materials"):
            materials = package.get("materials")
            if not bool(isinstance(materials, list) and materials):
                failures.append(f"package.materials 应为非空列表，实际 {materials!r:.200}")
            else:
                for entry in materials:
                    if not bool(isinstance(entry, dict) and set(entry) == {"name", "via"}):
                        failures.append(f"materials 元素应恰含 name/via，实际 {entry!r:.160}")
                names = {entry.get("name") for entry in materials if isinstance(entry, dict)}
                for wanted in ("skill", "requirement", "三件套编写规范"):
                    if not bool(wanted in names):
                        failures.append(f"materials 清单应覆盖 {wanted}，实际 {sorted(names)}")
                for entry in materials:
                    if not isinstance(entry, dict):
                        continue
                    via = entry.get("via")
                    if isinstance(via, str) and via.startswith("/"):
                        status, _headers, _body = probe(app, "GET", via)
                        if not bool(status == 200):
                            failures.append(f"materials via {via} 应 200，实际 {status}")
                    elif via == "package":
                        path = PACKAGE_KEY_BY_NAME.get(entry.get("name"))
                        present = bool(path) and (
                            package.get(path[0]) is not None if len(path) == 1
                            else (package.get(path[0]) or {}).get(path[1]) is not None)
                        if not bool(present):
                            failures.append(f"materials 声明 package 的材料 {entry.get('name')} 在包内缺对应键 {path}")
                    else:
                        failures.append(f"materials via 取值非法: {entry!r:.160}")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
