"""AC-04（must）：/guide 增「获取薄客户端」步骤（#71）。

探针（in-proc TestClient，私有 HOME + 案级绑定仓，不占用 8000）：
1. GET /guide 匿名 200；含「获取薄客户端」+「/api/client/download」+「SIGNET_BASE_URL」；
   「获取薄客户端」位于「第一步」之前（步骤序）；OS 中性（无 C:\\Users / C:/Users 形态，
   REQ-8/T29 同口径衔接）。
2. GET /api/client/download 匿名 200 + PK 魔数 + Content-Disposition 含 signet-client-
   （zip 下载面守护，基线即绿）。
基线红=步骤缺席（探针 1）；修后全绿。
"""
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t31_common import (  # noqa: E402
    fixture_fail, load_aidev, make_bound_repo, rehome_private_home, report,
)

CASE = "case-guide-client-step"


def main():
    started = time.monotonic()
    failures = []
    rehome_private_home("t31-guide-home-")
    root = Path(tempfile.mkdtemp(prefix="t31-guide-"))
    try:
        load_aidev()
        from aidev.web.app import create_app
        from starlette.testclient import TestClient
        bound = make_bound_repo(root)
        client = TestClient(create_app(str(bound)))
    except Exception as error:
        return fixture_fail(f"夹具搭建失败：{error!r}", started, CASE)

    # 探针 1：/guide 步骤与文案
    try:
        response = client.get("/guide")
        if not bool(response.status_code == 200):
            failures.append(f"GET /guide 匿名应 200，实际 {response.status_code}")
            body = ""
        else:
            body = response.text
        for token in ("获取薄客户端", "/api/client/download", "SIGNET_BASE_URL"):
            if not bool(token in body):
                failures.append(f"/guide 缺锚：{token!r}")
        if bool(body):
            pos_client = body.find("获取薄客户端")
            pos_step1 = body.find("第一步")
            if not bool(pos_client != -1 and pos_step1 != -1 and pos_client < pos_step1):
                failures.append("「获取薄客户端」未位于「第一步」之前")
            for bad in ("C:\\Users", "C:/Users"):
                if bool(bad in body):
                    failures.append(f"/guide 含非 OS 中性形态：{bad!r}")
    except Exception as error:
        return fixture_fail(f"探针 1 意外异常：{error!r}", started, CASE)
    print("PROBE1 guide step anchors done", flush=True)

    # 探针 2：zip 下载面守护（匿名 + PK 魔数 + 版本化文件名）
    try:
        response = client.get("/api/client/download")
        if not bool(response.status_code == 200):
            failures.append(f"GET /api/client/download 匿名应 200，实际 {response.status_code}")
        else:
            if not bool(response.content[:2] == b"PK"):
                failures.append("zip 魔数不符（非 PK 头）")
            disposition = response.headers.get("content-disposition", "")
            if not bool("signet-client-" in disposition):
                failures.append(f"Content-Disposition 缺 signet-client- 文件名：{disposition!r}")
    except Exception as error:
        return fixture_fail(f"探针 2 意外异常：{error!r}", started, CASE)
    print("PROBE2 client download guard done", flush=True)

    return report(not failures, failures, started, CASE)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        print(__import__("json").dumps(
            {"ok": False, "failures": [f"意外异常：{error!r}"], "stage": "fixture",
             "case": CASE}, ensure_ascii=False))
        sys.exit(1)
