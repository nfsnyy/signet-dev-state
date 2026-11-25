"""T21 公共夹具：项目与客户端模块化的结构护栏钉名清单（基线 commit b521de1 实机提取）。"""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

BASELINE_COMMIT = "b521de18a725e62a3a5e93c68de881ee08c0dd05"

# 重构 diff 允许范围（REQ-3 目标领域）：projects 与 signet_client 两个兼容面及其
# 包化子模块；其余一律零变更（含三个入口脚本、tests/、aidev/web/**、aidev/service*）。
ALLOWED_FILES = ("aidev/projects.py", "signet_client.py")
ALLOWED_PREFIXES = ("aidev/projects/", "signet_client/")

# 入口脚本（CLI 薄壳）钉名：本任务零变更，且必须保持可执行薄壳形态。
ENTRY_SCRIPTS = ("aidev-agent.py", "aidev-operator.py", "aidev-admin.py")

# CLI 动词面钉名（基线 --help 实机提取；拆分后动词集合不得增删）。
AGENT_VERBS = {
    "login", "handoff-inspect", "claim", "submit", "block", "enhancement",
    "status", "collab-send", "collab-answer", "health", "log",
}
OPERATOR_VERBS = {
    "login", "init-repository", "init-task", "freeze", "refreeze", "verify",
    "reject", "close", "ship", "void", "adjudicate", "sync", "veto", "inbox",
    "health", "log",
}
ADMIN_VERBS = {"create-user", "disable-user", "reset-password", "list-users"}

# aidev.projects 公开函数签名钉名（基线 inspect 实机提取，46 个公开函数 +
# 2 个测试消费私有函数；签名兼容=行为契约入口兼容）。
PROJECTS_PUBLIC_SIGNATURES = {
    "apply_credential_to_clone": "(clone, project_record, repo_kind='state')",
    "askpass_dir": "()",
    "askpass_path": "(project_id, repo_kind)",
    "builtin_record": "(bound_repository)",
    "clone_dir": "(project_id)",
    "clones_root": "()",
    "credential_required_for": "(url)",
    "credentials_path": "()",
    "data_dir": "()",
    "ensure_builtin": "(bound_repository)",
    "ensure_clone": "(project_record)",
    "fetch_integrate": "(clone, for_write=False)",
    "get_git_credential": "(project_id, repo_kind)",
    "get_project": "(project_id)",
    "git_auth_env": "(project_id=None, repo_kind='state')",
    "git_credential_metadata": "(project_id)",
    "is_path_form_repo": "(value)",
    "is_platform_derived": "(value, platform_repo, bound_repository, builtin_project_id)",
    "is_url_form": "(value)",
    "list_projects": "()",
    "load_credentials": "()",
    "load_registry": "()",
    "looks_like_ssh_private_key": "(secret)",
    "normalize_path_value": "(value)",
    "project_credentials_view": "(project_id)",
    "project_id_for_repository": "(repository)",
    "put_project": "(record)",
    "read_project_marker": "(repository)",
    "refresh_askpass_scripts": "(project_id)",
    "register_project": "(name, state_repo, code_repo, credentials, actor, platform_repo, bound_repository, builtin_project_id)",
    "registry_path": "()",
    "remote_auth_args": "()",
    "remove_askpass_script": "(project_id, repo_kind)",
    "remove_git_credential": "(project_id, repo_kind)",
    "save_credentials": "(document)",
    "save_registry": "(registry)",
    "search_task_repo": "(task_id, skip_repository=None)",
    "skeleton_tree": "(record, actor='signet-platform')",
    "update_project": "(project_id, **fields)",
    "upsert_git_credential": "(project_id, repo_kind, method, secret=None)",
    "url_scheme": "(value)",
    "validate_credential": "(method, secret)",
    "validate_repo_url": "(value, kind, platform_repo, bound_repository, builtin_project_id)",
    "validate_supplied_credentials": "(credentials)",
    "write_askpass_script": "(project_id, repo_kind, secret)",
    "write_project_marker": "(repository, project_id)",
    # tests 直接消费的私有名（test_clone_maintenance / test_git_credential_hygiene 钉名）：
    "_credstate_path": "(clone)",
    "_probe_clone": "(state_repo, credential)",
}

# signet_client 公开名签名钉名（基线 inspect 实机提取，34 个，含两个异常类；
# run 与 local_git_ship 为入口脚本及 T18 冻结案直接消费的钉名）。
CLIENT_PUBLIC_SIGNATURES = {
    "ClientInputError": "(code, message, exit_code=2, details=None)",
    "ServiceUnavailable": "(base_url, reason)",
    "build_request": "(role, arguments, sigt_payload=None)",
    "client_config_path": "()",
    "contract_assets": "(contract_path)",
    "decode_json": "(raw)",
    "dispatch_request": "(role, arguments, sigt, sigt_payload)",
    "emit_error": "(code, message, details, exit_code)",
    "emit_unreachable": "(error)",
    "encode_multipart": "(fields, files)",
    "handoff_claim": "(arguments)",
    "inspect_handoff": "(token)",
    "land_after_success": "(role, arguments, payload, base_url, token)",
    "land_handoff_workspace": "(workspace, token, package)",
    "land_projection": "(workspace, package, token=None, repo=None)",
    "local_git_ship": "(task_id)",
    "parser_for": "(role)",
    "perform": "(method, url, fields=None, files=None, role=None, token=None, sigt=None, raw=False)",
    "present": "(fields)",
    "pull_package": "(base_url, task_id, token=None, sigt=None, repo=None)",
    "read_server_secret": "()",
    "read_upload": "(path, missing_code, missing_exit=2)",
    "resolve_base_url": "()",
    "resolve_cli_user": "()",
    "resolve_task_id": "(workspace)",
    "resolve_token": "()",
    "run": "(role, argv=None)",
    "run_local_ship": "(arguments)",
    "server_secret_candidates": "()",
    "store_client_config": "(base_url, token, user=None)",
    "timeout_seconds": "()",
    "user_home": "()",
    "verify_sigt_local": "(token)",
    "workspace_handoff_token": "(workspace)",
}


def platform_root():
    return Path(os.environ["SIGNET_PLATFORM_REPO"])


def entry_scripts_dir():
    """三个入口脚本所在目录 = 平台仓工作副本根（signet_client 兼容面同目录）。"""
    return platform_root()


def load_aidev():
    """按净室约定从 SIGNET_PLATFORM_REPO 注入并返回 aidev 包。"""
    root = str(platform_root())
    if root not in sys.path:
        sys.path.insert(0, root)
    import aidev
    return aidev


def load_client():
    """按净室约定从 SIGNET_PLATFORM_REPO 注入并返回 signet_client 兼容面。"""
    root = str(platform_root())
    if root not in sys.path:
        sys.path.insert(0, root)
    import signet_client
    return signet_client


def git_lines(arguments, cwd=None, timeout=60):
    return subprocess.run(
        ["git"] + arguments, cwd=cwd, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=timeout)


def report(ok_value, failures, started):
    payload = {"ok": bool(ok_value and not failures), "failures": failures,
               "elapsed_seconds": round(time.monotonic() - started, 1)}
    print(json.dumps(payload, ensure_ascii=False))
    return 0 if payload["ok"] else 1
