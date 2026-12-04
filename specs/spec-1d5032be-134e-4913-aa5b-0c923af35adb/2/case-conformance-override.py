# -*- coding: utf-8 -*-
"""case-conformance-override：CLI/env 覆盖通道与凭据注入（REQ-14③，AC-03 红→绿）。

目标形态（裁决 B/C 已烘焙）：
- run_conformance_locally 增 surface_override / user_token 注入面（CLI
  --conformance-surface / --conformance-user-token 的落点），env 等价
  SIGNET_CONFORMANCE_SURFACE / SIGNET_CONFORMANCE_USER_TOKEN，CLI 显式优先于 env；
- 无 surface 声明且无覆盖、缺省分支不适用（外部 worktree 无 aidev）→ 硬失败
  人话化，新错误码 verify.conformance_surface_undeclared（裁决 B）。

探针（被测 worktree 均为外部形态：无 aidev 包；假 SUT 经 uvicorn 临时端口托管）：
① env 覆盖：契约无 surface + SIGNET_CONFORMANCE_SURFACE(kind=http+base_url) +
   SIGNET_CONFORMANCE_USER_TOKEN → 探测全绿（novel v3 在飞契约免 refreeze 解锁键）；
② CLI 优先于 env：env 指 bogus 端口、surface_override kwarg 指真实例 → 全绿
   （CLI 显式参数优先于 env 的语义锚）；
③ 凭据注入：EP-02 user_token 族需真实 Bearer（假 SUT 校验 "t39-probe-user-token"），
   注入真值 → 200 全绿；不注入 → 占位值探得 401 → auth_mismatch 红（凭据注入
   唯一通道语义锚，sigt/session_cookie 占位值探 401 本已通用）；
④ 硬失败人话化：无 surface + 无覆盖 + 外部 worktree → ClientInputError
   verify.conformance_surface_undeclared，消息指引补覆盖通道或 refreeze 声明 surface。
红态根因：现行无覆盖通道（kwargs 缺席 TypeError）、无该错误码。
"""
import json
import os
import sys
import tempfile
from pathlib import Path

from t39_probe import (
    ME_ENDPOINT,
    PING_ENDPOINT,
    PLATFORM,
    contract_with_interfaces,
    interfaces_document,
    isolate_home,
    make_external_worktree,
    run_conformance,
    serve,
    settle,
)

ENV_SURFACE = "SIGNET_CONFORMANCE_SURFACE"
ENV_TOKEN = "SIGNET_CONFORMANCE_USER_TOKEN"
TOKEN = "t39-probe-user-token"


def fake_sut_app():
    sys.path.insert(0, str(_WORKTREE))
    try:
        import fake_sut
    finally:
        sys.path.remove(str(_WORKTREE))
    return fake_sut.build_app(None)


