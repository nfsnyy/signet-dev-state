# -*- coding: utf-8 -*-
"""t41_probe：T41 机测案共享夹具（定位面 / verdict 结算 / 计数与哈希工具）。

纪律：
- 平台仓一律经净室注入的 SIGNET_PLATFORM_REPO 定位（禁硬编码绝对路径，规范 §2）；
- 需要权威账本（specs/ 冻结件）的探针经 SIGNET_STATE_REPO 定位；缺席即
  fixture 失败 → ok:false + stage=fixture（规范 §2.4，绝不 ok:true 假绿）；
- 终态 verdict：ok:true 只允许 stage=assert；末行单行 JSON 机器可抓。
"""
import ast
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

STAGE = {"value": "assert"}
FAILURES = []

# 自证锚范式三载体共享锚（规范 §2.5 / operator SKILL §7.12 / agent SKILL §6.2）。
# 单一事实源：文本成文脚本与本规格全部案体都从这里取词，杜绝"规范说 A、skill 写 B"。
PARADIGM_ANCHORS = {
    "section_ref": "§2.5",
    "debt_ref": "#109",
    "measure": "案数 + 案体 sha256 集合",
    "banned": "绝对全局计数钉",
    "banned_verdict": "禁用反模式",
    "scope": "本规格自身案集合",
    "reconcile": "contract.assets/mapping 可机械对账",
    "onward": "自下一个新冻结契约起强制",
    "no_backfill": "历史件不回填",
    "mutual_exclusion": "跨规格互斥",
}

# 规范 §2.1（T39/T40 既有面）零擦除锚——REQ-2「T39 八锚与既有人工走查锚零擦除」。
SPEC_LEGACY_ANCHORS = ("surface", "kind", "asgi", "base_url", "--conformance-surface",
                       "{user}", "{name}", "事后清理", "request.body", "probe_supplies",
                       "占位符通用合成", "缺省期望容纳")

# 分层口径共享锚（T26 §2.3 既有纪律，双 skill 在场，不回退）。
LAYERING_ANCHORS = ("快速层全绿 + 集成层影响面关联子集", "定时/发布/重大核心变更")


def fail(message):
    FAILURES.append(message)


def fixture_bail(message):
    """前置建立失败：以 ok:false + stage=fixture 收场（#53 假绿偿还口径）。"""
    STAGE["value"] = "fixture"
    settle([message], stage="fixture")


def settle(extra=None, stage=None):
    failures = list(FAILURES) + list(extra or [])
    verdict = {
        "ok": bool(not failures),
        "stage": stage or STAGE["value"],
        "failures": failures,
    }
    print(json.dumps(verdict, ensure_ascii=False, sort_keys=True))
    raise SystemExit(0 if verdict["ok"] else 1)


def platform_repo():
    raw = os.environ.get("SIGNET_PLATFORM_REPO", "").strip()
    if not raw:
        fixture_bail("SIGNET_PLATFORM_REPO 未注入，无法定位被测平台仓")
    path = Path(raw).expanduser()
    if not (path / "tests").is_dir():
        fixture_bail("SIGNET_PLATFORM_REPO 指向的目录不含 tests/：%s" % path)
    return path.resolve()


def state_repo():
    raw = os.environ.get("SIGNET_STATE_REPO", "").strip()
    if not raw:
        fixture_bail("SIGNET_STATE_REPO 未注入，无法定位权威账本 specs/ 冻结件")
    path = Path(raw).expanduser()
    if not (path / "specs").is_dir():
        fixture_bail("SIGNET_STATE_REPO 指向的目录不含 specs/：%s" % path)
    return path.resolve()


