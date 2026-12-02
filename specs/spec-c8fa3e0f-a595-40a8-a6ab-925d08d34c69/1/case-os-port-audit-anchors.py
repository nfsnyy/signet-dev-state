"""AC-03（must，同类全扫承载）：OS 移植审计事实锚 + normalize_path_value POSIX 语义
（§15 #90 同批 owner 举一反三硬要求，审计表全文见 task-draft §7）。

探针面：
- A1 可执行脚本生成点全列（现行即绿）：aidev/+signet_client/ 全仓扫描，
  ASKPASS_TEMPLATE 写盘点恰为 2 处（bootstrap.py 探测临时 + credentials.py 项目
  常驻）——#89 修复面完备性钉（漏一处=Linux 凭证链路仍断）；模板 `#!/bin/sh`
  shebang 在场。
- A2 Windows 专有 API 零命中（现行即绿，#87 核实结论复核）：msvcrt/winreg/
  ctypes/creationflags/shell=True 全仓零命中。
- A3 秘密文件 0600 语义落实（现行即绿）：server-secret 显式 chmod 0o600 在场；
  users.json/pats.json/git-credentials.json 经 atomic_write_bytes（mkstemp
  POSIX 0o600 + os.replace 保留）隐式落实——写盘通道锚钉住（改通道即红）。
- A4 normalize_path_value 消费方面（现行即绿）：全仓引用仅 registry.py 本体 +
  projects/__init__ 重导出——爆炸半径=validate_repo_url 一处（本案修安全性依据）。
- A5 审计表在档锚（现行即绿）：task-draft.md（随案资产）含 OS 移植审计表六维
  与处置分流列——审计表入档的硬要求承载。
- P1 normalize POSIX 语义（目标红→修后绿，裁决项-3 若裁「登记」则 refreeze 摘除
  本探针）：mock registry 命名空间 os 委托（T34 手法，不污染全局 os.name）——
  posix 下不 lower（"/SRV/PLATFORM" 与 "/srv/platform" 不得判等，大小写相异
  路径在 Linux 是不同目录）、不做分隔符转换、仅去尾斜杠；is_platform_derived
  子路径判定分隔符随行。〔基线红=lower 判等 + 反斜杠子路径分隔符〕
- P2 Windows 语义零回退（守护）：nt 下 lower+反斜杠+去尾斜杠原样。
"""
import json
import os
import re
import sys
import time
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t35_common import (  # noqa: E402
    assert_tokens, fixture_fail, iter_platform_py, load_module,
    read_case_asset, read_platform_text, report,
)

WINDOWS_ONLY_API = re.compile(r"\bmsvcrt\b|\bwinreg\b|\bctypes\b|creationflags|shell=True")


class _ModuleDelegate:
    """模块委托：name 钉目标值，其余属性透传真模块（T34 同型手法）。"""

    def __init__(self, real_module, **overrides):
        self._real = real_module
        for key, value in overrides.items():
            setattr(self, key, value)

    def __getattr__(self, item):
        return getattr(self._real, item)


