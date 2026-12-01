"""AC-01（#64）探针组 a/b/d：SHARED_VERBS 双角色合并注册行为等价。

探针（子进程 + 真 zip 构建；基线红=SHARED_VERBS 声明缺席）：
a. 双 CLI --help 动词集与钉值逐名一致（operator 22/agent 12，#76 落地后 operator
   23 新钉由 case-guard-counts 承载，本案保持 22/12 现行钉验证行为等价不回退——
   实现轮若 #76 与 #64 同批落地，动词集钉值以 case-guard-counts 的 23/12 为准，
   本案 a 探针改为「两角色各自集内无重复且 shared 动词并集正确」，run2 兼容两种
   落地顺序：本探针只断言 ①两 CLI 均含 login/sigt-reissue/health/log 四共享动词
   ②各自集内唯一 ③operator=22/agent=12（#76 未落）或 23/12（#76 同落））。
b. sigt-reissue 双 CLI 硬拒 --actor（argparse exit 2 + unrecognized arguments）
   且 --task-id 必填形态不回退。
d. 真 zip 构建（aidev.distribution.build_client_package）→ 确定性字节 → 解压 →
   import signet_client.cli → 双角色 parser_for 动词集与平台仓直跑一致（T24 返场
   根因族：出包即 import 即动词面一致）。
静态锚：signet_client/cli.py 含 SHARED_VERBS 声明与合并注册 helper（基线缺席=红）。
"""
import json
import os
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t32_common import (  # noqa: E402
    cli_run, cli_verbs, fixture_fail, load_aidev, platform_root, read_platform_text,
    report,
)

SHARED_EXPECTED = {"login", "sigt-reissue", "health", "log"}
OPERATOR_PIN_22 = {"login", "init-repository", "init-task", "freeze", "refreeze", "verify",
                   "reject", "close", "void", "adjudicate", "sync", "veto", "inbox",
                   "user-create", "user-disable", "user-reset-password", "user-list",
                   "sigt-reissue", "doc-get", "doc-put", "health", "log"}
OPERATOR_PIN_23 = OPERATOR_PIN_22 | {"requirement-closeout"}
AGENT_PIN = {"login", "handoff-inspect", "claim", "submit", "block", "enhancement", "status",
             "collab-send", "collab-answer", "sigt-reissue", "health", "log"}


def main():
    started = time.monotonic()
    case = "case-cli-shared-verbs"
    failures = []
    root = Path(tempfile.mkdtemp(prefix="t32-shared-verbs-"))
    try:
        aidev = load_aidev()
        import aidev.distribution  # noqa: F401
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"夹具 load_aidev 失败：{error!r}", started, case)

    # 静态锚：SHARED_VERBS 声明与合并注册 helper（基线缺席 → 真红）。
    cli_source = read_platform_text("signet_client/cli.py")
    if not bool("SHARED_VERBS" in cli_source):
        failures.append("SHARED_VERBS 声明缺席（cli.py 未抽公共动词表）")
    if not bool("_register_shared_verbs" in cli_source):
        failures.append("合并注册 helper（_register_shared_verbs）缺席")

    # 探针 a：双 CLI 动词集。
    try:
        operator_verbs = cli_verbs("operator")
        agent_verbs = cli_verbs("agent")
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"夹具 CLI --help 提取失败：{error!r}", started, case)
    for verb in SHARED_EXPECTED:
        if not bool(verb in operator_verbs):
            failures.append(f"operator CLI 共享动词缺席：{verb}")
        if not bool(verb in agent_verbs):
            failures.append(f"agent CLI 共享动词缺席：{verb}")
    if not bool(len(operator_verbs) == len(OPERATOR_PIN_22) or len(operator_verbs) == len(OPERATOR_PIN_23)):
        failures.append(f"operator 动词数异常：{len(operator_verbs)}（期望 22 或 23）")
    if not bool(len(agent_verbs) == len(AGENT_PIN)):
        failures.append(f"agent 动词数异常：{len(agent_verbs)}（期望 12）")
    if not bool(operator_verbs in (OPERATOR_PIN_22, OPERATOR_PIN_23)):
        failures.append(f"operator 动词集与钉值不符：{sorted(operator_verbs)}")
    if not bool(agent_verbs == AGENT_PIN):
        failures.append(f"agent 动词集与钉值不符：{sorted(agent_verbs)}")

    # 探针 b：sigt-reissue 双 CLI 硬拒 --actor。
    for role in ("aidev-operator.py", "aidev-agent.py"):
        rc, _out, err = cli_run([role, "sigt-reissue", "--task-id", "task-x", "--actor", "mallory"])
        if not bool(rc == 2 and "unrecognized arguments" in err):
            failures.append(f"{role} sigt-reissue 应硬拒 --actor（exit 2），实际 rc={rc} err={err[-120:]}")
        rc, _out, err = cli_run([role, "sigt-reissue", "--actor", "mallory"])
        if not bool(rc == 2):
            failures.append(f"{role} sigt-reissue 缺 --task-id 应 exit 2，实际 rc={rc}")

    # 探针 d：真 zip 构建 → 解压 → import → 双角色 parser 动词面一致。
    try:
        package = aidev.distribution.build_client_package(str(platform_root()))
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"夹具 zip 构建失败：{error!r}", started, case)
    if not bool(package.get("content")):
        return fixture_fail("夹具 zip 构建返回空内容", started, case)
    unpack = root / "unpacked"
    unpack.mkdir()
    try:
        with zipfile.ZipFile(__import__("io").BytesIO(package["content"])) as archive:
            archive.extractall(unpack)
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"夹具 zip 解压失败：{error!r}", started, case)
    manifest = json.loads((unpack / "manifest.json").read_text(encoding="utf-8"))
    cli_member = next((item for item in manifest.get("files", [])
                       if item.get("path") == "signet_client/cli.py"), None)
    if not bool(cli_member):
        failures.append("zip manifest 缺 signet_client/cli.py 成员")
    probe = root / "zip_probe.py"
    probe.write_text(
        "import sys\n"
        "sys.path.insert(0, sys.argv[1])\n"
        "import json\n"
        "from signet_client.cli import parser_for\n"
        "out = {}\n"
        "for role in ('operator', 'agent'):\n"
        "    parser = parser_for(role)\n"
        "    out[role] = sorted(parser._subparsers._group_actions[0].choices.keys())\n"
        "print(json.dumps(out))\n",
        encoding="utf-8")
    result = subprocess.run(
        [sys.executable, str(probe), str(unpack)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=60, check=False)
    if result.returncode != 0:
        failures.append(f"zip 内 signet_client.cli import/parser_for 失败：{result.stderr[-200:]}")
    else:
        try:
            zipped_sets = json.loads(result.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            failures.append(f"zip 探针输出不可解析：{result.stdout[-200:]}")
            zipped_sets = None
        if zipped_sets:
            if not bool(sorted(zipped_sets.get("operator", [])) == sorted(operator_verbs)):
                failures.append("zip 内 operator 动词集与平台仓直跑不一致")
            if not bool(sorted(zipped_sets.get("agent", [])) == sorted(agent_verbs)):
                failures.append("zip 内 agent 动词集与平台仓直跑不一致")
    for entry in ("aidev-agent.py", "aidev-operator.py", "signet_client/cli.py"):
        if not bool((unpack / entry).is_file()):
            failures.append(f"zip 解压成员缺席：{entry}")

    return report(not failures, failures, started, case=case)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:  # noqa: BLE001
        print(json.dumps({"ok": False, "failures": [f"意外异常：{error!r}"], "stage": "fixture"},
                         ensure_ascii=False))
        sys.exit(1)
