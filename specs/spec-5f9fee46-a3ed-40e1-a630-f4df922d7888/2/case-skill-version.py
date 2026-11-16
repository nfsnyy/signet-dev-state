"""case-skill-version：版本护栏两层机测——标识锚点 + 自检纯函数（REQ-4/AC-04、AC-05 safety-veto，规格目标红）。

in-proc 直调（临时平台仓夹具 + logging 捕获），不启动真实服务。argv 分部
（fixtures 共享本文件）：
  anchor（AC-04）：真仓 SKILL.md 现行文件不自带标识行（标识由 read_skill
    注入，commit 自指悖论）；注入模拟标识行（aidev.__version__@平台仓 HEAD
    短哈希）后应通过一致性校验；标识行格式 ^<!-- signet-skill v{version}@
    {commit} -->$ 锚定；
  guard（AC-05 safety-veto）：aidev.skillguard.check_skill_version_alignment(
    skill_text, version, commit)（钉名）四类漂移模式（版本不符 / commit 不符 /
    标识缺失 / 标识不可解析）→ 均返回含 reason 的漂移报告 dict，一致 → None；
    aidev.web.server.startup_skill_check(platform_root=None)（钉名）漂移平台仓
    返回漂移 dict 并打 WARNING 级日志（不得静默），一致平台仓返回 None 且无
    WARNING；server.py 启动路径源码引用 startup_skill_check（接线锚）。
现行平台无 aidev/skillguard.py、无 startup_skill_check、真仓 skill 无标识行：本案起草期红。
"""
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PLATFORM = r"C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1"
sys.path.insert(0, PLATFORM)

SKILL_REL = Path("skills") / "aidev-agent" / "SKILL.md"
MARKER = re.compile(r"^<!-- signet-skill v([^@]+)@([0-9a-f]{7,40}) -->\n?$", re.MULTILINE)


def git(repo, *arguments, check=True):
    return subprocess.run(["git", "-C", str(repo), *arguments],
                          capture_output=True, text=True, check=check)


