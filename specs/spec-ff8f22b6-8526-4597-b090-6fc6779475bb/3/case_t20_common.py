"""T20 公共夹具：结构护栏与冒烟案的钉名清单（基线 commit 7360df10 实机提取）。"""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

BASELINE_COMMIT = "7360df10bd75ad08efc02ca0b63a6964985fcca8"

# 基线路由全集：(method, path) 恰 73 对，含 FastAPI 默认文档路由；
# 模块化后路由注册不得增删改任何一对。
ROUTE_MANIFEST = [
    ('GET', '/'),
    ('GET', '/api/health'),
    ('GET', '/api/inbox'),
    ('GET', '/api/norms/{name:path}'),
    ('GET', '/api/pats'),
    ('GET', '/api/project'),
    ('GET', '/api/projects'),
    ('GET', '/api/projects/{project_id}'),
    ('GET', '/api/projects/{project_id}/credentials'),
    ('GET', '/api/requirements'),
    ('GET', '/api/requirements/{requirement_id}'),
    ('GET', '/api/skill'),
    ('GET', '/api/tasks'),
    ('GET', '/api/tasks/{task_id}'),
    ('GET', '/api/tasks/{task_id}/assets/{name:path}'),
    ('GET', '/api/tasks/{task_id}/events'),
    ('GET', '/api/tasks/{task_id}/evidence/{name:path}'),
    ('GET', '/api/tasks/{task_id}/package'),
    ('GET', '/api/tasks/{task_id}/status'),
    ('GET', '/docs'),
    ('GET', '/docs/oauth2-redirect'),
    ('GET', '/guide'),
    ('GET', '/login'),
    ('GET', '/openapi.json'),
    ('GET', '/projects'),
    ('GET', '/projects/{project_id}'),
    ('GET', '/redoc'),
    ('GET', '/requirements'),
    ('GET', '/requirements/{requirement_id}'),
    ('GET', '/settings'),
    ('GET', '/tasks'),
    ('GET', '/tasks/new'),
    ('GET', '/tasks/{task_id}'),
    ('POST', '/api/collaborations/{message_id}/answers'),
    ('POST', '/api/login'),
    ('POST', '/api/pats'),
    ('POST', '/api/pats/{pat_id}/revoke'),
    ('POST', '/api/projects'),
    ('POST', '/api/projects/{project_id}/configure'),
    ('POST', '/api/projects/{project_id}/credentials/remove'),
    ('POST', '/api/projects/{project_id}/disable'),
    ('POST', '/api/projects/{project_id}/enable'),
    ('POST', '/api/repositories'),
    ('POST', '/api/requirements'),
    ('POST', '/api/requirements/{requirement_id}'),
    ('POST', '/api/requirements/{requirement_id}/backlog-merge'),
    ('POST', '/api/requirements/{requirement_id}/closeout'),
    ('POST', '/api/requirements/{requirement_id}/confirm'),
    ('POST', '/api/requirements/{requirement_id}/submission'),
    ('POST', '/api/sync'),
    ('POST', '/api/tasks'),
    ('POST', '/api/tasks/{task_id}/adjudication'),
    ('POST', '/api/tasks/{task_id}/blocks'),
    ('POST', '/api/tasks/{task_id}/claims'),
    ('POST', '/api/tasks/{task_id}/close'),
    ('POST', '/api/tasks/{task_id}/collaborations'),
    ('POST', '/api/tasks/{task_id}/enhancements'),
    ('POST', '/api/tasks/{task_id}/freeze'),
    ('POST', '/api/tasks/{task_id}/refreeze'),
    ('POST', '/api/tasks/{task_id}/reject'),
    ('POST', '/api/tasks/{task_id}/ship'),
    ('POST', '/api/tasks/{task_id}/submission'),
    ('POST', '/api/tasks/{task_id}/verify'),
    ('POST', '/api/tasks/{task_id}/void'),
    ('POST', '/api/vetoes'),
    ('POST', '/login'),
    ('POST', '/projects'),
    ('POST', '/projects/{project_id}/configure'),
    ('POST', '/projects/{project_id}/disable'),
    ('POST', '/projects/{project_id}/enable'),
    ('POST', '/projects/{project_id}/switch'),
    ('POST', '/settings/pats'),
    ('POST', '/tasks'),
]

