"""case-skill-separate：AC-04 must-not——skill 单独下载通道不回归，客户端 zip 不含 skill。

in-proc TestClient（私有 HOME + 临时绑定仓）。探针全集：
  1. GET /api/skill 匿名 200（现行即绿）；
  2. skill 首行标识锚定 ^<!-- signet-skill v{version}@{commit} -->$（现行即绿）；
  3. GET /api/client/download 匿名 200 且 zip 条目不得含 SKILL.md 或 skills/
     前缀（端点缺失时记红：客户端下载能力未落地）。

基线：探针 1-2 绿，探针 3 红（HTTP 401）。
"""

import json
import os
import re
import sys
import tempfile
import time
import zipfile
import io
from pathlib import Path

_PRIVATE_HOME = tempfile.mkdtemp(prefix="t22-skill-home-")
os.environ["USERPROFILE"] = _PRIVATE_HOME
os.environ["HOME"] = _PRIVATE_HOME
os.environ["HOMEDRIVE"] = "C:"
os.environ["HOMEPATH"] = _PRIVATE_HOME

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t22_common import make_bound_repo, load_aidev, report  # noqa: E402

MARKER = re.compile(r"^<!-- signet-skill v[^@]+@[0-9a-f]{7,40} -->\n?$")


def main():
    started = time.monotonic()
    failures = []
    aidev = load_aidev()
    from aidev.web.app import create_app
    from starlette.testclient import TestClient

    temporary = tempfile.TemporaryDirectory(prefix="t22-skill-")
    bound = make_bound_repo(Path(temporary.name))
    client = TestClient(create_app(str(bound)))

    response = client.get("/api/skill")
    if not bool(response.status_code == 200):
        failures.append(f"GET /api/skill 匿名应 200，实际 HTTP {response.status_code}")
    else:
        first_line = response.text.split("\n", 1)[0]
        if not bool(MARKER.match(first_line)):
            failures.append(f"skill 首行标识不符锚点: {first_line[:120]!r}")

    download = client.get("/api/client/download")
    if not bool(download.status_code == 200):
        failures.append(f"GET /api/client/download 匿名应 200，实际 HTTP {download.status_code}（端点缺失或未公开）")
    elif not bool(zipfile.is_zipfile(io.BytesIO(download.content))):
        failures.append("下载体不是合法 zip")
    else:
        names = zipfile.ZipFile(io.BytesIO(download.content)).namelist()
        leaked = [name for name in names if "SKILL" in name or name.startswith("skills/")]
        if not bool(leaked == []):
            failures.append(f"客户端 zip 不得携带 skill（skill 单独下载），实际含: {leaked}")
    temporary.cleanup()
    return report(True, failures, started)


if __name__ == "__main__":
    sys.exit(main())
