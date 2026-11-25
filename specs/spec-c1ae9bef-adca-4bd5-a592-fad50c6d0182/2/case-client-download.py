"""case-client-download：REQ-1 版本化 zip 客户端包（AC-01）与版本接口（AC-02）——规格目标红。

in-proc TestClient 打真实 ASGI 应用（私有 HOME + 临时绑定仓）。argv 分部：
  core（AC-01）：GET /api/client/download 匿名 200 且为合法 zip；钉名内容=
    aidev-agent.py / aidev-operator.py / manifest.json / 空 workspaces/ 骨架
    （workspaces/ 下不得有任何文件条目）/ 客户端模块包 signet_client/（钉名成员
    恰好 __init__.py、http.py、credentials.py、projection.py、legacy_ship.py、
    requests.py、cli.py）；manifest.json 携 client_version(str)/api_version(int)/
    files[{path,sha256}]——只覆盖文件条目，目录条目（workspaces/ 等）豁免——
    每个文件条目须列入 manifest 且哈希逐一对上；zip 不得含 SKILL.md/skills/、
    aidev/ 服务端包、server-secret、需求/规范/材料类文件；
  version（AC-02）：GET /api/client/version 匿名 200，result 恰四键
    client_version(str)/api_version(int)/sha256(64 位 hex)/size(int)；
    sha256==下载包实际字节哈希、size==字节数、版本值与包内 manifest 一致。

现行基线（e87a4801，T21 完成后 signet_client 已包化）两分部均红：端点未实现，匿名探针被凭据中间件 401 拦下。
"""

import hashlib
import io
import json
import os
import sys
import tempfile
import time
import zipfile
from pathlib import Path

_PRIVATE_HOME = tempfile.mkdtemp(prefix="t22-dl-home-")
os.environ["USERPROFILE"] = _PRIVATE_HOME
os.environ["HOME"] = _PRIVATE_HOME
os.environ["HOMEDRIVE"] = "C:"
os.environ["HOMEPATH"] = _PRIVATE_HOME

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t22_common import make_bound_repo, load_aidev, report  # noqa: E402

HEX64 = __import__("re").compile(r"^[0-9a-f]{64}$")
PINNED_ENTRIES = ("aidev-agent.py", "aidev-operator.py", "manifest.json")
PACKAGE_MEMBERS = (
    "signet_client/__init__.py",
    "signet_client/http.py",
    "signet_client/credentials.py",
    "signet_client/projection.py",
    "signet_client/legacy_ship.py",
    "signet_client/requests.py",
    "signet_client/cli.py",
)
FORBIDDEN_MARKERS = ("SKILL", "skills/", "aidev/", "server-secret", "requirement", "norms/", "materials/")