# aidev.service 公开函数全集（55 个，签名保持兼容，逐一钉名）：
SERVICE_PUBLIC_SIGNATURES = {
    'authoritative_evidence_limits': '(repository, metadata)',
    'block': '(workspace, actor, on_behalf_of, reason, evidence_files)',
    'block_authoritative': '(repository, task_id, actor, reason, evidence)',
    'build_task_package': '(repository, metadata, body)',
    'claim': '(workspace, actor, on_behalf_of)',
    'claim_authoritative': '(repository, task_id, actor)',
    'claim_with_sigt': '(repository, task_id, actor, on_behalf_of=None, sigt_repo=None)',
    'closeout_requirement': '(repository, requirement_id, actor)',
    'collect_expired_leases': '(repository, changed_tasks, new_events)',
    'confirm_requirement': '(repository, requirement_id, entries, actor)',
    'create_requirement': '(repository, requirement_id, title, body, entries, actor, on_behalf_of, source=None)',
    'create_trace_review_task': '(repository, source_metadata, changed_tasks, events)',
    'enhancement': '(workspace, actor, on_behalf_of, title, details)',
    'evidence_basenames': '(evidence_items)',
    'evidence_manifest': '(evidence_files, limits=None)',
    'init_repository': '(repository, actor, name=None, owner=None)',
    'init_task': '(repository, workspace, title, requirement, owner, actor, req_items=None, validate_req_items=True)',
    'last_claim_delegate': '(repository, task_id)',
    'load_evidence_limits': '(environment)',
    'materialize_submit_evidence': '(repository, task_id, evidence_items)',
    'materialize_submit_evidence_bytes': '(repository, task_id, evidence_items, bytes_by_name)',
    'merge_backlog_item': '(repository, requirement_id, backlog_task_id, entry_id, actor)',
    'normalize_req_items': '(req_items)',
    'project_metadata': '(repository)',
    'propagate_pin_invalidation': '(repository, pin, actor, reason, source_task_id, changed_tasks, events, extra_paths, supersedes=None, veto_id=None)',
    'read_report': '(path)',
    'read_requirement': '(repository, requirement_id)',
    'record_pat_event': '(repository, event_type, actor, payload)',
    'requirement_body': '(repository, requirement_id)',
    'requirement_entries': '(body)',
    'requirement_file_path': '(repository, requirement_id)',
    'resolve_spec_asset': '(repository, metadata, name)',
    'resolve_task_evidence': '(repository, task_id, name)',
    'sigt_repo_field': '(repository)',
    'spec_asset_manifest': '(repository, metadata)',
    'spec_version_directory': '(repository, metadata)',
    'stamp_events': '(repository, events)',
    'status': '(workspace)',
    'submit': '(workspace, actor, on_behalf_of, report_file, evidence_files)',
    'submit_authoritative': '(repository, task_id, actor, report_file, evidence_files, on_behalf_of=None)',
    'submit_requirement': '(repository, requirement_id, actor, on_behalf_of)',
    'synchronize': '(repository, workspaces, actor, push=False)',
    'synchronize_uploaded': '(repository, proposals, evidence_lookup, actor, push=False, workspace_paths=None)',
    'task_inbox': '(repository, task_id)',
    'task_log': '(repository, task_id)',
    'task_materials': '(repository, metadata)',
    'unique_evidence_name': '(name, taken)',
    'update_requirement': '(repository, requirement_id, body, entries, actor, on_behalf_of, source=None)',
    'validate_active_lease': '(metadata, actor, operation)',
    'validate_req_items_against_requirement': '(repository, requirement, req_items)',
    'validate_requirement_derive': '(repository, requirement_id)',
    'validate_uploaded_proposals': '(proposals)',
    'validate_workspace_pin': '(workspace, metadata)',
    'verify_frozen_integrity': "(repository, metadata, actor, entrypoint='operator')",
    'workspace_evidence_limits': '(workspace)',
}


def platform_root():
    return Path(os.environ["SIGNET_PLATFORM_REPO"])


def load_aidev():
    """按净室约定从 SIGNET_PLATFORM_REPO 注入并返回 aidev 包。"""
    root = str(platform_root())
    if root not in sys.path:
        sys.path.insert(0, root)
    import aidev
    return aidev


def git_lines(arguments, cwd=None, timeout=60):
    return subprocess.run(
        ["git"] + arguments, cwd=cwd, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=timeout)


def report(ok_value, failures, started):
    payload = {"ok": bool(ok_value and not failures), "failures": failures,
               "elapsed_seconds": round(time.monotonic() - started, 1)}
    print(json.dumps(payload, ensure_ascii=False))
    return 0 if payload["ok"] else 1
