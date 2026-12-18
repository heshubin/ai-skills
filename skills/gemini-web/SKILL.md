---
name: gemini-web
description: 用 Playwright 浏览器驱动已登录的 Gemini 网页版（gemini.google.com）提问、等答复并取回文本或生成图片，把 Gemini 当模型用。当用户消息以 /gemini 或 !gemini 开头，或说"让 Gemini 问/画/生成图片"、ask-gemini 额度耗尽或 429、需要网页端 Pro 出图时使用。触发词：/gemini, !gemini, Gemini 网页, gemini.google.com, Gemini Web, 让 Gemini 生成图片, 让 Gemini 画, 帮我问 Gemini, 问一下 Gemini
---
# Gemini Web 浏览器问答 / 出图 / 多轮追问

## 触发词

- **主触发词 `/gemini`**（全局命令 `~/.trae-cn/commands/gemini.md` 也指向本流程）：用户消息 `/gemini <问题>` → 直接走下面步骤，把 Gemini 的答复取回来贴给用户（标明来自 Gemini 网页版）。
- `!gemini <问题>` 同样视为触发词（命令未注册或用户直接打字时生效）。
- 没有触发词但用户说"让 Gemini 问/画/生成图片"也会按 description 自动命中本 skill。

## 为什么走这里

Trae 的 Playwright 浏览器里有已登录的 Google 账号 `william.he@yamibuy.com`（Pro）的 Gemini 会话：不需要 API key，能直接出图（免费层 API 图片额度是 0，会 429）。2026-12-19 实测：文本问答 <10 秒，出图约 15-25 秒，分辨率 2720×1530。

## 何时用

- 用户要求 Gemini 生成/画图片 → 直接走这里。
- 用户让"问一下 Gemini"或要第二意见，而 `ask-gemini` 额度 429 / 报错 → 走这里。
- 普通快速文本第二意见可以仍用 `ask-gemini`；用户明确说"你自己去问、把结果取回来"时走这里。
- 隔几天再处理同一个问题 → 先按"找回并延续历史会话"续问，不要另起新会话。

## 会话稳定保障

### 通道优先级

1. **独立浏览器（首选）**：Trae MCP 的 `playwright-gemini` 服务（2026-12-19 加入用户级 `mcp.json`，独立 user-data-dir `%LOCALAPPDATA%\ms-playwright-mcp\mcp-chrome-gemini`，与别的任务的 `playwright` 完全隔离，不会被切 tab）。首次启用需要用户在它弹出的 Chrome 窗口里登录一次 Google（william.he@yamibuy.com）；工具前缀先用 ToolSearch 搜 "playwright gemini" 确认（类似 `mcp_playwright_gemini_browser_*`）。若该服务还没连上/没有工具，走下面的兜底。
2. **兜底：共用 `playwright` 服务**（下面步骤按它写）。它的 profile 也已登录同一账号，但其他 Trae/Kiro 会话共用这个浏览器，可能把 current tab 切走（实测切到 `http://127.0.0.1:8125/...`）。必须守"标签守卫"和"会话台账"。

### 标签守卫（用共用 playwright 时每步必须做）

- 不固定 tab 序号，按 URL 找：`mcp_playwright_browser_tabs {action:"list"}` 里找 URL 以 `https://gemini.google.com/` 开头的标签 → `action:"select"` 选中它。
- 没有 Gemini 标签时：`action:"new", url:"<台账里的会话 URL 或 https://gemini.google.com/app>"`（default context 才共享 Google 登录 cookie；**不要用 isolatedContext**，隔离开的上下文没有登录态）。
- 操作前确认 `location.href` 在 gemini.google.com；若 `browser_type` 报 selector does not match 或 evaluate 拿到别的主机，就是被切走了 → tabs list → select 回 Gemini 标签后重试当前步，不要误判为 Gemini 改版。
- 不要在 Gemini 标签里 navigate 去别的站点，也不要 close 它。

### 会话台账（找回 / 抗丢失）

- 文件：`C:\Users\Willi\.trae-cn\gemini-web-sessions.json`，结构 `{"sessions":[{"id","url","title","topic","keywords":["..."],"lastUsed":"yyyy-MM-dd"}]}`。
- 新建会话拿到 `/app/<id>` 后、或每次续问取回答复后，读-改-写更新台账（topic 是用户主题的一句话概括，keywords 放检索词）。
- Gemini 会话存在服务端：标签被切走或关掉都不丢，按台账 URL 重新打开即可恢复历史并续问。

