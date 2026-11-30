# REQ-8 guide Windows 路径真红证据（起草轮 case-smoke-run2）

## case-portability-hygiene 失败行（run2，stage=assert 真断言红）
{"case": "case-portability-hygiene.py", "exit": 1, "seconds": 36.9, "ok": false, "stage": "assert", "failures": ["guide: ��Windows �̷�·�� | actual=['<!doctype html><html lang=\"zh-CN\"><head><meta charset=\"utf-8\"><title>����ָ��</title><link rel=\"stylesheet\" href=\"/static/st']"], "stderr_tail": ""}

## 平台现存内容（aidev/web/pages.py:305-309，经 /guide 匿名下载面分发的字面）
        "：平台唯一事实源的当前"
        "版本全文，首行为版本标识（版本随平台 commit 自动更新，漂移可检出）。</p></div>"
        "<div class=\"card\"><h2>放置到本机 coder agent 的 skills 目录</h2>"
        "<p>kimi-code：将下载的 SKILL.md 存至本机 <code>.kimi-code/skills/aidev-agent/SKILL.md</code>"
        "（Windows 下即 <code>C:\\Users\\&lt;你&gt;\\.kimi-code\\skills\\aidev-agent\\</code>，"
        "目录不存在就新建）；其它 coder agent 放入其各自的 skills 目录即可。</p></div>"
        "<div class=\"card\"><h2>第二步：登录并开启 session</h2>"
        "<p>账号由 operator 开通：浏览器经 <a href=\"/login\">/login</a> 登录进工作面；"
