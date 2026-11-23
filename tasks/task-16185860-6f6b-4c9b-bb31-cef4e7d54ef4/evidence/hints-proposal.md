# hints-proposal（T18 经验教训，待 operator 评审合入）

- T18 冻结用例的 `_t18-shared/baseline.json` 在同一服务端生命周期内跨案共享项目/代码远端：按契约顺序连跑时 close-retry 与 close-recovery 默认实现内容相同，后者 fixture 侧 git commit 撞 nothing to commit（与实现无关）；自验需逐案删除 `_t18-shared` 重建基线。
- 本机 git 的 `check-ref-format` 不接受 `--branch=<name>` 连等号形态（rc=129 usage），只接受 `--branch <name>` 分离参数；写完 git 参数新用法先手动冒烟。
- verify 阶段源 commit 与分支的关系是「源为分支祖先」（分支可在 submit 后继续前进），submit 阶段才是「源恰携带分支 tip」；两个方向的 merge-base 检查不要抄串。
- 冻结案会用子串探针扫实现源码（如 codeflow 内不得出现 local_git_ship 字面量）：模块 docstring 也别写被禁词，改为描述性表述。
- Windows 机 git spawn 很慢（本机每案 25~97s）：8124 自验服务改码后必须重启（服务只启动时加载代码）；重型案 acceptance 若卡 60s 上限，先确认机器负载而非实现缺陷。
- 服务端 verify 给净室注入 SIGNET_CODE_WORKTREE 用 os.environ 置/摘（finally），经 allowed_env 白名单透传给用例子进程。
