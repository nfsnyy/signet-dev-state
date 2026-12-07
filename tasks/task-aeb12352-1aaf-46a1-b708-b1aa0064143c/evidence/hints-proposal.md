# t40-impl → hints 修订提案（供 operator 对账后择采）

1. **计数钉盘点必须全扫历史冻结案嵌钉**（U-新，T40 实现轮实证）：新卡钉
   `quick collect=N` 时，失效面盘点不能只扫 tests/ 与账本，必须 grep 状态仓
   `specs/*/*/case-*.py` 内嵌的同命令断言（`count != <N>` / `QUICK_PIN`）——
   T39 案④ 的 38 钉住在**冻结案体内**而非测试树，起草轮只跑九案冒烟完全暴露
   不出来（参考实现同撞，红被案体目录未跟踪的 error 掩盖）。落点：三件套编写
   规范 §2.1/失效面盘点清单加一条「同命令计数钉全历史扫描」。
2. **AC-06 类 git grep 守卫 vs wrapper 命名的互踩**（U-新）：守卫④按
   `git grep _probe_body|_probe_account` 扫跟踪件时，测试方法名含同字面即误伤
   （参考实现的 `test_test_probe_*` 名若入库必红）。写 wrapper 时方法名避开
   被测私有符号字面，或守卫正则加 `def test_` 排除位。
3. **PowerShell Out-File 产 UTF-16/BOM log**（强化既有）：`python ... | Out-File
   -Encoding utf8` 在 Windows PowerShell 5 系落 UTF-16LE/带 BOM，python utf-8
   读回要 `replace(chr(0),'')` 或改 `Set-Content -Encoding utf8`/cmd 重定向；
   取证 log 建议统一 Python 内写文件（本次 quick/integration log 均二次转换）。
4. **`git commit --amend -m "<长中文消息带引号>"` 会被 PS 拆参**（U-新）：消息含
   反引号/引号时 pathspec 误解析；统一 `-F <msgfile>` 并显式 utf-8 无 BOM 写盘
   （Set-Content -Encoding utf8 带 BOM，会进标题行）。