def main():
    global _WORKTREE
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    saved_env = {name: os.environ.get(name) for name in (ENV_SURFACE, ENV_TOKEN)}
    try:
        with tempfile.TemporaryDirectory(prefix="aidev-t39-override-") as temporary:
            isolate_home(temporary)
            _WORKTREE = make_external_worktree(temporary)
            base_url = serve(fake_sut_app())
            interfaces = interfaces_document([PING_ENDPOINT, ME_ENDPOINT])  # 无 surface（在飞契约形态）
            contract = contract_with_interfaces(interfaces)

            def clear_env():
                os.environ.pop(ENV_SURFACE, None)
                os.environ.pop(ENV_TOKEN, None)

            # 探针①：env 覆盖 + env 凭据注入
            clear_env()
            os.environ[ENV_SURFACE] = json.dumps({"kind": "http", "base_url": base_url})
            os.environ[ENV_TOKEN] = TOKEN
            error, unexpected = run_conformance(contract, "task-t39-ovr", _WORKTREE,
                                                Path(temporary) / "env")
            if unexpected is not None and isinstance(unexpected, TypeError):
                failures.append(f"env 覆盖通道缺席（红态根因）：{unexpected}")
            elif unexpected is not None:
                failures.append(f"env 覆盖探针抛非预期异常 {type(unexpected).__name__}: {unexpected}")
            elif error is not None:
                failures.append(f"env 覆盖+凭据注入应全绿，实际 {error.code}: {str(error.message)[:200]}")

            # 探针②：CLI（kwarg）优先于 env——env 指 bogus，kwarg 指真实例
            clear_env()
            os.environ[ENV_SURFACE] = json.dumps({"kind": "http", "base_url": "http://127.0.0.1:1"})
            os.environ[ENV_TOKEN] = "bogus-token"
            error, unexpected = run_conformance(
                contract, "task-t39-ovr", _WORKTREE, Path(temporary) / "cli",
                surface_override={"kind": "http", "base_url": base_url}, user_token=TOKEN)
            if unexpected is not None and isinstance(unexpected, TypeError):
                failures.append(f"surface_override/user_token 注入面缺席（红态根因）：{unexpected}")
            elif unexpected is not None:
                failures.append(f"CLI 优先探针抛非预期异常 {type(unexpected).__name__}: {unexpected}")
            elif error is not None:
                failures.append(f"CLI 显式覆盖应优先于 env 且全绿，实际 {error.code}: {str(error.message)[:200]}")

            # 探针③：凭据注入唯一通道——只覆盖 surface 不注入 token → user_token 族红
            clear_env()
            error, unexpected = run_conformance(
                contract, "task-t39-ovr", _WORKTREE, Path(temporary) / "notoken",
                surface_override={"kind": "http", "base_url": base_url})
            if unexpected is not None and isinstance(unexpected, TypeError):
                failures.append(f"surface_override 注入面缺席（红态根因）：{unexpected}")
            elif unexpected is not None:
                failures.append(f"凭据注入探针抛非预期异常 {type(unexpected).__name__}: {unexpected}")
            elif error is None:
                failures.append("未注入 user_token 时 EP-02 user_token 族应探得 401 auth_mismatch 红，实际全绿"
                                "（凭据注入唯一通道语义被破坏）")

            # 探针④：无 surface + 无覆盖 + 外部 worktree → verify.conformance_surface_undeclared
            clear_env()
            error, unexpected = run_conformance(contract, "task-t39-ovr", _WORKTREE,
                                                Path(temporary) / "undeclared")
            if unexpected is not None:
                failures.append(f"undeclared 探针抛非预期异常 {type(unexpected).__name__}: {unexpected}")
            elif error is None:
                failures.append("无 surface 声明且无覆盖、外部 worktree 应硬失败，实际全绿")
            elif error.code != "verify.conformance_surface_undeclared":
                failures.append(f"硬失败错误码应=verify.conformance_surface_undeclared（裁决 B 人话化），"
                                f"实际 {error.code}: {str(error.message)[:200]}")
            elif "surface" not in str(error.message):
                failures.append(f"undeclared 错误消息应指引补覆盖通道或 refreeze 声明 surface，实际 {error.message}")

            # 探针⑤：argparse 级 CLI 参数接线（v2 修订新增）
            # 以子进程真跑 operator CLI verify --help，断言 --conformance-surface/--conformance-user-token 两参数被识别
            import subprocess
            cli_help = subprocess.run(
                [sys.executable, "-X", "utf8", "aidev-operator.py", "verify", "--help"],
                cwd=str(PLATFORM),
                capture_output=True, text=True, encoding="utf-8", errors="replace",
                timeout=30, check=False)
            if cli_help.returncode != 0:
                failures.append(f"operator CLI verify --help 失败（exit={cli_help.returncode}）: {cli_help.stderr[:200]}")
            else:
                help_text = cli_help.stdout
                if "--conformance-surface" not in help_text:
                    failures.append("argparse 级 --conformance-surface 参数缺席（CLI 皮未接线，kwargs 注入面无法经 CLI 触发）")
                if "--conformance-user-token" not in help_text:
                    failures.append("argparse 级 --conformance-user-token 参数缺席（CLI 皮未接线，kwargs 注入面无法经 CLI 触发）")
    finally:
        for name, value in saved_env.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
    settle(failures)


_WORKTREE = None

if __name__ == "__main__":
    main()
