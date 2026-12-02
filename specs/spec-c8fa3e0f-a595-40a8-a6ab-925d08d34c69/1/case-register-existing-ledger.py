"""AC-02（must，目标红→修后绿）：注册既有账本仓硬拒（§15 #90，数据破坏级）。

背景（设计稿 §15 #90 仿真铁证 c2cd4c3）：register_project 对含既有项目账本的仓
会推「Bootstrap project skeleton」提交——project.json 身份改写、events.jsonl 清成
骨架、requirements/specs 整目录删除、hints.md 覆盖。机理：探测克隆 --no-checkout
后 checkout 不填充工作树，骨架 write_text 无条件覆盖 + git add -A 把「HEAD 已跟踪
但工作树缺席」的全部路径暂存为删除。

探针面（派活卡机测锚落地，三探针）：
- F1 拒止：异账本夹具仓（project.json 异 project_id + events.jsonl 3 行 +
  requirements/specs 既有内容）→ 必须拒 project.existing_ledger（人话+迁移指引），
  且零 push（远端 main sha 不变、events.jsonl 3 行原样）、零注册残留（注册表空、
  无克隆目录）。〔基线红=应拒未拒：注册成功+骨架提交毁账（sha 变、events 3→1、
  注册表/克隆残留）——毁账实测值写入 failures 作证据〕
- F2 回归：全新空仓 → 注册成功（record/克隆/远端单笔骨架提交/六件骨架路径/
  project.json 新 id/events 首笔 registered）——基线与修后均须绿。
- F3 显式 add 锚：非账本既有内容仓（README.md 一笔在先、无 project.json）→
  注册成功且骨架提交只触六件骨架路径、README 提交与内容原样在史——
  〔基线红=add -A 把 README 暂存为删除（与 #90 同机理的毁伤面）〕修后绿。

全部 git 远端=file:// 本地 bare 夹具（零网络零凭据），注册表/克隆落临时 HOME。
"""
import json
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t35_common import (  # noqa: E402
    SKELETON_FILES_PIN, file_url, fixture_fail, git, isolated_home,
    load_module, make_bare, make_ledger_remote, register_with_retry,
    remote_head, remote_show, report,
)

FOREIGN_ID = "project-foreign-ledger-t35"
FOREIGN_LEDGER = {
    "project.json": json.dumps({
        "project_id": FOREIGN_ID, "name": "异账本夹具", "owner": "owner-foreign",
        "created_at": "2026-01-01T00:00:00.000Z",
    }, ensure_ascii=False, sort_keys=True) + "\n",
    "events/events.jsonl": (
        '{"event_type":"project.registered","n":1}\n'
        '{"event_type":"task.created","n":2}\n'
        '{"event_type":"task.closed","n":3}\n'
    ),
    "requirements/existing-req.md": "---\nrequirement_id: existing-req\n---\n\n# 既有需求\n",
    "specs/existing-spec/spec.json": '{"spec_id": "existing-spec"}\n',
    "hints.md": "# 异账本 hints（既有内容，不得覆盖）\n",
    "README.md": "# 异账本仓 README\n",
}


def _register(projects, name, state_remote, code_remote, home_root):
    # file:// 传输形态（与 T17 测试同型）；Windows 下含只读 git 对象的克隆在
    # shutil.move 处与杀毒/索引器扫描竞争（WinError 5 瞬时锁，#56 同族）——
    # register_with_retry 重试+清残留，POSIX 无此面（重试空转）。
    return register_with_retry(
        projects,
        lambda: projects.register_project(
            name, file_url(state_remote), file_url(code_remote), None,
            f"owner-{name}", str(home_root / "platform-root"),
            str(home_root / "bound-none"), "project-builtin-fixed",
        ),
        home_root,
    )


def _skeleton_commit_paths(remote, rev="main"):
    out = git(remote, "show", "--pretty=", "--name-only", rev).stdout
    return sorted(line.strip() for line in out.splitlines() if line.strip())