def probe_core(failures):
    load_aidev()
    from aidev.web.app import create_app
    from starlette.testclient import TestClient

    temporary = tempfile.TemporaryDirectory(prefix="t22-dl-")
    bound = make_bound_repo(Path(temporary.name))
    client = TestClient(create_app(str(bound)))
    response = client.get("/api/client/download")
    if not bool(response.status_code == 200):
        failures.append(f"GET /api/client/download 匿名应 200，实际 HTTP {response.status_code}（端点缺失或未公开）")
        temporary.cleanup()
        return None
    payload = response.content
    if not bool(zipfile.is_zipfile(io.BytesIO(payload))):
        failures.append("下载体不是合法 zip（zipfile.is_zipfile=False）")
        temporary.cleanup()
        return None
    archive = zipfile.ZipFile(io.BytesIO(payload))
    names = archive.namelist()
    for entry in PINNED_ENTRIES:
        if not bool(entry in names):
            failures.append(f"zip 缺钉名条目: {entry}（实际 {sorted(names)[:12]}...）")
    for member in PACKAGE_MEMBERS:
        if not bool(member in names):
            failures.append(f"zip 缺 signet_client/ 钉名成员: {member}")
    stray_client_files = [name for name in names
                          if name.startswith("signet_client/") and not name.endswith("/") and name not in PACKAGE_MEMBERS]
    if not bool(stray_client_files == []):
        failures.append(f"signet_client/ 包出现非钉名文件成员: {stray_client_files}")
    if not bool("signet_client/" in names or any(name.startswith("signet_client/") for name in names)):
        failures.append("zip 缺 signet_client/ 包目录")
    if not bool(any(name == "workspaces/" or name.startswith("workspaces/") for name in names)):
        failures.append("zip 缺空 workspaces/ 骨架")
    workspace_files = [name for name in names if name.startswith("workspaces/") and not name.endswith("/")]
    if not bool(workspace_files == []):
        failures.append(f"workspaces/ 骨架必须为空，实际含文件: {workspace_files}")
    for name in names:
        for marker in FORBIDDEN_MARKERS:
            if marker in name:
                failures.append(f"zip 含禁止条目 {name!r}（命中 {marker!r}）")
    if "manifest.json" in names:
        try:
            manifest = json.loads(archive.read("manifest.json").decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as error:
            failures.append(f"manifest.json 不是合法 JSON: {error}")
            manifest = None
        if isinstance(manifest, dict):
            if not bool(isinstance(manifest.get("client_version"), str) and manifest["client_version"]):
                failures.append(f"manifest.client_version 应为非空字符串，实际 {manifest.get('client_version')!r}")
            if not bool(isinstance(manifest.get("api_version"), int)):
                failures.append(f"manifest.api_version 应为整数，实际 {manifest.get('api_version')!r}")
            listed = manifest.get("files")
            if not bool(isinstance(listed, list) and listed):
                failures.append("manifest.files 应为非空清单")
                listed = []
            declared = {}
            for item in listed:
                if isinstance(item, dict) and isinstance(item.get("path"), str) and isinstance(item.get("sha256"), str):
                    declared[item["path"]] = item["sha256"]
                else:
                    failures.append(f"manifest.files 条目缺 path/sha256: {item!r}")
            for name in names:
                if name == "manifest.json" or name.endswith("/"):
                    continue
                if not bool(name in declared):
                    failures.append(f"zip 条目未列入 manifest.files: {name}")
                else:
                    actual = hashlib.sha256(archive.read(name)).hexdigest()
                    if not bool(actual == declared[name]):
                        failures.append(f"manifest 哈希不符 {name}: 声明 {declared[name][:12]}… 实际 {actual[:12]}…")
    temporary.cleanup()
    return payload


def probe_version(failures):
    load_aidev()
    from aidev.web.app import create_app
    from starlette.testclient import TestClient

    temporary = tempfile.TemporaryDirectory(prefix="t22-ver-")
    bound = make_bound_repo(Path(temporary.name))
    client = TestClient(create_app(str(bound)))
    response = client.get("/api/client/version")
    if not bool(response.status_code == 200):
        failures.append(f"GET /api/client/version 匿名应 200，实际 HTTP {response.status_code}（端点缺失或未公开）")
        temporary.cleanup()
        return None
    try:
        document = response.json()
    except ValueError:
        failures.append("版本端点响应不是 JSON")
        temporary.cleanup()
        return None
    result = document.get("result") if isinstance(document, dict) else None
    if not bool(document.get("ok") is True and isinstance(result, dict)):
        failures.append(f"版本端点响应形态应 {{ok:true,result:{{...}}}}，实际 {str(document)[:200]}")
        temporary.cleanup()
        return None
    expected_keys = {"client_version", "api_version", "sha256", "size"}
    if not bool(set(result) == expected_keys):
        failures.append(f"version.result 应恰含四键 {sorted(expected_keys)}，实际 {sorted(result)}")
    checks = [
        ("client_version", isinstance(result.get("client_version"), str) and bool(result.get("client_version"))),
        ("api_version", isinstance(result.get("api_version"), int)),
        ("sha256", isinstance(result.get("sha256"), str) and bool(HEX64.match(result.get("sha256", "")))),
        ("size", isinstance(result.get("size"), int) and result.get("size", 0) > 0),
    ]
    for label, ok in checks:
        if not bool(ok):
            failures.append(f"version.result.{label} 类型/形态不符: {result.get(label)!r}")
    download = client.get("/api/client/download")
    if bool(response.status_code == 200 and download.status_code == 200 and HEX64.match(str(result.get("sha256", "")))):
        payload = download.content
        if not bool(hashlib.sha256(payload).hexdigest() == result["sha256"]):
            failures.append("version.sha256 与下载包实际字节哈希不一致")
        if not bool(len(payload) == result["size"]):
            failures.append(f"version.size({result['size']}) 与下载包字节数({len(payload)})不一致")
        if zipfile.is_zipfile(io.BytesIO(payload)):
            manifest = json.loads(zipfile.ZipFile(io.BytesIO(payload)).read("manifest.json").decode("utf-8"))
            if not bool(manifest.get("client_version") == result["client_version"] and manifest.get("api_version") == result["api_version"]):
                failures.append("包内 manifest 版本字段与版本端点不一致")
    else:
        failures.append("无法取得下载包以核对 sha256/size（前置端点缺失）")
    temporary.cleanup()
    return result


def main():
    part = sys.argv[1] if len(sys.argv) > 1 else "all"
    if part not in ("all", "core", "version"):
        print(json.dumps({"ok": False, "failures": [f"未知分部: {part}"]}, ensure_ascii=False))
        return 1
    started = time.monotonic()
    failures = []
    if part in ("all", "core"):
        probe_core(failures)
    if part in ("all", "version"):
        probe_version(failures)
    return report(True, failures, started)


if __name__ == "__main__":
    sys.exit(main())
