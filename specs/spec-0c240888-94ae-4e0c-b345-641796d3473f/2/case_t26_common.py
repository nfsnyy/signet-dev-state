"""T26 公共夹具：平台仓定位、净室子进程、tests/ 分层静态勘察、JSON 结算。

起草纪律（对应验收卡 verify_notes）：
- 平台仓一律从环境变量 SIGNET_PLATFORM_REPO 定位（禁止硬编码绝对路径）。
- 本案无服务端编排：不起被测服务、不写状态仓、不建账号；探针=静态 walks +
  子进程跑 tests 分层入口，数据全部只读平台仓与临时目录。
- 终态 verdict 必须区分 stage（#53 假绿教训）：fixture 前置失败（环境变量缺失、
  子进程超时、意外异常）一律 {"ok": false, "stage": "fixture"}；被测能力缺失/不符
  为 {"ok": false, "stage": "assert"}；{"ok": true} 只允许 stage="assert" 全过。
"""

import json
import os
import subprocess
import sys
import time
from pathlib import Path


# 归类钉扎清单（75 案逐文件；口径见 acceptance-card AC-01）：
# 集成层 = 直接或间接起被测平台服务（helpers.start_service 起的 uvicorn 实例、
# TestClient(create_app(...)) 应用实例），或经 CLI 子进程以 SIGNET_BASE_URL 打服务；
# 快速层 = 不触被测服务（直调 aidev 模块、纯文档断言、git 子进程、本地替身 HTTP）。
QUICK_FILES = {
    "test_clone_maintenance.py": 4,
    "test_git_credential_hygiene.py": 7,
    "test_operator_skill.py": 13,
    "test_skill.py": 10,
}

INTEGRATION_FILES = {
    "test_collaboration.py": 4,
    "test_core_workflow.py": 2,
    "test_evidence_project_routing.py": 5,
    "test_execution.py": 3,
    "test_freeze_submit_gates.py": 3,
    "test_global_task_location_boundary.py": 6,
    "test_init_repository.py": 3,
    "test_lifecycle.py": 2,
    "test_project.py": 2,
    "test_refreeze.py": 4,
    "test_sync_conflicts.py": 2,
    "test_verify_async_wiring.py": 1,
    "test_veto.py": 4,
}

QUICK_COUNT = sum(QUICK_FILES.values())          # 34
INTEGRATION_COUNT = sum(INTEGRATION_FILES.values())  # 41
TOTAL_COUNT = QUICK_COUNT + INTEGRATION_COUNT    # 75

# 集成层触碰被测服务的源码信号（quick 层文件不得出现；helpers.py 不参与分层）。
SERVICE_SIGNALS = (
    "start_service",
    "TestClient",
    "create_app",
    "self.agent(",
    "self.operator(",
    "run_json(",
)

# 冻结件钉名的 tests 模块导入路径（分目录迁移即红，AC-03 护栏）。
PINNED_MODULE_PATHS = (
    "tests.test_operator_skill",
    "tests.test_skill",
    "tests.test_freeze_submit_gates",
)

LAYER_VALUES = ("quick", "integration")

# tests.run 入口钉形（AC-02）：python -m tests.run <layer> [--collect-only]，
# 末行 JSON 结算 {"ok","layer","count"}。
RUN_ENTRY_MODULE = "tests.run"
QUICK_BUDGET_SECONDS = 300  # 快速层分钟级：验收机墙钟 ≤5 分钟（基线实测 102s 含 1 红）


def platform_root():
    return Path(os.environ["SIGNET_PLATFORM_REPO"])


def tests_dir():
    return platform_root() / "tests"


def report(ok_value, failures, started, stage="assert", extra=None):
    payload = {
        "ok": bool(ok_value and not failures),
        "stage": stage,
        "failures": failures,
        "elapsed_seconds": round(time.monotonic() - started, 1),
    }
    if extra:
        payload.update(extra)
    print(json.dumps(payload, ensure_ascii=False))
    return 0 if payload["ok"] else 1


def fixture_fail(started, message):
    return report(False, [message], started, stage="fixture")


def clean_env():
    """净室环境：仅 allowed_env 白名单 + PYTHONUTF8。"""
    keep = (
        "PATH", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR",
        "USERPROFILE", "HOMEDRIVE", "HOMEPATH", "TEMP", "TMP",
    )
    env = {name: os.environ[name] for name in keep if name in os.environ}
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["SIGNET_PLATFORM_REPO"] = str(platform_root())
    return env


def run_probe(arguments, timeout, cwd=None):
    """净室子进程探针；返回 (rc, stdout+stderr 文本)。抛 TimeoutExpired 由调用方
    转 fixture fail（#53：fixture 失败不得呈现 ok:true）。"""
    completed = subprocess.run(
        [sys.executable, *arguments],
        cwd=str(cwd or platform_root()),
        env=clean_env(),
        capture_output=True,
        timeout=timeout,
    )
    text = (completed.stdout or b"").decode("utf-8", "replace") + "\n" + (
        completed.stderr or b"").decode("utf-8", "replace")
    return completed.returncode, text


def last_json_line(text):
    for line in reversed(text.strip().splitlines()):
        stripped = line.strip()
        if stripped.startswith("{") and stripped.endswith("}"):
            try:
                return json.loads(stripped)
            except ValueError:
                continue
    return None
