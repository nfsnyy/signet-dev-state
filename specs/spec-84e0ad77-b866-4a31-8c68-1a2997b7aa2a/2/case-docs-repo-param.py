"""AC-05（must，基线红=硬编码 None+仅会话活动项目）：docs 端点 repo 参数（E-01，裁定-5）。

钉死形态：GET/POST /api/docs/{name} 支持显式 repo 查询参数（逻辑 project_id）；
doc-get/doc-put 凭据面=user 凭据族（交互 Bearer + PAT），doc-put 不给 sigt（403）；
省略 repo 回退现行「会话活动项目→绑定默认」语义零回退（BoundWorld 守护）；
版本冲突/白名单既有语义不动；norms 端点同族核对（平台 doc/ 名册面零回退）。

基线红面：doc_get/doc_put resolve_repo 硬编码 None（routes_core.py:172/191）→
无活动项目 repo.no_active_project；require_user_context 门禁 PAT 403。
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t36_common import (  # noqa: E402
    BoundWorld, Checker, RegistryWorld, error_code, fixture_fail, load_module, report,
)

DOC_NAME = "design/t36-ac05-note.md"


def mint_project_pat(world, label="t36-ac05-pat"):
    """项目级 PAT（in-proc 铸发+登记，夹具级直调——签发策略面非本案断言对象）。"""
    authn = load_module("aidev.authn")
    scope = ["requirement:create"]
    token = authn.mint_pat(world.owner, scope, "agent-t36p",
                           authn.pat_expires_at("24h"), project_id=world.project_id)
    authn.register_pat(world.owner, label, scope, "agent-t36p", "24h", token,
                       project_id=world.project_id)
    return token


def probe_docs_repo_param(world, checker):
    pid = world.project_id

    # ① doc-get 显式 repo + 交互 Bearer → 200（注册表项目骨架 hints.md 在场）。
    status, payload = world.api("GET", f"/api/docs/hints.md?repo={pid}", bearer=world.token)
    checker.expect(status == 200 and isinstance(payload, dict)
                   and isinstance((payload.get("result") or {}).get("content"), str),
                   "① doc-get?repo=pid Bearer 应 200",
                   actual=(status, error_code(payload)))

    # ② doc-put 显式 repo + Bearer → 200 创建；回读内容一致；版本冲突语义不动。
    content = "# t36 ac05 探针文档\n"
    status, payload = world.api("POST", f"/api/docs/{DOC_NAME}?repo={pid}",
                                {"content": content, "base_sha256": None}, bearer=world.token)
    checker.expect(status == 200 and payload.get("ok") is True,
                   "② doc-put?repo=pid Bearer 创建应 200",
                   actual=(status, error_code(payload)))
    status, payload = world.api("GET", f"/api/docs/{DOC_NAME}?repo={pid}", bearer=world.token)
    checker.expect(status == 200 and (payload.get("result") or {}).get("content") == content,
                   "② doc-put 后回读内容应一致",
                   actual=(status, (payload.get("result") or {}).get("content")))
    status, payload = world.api("POST", f"/api/docs/{DOC_NAME}?repo={pid}",
                                {"content": "覆盖\n", "base_sha256": None}, bearer=world.token)
    checker.expect(status == 409 and error_code(payload) == "doc.version_conflict",
                   "② 版本冲突语义不动（base_sha256 缺省对既有文档 409）",
                   actual=(status, error_code(payload)))

    # ③ PAT 凭据面（裁定-5 user 凭据族）：doc-get/doc-put 携项目 PAT 应可用。
    pat = mint_project_pat(world)
    status, payload = world.api("GET", f"/api/docs/hints.md?repo={pid}", bearer=pat)
    checker.expect(status == 200 and payload.get("ok") is True,
                   "③ doc-get?repo=pid PAT 应 200（user 凭据族放开）",
                   actual=(status, error_code(payload)))
    status, payload = world.api("POST", f"/api/docs/design/t36-ac05-pat.md?repo={pid}",
                                {"content": "pat 写入\n", "base_sha256": None}, bearer=pat)
    checker.expect(status == 200 and payload.get("ok") is True,
                   "③ doc-put?repo=pid PAT 应 200（user 凭据族放开）",
                   actual=(status, error_code(payload)))

    # ④ doc-put 不给 sigt（裁定-5）：sigt 凭据一律 403。
    task = world.new_task("t36-ac05-sigt")
    sigt = world.authoritative_claim(task, "agent-t36x")["handoff_token"]
    status, payload = world.api("POST", f"/api/docs/design/t36-ac05-sigt.md?repo={pid}",
                                {"content": "sigt 写入\n", "base_sha256": None}, bearer=sigt)
    checker.expect(status == 403,
                   "④ doc-put 携 sigt 应 403（doc-put 不给 sigt）",
                   actual=(status, error_code(payload)))

    # ⑤ 白名单语义不动：越白名单名 404、穿越 400。
    status, payload = world.api("GET", f"/api/docs/tasks/evil.md?repo={pid}", bearer=world.token)
    checker.expect(status == 404 and error_code(payload) == "doc.not_found",
                   "⑤ 白名单外名应 404 doc.not_found（语义不动）",
                   actual=(status, error_code(payload)))
    status, payload = world.api("GET", f"/api/docs/..%2Fescape.md?repo={pid}", bearer=world.token)
    checker.expect((status == 400 and error_code(payload) == "doc.invalid_name") or status == 404,
                   "⑤ 父引用穿越应拒（400 doc.invalid_name 或路由层 404，不读仓外文件）",
                   actual=(status, error_code(payload)))

    # ⑥ norms 端点同族核对：平台 doc/ 名册面零回退（匿名 200 + X-Signet-Norm 头）。
    distribution = load_module("aidev.distribution")
    roster = distribution.norm_roster(str(load_module("aidev.distribution").resolve_platform_root(None)))
    if not roster:
        checker.expect(False, "⑥ 平台 doc/ 规范名册为空（夹具前提破坏）")
    else:
        import urllib.request
        name = sorted(roster)[0]
        request = urllib.request.Request(
            world.service.base_url + "/api/norms/" + __import__("urllib.parse", fromlist=["parse"]).quote(name),
            method="GET")
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                checker.expect(response.status == 200 and response.headers.get("X-Signet-Norm"),
                               "⑥ norms 端点应匿名 200 + X-Signet-Norm 头（零回退）",
                               actual=(response.status, dict(response.headers).get("X-Signet-Norm")))
        except Exception as error:  # noqa: BLE001
            checker.expect(False, f"⑥ norms 端点探针失败：{error!r}")


def probe_docs_fallback_unchanged(checker):
    """省略 repo 回退现行语义零回退（BoundWorld：绑定默认直返）。"""
    world = BoundWorld()
    try:
        status, payload = world.api("GET", "/api/docs/hints.md", bearer=world.token)
        checker.expect(status == 200 and "如何反哺" in ((payload.get("result") or {}).get("content") or ""),
                       "⑦ 省略 repo doc-get 应回退绑定默认（200，内容=绑定仓 hints.md）",
                       actual=(status, error_code(payload)))
    finally:
        world.close()


def main():
    started = time.monotonic()
    case = "case-docs-repo-param"
    checker = Checker()
    try:
        world = RegistryWorld()
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"注册表世界构建失败：{error!r}", started, case)
    try:
        try:
            probe_docs_repo_param(world, checker)
        except Exception as error:  # noqa: BLE001
            return fixture_fail(f"docs 探针夹具异常：{error!r}", started, case)
    finally:
        world.close()
    try:
        probe_docs_fallback_unchanged(checker)
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"绑定世界探针夹具异常：{error!r}", started, case)
    return report(not checker.failures, checker.failures, started, case=case)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:  # noqa: BLE001
        print(__import__("json").dumps(
            {"ok": False, "failures": [f"意外异常：{error!r}"], "stage": "fixture"},
            ensure_ascii=False))
        sys.exit(1)
