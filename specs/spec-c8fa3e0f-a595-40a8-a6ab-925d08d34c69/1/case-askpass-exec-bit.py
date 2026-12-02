"""AC-01（must，目标红→修后绿）：askpass 脚本 POSIX 执行位（§15 #89）。

两处 askpass 生成点（全仓枚举锚见 case-os-port-audit-anchors A1）：
- P1 credentials.write_askpass_script（项目常驻 askpass，credentials.py:148 区）——
  基线 chmod 0o600 无执行位；
- P2 bootstrap._probe_clone（注册探测临时 askpass，bootstrap.py:181 区）——
  基线 write_text 后零 chmod。

探针面（派活卡机测锚建议落地）：
- chmod 间谍（wraps 真 chmod，双 OS 可跑）：两生成点都必须以 0o700 落 chmod——
  基线 P1=0o600、P2=无调用，皆红；修后 0o700 绿。Windows 无执行位语义，
  chmod 调用即锚（0o700 对 Windows 无害）；
- POSIX 真机断言（os.name=="posix" 分支）：生成脚本 st_mode & 0o111 非零
  （Linux 部署实证症状=git exec askpass EACCES「cannot exec ... Permission
  denied」→ project.state_repo_unreachable，凭证类远端 git 操作全灭）；
  Windows 分支跳过 mode 断言（无执行位语义），仅钉 chmod 调用。

P2 走 file:// 本地 bare 夹具（零网络零凭据真用——https_pat 凭据仅触发 askpass
写盘分支），临时目录随案即弃。
"""
import json
import os
import shutil
import stat
import sys
import time
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t35_common import (  # noqa: E402
    file_url, fixture_fail, isolated_home, load_module, make_bare, report,
)


def _spy_calls(calls):
    real_chmod = os.chmod

    def spy(path, mode, *args, **kwargs):
        calls.append((str(path), mode))
        return real_chmod(path, mode, *args, **kwargs)

    return spy


def _chmod_modes(calls, target):
    return [mode for path, mode in calls if path == str(target)]


def main():
    started = time.monotonic()
    case = "case-askpass-exec-bit"
    failures = []

    try:
        projects = load_module("aidev.projects")
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"夹具 import aidev.projects 失败：{error!r}", started, case)

    # P1：项目常驻 askpass（write_askpass_script）——基线 chmod 0o600 无执行位。
    try:
        with isolated_home():
            calls = []
            with mock.patch.object(os, "chmod", _spy_calls(calls)):
                script = projects.write_askpass_script("project-t35-ask", "state", "t35-p1-secret")
            if not bool(script.is_file()):
                failures.append(f"P1 askpass 脚本未落盘：{script}")
            else:
                modes = _chmod_modes(calls, script)
                if not bool(0o700 in modes):
                    failures.append(f"P1 write_askpass_script 未以 0o700 chmod（实际调用序列：{modes or '无'}）"
                                    "——POSIX 下 git exec askpass EACCES（#89 病灶②）")
                if os.name == "posix":
                    mode_bits = stat.S_IMODE(os.stat(script).st_mode)
                    if not bool(mode_bits & 0o111):
                        failures.append(f"P1 POSIX 执行位断言失败：st_mode={oct(mode_bits)} 无执行位")
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"P1 探针执行异常：{error!r}", started, case)

    # P2：注册探测临时 askpass（_probe_clone）——基线 write_text 后零 chmod。
    temporary_probe = None
    try:
        with isolated_home() as home_root:
            remote = make_bare(home_root, "p2-remote.git")
            calls = []
            with mock.patch.object(os, "chmod", _spy_calls(calls)):
                temporary_probe, _probed = projects._probe_clone(
                    file_url(remote), {"method": "https_pat", "secret": "t35-p2-secret"})
            askpass = Path(temporary_probe) / "askpass.sh"
            if not bool(askpass.is_file()):
                failures.append(f"P2 探测 askpass 未落盘：{askpass}")
            else:
                modes = _chmod_modes(calls, askpass)
                if not bool(0o700 in modes):
                    failures.append(f"P2 _probe_clone 未以 0o700 chmod（实际调用序列：{modes or '无'}）"
                                    "——POSIX 下注册探测克隆即 EACCES（#89 病灶①）")
                if os.name == "posix":
                    mode_bits = stat.S_IMODE(os.stat(askpass).st_mode)
                    if not bool(mode_bits & 0o111):
                        failures.append(f"P2 POSIX 执行位断言失败：st_mode={oct(mode_bits)} 无执行位")
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"P2 探针执行异常：{error!r}", started, case)
    finally:
        if temporary_probe:
            shutil.rmtree(temporary_probe, ignore_errors=True)

    return report(not failures, failures, started, case=case)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:  # noqa: BLE001
        print(json.dumps({"ok": False, "failures": [f"意外异常：{error!r}"], "stage": "fixture"},
                         ensure_ascii=False))
        sys.exit(1)
