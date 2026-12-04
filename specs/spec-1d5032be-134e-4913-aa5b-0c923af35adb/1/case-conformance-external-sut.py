# -*- coding: utf-8 -*-
"""case-conformance-external-sut：外部 SUT conformance（REQ-14①，AC-01 红→绿主案）。

目标形态：契约 interfaces 携 surface={"kind":"asgi","app":"fake_sut:build_app",
"credentials":"fake_sut:probe_credentials"}，被测 worktree 为外部项目（无 aidev 包，
F-12 现场形态），run_conformance_locally 经 importlib 自 worktree 装载假 ASGI 工厂与
假凭据钩子完成逐项 diff 并全绿——证明 bootstrap 零 signet 特化 + PYTHONPATH bundle 根
兜底（子进程 import aidev.conformance 引擎只能靠 bundle 根，worktree 里没有）。

探针：
① 外部 SUT asgi surface 探测全绿（红态根因：bootstrap 硬编码 aidev 本体 →
   ModuleNotFoundError / verify.conformance_failed）；
② CONFORMANCE_BOOTSTRAP 源零 signet 特化字面量（不得含 "from aidev import authn" /
   "create_app(" / "mint_sigt" 硬编码逻辑——signet 缺省走数据态 legacy surface 常量，
   不走代码分支）；
③ 凭据钩子真被调用（钩子返回的 user_token 决定 EP-02 user_token 族 200，
   未装载钩子则占位值探得 401 → auth_mismatch 红）。
"""
import json
import sys
import tempfile
from pathlib import Path

from t39_probe import (
    ME_ENDPOINT,
    PING_ENDPOINT,
    contract_with_interfaces,
    interfaces_document,
    make_external_worktree,
    run_conformance,
    settle,
)

ASGI_SURFACE = {"kind": "asgi", "app": "fake_sut:build_app", "credentials": "fake_sut:probe_credentials"}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t39-external-") as temporary:
        from t39_probe import isolate_home
        isolate_home(temporary)
        worktree = make_external_worktree(temporary)

        # 探针①③：asgi surface 全程探测（EP-01 全族 200 + EP-02 凭据钩子注入面）
        interfaces = interfaces_document([PING_ENDPOINT, ME_ENDPOINT], surface=ASGI_SURFACE)
        contract = contract_with_interfaces(interfaces)
        error, unexpected = run_conformance(contract, "task-t39-probe", worktree,
                                            Path(temporary) / "run1")
        if unexpected is not None:
            failures.append(f"外部 SUT asgi surface 探测抛非预期异常 {type(unexpected).__name__}: {unexpected}")
        elif error is not None:
            failures.append(
                f"外部 SUT asgi surface 探测应全绿，实际 {error.code}: "
                f"{str(error.message)[:200]}（红态根因=bootstrap 耦合 aidev 本体 / 无 surface 装载通道）")

        # 探针②：bootstrap 源零 signet 特化字面量
        from signet_client import local_verify
        source = local_verify.CONFORMANCE_BOOTSTRAP
        for banned in ("from aidev import authn", "aidev.web", "create_app(", "mint_sigt"):
            if banned in source:
                failures.append(f"CONFORMANCE_BOOTSTRAP 仍含 signet 特化字面量 {banned!r}（零特判裁定违例）")
    settle(failures)


if __name__ == "__main__":
    main()