## 步骤

### 1. 打开并确认登录

- `tabs list` 确认浏览器可用（本机 `localhost:9222` 没开也没关系，MCP 用自己的 Chrome）。
- 新会话：`browser_navigate` `{"url": "https://gemini.google.com/app"}`。
- `browser_evaluate`：

```js
() => ({ href: location.href, editor: !!document.querySelector('div[contenteditable="true"].ql-editor'), tail: document.body.innerText.slice(-300) })
```

看到 `William He` / `william.he@yamibuy.com` 且 `editor: true` 即就绪。若跳到 Google 登录页：不要在页面上输账号密码，停下来让用户在这个浏览器窗口里手动登录。

### 2. 提问 / 续问

`mcp_playwright_browser_type`：

```json
{ "target": "div[contenteditable=\"true\"].ql-editor", "element": "Gemini 输入框", "text": "<提问>", "submit": true }
```

- 新会话提问后 URL 变为 `https://gemini.google.com/app/<会话id>`，记入台账。
- 同一会话继续追问：不要重新 navigate，直接再 type 一次。
- 有附件时见下面"附件上传"一节，先挂附件再输入并 submit。

### 3. 等答复并取回文本

轮询 `mcp_playwright_browser_evaluate`（在页面内 sleep）：

```js
() => new Promise(r => setTimeout(() => {
  const u = [...document.querySelectorAll('user-query')];
  const m = [...document.querySelectorAll('message-content')];
  const last = m[m.length - 1];
  r({
    href: location.href,
    round: m.length,
    asked: u.length ? u[u.length - 1].innerText.trim() : '',
    answer: last ? last.innerText.trim() : '',
    images: last ? [...last.querySelectorAll('img')].filter(i => i.naturalWidth > 200).map(i => ({ src: (i.currentSrc || i.src).slice(0, 120), w: i.naturalWidth, h: i.naturalHeight })) : []
  });
}, 8000))
```

- 完成判定：`answer` 非空且连续两次轮询内容不变。文本通常第一轮就够；出图时 `answer` 可能先出现"为您生成的图片如下"，要等 `images` 非空且加载完成。
- 超时上限：文本约 1 分钟，出图最多等 2-3 分钟。久等无果可 `browser_take_screenshot` 看是否卡在验证/限流页。
- `message-content` 只含模型回复，用户提问在 `user-query`。
- 多轮：每轮取回后自己判断是否满足用户要求，不满意就在同一会话继续追问纠偏（默认最多约 5 轮），定稿后一次返回给用户。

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

- 调 `browser_evaluate` 时传 `filename: ".tmp-gemini-<名字>.b64"`、`format: "json"`。
- ⚠️ 结果文件落在 **`C:\Users\Willi\<filename>`**（MCP 进程 cwd 是 `C:\Users\Willi`，不在当前 workspace）。
- 用 python 解码 data URL 写到目标路径，删掉 `.b64`：

```python
import base64, re
raw = open(r"C:\Users\Willi\.tmp-gemini-xxx.b64", encoding="utf-8").read()
m = re.search(r"data:image/(\w+);base64,([A-Za-z0-9+/=]+)", raw)
open(r"<目标路径>.jpg", "wb").write(base64.b64decode(m.group(2)))
```

- 保存到工作区后用 `computer://` 链接给用户，并 Read 看一眼确认内容正确。多张图对 `images` 逐个 canvas 导出。

### 5. 找回并延续历史会话

1. **查台账**：读 `gemini-web-sessions.json`，按 topic/keywords 匹配，拿到 url 直接 `browser_navigate`（或 `tabs new`）。
2. **台账没有时读侧栏**：侧栏历史会话是 `a[href*="/app/"]`，可取可视图的标题匹配关键词：

```js
() => [...document.querySelectorAll('a[href*="/app/"]')]
  .filter(a => a.offsetWidth || a.offsetHeight)
  .map(a => ({ href: a.getAttribute('href'), text: a.innerText.trim().slice(0, 80) }))
```

