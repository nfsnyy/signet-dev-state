# -*- coding: utf-8 -*-
"""case-conformance-signet-guard：signet 本体零回退 + 显式声明新范式 + 计数钉（AC-02）。

探针：
① 守护面（现行即绿）：无 surface 键旧契约走缺省分支——被测=SIGNET_PLATFORM_REPO
   工作副本（signet 本体），GET /api/health 全族 200 探测全绿；实现轮重构后此面
   行为不得回退（缺省=数据态 legacy surface 常量，§15 #105 退役口径注释在场）；
② 红→绿：signet 新契约同范式显式声明 {"kind":"asgi","app":"aidev.web.app:create_app",
   "credentials":"aidev.conformance:signet_probe_credentials"} 探测全绿——
   aidev.conformance.signet_probe_credentials 公开钩子（打包 create_session/mint_sigt）
   现缺席，红；
③ 红→绿：#105 退役口径注释在场（local_verify 源含 "#105" 退役标注）；
④ 红→绿：计数钉随动——快速层 collect=38（现值 34，实现轮四案入 tests/ quick 层后
   钉更新；本探针即计数钉载体，与 T37 AC-08 计数钉同构）。
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from t39_probe import (
    PLATFORM,
    contract_with_interfaces,
    interfaces_document,
    isolate_home,
    run_conformance,
    settle,
)

HEALTH_ENDPOINT = {
    "id": "EP-01",
    "method": "GET",
    "path": "/api/health",
    "auth": {"anonymous": 200, "user_token": 200, "sigt": 200, "session_cookie": 200},
    "responses": {
        "success": {"type": "object", "required": ["status"], "properties": {"status": {"const": "ok"}}},
        "rejection": {"type": "object", "required": ["ok"], "properties": {"ok": {"const": False}}},
    },
}

SIGNET_EXPLICIT_SURFACE = {
    "kind": "asgi",
    "app": "aidev.web.app:create_app",
    "credentials": "aidev.conformance:signet_probe_credentials",
}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t39-guard-") as temporary:
        isolate_home(temporary)
        platform_root = Path(PLATFORM)

        # 探针①：无 surface 旧契约缺省分支守护（现行即绿，重构后不得回退）
        legacy = contract_with_interfaces(interfaces_document([HEALTH_ENDPOINT]))
        error, unexpected = run_conformance(legacy, "task-t39-guard", platform_root,
                                            Path(temporary) / "legacy")
        if unexpected is not None:
            failures.append(f"缺省分支守护面抛非预期异常 {type(unexpected).__name__}: {unexpected}")
        elif error is not None:
            failures.append(f"缺省分支守护面（无 surface 旧契约 + signet 本体）应全绿，实际 {error.code}: "
                            f"{str(error.message)[:200]}")

        # 探针②：signet 显式声明新范式（红→绿；公开凭据钩子现缺席）
        import inspect

        from aidev import conformance as _conformance
        hook = getattr(_conformance, "signet_probe_credentials", None)
        if hook is None:
            failures.append("aidev.conformance.signet_probe_credentials 公开凭据钩子缺席"
                            "（打包 create_session/mint_sigt，signet 新契约显式声明的装载目标）")
        else:
            params = list(inspect.signature(hook).parameters)
            if params[:2] != ["task_id", "repository"]:
                failures.append(f"signet_probe_credentials 签名应为 (task_id, repository)，实际 {params}")
        explicit = contract_with_interfaces(
            interfaces_document([HEALTH_ENDPOINT], surface=SIGNET_EXPLICIT_SURFACE))
        error, unexpected = run_conformance(explicit, "task-t39-guard", platform_root,
                                            Path(temporary) / "explicit")
        if unexpected is not None:
            failures.append(f"signet 显式 surface 探测抛非预期异常 {type(unexpected).__name__}: {unexpected}")
        elif error is not None:
            failures.append(f"signet 显式 surface 声明探测应全绿，实际 {error.code}: "
                            f"{str(error.message)[:200]}（红态根因=surface 装载通道/signet_probe_credentials 钩子缺席）")

        # 探针③：#105 退役口径注释在场
        source = (platform_root / "signet_client" / "local_verify.py").read_text(encoding="utf-8")
        if "#105" not in source:
            failures.append("local_verify.py 缺 §15 #105 退役口径注释（缺省分支=legacy surface 常量，"
                            "活跃契约全部显式声明之日删除）")

        # 探针④：计数钉 quick=38（现值 34，红→绿）
        completed = subprocess.run(
            [sys.executable, "-X", "utf8", "-m", "tests.run", "quick", "--collect-only"],
            cwd=PLATFORM, capture_output=True, text=True, encoding="utf-8", errors="replace",
            env={**os.environ, "PYTHONUTF8": "1"}, timeout=240, check=False)
        count = None
        for line in reversed((completed.stdout or "").strip().splitlines()):
            try:
                count = json.loads(line).get("count")
                break
            except (ValueError, AttributeError):
                continue
        if count != 38:
            failures.append(f"计数钉漂移：快速层 collect={count}，钉=38（实现轮四案入 tests/ quick 层随动）")
    settle(failures)


if __name__ == "__main__":
    main()
