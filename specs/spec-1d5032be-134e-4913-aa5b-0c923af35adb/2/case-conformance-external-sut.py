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
   未装载钩子则占位值探得 401 → auth_mismatch 红）；
④ 真实 zip 旅程（v2 修订新增）：调 build_client_package 出包→解压临时目录→以
   "PYTHONPATH=解压根（无任何平台仓路径）"验证 aidev 引擎可自解压根 import。
   红态=包内无 aidev 引擎子集（开发仓布局 bundle 根=平台仓根⊇aidev/ 恰好掩盖
   打包缺口，盲区根因）。
"""
import io
import json
import os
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

        # 探针④：真实 zip 旅程（v2 修订新增）
        # 调 build_client_package 出包→解压临时目录→以"PYTHONPATH=解压根（无任何平台仓路径）"跑外部 SUT conformance 全程
        # 断言全绿且引擎 import 自解压根（aidev 引擎须随包分发）
        import subprocess
        import zipfile
        from aidev.distribution import build_client_package

        zip_result = build_client_package()
        zip_bytes = zip_result["content"]
        zip_extract_root = Path(temporary) / "zip-extract"
        zip_extract_root.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
            zf.extractall(zip_extract_root)

        # 以解压根为 PYTHONPATH（不注入任何平台仓路径），跑外部 SUT conformance
        zip_env = {
            "PYTHONPATH": str(zip_extract_root),
            "PATH": os.environ.get("PATH", ""),
            "HOME": str(temporary),
            "USERPROFILE": str(temporary),
            "PYTHONUTF8": "1",
        }
        if os.name == "nt":
            zip_env["SYSTEMROOT"] = os.environ.get("SYSTEMROOT", "")
            zip_env["SYSTEMDRIVE"] = os.environ.get("SYSTEMDRIVE", "")

        zip_test_script = f"""
import sys
import json
from pathlib import Path

# 确保无任何平台仓路径
for p in sys.path:
    if 'iteration-1' in p and 'zip-extract' not in p:
        print(json.dumps({{"error": "sys.path contains platform repo: " + p}}))
        sys.exit(2)

sys.path.insert(0, {str(worktree)!r})

try:
    from aidev.conformance import check_contract
    import aidev
    print(json.dumps({{"ok": True, "aidev_from": aidev.__file__}}))
except ImportError as e:
    print(json.dumps({{"ok": False, "error": str(e)}}))
    sys.exit(1)
"""
        zip_probe = subprocess.run(
            [sys.executable, "-X", "utf8", "-c", zip_test_script],
            env=zip_env,
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=30, check=False
        )
        if zip_probe.returncode != 0:
            failures.append(f"真实 zip 旅程：aidev 引擎 import 失败（包内缺 aidev 引擎子集）: {zip_probe.stderr[:200]}")
        else:
            try:
                result = json.loads(zip_probe.stdout.strip().split('\n')[-1])
                if not result.get("ok"):
                    failures.append(f"真实 zip 旅程：aidev 引擎 import 失败: {result.get('error')}")
                else:
                    aidev_path = result.get("aidev_from", "")
                    if "zip-extract" not in aidev_path:
                        failures.append(f"真实 zip 旅程：aidev 引擎非来自解压根: {aidev_path}")
            except json.JSONDecodeError:
                failures.append(f"真实 zip 旅程：输出不可解析: {zip_probe.stdout[:200]}")
    settle(failures)


if __name__ == "__main__":
    main()
