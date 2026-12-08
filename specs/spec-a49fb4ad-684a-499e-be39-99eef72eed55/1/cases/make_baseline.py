# -*- coding: utf-8 -*-
"""生成 T41 冻结面/引擎面基线快照资产（起草轮取证，只读，勿手改）。

两类基线：
- frozen_specs：REQ-1/REQ-5 must-not 触碰面——两份冻结规格目录内**全部文件**的
  {相对路径: sha256}（自证锚量纲：文件集合 + 哈希集合，不用计数）。
- engine_face：REQ-4 client zip 重发行豁免依据——conformance/specs/distribution
  三件引擎面文件的 sha256（零改动即豁免，须重发则改判）。

用法（幂等重写）：
    python -X utf8 make_baseline.py            # 写 cases/frozen-baseline.json
"""
import datetime
import hashlib
import json
import subprocess
from pathlib import Path


def git_revision(repository):
    result = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=str(repository),
                            capture_output=True, text=True, timeout=60)
    return result.stdout.strip() or "unknown"

OUTER = Path(__file__).resolve().parents[4]   # 辅助开发平台/
STATE = OUTER / "signet-dev-state"
ITER = OUTER / "iteration-1"
OUT = Path(__file__).resolve().parent / "frozen-baseline.json"

SPEC_DIRS = [
    STATE / "specs" / "spec-1d5032be-134e-4913-aa5b-0c923af35adb",
    STATE / "specs" / "spec-36b34c92-f195-4a46-901b-64d33b836902",
]
ENGINE_FILES = [
    ITER / "aidev" / "conformance.py",
    ITER / "aidev" / "specs.py",
    ITER / "aidev" / "distribution.py",
]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    frozen = {}
    for base in SPEC_DIRS:
        if not base.is_dir():
            raise SystemExit("冻结规格目录缺席：%s" % base)
        for path in sorted(base.rglob("*")):
            if path.is_file():
                frozen["%s/%s" % (base.name, path.relative_to(base).as_posix())] = sha(path)
    engine = {}
    for path in ENGINE_FILES:
        if not path.is_file():
            raise SystemExit("引擎面文件缺席：%s" % path)
        engine[path.relative_to(ITER).as_posix()] = sha(path)
    document = {
        "schema": 1,
        "note": "T41 起草轮基线快照（agent-t41 生成，只读取证；REQ-1/REQ-4/REQ-5 must-not 面锚）",
        "captured_at_utc": datetime.datetime.now(datetime.timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"),
        "state_repo_revision": git_revision(STATE),
        "platform_repo_revision": git_revision(ITER),
        "frozen_specs": frozen,
        "engine_face": engine,
    }
    OUT.write_text(json.dumps(document, ensure_ascii=False, sort_keys=True, indent=1) + "\n",
                   encoding="utf-8", newline="\n")
    print("written:", OUT)
    print("frozen files:", len(frozen), "| engine files:", len(engine))
    for key in sorted(frozen):
        print("  F", key, frozen[key][:16])
    for key in sorted(engine):
        print("  E", key, engine[key][:16])


if __name__ == "__main__":
    main()
