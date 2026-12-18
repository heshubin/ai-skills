---
name: gemini-web
description: 用 Playwright 浏览器驱动已登录的 Gemini 网页版（gemini.google.com）提问、等答复并取回文本或生成图片，把 Gemini 当模型用。当用户消息以 /gemini 或 !gemini 开头，或说"让 Gemini 问/画/生成图片"、ask-gemini 额度耗尽或 429、需要网页端 Pro 出图时使用。触发词：/gemini, !gemini, Gemini 网页, gemini.google.com, Gemini Web, 让 Gemini 生成图片, 让 Gemini 画, 帮我问 Gemini, 问一下 Gemini
---
# Gemini Web 浏览器问答 / 出图

## 触发词

- **主触发词 `/gemini`**（全局命令 `~/.trae-cn/commands/gemini.md` 也指向本流程）：用户消息 `/gemini <问题>` → 直接走下面步骤，把 Gemini 的答复取回来贴给用户（标明来自 Gemini 网页版）。
- `!gemini <问题>` 同样视为触发词（命令未注册或用户直接打字时生效）。
- 没有触发词但用户说"让 Gemini 问/画/生成图片"也会按 description 自动命中本 skill。

## 为什么走这里

Trae 的 Playwright MCP 浏览器里有已登录的 Google 账号 `william.he@yamibuy.com`（Pro）的 Gemini 会话：不需要 API key，能直接出图（免费层 API 图片额度是 0，会 429）。2026-12-19 实测：文本问答 <10 秒，出图约 15-25 秒，分辨率 2720×1530。

## 何时用

- 用户要求 Gemini 生成/画图片 → 直接走这里。
- 用户让"问一下 Gemini"或要第二意见，而 `ask-gemini` 额度 429 / 报错 → 走这里。
- 普通快速文本第二意见可以仍用 `ask-gemini`；用户明确说"你自己去问、把结果取回来"时走这里。

## 步骤

### 1. 打开并确认登录

- `mcp_playwright_browser_tabs` `{"action": "list"}` 确认 Playwright MCP 浏览器可用。即使本机 `localhost:9222` 没开，MCP 也能用自己的浏览器（已实测）。
- `mcp_playwright_browser_navigate` `{"url": "https://gemini.google.com/app"}`（新会话）。
- `mcp_playwright_browser_evaluate`：

```js
() => ({ href: location.href, editor: !!document.querySelector('div[contenteditable="true"].ql-editor'), tail: document.body.innerText.slice(-300) })
```

看到 `William He` / `william.he@yamibuy.com` 且 `editor: true` 即就绪。若跳到 Google 登录页：不要在页面上输账号密码，停下来让用户在这个浏览器窗口里手动登录。

### 2. 提问

`mcp_playwright_browser_type`：

```json
{ "target": "div[contenteditable=\"true\"].ql-editor", "element": "Gemini 输入框", "text": "<提问>", "submit": true }
```

- 新会话提问后页面 URL 变为 `https://gemini.google.com/app/<会话id>`，记下来可复用。
- 同一会话继续追问：不要重新 navigate，直接再 type 一次。
- 回到老会话：navigate 到 `https://gemini.google.com/app/<id>`，或点左侧历史会话。

### 3. 等答复并取回文本

轮询 `mcp_playwright_browser_evaluate`（在页面内 sleep）：

```js
() => new Promise(r => setTimeout(() => {
  const u = [...document.querySelectorAll('user-query')];
  const m = [...document.querySelectorAll('message-content')];
  const last = m[m.length - 1];
  r({
    round: m.length,
    asked: u.length ? u[u.length - 1].innerText.trim() : '',
    answer: last ? last.innerText.trim() : '',
    images: last ? [...last.querySelectorAll('img')].filter(i => i.naturalWidth > 200).map(i => ({ src: (i.currentSrc || i.src).slice(0, 120), w: i.naturalWidth, h: i.naturalHeight })) : []
  });
}, 8000))
```

- 完成判定：`answer` 非空，且连续两次轮询内容不变。文本通常第一轮就够；出图时 `answer` 可能先出现"为您生成的图片如下"，要等 `images` 非空且加载完成。
- 超时上限：文本约 1 分钟，出图最多等 2-3 分钟。久等无果可 `mcp_playwright_browser_take_screenshot` 看是否卡在验证/限流页。
- `message-content` 只含模型回复，用户提问在 `user-query`。

### 4. 取回图片（重要）

最后一条 `message-content` 里图片 `src` 是 `blob:https://gemini.google.com/...`，**直接 `fetch(blob)` 会报 `TypeError: Failed to fetch`**（实测），改用 canvas 导出：

```js
() => {
  const m = [...document.querySelectorAll('message-content')];
  const img = [...m[m.length - 1].querySelectorAll('img')].filter(i => i.naturalWidth > 200).pop();
  if (!img) return { ok: false };
  const c = document.createElement('canvas');
  c.width = img.naturalWidth; c.height = img.naturalHeight;
  c.getContext('2d').drawImage(img, 0, 0);
  return { ok: true, w: c.width, h: c.height, url: c.toDataURL('image/jpeg', 0.95) };
}
```

- 调 `mcp_playwright_browser_evaluate` 时传 `filename: ".tmp-gemini-<名字>.b64"`、`format: "json"`。
- ⚠️ 结果文件落在 **`C:\Users\Willi\<filename>`**（MCP 进程 cwd 是 `C:\Users\Willi`，不在当前 workspace）。
- 用 python 解码 data URL 写到目标路径，然后删掉 `.b64` 临时文件：

```python
import base64, re
raw = open(r"C:\Users\Willi\.tmp-gemini-xxx.b64", encoding="utf-8").read()
m = re.search(r"data:image/(\w+);base64,([A-Za-z0-9+/=]+)", raw)
open(r"<目标路径>.jpg", "wb").write(base64.b64decode(m.group(2)))
```

- 图片存到工作区（用户要的交付物放工作区根或其指定目录），用 `computer://` 链接给用户，并 Read 看一眼确认内容正确（不是空白/报错图）。
- 多张图：对 `images` 逐个 canvas 导出。

## 验证记录（2026-12-19）

会话 `https://gemini.google.com/app/10522a1ed784a628`：先问"1+1等于几" → "1+1等于2。"；同一会话再问"生成一张飞艇的图片" → 15 秒后出图 2720×1530，JPEG 690KB。浏览器 profile 已登录（Pro），全程未输入凭据。

## 注意

- 不要替用户在页面上登录或输入密码；登录态失效时让用户自己在这个浏览器窗口里处理。
- 未经用户同意，不要把公司内部敏感代码整段贴给网页端。
- 选择器依赖 Gemini Web UI（`div[contenteditable="true"].ql-editor`、`user-query`、`message-content`）。改版失效时先 `browser_snapshot` / `evaluate` 重新定位，再把新选择器更新回本 skill。
- **浏览器可能被其他 Trae/Kiro 会话共用**（它们用 isolatedContext 新开标签页做页面走查，会把 current tab 切走，表现为 `evaluate` 拿到别的 URL、`type` 报 selector does not match）。每次操作前用 `location.href` 或 `tabs list` 确认当前是 `gemini.google.com` 标签；不是就 `tabs select` 回我们的标签页再继续，不要误判为 Gemini 改版。2026-12-19 实测被切到 `http://127.0.0.1:8125/...` 两次，select 回 0 号标签后恢复正常。
- 运行时页面留在当次 Gemini 会话上，方便用户查看和继续；MCP 的 console 日志和 snapshot 落在 `C:\Users\Willi\.playwright-mcp`。