def self_anchor_index():
    """本规格自证锚索引件 cases/self-anchor.json（§2.5 量纲的机器可读载体）。

    为何不住 contract.json 本体：`contract_asset_paths` 要求每个 dependency/fixture
    都在 assets 有 64 位哈希（c3.asset_hash_missing），而 assets 自身的哈希无法写进
    自己（自指不可能）——故声明面必须是**被 contract 钉值的独立资产件**。
    运行时先试 cwd（verify 的 exec_dir 复制面），再试本文件上级 draft 目录（起草期）。
    """
    for candidate in (Path.cwd() / "cases" / "self-anchor.json",
                      Path(__file__).resolve().parent / "self-anchor.json"):
        if candidate.is_file():
            try:
                document = json.loads(candidate.read_text(encoding="utf-8"))
            except json.JSONDecodeError as error:
                fixture_bail("self-anchor.json 解析失败 %s: %s" % (candidate, error))
            if not isinstance(document, dict):
                fixture_bail("self-anchor.json 顶层不是对象: %s" % candidate)
            return document, candidate
    fixture_bail("未找到 cases/self-anchor.json（cwd=%s）" % Path.cwd())
    raise AssertionError("unreachable")


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run_python(argv, cwd, env=None, timeout=600):
    """子进程跑 python，返回 CompletedProcess。"""
    return subprocess.run([sys.executable, "-X", "utf8", *argv], cwd=str(cwd),
                          env=env or os.environ.copy(), capture_output=True,
                          text=True, encoding="utf-8", errors="replace",
                          timeout=timeout)


def git_bash_bin():
    """Git for Windows 的 usr/bin（含 sh.exe），找不到返回 None。

    定位顺序不得依赖 allowed_env 之外的变量：标准 9 项含 USERPROFILE 不含
    LOCALAPPDATA/PROGRAMFILES，故首选用 Path.home()（Windows 读 USERPROFILE）
    派生 `%USERPROFILE%\\AppData\\Local\\Programs\\Git`，其余为兜底。
    """
    candidates = [Path.home() / "AppData" / "Local" / "Programs" / "Git" / "usr" / "bin"]
    for name in ("LOCALAPPDATA", "PROGRAMFILES", "PROGRAMFILES(X86)"):
        raw = os.environ.get(name, "").strip()
        if raw:
            candidates.append(Path(raw) / "Programs" / "Git" / "usr" / "bin")
            candidates.append(Path(raw) / "Git" / "usr" / "bin")
    for candidate in candidates:
        try:
            if (candidate / "sh.exe").is_file():
                return candidate
        except OSError:
            continue
    return None


def clean_env(platform, extra=None):
    """按本 contract allowed_env 白名单装配子进程 env；Windows 下补 Git Bash PATH
    （§15 #106 卡面口径：quick 层须在有 sh 的壳环境下跑）。"""
    env = {}
    for name in ("PATH", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "USERPROFILE",
                 "HOMEDRIVE", "HOMEPATH", "TEMP", "TMP", "LOCALAPPDATA", "PROGRAMFILES"):
        if name in os.environ:
            env[name] = os.environ[name]
    env["SIGNET_PLATFORM_REPO"] = str(platform)
    env["PYTHONUTF8"] = "1"
    if os.name == "nt":
        bash = git_bash_bin()
        if bash is not None and str(bash) not in env.get("PATH", ""):
            env["PATH"] = str(bash) + os.pathsep + env.get("PATH", "")
    if os.environ.get("SIGNET_STATE_REPO", "").strip():
        env["SIGNET_STATE_REPO"] = os.environ["SIGNET_STATE_REPO"].strip()
    env.update(extra or {})
    return env


def collect_quick(platform):
    """`python -m tests.run quick --collect-only` 的 count（唯一计数口径）。"""
    result = run_python(["-m", "tests.run", "quick", "--collect-only"], platform,
                        env=clean_env(platform), timeout=240)
    for line in reversed((result.stdout or "").strip().splitlines()):
        try:
            payload = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(payload, dict) and "count" in payload:
            return payload.get("count"), result.returncode
    return None, result.returncode


def discover_case_ids(platform, layer="quick"):
    """某层实际收集到的 unittest id 全集（自证锚的分母口径）。"""
    script = (
        "import json,sys;"
        "sys.path.insert(0, r'%s');"
        "from tests.run import collect_cases;"
        "print(json.dumps(sorted(c.id() for c in collect_cases(%r))))" % (platform, layer)
    )
    result = run_python(["-c", script], platform, env=clean_env(platform), timeout=240)
    for line in reversed((result.stdout or "").strip().splitlines()):
        try:
            payload = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(payload, list):
            return payload
    fixture_bail("无法枚举 %s 层收集面: rc=%s stderr=%s"
                 % (layer, result.returncode, (result.stderr or "")[-240:]))
    raise AssertionError("unreachable")


