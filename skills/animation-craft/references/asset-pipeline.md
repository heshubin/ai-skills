# 素材管线：AI 生成 → 抠图切帧 → 内联 / 按需

## 1. 什么时候用帧动画

- 角色是写实/3D 渲染/卡通吉祥物，需要自然肢体动作、转身、跳跃、翻转 → **帧动画**（雪碧图逐帧切）。
- 不适合帧动画：纯图标变形（SVG/CSS）、粒子/彩屑（Canvas）、需要任意交互驱动的真 3D（WebGL/骨骼）。
- 已验证不可用：把单张 3D 渲染图按肢体切开做伪骨骼（接缝撕裂、洋红线、比例怪异）；纯手绘 SVG 仿写实角色（易失真）。

## 2. AI 生成帧序列（Gemini 网页版为例）

### 2.1 会话与一致性
- 用浏览器里已登录的 Gemini（Pro）**同一会话**持续生成同一角色，会话上下文保留角色设定；记录会话 URL 便于续问。
- 第一轮先给官方参考图（若用户提供）生成角色 3D 形象；后续动作/转身/多组动作用同一会话追加。
- 会话可能被界面自动消息或其他人打断：取图时**回溯最后一条包含大图的 `message-content`**，并先核对 `user-query` 内容，不要盲取最后一条。

### 2.2 Prompt 模板（单行绿幕雪碧图）

```
保持完全相同的角色设定、3D 软胶渲染质感和视角，生成一张 N 帧横向雪碧图
（只有 1 行 N 格，每格等宽，纯色亮绿背景 #00FF66 平涂无阴影，无分隔线、无边框、无文字、无水印，
每帧角色大小/位置/视角完全一致、全身居中完整，整张图宽高比约 N:1）：
角色「动作名」的完整连续动作（帧与帧之间动作幅度小而连贯，像 3D 动画电影逐帧过渡，转身要有真实透视和前后遮挡，不是简单镜像）：
帧1 …；
帧2 …；
…
帧N …。
要求：每帧都是同一角色（列出关键特征：颜色/配件/标志/腮红等），背面帧不要画脸，
侧面帧只露半张脸；转身方向全程一致（俯视看顺时针）；每帧居中、大小一致、不裁切，3D 体积感和材质高光细腻。
```

- 常见输出 4096×512；**要求 10 帧可能给 12 帧，要求 12 帧也可能只给 8 帧** → 用完以后按实际连通域数量切，不要写死预期；帧更多通常更细腻。
- 转身/掉头：明确写出「面左 → 左前 3/4 → 侧面 → 背 3/4 → 完全背面（看不到脸）→ 右后 3/4 → 右侧面 → 面右」，防止模型偷懒镜像。
- 多组动作（点击随机）：分别生成，例如 ① 跳跃转体 ② 开心双蹦 ③ 后空翻比 V ④ 惊吓→捂脸偷看→比心→挥手；每组 12 帧，风格描述保持一致。
- 其它渠道：图像编辑/inpaint（眨眼覆盖层）、视频模型拆帧、图生 3D 后再渲染、Blender/Three.js 离线渲染帧序列。

### 2.3 取回图片（浏览器自动化）

- Gemini 图片 `src` 是 `blob:`，`fetch` 会失败；用 canvas 导出：
```js
const m = [...document.querySelectorAll('message-content')];
const last = m[m.length - 1];
const img = [...last.querySelectorAll('img')].filter(i => i.naturalWidth > 200).pop();
const c = document.createElement('canvas'); c.width = img.naturalWidth; c.height = img.naturalHeight;
c.getContext('2d').drawImage(img, 0, 0);
return c.toDataURL('image/jpeg', 0.95);
```
- Playwright MCP 的 `browser_evaluate` 可带 `filename` 把结果落到 MCP cwd（常在 `C:\Users\Willi\`）；再用脚本解码 `data:image/...;base64,...` 写到工作目录。
- 浏览器会话可能被其它任务切标签：每步前确认 `location.href` 是 gemini.google.com，必要时 `tabs select` 回来。

## 3. 切帧与抠图（关键算法）

完整实现直接用 `scripts/split_sheet.py`（见 `--help`）。原理：

1. **测背景色**：取四角 16×16 像素中位数，不要写死 `#00FF66`（生成图会偏）。
2. **色度键**：RGB 与背景色欧氏距离归一化为软 alpha（阈值约 42→150，再做一次 smoothstep）；反预乘去绿边；对绿色通道做去溢色（`g - max(r,b)` 溢出部分按 alpha 压低）。
3. **切帧必须用连通域**（8 邻域 + 5×5 闭运算，过滤面积 < 0.2% 的噪点）：帧数 = 连通域数量；不等就报错重来。**不要等分**：多帧时角色手臂常贴到格边，等分会切手/串格。
4. **共享垂直带**：取所有帧 bbox 的 `minY .. maxY(max y+h)`（+padding）作为统一裁剪高度，水平按各自 bbox 居中 → 跳跃高度、下蹲、倒立等垂直信息不丢，帧尺寸一致。
5. **统一缩放**：按目标帧高（显示高度的 2–3 倍）等比缩放，逐帧横向拼接为 strip。
6. **压缩**：WebP `quality 62–72, method=6, alpha_quality=92`；单条 12 帧约 30KB（原始 WebP）。预览拼到浅色/深色底检查边缘绿边。

## 4. 放进页面

- 小/关键素材：`css_mascots.html` 里 `:root { --name: url("data:image/webp;base64,..."); }`（base64 纯 ASCII，中文只在注释）。
- CSS 帧条：
```css
.act { width: Wpx; height: Hpx; overflow: hidden; }
.act .strip { position: absolute; inset: 0 auto auto 0; width: N*100%; height: 100%;
  background: var(--name) no-repeat 0 0 / 100% 100%; transform: translateX(0); }
```
- 容器宽高比 = 帧格宽高比（`w = h * cellW / cellH`），否则人物被拉扁。
- 大素材（多组动作）：不要全塞首屏；放服务端常量/独立文件按需加载（见 `technique-matrix.md` §3.5）。
- 眨眼/微表情可用同尺寸覆盖层（inpaint 取无缝底色 + 只画眼部 alpha），与主图共用同一裁剪框保证像素对齐。

## 5. 素材体积参考

| 素材 | 尺寸 | 原始 WebP | 说明 |
|---|---|---|---|
| 单张静态 3D 角色 | 300px 高 | 10–25KB | 首屏可内联 |
| 6 帧挥手 | 792×112 | ~17KB | CSS 帧条 |
| 8 帧快跑 | 912×100 | 22KB | CSS 帧条 |
| 8 帧掉头 | 832×88 | 19KB | JS 切帧（欢迎转身） |
| 12 帧点击动作 | 1212×110 | 30–38KB | 4 组 base64 约 177KB → 按需加载 |
| 8 帧推车（大米） | 720×88 | 28KB | 加载态 |
