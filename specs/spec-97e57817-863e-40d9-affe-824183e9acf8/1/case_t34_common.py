"""T34 公共夹具：平台仓定位、静态锚、双 OS 标准集钉值、§2.4 stage 纪律。

起草纪律（对应验收卡 verify_notes / 三件套编写规范 §2.4）：
- 平台仓一律从 SIGNET_PLATFORM_REPO 定位（禁硬编码绝对路径）；
- 终态 verdict：ok:true 必带 stage=assert；fixture 前置失败一律
  ok:false+stage=fixture；目标红=真实断言失败（ok:false+stage=assert）；
- 双 OS 标准集钉值为本案自有钉（不 import 被测仓定义——钉值与被测面必须独立，
  否则被测面改错时钉跟着错）。
"""
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

# §15 #87 / T34 钉值：allowed_env 按宿主 OS 取标准集。
STANDARD_ENV_WINDOWS = [
    "PATH", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR",
    "USERPROFILE", "HOMEDRIVE", "HOMEPATH", "TEMP", "TMP",
]
STANDARD_ENV_LINUX = ["PATH", "HOME", "USER", "LANG", "LC_ALL", "TMPDIR"]
LINUX_SET_LITERAL = "`PATH/HOME/USER/LANG/LC_ALL/TMPDIR`"

VERB_CACHE = {}


def platform_root():
    return Path(os.environ["SIGNET_PLATFORM_REPO"])


def read_platform_text(relative):
    path = platform_root() / relative
    if not path.is_file():
        raise FileNotFoundError(f"平台仓文件不在场：{relative}")
    return path.read_text(encoding="utf-8")


def read_case_asset(name):
    """读取随案冻结资产（与案脚本同目录——净室执行时资产已拷入 exec_dir）。"""
    path = Path(__file__).resolve().parent / name
    if not path.is_file():
        raise FileNotFoundError(f"随案资产不在场：{name}")
    return path.read_text(encoding="utf-8")


def load_module(relative):
    """按平台仓相对路径 import 模块（sys.path 注入平台仓根）。"""
    root = str(platform_root())
    if root not in sys.path:
        sys.path.insert(0, root)
    import importlib
    return importlib.import_module(relative)


def report(ok_value, failures, started, case, **extra):
    payload = {"ok": bool(ok_value and not failures), "failures": list(failures),
               "stage": "assert", **extra,
               "elapsed_seconds": round(time.monotonic() - started, 1),
               "case": case}
    print(json.dumps(payload, ensure_ascii=False))
    return 0 if payload["ok"] else 1


def fixture_fail(message, started, case):
    print(json.dumps({"ok": False, "failures": [message], "stage": "fixture",
                      "elapsed_seconds": round(time.monotonic() - started, 1),
                      "case": case}, ensure_ascii=False))
    return 1


def assert_tokens(text, present, absent, label, failures):
    """静态锚：present 逐条在场、absent 逐条缺席（bool 显式包裹，P1 教训）。"""
    for token in present:
        if not bool(token in text):
            failures.append(f"{label} 在场锚缺席：{token!r}")
    for token in absent:
        if bool(token in text):
            failures.append(f"{label} 缺席锚仍在：{token!r}")


def cli_verbs(role):
    """双 CLI --help 动词集提取（与 tests/test_skill.py 同口径）。"""
    if role in VERB_CACHE:
        return VERB_CACHE[role]
    script = platform_root() / f"aidev-{role}.py"
    result = subprocess.run(
        [sys.executable, str(script), "--help"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=30, check=False)
    if result.returncode != 0:
        raise RuntimeError(f"{script.name} --help 退出 {result.returncode}：{(result.stderr or '')[-200:]}")
    groups = re.findall(r"\{([^{}]+)\}", result.stdout)
    if not groups:
        raise RuntimeError(f"{script.name} --help 输出无子命令组")
    group = max(groups, key=lambda item: len(item.split(",")))
    VERB_CACHE[role] = {item.strip() for item in group.split(",") if item.strip()}
    return VERB_CACHE[role]


def cli_run(argv, timeout=60):
    """CLI 子进程（平台仓入口脚本）；返回 (rc, stdout, stderr)。"""
    result = subprocess.run(
        [sys.executable] + [str(platform_root() / argv[0])] + list(argv[1:]),
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=timeout, check=False)
    return result.returncode, result.stdout, result.stderr


def method_count(relative):
    text = read_platform_text(relative)
    return len(re.findall(r"^\s+def test_", text, flags=re.MULTILINE))
