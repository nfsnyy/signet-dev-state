"""AC-04（must-not 守护，基线与修后均须绿）：注册/凭据/骨架既有行为与计数钉零回退。

守护面：
① 计数钉零回退：tests/test_skill.py=10、tests/test_operator_skill.py=13 方法计数、
   快速层 collect=34、双 CLI 动词集 operator 23/agent 12 逐名一致、sigt-reissue
   双 CLI 硬拒 --actor（exit 2）——本案零增删动词/测试方法（T34 钉值沿用，
   freeze 前复测，裁决项-7）。
② askpass 模板与凭据卫生面零回退（AC-19 族）：ASKPASS_TEMPLATE 四锚（shebang/
   case 分派/Username/Password）、_shquote POSIX 单引号转义、git_auth_env 三件套
   （GIT_TERMINAL_PROMPT=0/GCM_INTERACTIVE=never/GCM_MODAL_PROMPT=false）、
   remote_auth_args 清空 helper、server-secret 显式 0600 不被「顺手修」成 0700。
③ 注册校验序零回退（#90 修复不得扰动既有门序）：name 必填 → state/code 必填 →
   回退禁 → 形态 → 嵌凭据拒 → 凭据供给（project.credential_required 先于可达性）——
   in-proc 逐门触发（零 git 副作用面）。
④ 骨架文件集零回退：SKELETON_FILES 六件/SKELETON_DIRS 四目录钉值、
   GETTING_STARTED_BODY/HINTS_TEMPLATE 内容锚——#90 skip-if-exists 改写不得
   增减骨架面。
"""
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t35_common import (  # noqa: E402
    SKELETON_FILES_PIN, assert_tokens, cli_run, cli_verbs, fixture_fail,
    load_module, method_count, platform_root, read_platform_text, report,
)

OPERATOR_PIN = {"login", "init-repository", "init-task", "freeze", "refreeze", "verify",
                "reject", "close", "void", "adjudicate", "sync", "veto", "inbox",
                "user-create", "user-disable", "user-reset-password", "user-list",
                "sigt-reissue", "doc-get", "doc-put", "health", "log", "requirement-closeout"}
AGENT_PIN = {"login", "handoff-inspect", "claim", "submit", "block", "enhancement", "status",
             "collab-send", "collab-answer", "sigt-reissue", "health", "log"}