def with_marker(version, commit, body="# skill\n"):
    return f"<!-- signet-skill v{version}@{commit} -->\n" + body


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    part = sys.argv[1] if len(sys.argv) > 1 else "all"
    if part not in ("all", "anchor", "guard"):
        print(json.dumps({"ok": False, "failures": [f"未知分部: {part}"]}, ensure_ascii=False))
        sys.exit(1)
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t15-ver-") as temporary:
        os.environ["HOME"] = temporary
        os.environ["USERPROFILE"] = temporary
        os.environ["HOMEDRIVE"] = "C:"
        os.environ["HOMEPATH"] = temporary

        import aidev
        head = git(PLATFORM, "rev-parse", "HEAD").stdout.strip()
        short = head[:7]
        raw = (Path(PLATFORM) / SKILL_REL).read_text(encoding="utf-8")

        try:
            from aidev.skillguard import check_skill_version_alignment
        except ImportError as error:
            failures.append("缺 aidev/skillguard 模块（自检纯函数未落地）: " + str(error))
            check_skill_version_alignment = None

        if part in ("all", "anchor"):
            if not bool(MARKER.match(raw) is None):
                failures.append("真仓 SKILL.md 现行文件不应自带标识行（标识由 read_skill 注入，commit 自指悖论）")
            simulated = f"<!-- signet-skill v{aidev.__version__}@{short} -->\n" + raw
            match = MARKER.match(simulated)
            if not bool(match and match.group(1) == aidev.__version__ and match.group(2) == short):
                failures.append(f"注入模拟标识行格式应匹配 signet-skill v{aidev.__version__}@{short}")
            if check_skill_version_alignment is not None:
                try:
                    outcome = check_skill_version_alignment(simulated, aidev.__version__, short)
                except Exception as error:  # noqa: BLE001
                    failures.append(f"真仓注入锚点一致性校验抛 {type(error).__name__}: {error}")
                else:
                    if not bool(outcome is None):
                        failures.append(f"真仓注入锚点应通过一致性校验，实际 {outcome!r:.160}")

        if part in ("all", "guard"):
            if check_skill_version_alignment is not None:
                cases = [
                    ("一致", with_marker(aidev.__version__, short), aidev.__version__, short, None),
                    ("版本不符", with_marker("0.0.0", short), aidev.__version__, short, "dict"),
                    ("commit 不符", with_marker(aidev.__version__, "0000000"), aidev.__version__, short, "dict"),
                    ("标识缺失", "# skill\n", aidev.__version__, short, "dict"),
                    ("标识不可解析", "<!-- signet-skill 乱写 -->\n# skill\n", aidev.__version__, short, "dict"),
                ]
                for label, text, version, commit, expect in cases:
                    try:
                        outcome = check_skill_version_alignment(text, version, commit)
                    except Exception as error:  # noqa: BLE001
                        failures.append(f"{label}：纯函数抛 {type(error).__name__}: {error}")
                        continue
                    if expect is None:
                        if not bool(outcome is None):
                            failures.append(f"{label}：应返回 None，实际 {outcome!r:.160}")
                    else:
                        if not bool(isinstance(outcome, dict) and outcome.get("reason")):
                            failures.append(f"{label}：应返回含 reason 的漂移报告，实际 {outcome!r:.160}")

            try:
                from aidev.web import server as web_server
            except ImportError as error:
                failures.append("缺 aidev.web.server 模块: " + str(error))
                web_server = None
            if web_server is not None:
                if not bool(hasattr(web_server, "startup_skill_check")):
                    failures.append("aidev.web.server 缺 startup_skill_check（启动自检未落地）")
                else:
                    drift_root = Path(temporary) / "drift-platform"
                    (drift_root / SKILL_REL.parent).mkdir(parents=True)
                    (drift_root / SKILL_REL).write_text(
                        with_marker("0.0.0", "0000000"), encoding="utf-8", newline="\n")
                    ok_root = Path(temporary) / "ok-platform"
                    (ok_root / SKILL_REL.parent).mkdir(parents=True)
                    (ok_root / SKILL_REL).write_text(
                        with_marker(aidev.__version__, short), encoding="utf-8", newline="\n")

                    root_logger = logging.getLogger()
                    old_level = root_logger.level
                    root_logger.setLevel(logging.WARNING)
                    records = []

                    class _Handler(logging.Handler):
                        def emit(self, record):
                            records.append(record)

                    handler = _Handler()
                    root_logger.addHandler(handler)

                    def run_check(platform_root):
                        try:
                            return web_server.startup_skill_check(platform_root, log=logging.getLogger("signet"))
                        except TypeError:
                            return web_server.startup_skill_check(platform_root)

                    try:
                        drift_outcome = run_check(str(drift_root))
                        warnings = [r for r in records if r.levelno >= logging.WARNING]
                        if not bool(isinstance(drift_outcome, dict)):
                            failures.append(f"漂移平台仓 startup_skill_check 应返回漂移报告，实际 {drift_outcome!r:.160}")
                        if not bool(warnings):
                            failures.append("漂移平台仓 startup_skill_check 应打 WARNING 级日志（不得静默，AC-05 safety-veto）")
                        records.clear()
                        ok_outcome = run_check(str(ok_root))
                        warnings = [r for r in records if r.levelno >= logging.WARNING]
                        if not bool(ok_outcome is None):
                            failures.append(f"一致平台仓 startup_skill_check 应返回 None，实际 {ok_outcome!r:.160}")
                        if not bool(not warnings):
                            failures.append(f"一致平台仓不应产生 WARNING，实际 {[r.getMessage() for r in warnings]}")
                    finally:
                        root_logger.removeHandler(handler)
                        root_logger.setLevel(old_level)

                source = (Path(PLATFORM) / "aidev" / "web" / "server.py").read_text(encoding="utf-8")
                if not bool("startup_skill_check" in source):
                    failures.append("server.py 启动路径未引用 startup_skill_check（接线缺失）")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
