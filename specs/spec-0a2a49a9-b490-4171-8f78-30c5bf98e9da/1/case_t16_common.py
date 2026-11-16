"""case_t16_common：T16 api-remote-ready 冻结用例公共夹具（目标形态）。

平台仓定位一律从 SIGNET_PLATFORM_REPO 环境变量取值（REQ-2 净室注入），本文件零硬编码绝对路径。
被测面：SIGNET_BASE_URL 指向的被测服务（服务端执行机器用例，取服务端进程环境）。
编排面：SIGNET_STATE_REPO 指向可弃置状态仓克隆（用例可直接 git 读写制造夹具/断言落盘）。
编排账号：t16-orch（t16* 前缀，验收人事先建立，口令本夹具内置——T6 t6_common 同范式）。
"""
import hashlib
import json
import os
import random
import string
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ORCH_USER = "t16-orch"
ORCH_PASSWORD = "t16-orch-pass-123"


def unique(prefix):
    suffix = "".join(random.choice(string.ascii_lowercase + string.digits) for _ in range(6))
    return f"{prefix}-{suffix}"


def base_url():
    value = os.environ.get("SIGNET_BASE_URL")
    if not value:
        raise RuntimeError("SIGNET_BASE_URL is required")
    return value.rstrip("/")


def state_repo():
    value = os.environ.get("SIGNET_STATE_REPO")
    if not value:
        raise RuntimeError("SIGNET_STATE_REPO is required")
    return Path(value)


def platform_root():
    value = os.environ.get("SIGNET_PLATFORM_REPO")
    if not value:
        raise RuntimeError("SIGNET_PLATFORM_REPO is required")
    return Path(value)


def encode_multipart(fields, files):
    """fields: {name: str}; files: [(name, filename, bytes)]——与 signet_client.encode_multipart 同构。"""
    boundary = "----t16Boundary" + "".join(random.choice(string.hexdigits.lower()) for _ in range(8))
    body = bytearray()
    for name, value in fields.items():
        body.extend(
            f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode("utf-8")
        )
    for name, filename, content in files:
        body.extend(
            f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"; filename="{filename}"\r\n'
            f"Content-Type: application/octet-stream\r\n\r\n".encode("utf-8")
        )
        body.extend(content)
        body.extend(b"\r\n")
    body.extend(f"--{boundary}--\r\n".encode("utf-8"))
    return bytes(body), f"multipart/form-data; boundary={boundary}"


