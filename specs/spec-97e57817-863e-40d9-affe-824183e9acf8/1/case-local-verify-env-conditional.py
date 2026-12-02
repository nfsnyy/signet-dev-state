"""AC-02（must，目标红→修后绿）：local_verify conformance env 装配 OS 条件化——
in-proc mock 平台判定断言装配产物（无 Linux 真机依赖）。

探针面（§15 #87 偿还方向 b，signet_client/local_verify.py run_conformance_locally
env 装配段）：
- L 分支（mock os.name=posix / sys.platform=linux + patch.dict 构造 Linux 形
  os.environ）：装配产物不得含 USERPROFILE/HOMEDRIVE/HOMEPATH（Windows 专有，
  注入即语义错位）；HOME 必须注入；PYTHONPATH 以被测代码根开头；PYTHONUTF8=1；
  SIGNET_STATE_REPO 必须摘除。〔基线红=三变量被无条件注入〕
- W 分支（mock os.name=nt / sys.platform=win32 + Windows 形 os.environ）：守护——
  USERPROFILE/HOMEPATH=str(home)、HOMEDRIVE=盘符截断（str(home)[:2]，如 C:）、
  HOME 同注（Windows 9 项语义零回退）。

手法：mock.patch.dict(os.environ, clear=True) 构造目标 OS 形环境（宿主为 Windows，
不控 os.environ 则 dict(os.environ) 自带 USERPROFILE，Linux 断言失真）；平台判定
mock 面=lv 命名空间内的 os/sys 模块引用换为委托对象（name/platform 钉目标值，
其余属性透传真模块）——不污染全局 os.name，pathlib 仍按宿主真实 os.name 实例化
WindowsPath，文件系统操作不受 mock 影响；捕获面=mock subprocess.run
（local_verify._git 与 bootstrap 子进程同走 subprocess.run，一处 patch 两处截获），
不真起子进程、不真建 git 仓。不钉实现形态（是否抽 helper 由实现轮自定），只钉
装配产物；实现轮平台判定若读 os.name/sys.platform 以外的面，本案即红、走 refreeze
对账（裁决项-4）。
"""
import json
import os
import shutil
import sys
import tempfile
import time
import types
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t34_common import fixture_fail, load_module, platform_root, report  # noqa: E402

WINDOWS_ENVIRON = {
    "PATH": r"C:\Windows\System32;C:\Windows",
    "SYSTEMROOT": r"C:\Windows",
    "USERPROFILE": r"C:\Users\fixture",
    "HOMEDRIVE": "C:",
    "HOMEPATH": r"\Users\fixture",
    "TEMP": r"C:\Users\fixture\AppData\Local\Temp",
    "TMP": r"C:\Users\fixture\AppData\Local\Temp",
    "SIGNET_STATE_REPO": r"C:\fixture\state-repo",
}
LINUX_ENVIRON = {
    "PATH": "/usr/local/bin:/usr/bin:/bin",
    "HOME": "/home/fixture",
    "USER": "fixture",
    "LANG": "C.UTF-8",
    "TMPDIR": "/tmp",
    "SIGNET_STATE_REPO": "/srv/fixture/state-repo",
}


class _ModuleDelegate:
    """模块委托：name/platform 钉目标值，其余属性透传真模块（os/sys 用）。"""

    def __init__(self, real_module, **overrides):
        self._real = real_module
        for key, value in overrides.items():
            setattr(self, key, value)

    def __getattr__(self, item):
        return getattr(self._real, item)