def main():
    started = time.monotonic()
    case = "case-regression-guard"
    failures = []

    # ① 计数钉 + CLI 动词面。
    try:
        if not bool(method_count("tests/test_skill.py") == 10):
            failures.append(f"tests/test_skill.py 方法计数非 10：{method_count('tests/test_skill.py')}")
        if not bool(method_count("tests/test_operator_skill.py") == 13):
            failures.append(f"tests/test_operator_skill.py 方法计数非 13：{method_count('tests/test_operator_skill.py')}")
        result = subprocess.run(
            [sys.executable, "-m", "tests.run", "quick", "--collect-only"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=120, check=False, cwd=str(platform_root()))
        last_line = ""
        for line in (result.stdout or "").splitlines():
            if line.strip():
                last_line = line.strip()
        document = json.loads(last_line)
        if not bool(result.returncode == 0 and document.get("ok") is True and document.get("count") == 34):
            failures.append(f"快速层 collect 钉非 34：rc={result.returncode} {last_line}")
        operator_verbs = cli_verbs("operator")
        agent_verbs = cli_verbs("agent")
        if not bool(operator_verbs == OPERATOR_PIN):
            failures.append(f"operator 动词集与 23 钉不符：{sorted(operator_verbs)}")
        if not bool(agent_verbs == AGENT_PIN):
            failures.append(f"agent 动词集与 12 钉不符：{sorted(agent_verbs)}")
        for role in ("aidev-operator.py", "aidev-agent.py"):
            rc, _out, err = cli_run([role, "sigt-reissue", "--task-id", "task-x", "--actor", "mallory"])
            if not bool(rc == 2 and "unrecognized arguments" in err):
                failures.append(f"{role} sigt-reissue 应硬拒 --actor（exit 2），实际 rc={rc}")
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"① 计数钉/动词面探针失败：{error!r}", started, case)

    # ② askpass 模板与凭据卫生面零回退。
    try:
        credentials = load_module("aidev.projects.credentials")
        template = credentials.ASKPASS_TEMPLATE
        assert_tokens(template, ["#!/bin/sh", 'case "$1" in', "*Username*)", "*Password*)"], [],
                      "② ASKPASS_TEMPLATE", failures)
        if not bool(credentials._shquote("a'b") == "'a'\\''b'"):
            failures.append(f"② _shquote 转义回退：{credentials._shquote(chr(97) + chr(39) + chr(98))!r}")
        env = credentials.git_auth_env()
        for key, value in (("GIT_TERMINAL_PROMPT", "0"), ("GCM_INTERACTIVE", "never"),
                           ("GCM_MODAL_PROMPT", "false")):
            if not bool(env.get(key) == value):
                failures.append(f"② git_auth_env {key} 应={value!r}：{env.get(key)!r}")
        if not bool(credentials.remote_auth_args() == ["-c", "credential.helper="]):
            failures.append(f"② remote_auth_args 回退：{credentials.remote_auth_args()!r}")
        authn_text = read_platform_text("aidev/authn.py")
        assert_tokens(authn_text, ["os.chmod(path, 0o600)"], [], "② server-secret 0600 守护", failures)
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"② 凭据卫生面探针失败：{error!r}", started, case)

    # ③ 注册校验序零回退（in-proc，零 git 副作用）。
    try:
        projects = load_module("aidev.projects")

        def expect_code(label, expected, **kwargs):
            try:
                projects.register_project(**kwargs)
            except Exception as error:  # noqa: BLE001
                if getattr(error, "code", None) != expected:
                    failures.append(f"③ {label} 错误码非 {expected}：{getattr(error, 'code', None)!r}")
                return
            failures.append(f"③ {label} 应拒未拒（{expected}）")

        base = {"name": "guard", "state_repo": "https://git.example.invalid/s.git",
                "code_repo": "https://git.example.invalid/c.git", "credentials": None,
                "actor": "owner-guard", "platform_repo": str(platform_root()),
                "bound_repository": None, "bound_project_id": None}
        expect_code("name 必填", "project.name_required", **{**base, "name": "  "})
        expect_code("state_repo 必填", "project.state_repo_required", **{**base, "state_repo": ""})
        expect_code("code_repo 必填", "project.code_repo_required", **{**base, "code_repo": " "})
        expect_code("嵌凭据拒", "project.repo_url_with_credentials",
                    **{**base, "state_repo": "https://user:pass@git.example.invalid/s.git"})
        expect_code("凭据供给先于可达性", "project.credential_required", **base)
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"③ 校验序探针失败：{error!r}", started, case)

    # ④ 骨架文件集零回退。
    try:
        bootstrap = load_module("aidev.projects.bootstrap")
        if not bool(tuple(bootstrap.SKELETON_FILES) == SKELETON_FILES_PIN):
            failures.append(f"④ SKELETON_FILES 非六件钉值：{bootstrap.SKELETON_FILES!r}")
        if not bool(tuple(bootstrap.SKELETON_DIRS) == ("requirements", "events", "specs", "tasks")):
            failures.append(f"④ SKELETON_DIRS 回退：{bootstrap.SKELETON_DIRS!r}")
        assert_tokens(bootstrap.GETTING_STARTED_BODY, ["入门引导", "判据条目"], [],
                      "④ GETTING_STARTED_BODY", failures)
        assert_tokens(bootstrap.HINTS_TEMPLATE, ["如何反哺", "/api/norms"], [],
                      "④ HINTS_TEMPLATE", failures)
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"④ 骨架面探针失败：{error!r}", started, case)

    return report(not failures, failures, started, case=case)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:  # noqa: BLE001
        print(json.dumps({"ok": False, "failures": [f"意外异常：{error!r}"], "stage": "fixture"},
                         ensure_ascii=False))
        sys.exit(1)
