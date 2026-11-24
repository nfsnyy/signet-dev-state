# -*- coding: utf-8 -*-
"""AC-09 二返直接探针：POST /api/repositories 恢复基线 resolve_repo 解析后，
端点处理路径不再触发 settle_expired_vetoes（无基线没有的 veto 结算及状态/Git 副作用）。

探针设计：
  A. 进程级 shim 记录 aidev.web.context.settle_expired_vetoes 调用次数
     （operator_repo 经模块全局引用它，端点若走 operator_repo 必被计数）；
  B. 未绑定服务（create_app()，SIGNET_STATE_REPO 清空）+ 用户令牌
     POST /api/repositories {repo: <新临时路径>} → 期望 200 且新仓真实初始化；
  C. 断言该请求期间 shim 计数为 0（无 veto 结算副作用）；
  D. 正控：直接调用 operator_repo 一次，断言 shim 计数 +1——证明 shim 生效、
     上述 0 计数不是漏接；
  E. 静态断言：repositories_endpoint 源码不含 operator_repo。
仅使用可弃置临时目录与私有 HOME，不触碰主账本/共享注册表。
"""
import inspect
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

_PRIVATE_HOME = tempfile.mkdtemp(prefix="t20-ac09r2-home-")
os.environ["USERPROFILE"] = _PRIVATE_HOME
os.environ["HOME"] = _PRIVATE_HOME
os.environ.pop("SIGNET_STATE_REPO", None)

sys.path.insert(0, r"C:/myFolder/dsh/ai-registry/辅助开发平台/iteration-1")

from aidev import authn  # noqa: E402
import aidev.web.context as web_context  # noqa: E402
from aidev.web.app import create_app  # noqa: E402
from starlette.testclient import TestClient  # noqa: E402

calls = {"count": 0}
original_settle = web_context.settle_expired_vetoes


def recording_settle(repository):
    calls["count"] += 1
    return original_settle(repository)


web_context.settle_expired_vetoes = recording_settle

temporary = tempfile.TemporaryDirectory(prefix="t20-ac09r2-")
new_repo = Path(temporary.name) / "fresh-state"
new_repo.mkdir()

app = create_app()
client = TestClient(app)
token = authn.create_session("owner-x")
bearer = {"Authorization": "Bearer " + token}

# --- B. 端点实调 ---
response = client.post("/api/repositories", json={"repo": str(new_repo), "actor": "owner-x"}, headers=bearer)
assert response.status_code == 200, f"POST /api/repositories 期望 200 实际 {response.status_code}: {response.text[:300]}"
assert (new_repo / "project.json").is_file(), "新状态仓未真实初始化（project.json 缺失）"
print(f"PROBE-B OK POST /api/repositories -> 200，新仓已初始化 project.json，返回体: {response.text[:200]}")

# --- C. 核心断言：端点路径零 veto 结算 ---
assert calls["count"] == 0, f"端点处理期间 settle_expired_vetoes 被调用 {calls['count']} 次（基线无副作用）"
print("PROBE-C OK 端点处理期间 settle_expired_vetoes 调用计数 = 0（无 veto 结算/状态/Git 副作用）")

# --- D. 正控：operator_repo 仍带结算（其它端点基线语义不动） ---
app_ctx = app.state.app_ctx
probe_repo = Path(temporary.name) / "probe-state"
probe_repo.mkdir()
subprocess.run(["git", "init", "--initial-branch=main", str(probe_repo)], check=True, capture_output=True)
subprocess.run(["git", "-C", str(probe_repo), "commit", "--allow-empty", "-m", "init"], check=True, capture_output=True)
before = calls["count"]
resolved = web_context.operator_repo(app_ctx, str(probe_repo))
assert calls["count"] == before + 1, "正控失败：operator_repo 未触发 settle_expired_vetoes，shim 可能漏接"
print(f"PROBE-D OK 正控成立：operator_repo({resolved is not None}) 触发结算 +1，shim 生效")

# --- E. 静态断言：端点源码不再引用 operator_repo ---
from aidev.web import routes_lifecycle  # noqa: E402
source = inspect.getsource(routes_lifecycle.repositories_endpoint)
assert "operator_repo" not in source, "repositories_endpoint 源码仍引用 operator_repo"
assert "resolve_repo(app_ctx, body.repo)" in source, "repositories_endpoint 未恢复 resolve_repo 解析"
print("PROBE-E OK repositories_endpoint 源码仅经 resolve_repo 解析")

print(f"ALL-PROBES-PASS settle_calls_total={calls['count']}（全部来自正控）")