3. **侧栏搜索（可选，已知不稳定）**：点 `button[aria-label="搜索对话内容"]`，然后操作 `input[type=search]`。注意 `browser_type` 的 fill 已设值，再用 `slowly:true` 会在后面追加（"幂等" 变 "幂等幂等"）；先 `type ""` 清空再用一种方式输入。2026-12-19 实测该搜索请求 `executeQuery` 返回 `net::ERR_CONNECTION_CLOSED`、侧栏列表没刷新，拿不到结果就直接走 1/2。
4. 打开后**先核对**：`[...document.querySelectorAll('user-query')]` 的提问、`message-content` 条数与要找的主题一致（`round` 数即历史轮数），避免问错会话。
5. 在同一页面（不 navigate）用 `div[contenteditable="true"].ql-editor` 续问并 submit，按第 3 步取答复，更新台账 `lastUsed`。

### 6. 附件上传（文件 / 截图 / 图片）

附件路径用绝对路径（工作区文件或本机可见文件）。

**文档类**（.txt .md .pdf .doc/.docx .xlsx .csv .zip .java .ts .py 等，accept 列表覆盖常见文本/代码/文档/表格/zip）：

1. `browser_click` `{"target": "button[aria-label=\"上传和工具\"]"}`。
2. `browser_evaluate` 点可见的上传菜单项（Playwright 的 click 会命中隐藏的重复节点报 element not visible；JS 点可见节点同样能留下 File chooser pending 状态）：

```js
() => { const b = [...document.querySelectorAll('button[data-test-id="local-images-files-uploader-button"]')].find(x => x.offsetWidth || x.offsetHeight); if (!b) return { clicked: false }; b.click(); return { clicked: true }; }
```

3. 返回出现 `Modal state - [File chooser]` 后调用 `browser_file_upload` `{"paths": ["<绝对路径>", ...]}`。
4. 编辑器区出现文件名 chip 且 `progressbar`（正在加载附件）消失后，再 `browser_type` 输入 prompt + submit。

**图片 / 截图类**（png/jpg 等，accept `image/*,video/*`）：

1. `browser_evaluate` 直接点隐藏的图片 input 触发 chooser：

```js
() => { const inp = [...document.querySelectorAll('input[type=file]')].find(i => (i.accept || '').includes('image/')); if (!inp) return { clicked: false }; inp.click(); return { clicked: true }; }
```

2. 出现 File chooser modal 后 `browser_file_upload` `{"paths": ["<绝对路径>"]}`。
3. 等进度条「正在加载图片」消失、输入框区出现「编辑图片」「移除附件」按钮即挂载成功。**图片附件不会在 body 文本里显示文件名**，不要用 innerText 判断。
4. 输入 prompt + submit。截图先用 `browser_take_screenshot`（带 `filename` 存到工作区）或已有图片文件。

- 实测（2026-12-19）：上传 txt 问内容，Gemini 正确答出项目代号/上线日期（会话 `2877e10f186372ad`）；上传 jpg 问描述，正确描述画面（会话 `3718c17822308a60`）。
- 小文本文件可直接把内容 inline 进 prompt，比附件更稳；大文件/表格/截图再走附件。贴内部代码或截图前确认用户同意。

## 验证记录（2026-12-19）

- 新会话文本问答（1+1）、出图（飞艇 2720×1530），同一会话续问成功。
- 多轮与续问：幂等方案会话 `8a9ba20beae552e1` 问 2 轮；后来按 URL 重开，2 轮历史都在，续问第 3 轮成功。
- 附件：txt 与 jpg 均成功读取回答。
- 台账已录入上述 4 个会话（幂等方案、一加一、查询项目代号、图片内容描述）。
- 干扰记录：其他会话把 current tab 切到 `http://127.0.0.1:8125/...`；`tabs list` → `tabs select` 回 Gemini 标签后恢复正常。

## 注意

- 不要替用户在页面上登录或输入密码；登录态失效时让用户自己在这个浏览器窗口里处理。
- 未经用户同意，不要把公司内部敏感代码整段贴给网页端。
- 选择器依赖 Gemini Web UI（`div[contenteditable="true"].ql-editor`、`user-query`、`message-content`、`button[aria-label="上传和工具"]`、`data-test-id="local-images-files-uploader-button"`、`input[type=search]`）。改版失效时先 `browser_snapshot` / `evaluate` 重新定位，再把新选择器更新回本 skill。
- 浏览器可能被其他 Trae/Kiro 会话共用并切走 current tab：每步前核对 URL，必要时 `tabs select` 回 Gemini 标签，不要误判为 Gemini 改版。
- 运行时页面留在当次 Gemini 会话上，方便用户查看和继续；MCP 的 console 日志和 snapshot 落在 `C:\Users\Willi\.playwright-mcp`。
