"""T35 公共夹具：平台仓定位、静态锚、git 夹具（bare 远端/异账本仓）、HOME 隔离、
§2.4 stage 纪律。

起草纪律（对应验收卡 verify_notes / 三件套编写规范 §2.4）：
- 平台仓一律从 SIGNET_PLATFORM_REPO 定位（禁硬编码绝对路径）；
- 终态 verdict：ok:true 必带 stage=assert；fixture 前置失败一律
  ok:false+stage=fixture；目标红=真实断言失败（ok:false+stage=assert）；
- 注册类探针的注册表/克隆/凭据全部落临时 HOME（patch.dict HOME+USERPROFILE
  双注，与 tests/helpers.py WorkflowTestCase 同型），不碰真实 HOME 与开发主仓；
- git 远端夹具一律 bare（hints：clone 带检出分支的工作副本 push 会被拒）。
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

VERB_CACHE = {}

# §15 #90/T35 钉值：骨架文件集（显式 add 路径清单的钉扎面，与 bootstrap.SKELETON_FILES 对账）。
SKELETON_FILES_PIN = (
    "project.json", "hints.md", "requirements/getting-started.md",
    "events/events.jsonl", "specs/.gitkeep", "tasks/.gitkeep",
)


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


def iter_platform_py():
    """aidev/ + signet_client/ 全部 .py 文件（OS 移植审计扫描面）。"""
    root = platform_root()
    for package in ("aidev", "signet_client"):
        for path in sorted((root / package).rglob("*.py")):
            if "__pycache__" in path.parts:
                continue
            yield path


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


# ---------------------------------------------------------------------------
# git 夹具（bare 远端 + 异账本仓）
# ---------------------------------------------------------------------------

def git(cwd, *arguments, check=True):
    result = subprocess.run(
        ["git", *arguments], cwd=str(cwd),
        capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    if check and result.returncode != 0:
        raise RuntimeError(f"git {' '.join(arguments)} 失败（{cwd}）：{(result.stderr or result.stdout)[-300:]}")
    return result


def make_bare(parent, name):
    """空 bare 远端（HEAD 指 main——hints：裸仓 HEAD 未指 main 的连锁坑）。"""
    remote = Path(parent) / name
    git(parent, "init", "--bare", "--initial-branch=main", str(remote))
    return remote


def file_url(path):
    return Path(path).resolve().as_uri()


def make_ledger_remote(parent, name, ledger_files):
    """异账本夹具仓：bare 远端 + 一笔既有账本提交（ledger_files={相对路径: 内容}）。

    返回 (remote_path, seed_head)。seed_head=推送前远端 main 的 sha（零 push 对账基准）。
    """
    remote = make_bare(parent, name)
    seed = Path(parent) / f"{name}-seed"
    seed.mkdir()
    git(seed, "init", "--initial-branch=main", ".")
    git(seed, "config", "user.name", "t35-fixture")
    git(seed, "config", "user.email", "t35-fixture@local.invalid")
    for relative, content in ledger_files.items():
        target = seed / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8", newline="\n")
    git(seed, "add", "--", *sorted(ledger_files))
    git(seed, "commit", "-m", "existing ledger seed")
    git(seed, "push", str(remote), "main")
    head = git(remote, "rev-parse", "main").stdout.strip()
    shutil.rmtree(seed, ignore_errors=True)
    return remote, head


def remote_head(remote):
    result = git(remote, "rev-parse", "main", check=False)
    return result.stdout.strip() if result.returncode == 0 else None


def remote_show(remote, revision_path):
    """git show <rev>:<path>（远端 bare 直读；缺席返回 None）。"""
    result = git(remote, "show", revision_path, check=False)
    return result.stdout if result.returncode == 0 else None


def robust_rmtree(path):
    """Windows 只读 git 对象容忍的 rmtree（specs.py make_writable 同型）：
    onerror 先 chmod 加写位再重试 unlink/rmdir——shutil.rmtree(ignore_errors=True)
    对只读 pack/松散对象静默留残留（T35 起草轮实证）。"""
    import stat

    def make_writable(function, target, _error):
        try:
            os.chmod(target, stat.S_IWRITE | stat.S_IREAD)
        except OSError:
            pass
        try:
            function(target)
        except OSError:
            pass

    shutil.rmtree(path, onerror=make_writable)


def register_with_retry(projects, register_call, home_root, attempts=4):
    """register_project 调用包装：Windows 瞬时锁（WinError 5，杀毒/索引器扫描新鲜
    git 对象窗口与 shutil.move  rename 竞争——#56 同族环境抖动，POSIX 无此面）
    重试；每次重试前 robust_rmtree 清 clones 残留（失败尝试的 copytree 半成品含
    只读对象，ignore_errors 清不掉会让下一次 move 嵌套错位）。非权限类异常直抛。"""
    import errno

    last = None
    for attempt in range(attempts):
        try:
            return register_call()
        except OSError as error:
            if error.errno not in (errno.EACCES, errno.EPERM) and getattr(error, "winerror", None) != 5:
                raise
            last = error
            clones_root = projects.clones_root()
            if clones_root.is_dir():
                for child in clones_root.iterdir():
                    robust_rmtree(child)
            registry_file = projects.data_dir() / "projects.json"
            registry_file.unlink(missing_ok=True)
            time.sleep(0.5)
    raise last


@contextmanager
def isolated_home():
    """临时 HOME 隔离（注册表/克隆/凭据落临时目录）——patch.dict 双注
    HOME+USERPROFILE（WorkflowTestCase 同型；Path.home() Windows 读 USERPROFILE、
    Linux 读 HOME）。yield 临时根 Path。"""
    temporary = tempfile.mkdtemp(prefix="t35-home-")
    home = Path(temporary) / "home"
    home.mkdir()
    try:
        with mock.patch.dict(os.environ, {"HOME": str(home), "USERPROFILE": str(home)}):
            yield Path(temporary)
    finally:
        shutil.rmtree(temporary, ignore_errors=True)
