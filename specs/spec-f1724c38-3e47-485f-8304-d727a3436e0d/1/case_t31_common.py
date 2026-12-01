"""T31 公共夹具：平台仓定位、私有 HOME、绑定仓、CLI 动词集提取、§2.4 stage 纪律。

起草纪律（对应验收卡 verify_notes / 三件套编写规范 §2.4）：
- 平台仓一律从 SIGNET_PLATFORM_REPO 定位（禁硬编码绝对路径）；
- 需要服务端数据目录隔离的案（AC-04）先把 USERPROFILE/HOME 指到临时 HOME，
  绑定仓 origin 挂 bare sink，编排真实写案级绑定仓、随案即弃；
- 终态 verdict：ok:true 必带 stage=assert；fixture 前置失败一律
  ok:false+stage=fixture；目标红=真实断言失败（ok:false+stage=assert）。
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

VERB_CACHE = {}


def rehome_private_home(prefix):
    """case 进程私有 HOME（服务端数据目录隔离）；须在 load_aidev 之前调用。"""
    home = Path(tempfile.mkdtemp(prefix=prefix))
    os.environ["USERPROFILE"] = str(home)
    os.environ["HOME"] = str(home)
    os.environ["HOMEDRIVE"] = "C:"
    os.environ["HOMEPATH"] = str(home)
    return home


def platform_root():
    return Path(os.environ["SIGNET_PLATFORM_REPO"])


def load_aidev():
    root = str(platform_root())
    if root not in sys.path:
        sys.path.insert(0, root)
    import aidev
    return aidev


def read_platform_text(relative):
    path = platform_root() / relative
    if not path.is_file():
        raise FileNotFoundError(f"平台仓文件不在场：{relative}")
    return path.read_text(encoding="utf-8")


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


def assert_tokens(text, present, absent, label, failures):
    """静态锚：present 逐条在场、absent 逐条缺席（bool 显式包裹，P1 教训）。"""
    for token in present:
        if not bool(token in text):
            failures.append(f"{label} 在场锚缺席：{token!r}")
    for token in absent:
        if bool(token in text):
            failures.append(f"{label} 缺席锚仍在：{token!r}")


def make_bound_repo(root: Path):
    """bare sink + 绑定克隆 + project.json + 需求正文 + hints.md + origin/push。"""
    sink = root / "sink.git"
    bound = root / "bound-state"
    subprocess.run(["git", "init", "--bare", "--initial-branch=main", str(sink)],
                   check=True, capture_output=True)
    subprocess.run(["git", "init", "--initial-branch=main", str(bound)],
                   check=True, capture_output=True)
    (bound / "project.json").write_text(
        json.dumps({"project_id": "project-t31-fixture", "name": "t31-fixture",
                    "owner": "owner-t31o"}) + "\n",
        encoding="utf-8")
    requirement_dir = bound / "requirements" / "remote-platform-usage"
    requirement_dir.mkdir(parents=True)
    (requirement_dir / "requirement.md").write_text(
        "---\nrequirement_id: remote-platform-usage\ntitle: T31 fixture\nstatus: confirmed\n---\n\n"
        "## 判据条目\n\n- REQ-1：夹具需求正文行\n- REQ-8：夹具需求正文行\n",
        encoding="utf-8")
    (bound / "hints.md").write_text("# t31 夹具 hints\n\n- 夹具经验行\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(bound), "add", "-A"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(bound), "-c", "user.name=t31-fixture",
                    "-c", "user.email=t31@fixture.local", "commit", "-m", "init"],
                   check=True, capture_output=True)
    subprocess.run(["git", "-C", str(bound), "remote", "add", "origin", str(sink)],
                   check=True, capture_output=True)
    subprocess.run(["git", "-C", str(bound), "push", "-u", "origin", "main"],
                   check=True, capture_output=True)
    return bound
