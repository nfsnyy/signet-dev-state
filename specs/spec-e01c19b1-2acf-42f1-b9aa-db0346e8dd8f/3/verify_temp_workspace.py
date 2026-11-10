import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t6_common import Checker, claim_task, create_user, cli_login, fresh_home, init_task, repo_root, unique


def main():
    checker = Checker()
    root = repo_root()
    alias = unique("t6tmpusr")
    create_user(alias)
    token = cli_login(alias, fresh_home())
    slug = unique("t6tmp")
    before = {p.name for p in root.iterdir()}
    task_id = init_task(token, slug)
    claim_task(task_id, token)  # 触发服务端物化编排工作区
    after = {p.name for p in root.iterdir()}
    new_workspace_dirs = sorted(name for name in (after - before) if name.startswith("ws-"))
    checker.expect(
        not new_workspace_dirs,
        "platform repo root gained ws-* orchestration workspace dirs",
        new_workspace_dirs,
    )
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