def unittest_module(platform, module, timeout=600, env=None):
    """在平台仓跑 unittest 模块，返回 (rc, 末 6 行文本)。"""
    result = run_python(["-m", "unittest", module], platform,
                        env=env or clean_env(platform), timeout=timeout)
    tail = "\n".join(((result.stderr or "") + "\n" + (result.stdout or "")).splitlines()[-6:])
    return result.returncode, tail


def load_source(path):
    return Path(path).read_text(encoding="utf-8")


def workspaces_anchor_modules(platform):
    """REQ-6 判据集合：tests/*.py 中 AST 含 `… / "workspaces" / …` 锚路径段的模块名。

    纯静态、不跑测试、不看目录在不在——判定的是「结果层锚定出生层」这一**形态**，
    而非某次运行的红名单（形态即缺陷：被 .git/info/exclude 排除的根在 clean checkout
    必缺席）。禁写死件数/名单（§2.5 同纪律）：扩案/改名后集合自动跟随。
    """
    modules = []
    for path in sorted((platform / "tests").glob("*.py")):
        try:
            tree = ast.parse(load_source(path))
        except (SyntaxError, UnicodeDecodeError):
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
                def flat(n):
                    if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Div):
                        return flat(n.left) + flat(n.right)
                    if isinstance(n, ast.Constant) and isinstance(n.value, str):
                        return [n.value]
                    return []

                if "workspaces" in flat(node):
                    modules.append(path.stem)
                    break
    return sorted(set(modules))


def git(*args, cwd=None):
    result = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True,
                            text=True, encoding="utf-8", errors="replace", timeout=120)
    return result.returncode, (result.stdout or "").strip(), (result.stderr or "").strip()


def clean_checkout(platform, scratch_dir):
    """HEAD 的干净检出（REQ-6 硬验收门面：workspaces/ 天然缺席——该根未入 HEAD 树）。

    机制 = `git clone --no-hardlinks <platform> <tmp>`（HEAD 检出自本地路径，零网络、
    不写平台仓一字节）：与卡面 `git worktree add --detach` 的 tracked 面等价，而
    worktree 会把元数据写进平台仓 .git/worktrees/——verify 现场不许。
    **检出面必须含 .git**（实证教训：git archive 裸解包无 .git 时，
    test_t40_signet_legacy_parity 的活体 conformance 两路 anonymous GET 假红 400；
    clone/worktree 均绿）。HEAD 对账不符即 fixture bail。
    """
    target = Path(scratch_dir)
    if target.exists():
        shutil.rmtree(target, ignore_errors=True)
    target.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(["git", "clone", "-q", "--no-hardlinks", str(platform), str(target)],
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=600)
    if proc.returncode != 0:
        fixture_bail("干净检出 clone 失败：%s" % (proc.stderr or "")[:240])
    if git("rev-parse", "HEAD", cwd=target)[1] != git("rev-parse", "HEAD", cwd=platform)[1]:
        fixture_bail("检出面 HEAD 与平台仓不一致")
    if not (target / "tests").is_dir():
        fixture_bail("检出解出后不含 tests/：%s" % target)
    if (target / "workspaces").exists() and any((target / "workspaces").iterdir()):
        fail_note = "克隆面竟含 workspaces/ 内容（HEAD 被塞草稿？）"
        fail(fail_note)
    return target


def untracked_anchor_paths(platform):
    """HEAD 树内的 workspaces/ 条目（应为空——REQ-6 缺陷的 git 侧定义）。"""
    rc, out, _err = git("ls-tree", "-r", "--name-only", "HEAD", "--", "workspaces",
                        cwd=platform)
    return out


def count_test_methods(path):
    """AST 取 TestCase 测试方法数（钉名数量口径，禁手数——hints T21 教训）。"""
    tree = ast.parse(load_source(path))
    total = 0
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            total += sum(1 for item in node.body
                         if isinstance(item, ast.FunctionDef)
                         and item.name.startswith("test"))
    return total


def ensure_platform_on_path(platform):
    root = str(platform)
    if root not in sys.path:
        sys.path.insert(0, root)


__all__ = [
    "fail", "fixture_bail", "settle", "platform_repo", "state_repo",
    "self_anchor_index", "sha256_file", "run_python", "clean_env", "git_bash_bin",
    "collect_quick", "discover_case_ids", "unittest_module", "load_source",
    "count_test_methods", "ensure_platform_on_path",
    "workspaces_anchor_modules", "clean_checkout", "git", "untracked_anchor_paths",
]
