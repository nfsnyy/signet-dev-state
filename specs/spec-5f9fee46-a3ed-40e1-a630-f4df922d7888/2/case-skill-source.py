"""case-skill-source：skill 唯一事实源三处分发同源、标识行注入与第二份拷贝禁令（REQ-1/AC-01 + AC-04 锚点，规格目标红）。

in-proc 直调（临时 git 状态仓夹具 + 临时平台仓夹具 + 进程内临时 HOME 与
SIGNET_PLATFORM_REPO）。断言：
  · aidev.distribution.read_skill(platform_root) 输出 = 标识行 + 平台仓
    skills/aidev-agent/SKILL.md 文件原文字节（非标识部分逐字节相等）；
  · 标识行首行格式 <!-- signet-skill v{version}@{commit} -->，version 等于
    aidev.__version__，commit 等于平台仓 HEAD 短哈希（>=7 位）；
  · 三处分发同源：read_skill 输出 == 任务包 skill.content == 任务包
    workspace_files[\".signet-skill.md\"]；
  · 第二份拷贝禁令：平台仓与状态仓 git ls-files 全量恰无第二份 SKILL.md。
现行平台无 aidev.distribution 模块、任务包无 skill 字段：本案起草期红。
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PLATFORM = r"C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1"
STATE_REPO = r"C:\myFolder\dsh\ai-registry\辅助开发平台\signet-dev-state"
sys.path.insert(0, PLATFORM)

SKILL_REL = Path("skills") / "aidev-agent" / "SKILL.md"
MARKER = re.compile(r"^<!-- signet-skill v([^@]+)@([0-9a-f]{7,40}) -->$")


def git(repo, *arguments, check=True):
    return subprocess.run(["git", "-C", str(repo), *arguments],
                          capture_output=True, text=True, check=check)


def git_output(repo, *arguments):
    return git(repo, *arguments).stdout


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t15-src-") as temporary:
        os.environ["HOME"] = temporary
        os.environ["USERPROFILE"] = temporary
        os.environ["HOMEDRIVE"] = "C:"
        os.environ["HOMEPATH"] = temporary

        platform_root = Path(temporary) / "platform"
        (platform_root / SKILL_REL.parent).mkdir(parents=True)
        shutil.copyfile(Path(PLATFORM) / SKILL_REL, platform_root / SKILL_REL)
        os.environ["SIGNET_PLATFORM_REPO"] = str(platform_root)

        # 临时状态仓 + 一个 fixture 任务（供 build_task_package 使用）
        repo = Path(temporary) / "repo"
        repo.mkdir()
        init = subprocess.run(["git", "init", str(repo)], capture_output=True, text=True)
        if init.returncode != 0:
            print(json.dumps({"ok": False, "failures": ["git init 失败: " + init.stderr]}, ensure_ascii=False))
            sys.exit(1)
        git(repo, "config", "user.name", "t15-probe")
        git(repo, "config", "user.email", "t15-probe@example.invalid")
        (repo / "hints.md").write_text("t15 probe hints\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "hints")

        try:
            from aidev.distribution import read_skill
        except ImportError as error:
            failures.append("缺 aidev.distribution 模块（read_skill 未落地）: " + str(error))
            read_skill = None

        if read_skill is not None:
            document = read_skill(str(platform_root))
            if not bool(set(["version", "commit", "content"]) <= set(document)):
                failures.append(f"read_skill 输出应含 version/commit/content 键，实际 {sorted(document)}")
            else:
                raw = (platform_root / SKILL_REL).read_text(encoding="utf-8")
                content = document["content"]
                first_line, _, rest = content.partition("\n")
                match = MARKER.match(first_line)
                if not bool(match):
                    failures.append(f"首行应含 signet-skill 标识行，实际: {first_line[:120]}")
                else:
                    import aidev
                    if not bool(match.group(1) == aidev.__version__):
                        failures.append(f"标识版本应=aidev.__version__({aidev.__version__})，实际 {match.group(1)}")
                    head = git_output(PLATFORM, "rev-parse", "HEAD").strip()
                    if not bool(match.group(2) == head[:7] and match.group(2) == document["commit"]):
                        failures.append(f"标识 commit 应=平台仓 HEAD 短哈希({head[:7]})，实际 {match.group(2)}")
                    if not bool(document["version"] == aidev.__version__):
                        failures.append(f"read_skill version 应=aidev.__version__，实际 {document['version']}")
                if not bool(rest == raw):
                    failures.append("read_skill 输出非标识部分应与仓内文件逐字节一致")
                if not bool(content.startswith("<!-- signet-skill v")):
                    failures.append("分发全文首行应为 signet-skill 标识行（AC-04 锚点）")

                # 三处分发同源：任务包 skill 字段 + .signet-skill.md
                from aidev.service import build_task_package, init_task
                from aidev.taskfile import read_task
                workspace = Path(temporary) / "ws"
                created = init_task(str(repo), str(workspace), "同源探针", "skill-distribution",
                                    "nfsnyy", "spec-t15")
                metadata, body = read_task(repo / "tasks" / created["task_id"] / "task.md")
                package = build_task_package(str(repo), metadata, body)
                skill = package.get("skill")
                if not bool(isinstance(skill, dict) and set(skill) == {"version", "content"}):
                    failures.append(f"任务包应含恰两键 skill 字段，实际 {skill!r:.200}")
                else:
                    if not bool(skill["content"] == content):
                        failures.append("任务包 skill.content 应与 read_skill 输出逐字节一致（三处同源）")
                landed = (package.get("workspace_files") or {}).get(".signet-skill.md")
                if not bool(isinstance(landed, str) and landed == content):
                    failures.append("workspace_files[\".signet-skill.md\"] 应与 read_skill 输出逐字节一致（三处同源）")

        # 第二份拷贝禁令（只读扫描真仓；operator 的 skills/aidev-operator/SKILL.md 为
        # 另一技能正本，不在本禁令范围——只锚 aidev-agent skill 的第二份拷贝）
        for label, root in (("平台仓", PLATFORM), ("状态仓", STATE_REPO)):
            if not Path(root).is_dir():
                continue
            listed = [line for line in git_output(root, "ls-files").splitlines()
                      if line.endswith("aidev-agent/SKILL.md")]
            expected = ["skills/aidev-agent/SKILL.md"] if label == "平台仓" else []
            if not bool(sorted(listed) == sorted(expected)):
                failures.append(f"{label}出现第二份 skill 拷贝: {listed}")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