def main():
    started = time.monotonic()
    case = "case-register-existing-ledger"
    failures = []

    try:
        projects = load_module("aidev.projects")
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"夹具 import aidev.projects 失败：{error!r}", started, case)

    # ------------------------------------------------------------------ F1 拒止
    try:
        with isolated_home() as home_root:
            remote, seed_head = make_ledger_remote(home_root, "f1-state.git", FOREIGN_LEDGER)
            code_remote = make_bare(home_root, "f1-code.git")
            rejected = None
            try:
                _register(projects, "t35-f1", remote, code_remote, home_root)
            except Exception as error:  # noqa: BLE001
                rejected = error
            if rejected is None:
                failures.append("F1 应拒未拒：注册含异 project_id 账本的仓竟成功（#90 毁账路径在场）")
            elif getattr(rejected, "code", None) != "project.existing_ledger":
                failures.append(f"F1 拒止错误码非 project.existing_ledger：{getattr(rejected, 'code', None)!r}"
                                f"（{rejected}）")
            head_after = remote_head(remote)
            events_after = remote_show(remote, "main:events/events.jsonl")
            events_lines = len([ln for ln in (events_after or "").splitlines() if ln.strip()])
            if rejected is None:
                # 基线毁账实证（证据面，非额外断言）：sha 变化 + events 清成骨架 + 身份改写。
                destroyed = []
                if head_after != seed_head:
                    destroyed.append(f"远端 main 被推进（{seed_head[:8]}→{(head_after or '')[:8]}）")
                if events_lines != 3:
                    destroyed.append(f"events.jsonl 3 行→{events_lines} 行")
                rewritten = remote_show(remote, "main:project.json") or ""
                if FOREIGN_ID not in rewritten:
                    destroyed.append("project.json 身份被改写")
                if destroyed:
                    failures.append(f"F1 毁账实证（#90 仿真同机理）：{'；'.join(destroyed)}")
            else:
                if head_after != seed_head:
                    failures.append(f"F1 拒止后远端仍被写：main {seed_head[:8]}→{(head_after or '')[:8]}")
                if events_lines != 3:
                    failures.append(f"F1 拒止后远端 events.jsonl 行数变：3→{events_lines}")
            residue = []
            try:
                registry = projects.load_registry()
                if registry:
                    residue.append(f"注册表残留 {sorted(registry)}")
            except Exception as error:  # noqa: BLE001
                residue.append(f"注册表读取异常：{error!r}")
            clones_root = projects.clones_root()
            if clones_root.is_dir() and any(clones_root.iterdir()):
                residue.append(f"克隆目录残留：{[p.name for p in clones_root.iterdir()]}")
            if residue:
                failures.append(f"F1 零注册残留断言失败：{'；'.join(residue)}")
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"F1 探针执行异常：{error!r}", started, case)

    # ------------------------------------------------------------------ F2 回归
    try:
        with isolated_home() as home_root:
            remote = make_bare(home_root, "f2-state.git")
            code_remote = make_bare(home_root, "f2-code.git")
            try:
                record = _register(projects, "t35-f2", remote, code_remote, home_root)
            except Exception as error:  # noqa: BLE001
                return fixture_fail(f"F2 全新空仓注册失败（回归基线即破）：{getattr(error, 'code', None)!r} {error}",
                                    started, case)
            pid = record.get("project_id") or ""
            if not pid.startswith("project-"):
                failures.append(f"F2 project_id 形态异常：{pid!r}")
            if not (projects.clone_dir(pid) / ".git").exists():
                failures.append(f"F2 服务端克隆未建立：{projects.clone_dir(pid)}")
            count = git(remote, "rev-list", "--count", "main").stdout.strip()
            if count != "1":
                failures.append(f"F2 空仓远端应恰一笔骨架提交，实际 {count}")
            paths = _skeleton_commit_paths(remote)
            if paths != sorted(SKELETON_FILES_PIN):
                failures.append(f"F2 骨架提交路径集非六件钉值：{paths}")
            document = json.loads(remote_show(remote, "main:project.json") or "{}")
            if document.get("project_id") != pid:
                failures.append(f"F2 远端 project.json 身份非新 id：{document.get('project_id')!r} != {pid!r}")
            events = (remote_show(remote, "main:events/events.jsonl") or "").strip().splitlines()
            if not (len(events) == 1 and "project.registered" in events[0]):
                failures.append(f"F2 远端 events.jsonl 非单笔 registered：{events!r}")
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"F2 探针执行异常：{error!r}", started, case)

    # ------------------------------------------------------------------ F3 显式 add 锚
    try:
        with isolated_home() as home_root:
            readme = "# 既有 README（非账本内容，注册不得毁伤）\n"
            remote, seed_head = make_ledger_remote(home_root, "f3-state.git", {"README.md": readme})
            code_remote = make_bare(home_root, "f3-code.git")
            try:
                _register(projects, "t35-f3", remote, code_remote, home_root)
            except Exception as error:  # noqa: BLE001
                return fixture_fail(f"F3 非账本既有内容仓注册失败：{getattr(error, 'code', None)!r} {error}",
                                    started, case)
            count = git(remote, "rev-list", "--count", "main").stdout.strip()
            if count != "2":
                failures.append(f"F3 远端历史应=seed+骨架两笔，实际 {count}（seed={seed_head[:8]}）")
            paths = _skeleton_commit_paths(remote)
            if paths != sorted(SKELETON_FILES_PIN):
                failures.append(f"F3 骨架提交路径集越出六件钉值（git add -A 毁伤面，#90 同机理）：{paths}")
            preserved = remote_show(remote, "main:README.md")
            if preserved != readme:
                failures.append(f"F3 README 内容未原样保留：{(preserved or '（缺席）')[:120]!r}")
            first = git(remote, "rev-list", "--max-parents=0", "main").stdout.strip()
            if first != seed_head:
                failures.append(f"F3 既有 seed 提交不在史：{first[:8]} != {seed_head[:8]}")
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"F3 探针执行异常：{error!r}", started, case)

    return report(not failures, failures, started, case=case)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:  # noqa: BLE001
        print(json.dumps({"ok": False, "failures": [f"意外异常：{error!r}"], "stage": "fixture"},
                         ensure_ascii=False))
        sys.exit(1)