def main():
    started = time.monotonic()
    case = "case-os-port-audit-anchors"
    failures = []

    # A1 可执行脚本生成点全列。
    try:
        write_sites = []
        for path in iter_platform_py():
            text = path.read_text(encoding="utf-8")
            if "ASKPASS_TEMPLATE.format(" in text:
                write_sites.append(path.name)
        if not bool(sorted(write_sites) == ["bootstrap.py", "credentials.py"]):
            failures.append(f"A1 askpass 写盘点枚举非钉值 2 处：{sorted(write_sites)}")
        credentials_text = read_platform_text("aidev/projects/credentials.py")
        assert_tokens(credentials_text, ['ASKPASS_TEMPLATE = (\n    "#!/bin/sh\\n"'], [],
                      "A1 askpass 模板 shebang", failures)
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"A1 扫描失败：{error!r}", started, case)

    # A2 Windows 专有 API 零命中。
    try:
        hits = []
        for path in iter_platform_py():
            for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if WINDOWS_ONLY_API.search(line):
                    hits.append(f"{path.name}:{lineno}")
        if hits:
            failures.append(f"A2 Windows 专有 API/shell=True 命中（#87 核实结论回退）：{hits}")
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"A2 扫描失败：{error!r}", started, case)

    # A3 秘密文件 0600 语义落实通道锚。
    try:
        authn_text = read_platform_text("aidev/authn.py")
        assert_tokens(authn_text, ["os.chmod(path, 0o600)"], [], "A3 server-secret 显式 0600", failures)
        assert_tokens(authn_text, ["atomic_write_bytes(users_path(", "atomic_write_bytes(pats_path("], [],
                      "A3 users/pats 写盘通道", failures)
        registry_text = read_platform_text("aidev/projects/registry.py")
        assert_tokens(registry_text, ["atomic_write_bytes(credentials_path("], [],
                      "A3 git-credentials 写盘通道", failures)
        jsonio_text = read_platform_text("aidev/jsonio.py")
        assert_tokens(jsonio_text, ["tempfile.mkstemp(", "os.replace(temporary_name, path)"], [],
                      "A3 atomic_write_bytes mkstemp+replace 语义（POSIX 0o600 隐式落实依据）", failures)
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"A3 扫描失败：{error!r}", started, case)

    # A4 normalize_path_value 消费方面。
    try:
        consumers = set()
        for path in iter_platform_py():
            if "normalize_path_value" in path.read_text(encoding="utf-8"):
                consumers.add(f"{path.parent.name}/{path.name}")
        if not bool(consumers == {"projects/registry.py", "projects/__init__.py"}):
            failures.append(f"A4 normalize_path_value 消费方越出钉值面：{sorted(consumers)}")
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"A4 扫描失败：{error!r}", started, case)

    # A5 审计表在档锚（task-draft 随案资产）。
    try:
        draft = read_case_asset("task-draft.md")
        assert_tokens(draft, ["OS 移植审计表", "权限位", "大小写", "分隔符", "行尾", "可执行解析",
                              "本案修", "登记", "无需动"], [],
                      "A5 task-draft 审计表六维与分流", failures)
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"A5 资产读取失败：{error!r}", started, case)

    # P1/P2 normalize_path_value 语义探针（in-proc，mock registry 命名空间 os 委托）。
    try:
        registry = load_module("aidev.projects.registry")
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"夹具 import aidev.projects.registry 失败：{error!r}", started, case)

    with mock.patch.object(registry, "os", _ModuleDelegate(os, name="posix"), create=True):
        normalized = registry.normalize_path_value("/Srv/Platform/")
        if not bool(normalized == "/Srv/Platform"):
            failures.append(f"P1 posix normalize 应保大小写/正斜杠仅去尾斜杠：{normalized!r}"
                            "（lower/反斜杠转换为 Windows 语义，Linux 路径大小写敏感）")
        derived = registry.is_platform_derived("/SRV/PLATFORM", "/srv/platform", None, None)
        if not bool(derived is False):
            failures.append("P1 posix is_platform_derived 大小写相异路径不得判等"
                            "（/SRV/PLATFORM vs /srv/platform 在 Linux 是不同目录，误拒=可用性损）")
        sub = registry.is_platform_derived("/srv/platform/sub/dir", "/srv/platform", None, None)
        if not bool(sub is True):
            failures.append("P1 posix is_platform_derived 子路径判定失败（分隔符应随行 '/'）")

    with mock.patch.object(registry, "os", _ModuleDelegate(os, name="nt"), create=True):
        normalized = registry.normalize_path_value("C:/Foo/Bar/")
        if not bool(normalized == "c:\\foo\\bar"):
            failures.append(f"P2 Windows normalize 语义回退：{normalized!r}（应 lower+反斜杠+去尾斜杠）")
        derived = registry.is_platform_derived("c:\\foo\\bar\\sub", "C:/Foo/Bar", None, None)
        if not bool(derived is True):
            failures.append("P2 Windows is_platform_derived 子路径判定回退")

    return report(not failures, failures, started, case=case)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:  # noqa: BLE001
        print(json.dumps({"ok": False, "failures": [f"意外异常：{error!r}"], "stage": "fixture"},
                         ensure_ascii=False))
        sys.exit(1)