def _capture_env(lv, os_name, sys_platform, environ):
    """以指定平台判定与环境调用 run_conformance_locally，截获 bootstrap env。"""
    captured = {}

    def fake_run(cmd, **kwargs):
        if isinstance(cmd, list) and cmd and cmd[0] == "git":
            return types.SimpleNamespace(returncode=0, stdout="", stderr="")
        captured["env"] = dict(kwargs.get("env") or {})
        return types.SimpleNamespace(returncode=0, stdout='{"findings": []}\n', stderr="")

    temporary = tempfile.mkdtemp(prefix="t34-conformance-")
    contract = {"interfaces": {"version": 1, "endpoints": [{"id": "EP-01"}], "forms": [], "events": []}}
    root = platform_root()  # 须在 patch.dict(clear=True) 窗口外取值（窗口内 os.environ 已换目标 OS 形）
    try:
        with mock.patch.dict(os.environ, environ, clear=True), \
             mock.patch.object(lv, "os", _ModuleDelegate(os, name=os_name)), \
             mock.patch.object(lv, "sys", _ModuleDelegate(sys, platform=sys_platform)), \
             mock.patch.object(lv.subprocess, "run", fake_run):
            lv.run_conformance_locally(contract, "task-t34-fixture", root, temporary)
    finally:
        shutil.rmtree(temporary, ignore_errors=True)
    return captured.get("env")


def main():
    started = time.monotonic()
    case = "case-local-verify-env-conditional"
    failures = []

    try:
        lv = load_module("signet_client.local_verify")
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"夹具 import signet_client.local_verify 失败：{error!r}", started, case)

    # L 分支：Linux 装配产物（目标红——基线无条件注入 USERPROFILE/HOMEDRIVE/HOMEPATH）。
    try:
        env = _capture_env(lv, "posix", "linux", LINUX_ENVIRON)
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"L 分支装配执行异常：{error!r}", started, case)
    if env is None:
        return fixture_fail("L 分支未截获 bootstrap env（subprocess.run 未被调用）", started, case)
    for name in ("USERPROFILE", "HOMEDRIVE", "HOMEPATH"):
        if bool(name in env):
            failures.append(f"L 分支不得注入 {name}（Windows 专有），实际值：{env.get(name)!r}")
    if not bool(env.get("HOME")):
        failures.append("L 分支 HOME 必须注入（双 OS），实际缺席")
    if not bool(str(env.get("PYTHONPATH", "")).startswith(str(platform_root()))):
        failures.append(f"L 分支 PYTHONPATH 未以被测代码根开头：{env.get('PYTHONPATH')!r}")
    if not bool(env.get("PYTHONUTF8") == "1"):
        failures.append(f"L 分支 PYTHONUTF8 非 '1'：{env.get('PYTHONUTF8')!r}")
    if bool("SIGNET_STATE_REPO" in env):
        failures.append("L 分支 SIGNET_STATE_REPO 必须摘除（防绑定变量泄漏进 conformance 子进程）")

    # W 分支：Windows 装配产物零回退（守护——基线与修后均须绿）。
    try:
        env = _capture_env(lv, "nt", "win32", WINDOWS_ENVIRON)
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"W 分支装配执行异常：{error!r}", started, case)
    if env is None:
        return fixture_fail("W 分支未截获 bootstrap env（subprocess.run 未被调用）", started, case)
    home = env.get("HOME")
    if not bool(home):
        failures.append("W 分支 HOME 必须注入，实际缺席")
    else:
        if not bool(env.get("USERPROFILE") == home):
            failures.append(f"W 分支 USERPROFILE 应=str(home)：{env.get('USERPROFILE')!r} != {home!r}")
        if not bool(env.get("HOMEPATH") == home):
            failures.append(f"W 分支 HOMEPATH 应=str(home)：{env.get('HOMEPATH')!r} != {home!r}")
        expected_drive = home[:2] if str(home)[1:2] == ":" else str(home)
        if not bool(env.get("HOMEDRIVE") == expected_drive):
            failures.append(f"W 分支 HOMEDRIVE 盘符截断语义回退：{env.get('HOMEDRIVE')!r} != {expected_drive!r}")
    if bool("SIGNET_STATE_REPO" in env):
        failures.append("W 分支 SIGNET_STATE_REPO 必须摘除")

    return report(not failures, failures, started, case=case)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:  # noqa: BLE001
        print(json.dumps({"ok": False, "failures": [f"意外异常：{error!r}"], "stage": "fixture"},
                         ensure_ascii=False))
        sys.exit(1)