def request(method, path, bearer=None, sigt=None, cookie=None, fields=None, files=None, timeout=30):
    """HTTP 探针：fields 为 dict 走 JSON（files 存在则走 multipart）。返回 (status, payload_dict)。"""
    headers = {}
    data = None
    if files is not None:
        data, content_type = encode_multipart(fields or {}, files)
        headers["Content-Type"] = content_type
    elif fields is not None:
        data = json.dumps(fields, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if bearer:
        headers["Authorization"] = "Bearer " + bearer
    if sigt:
        headers["Authorization"] = "sigt " + sigt
    if cookie:
        headers["Cookie"] = cookie
    req = urllib.request.Request(base_url() + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return resp.status, _payload(raw)
    except urllib.error.HTTPError as error:
        return error.code, _payload(error.read().decode("utf-8", errors="replace"))
    except urllib.error.URLError as error:
        return -1, {"unreachable": str(error.reason)}


def _payload(raw):
    try:
        return json.loads(raw)
    except (ValueError, TypeError):
        return {"unparsed": (raw or "")[:200]}


def login(user=ORCH_USER, password=ORCH_PASSWORD):
    status, payload = request("POST", "/api/login", fields={"user": user, "password": password})
    assert status == 200 and payload.get("ok"), f"编排账号登录失败: status={status} payload={payload}"
    return payload["result"]["token"]


def login_cookie(user=ORCH_USER, password=ORCH_PASSWORD):
    """页面会话 cookie：POST /api/login 在 JSON 响应上同样 set-cookie（HttpOnly 会话）。"""
    body = json.dumps({"user": user, "password": password}).encode("utf-8")
    req = urllib.request.Request(
        base_url() + "/api/login", data=body, method="POST",
        headers={"Content-Type": "application/json"},
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(req, timeout=30) as resp:
        cookie = resp.headers.get("Set-Cookie") or ""
    return cookie.split(";")[0]


def sha256_bytes(content):
    return hashlib.sha256(content).hexdigest()


def git(repo, *arguments, check=True):
    result = subprocess.run(
        ["git", "-C", str(repo), *arguments],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
    )
    if check and result.returncode != 0:
        raise RuntimeError(f"git {' '.join(arguments)} 失败: {(result.stderr or result.stdout)[-300:]}")
    return result


def read_events(repo=None):
    path = (repo or state_repo()) / "events" / "events.jsonl"
    if not path.is_file():
        return []
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def project_id():
    path = state_repo() / "project.json"
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8")).get("project_id")


MINI_CASE = {
    "case_id": "case-t16-fixture-probe",
    "title": "fixture 探针用例",
    "command": ["python", "-c", "print('{\"ok\": true}')"],
    "fixtures": [],
    "expect": {"exit_code": 0, "stdout_contains": "\"ok\": true"},
}


def mini_three(title_suffix=""):
    """mini 三件套（target 型、单判据单用例、interfaces null）——返回 (card, contract, mapping) 字典。"""
    card = {
        "card_id": unique("t16-fixture-card"),
        "title": "T16 编排夹具卡" + title_suffix,
        "verify_notes": "fixture：HTTP 编排，mini 三件套。",
        "criteria": [
            {"criterion_id": "AC-F1", "strength": "must", "reqs": ["REQ-1"], "text": "夹具判据一。"},
        ],
    }
    contract = {
        "contract_id": unique("t16-fixture-contract"),
        "contract_type": "target",
        "operation_set": None,
        "environment": {
            "runner": "python",
            "allowed_env": ["PATH", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "USERPROFILE",
                            "HOMEDRIVE", "HOMEPATH", "TEMP", "TMP"],
            "dependency_files": [],
            "endpoints": {},
        },
        "interfaces": None,
        "assets": {},
        "cases": [dict(MINI_CASE)],
    }
    mapping = {
        "mapping_id": unique("t16-fixture-mapping"),
        "rows": [{"criterion_id": "AC-F1", "manual": False, "reqs": ["REQ-1"], "case_ids": ["case-t16-fixture-probe"]}],
    }
    return card, contract, mapping


def dump_json(path, document):
    Path(path).write_text(
        json.dumps(document, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    return Path(path)


def freeze_files(card, contract, mapping, extra_assets=None):
    """组装 freeze/refreeze multipart files：三件套 + 摘要字段 + 资产（extra_assets={相对名: bytes}）。

    返回 (fields, files)——目标形态：card_sha256/contract_sha256/mapping_sha256 随件摘要，
    asset_manifest 为 [{"path","sha256"}] 对象列表。
    """
    card_b = json.dumps(card, ensure_ascii=False, indent=1).encode("utf-8")
    contract_b = json.dumps(contract, ensure_ascii=False, indent=1).encode("utf-8")
    mapping_b = json.dumps(mapping, ensure_ascii=False, indent=1).encode("utf-8")
    fields = {
        "h1_actor": "t16-h1",
        "h2_actor": "t16-h2",
        "card_sha256": sha256_bytes(card_b),
        "contract_sha256": sha256_bytes(contract_b),
        "mapping_sha256": sha256_bytes(mapping_b),
    }
    files = [
        ("card", "acceptance-card.json", card_b),
        ("contract", "contract.json", contract_b),
        ("mapping", "mapping.json", mapping_b),
    ]
    manifest = []
    for relative, content in (extra_assets or {}).items():
        manifest.append({"path": relative, "sha256": sha256_bytes(content)})
        files.append(("assets", relative, content))
    fields["asset_manifest"] = json.dumps(manifest, ensure_ascii=False)
    return fields, files


def api_init_task(bearer, title, requirement="t16-fixture"):
    status, payload = request("POST", "/api/tasks", bearer=bearer,
                              fields={"title": title, "requirement": requirement})
    assert status == 200 and payload.get("ok"), f"init-task 失败: status={status} payload={payload}"
    return payload["result"]["task_id"]


def api_freeze(bearer, task_id, card, contract, mapping, repo="__OMIT__", workspace="__OMIT__",
               extra_assets=None, digest_overrides=None, manifest_override="__DEFAULT__"):
    """freeze API。repo/workspace 缺省不携带；digest_overrides 改摘要制造错摘要变体。"""
    fields, files = freeze_files(card, contract, mapping, extra_assets=extra_assets)
    if digest_overrides:
        fields.update(digest_overrides)
    if manifest_override != "__DEFAULT__":
        fields["asset_manifest"] = manifest_override
    if repo != "__OMIT__":
        fields["repo"] = repo
    if workspace != "__OMIT__":
        fields["workspace"] = workspace
    return request("POST", f"/api/tasks/{task_id}/freeze", bearer=bearer, fields=fields, files=files)


def api_refreeze(bearer, task_id, card, contract, mapping, reason="t16 fixture refreeze",
                 repo="__OMIT__", workspace="__OMIT__"):
    fields, files = freeze_files(card, contract, mapping)
    fields["reason"] = reason
    if repo != "__OMIT__":
        fields["repo"] = repo
    if workspace != "__OMIT__":
        fields["workspace"] = workspace
    return request("POST", f"/api/tasks/{task_id}/refreeze", bearer=bearer, fields=fields, files=files)


def ready_task(bearer, title, requirement="t16-fixture"):
    """init-task → freeze 的 Ready 夹具任务（内容上传目标形态）。"""
    task_id = api_init_task(bearer, title, requirement)
    card, contract, mapping = mini_three()
    status, payload = api_freeze(bearer, task_id, card, contract, mapping)
    assert status == 200 and payload.get("ok"), f"夹具冻结失败: status={status} payload={payload}"
    return task_id, card


def implemented_task(bearer, title, requirement="t16-fixture"):
    """Ready 夹具 → 编排 claim（拿 sigt）→ sigt 直回流 submit → Implemented。"""
    task_id, _card = ready_task(bearer, title, requirement)
    status, payload = request("POST", f"/api/tasks/{task_id}/claims", bearer=bearer, fields={})
    assert status == 200 and payload.get("ok"), f"编排 claim 失败: {payload}"
    sigt = payload["result"]["handoff_token"]
    report = {
        "implemented": "t16 fixture submit",
        "executed": [{"command": ["fixture"], "output": "ran"}],
        "not_executed": [],
        "deviations": [],
        "collaboration_requests": [],
    }
    evidence = b"t16 fixture evidence\n"
    fields = {"actor": "t16-orch", "on_behalf_of": "t16-orch"}
    files = [("report", "report.json", json.dumps(report, ensure_ascii=False).encode("utf-8")),
             ("evidence", "evidence.txt", evidence)]
    status, payload = request("POST", f"/api/tasks/{task_id}/submission", sigt=sigt, fields=fields, files=files)
    assert status == 200 and payload.get("ok"), f"直回流 submit 失败: {payload}"
    return task_id, sigt


def report_doc():
    """五段式提交报告（直回流 submit 用）。"""
    return {
        "implemented": "t16 fixture submit",
        "executed": [{"command": ["fixture"], "output": "ran"}],
        "not_executed": [],
        "deviations": [],
        "collaboration_requests": [],
    }


class Checker:
    """布尔断言必须显式 bool() 包裹（编写规范 P1）；失败收集后统一 JSON 结算。"""

    def __init__(self):
        self.failures = []

    def expect(self, condition, message, actual=None):
        if not bool(condition):
            entry = message + (f" | actual={actual!r}" if actual is not None else "")
            self.failures.append(entry)
            print("FAIL:", entry)

    def emit(self):
        if self.failures:
            print(json.dumps({"ok": False, "failures": self.failures}, ensure_ascii=False))
            return 1
        print(json.dumps({"ok": True}, ensure_ascii=False))
        return 0
