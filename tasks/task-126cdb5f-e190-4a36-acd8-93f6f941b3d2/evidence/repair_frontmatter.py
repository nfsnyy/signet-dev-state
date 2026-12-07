# -*- coding: utf-8 -*-
"""修复 T41 权威账本 task.md 的 frontmatter 开栏（operator 专用工具，agent 不代跑）。

起因：commit 57fb49b（2026-12-07 15:02:04 +08:00，"chore(t41): init-task 后补 frontmatter
旗标"）把开栏 `---\\n{` 写成 `---{`（偏移 3 处少一个 0x0A），aidev/taskfile.loads 一律拒
task.invalid_frontmatter，claim/status/block/package 全灭。

最小修复 = 在偏移 3 插入一个 0x0A 字节；JSON 内容与正文一字不动。
修复后字节与 aidev.taskfile.dumps(metadata, body) 逐字节相同（已由 dry-run 验证）。

用法：
    python repair_frontmatter.py            # 只诊断，不写盘（默认）
    python repair_frontmatter.py --apply    # 写盘（operator 执行）
"""
import argparse
import hashlib
import pathlib
import sys

TASK_ID = "task-126cdb5f-e190-4a36-acd8-93f6f941b3d2"
RELPATH = pathlib.PurePath("tasks") / TASK_ID / "task.md"
DEFAULT_REPO = pathlib.Path("C:/myFolder/dsh/ai-registry/辅助开发平台/signet-dev-state")

sys.path.insert(0, "C:/myFolder/dsh/ai-registry/辅助开发平台/iteration-1")
from aidev import taskfile  # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=pathlib.Path, default=DEFAULT_REPO)
    parser.add_argument("--apply", action="store_true", help="写盘修复（默认只诊断）")
    args = parser.parse_args()

    path = args.repo / RELPATH
    raw = path.read_bytes()
    print("target            :", path)
    print("current sha256    :", hashlib.sha256(raw).hexdigest())
    print("first 8 bytes     :", raw[:8])

    if raw[:4] == b"---\n":
        try:
            taskfile.loads(raw)
            print("verdict           : 已是合法 frontmatter，无需修复（未写盘）")
            return 0
        except Exception as exc:  # noqa: BLE001
            print("verdict           : 开栏正常但解析失败，非本工具处置范围：", exc)
            return 2

    fixed = b"---\n" + raw[3:]
    meta, body = taskfile.loads(fixed)
    canonical = taskfile.dumps(meta, body)
    print("repaired sha256   :", hashlib.sha256(fixed).hexdigest())
    print("repaired bytes    :", len(raw), "->", len(fixed), "(insert 1 x 0x0A @ offset 3)")
    print("== canonical dumps:", canonical == fixed)
    print("JSON 内容未改动   :", json_equal(meta, raw, fixed))
    print("正文未改动        :", body.encode("utf-8") in raw)
    print("解析结果          : state=%s spec_pin=%s lease_by=%s req_items=%s code_class=%s"
          % (meta["state"], meta["spec_pin"], (meta["lease"] or {}).get("claimed_by"),
             ",".join(meta["req_items"]), meta.get("code_class")))

    if not args.apply:
        print("mode              : DRY-RUN（未写盘）；确认无误后加 --apply")
        return 0
    path.write_bytes(fixed)
    print("mode              : APPLIED，已写盘")
    print("re-read parses OK :", bool(taskfile.loads(path.read_bytes())[0]["task_id"]))
    print("提示：提交前请 operator 自查 git diff 仅此一个字节位移，"
          "并按既有簿记口径 commit（本案披露：修复 57fb49b 的开栏损坏）。")
    return 0


def json_equal(meta, raw, fixed):
    import json
    end_old = raw.find(b"\n---\n")
    try:
        old = json.loads(raw[3:end_old].decode("utf-8"))
    except Exception:  # noqa: BLE001
        return "旧开栏缺换行，JSON 体本身可解析且与新件相同: " + str(
            json.loads(fixed[4:fixed.find(b"\n---\n", 4)].decode("utf-8")) == meta)
    return str(old == meta)


if __name__ == "__main__":
    raise SystemExit(main())
