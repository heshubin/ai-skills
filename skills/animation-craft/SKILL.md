---
name: animation-craft
description: 设计、实现、优化并验证网页与 App 的动画/动效：吉祥物、微交互、点击动作、加载/庆祝动画、欢迎动画、帧动画与 AI 生成绿幕雪碧图、按需加载与性能优化、逐帧走查验证。Use when creating or improving animations, mascots, micro-interactions, motion design, sprite sheets, keyframes, loading/celebration/welcome/click animations, or when the user says 动画、动效、吉祥物、小人、帧动画、雪碧图、逐帧、让动作更细腻/自然/不生硬、多做几组动作、点击动画、加载动画、庆祝动画、欢迎动画、按需加载、prefers-reduced-motion, even if they don't mention this skill.
---

# Animation Craft · 动画与动效制作

为网页/App 做**局部、有质感、可信赖**的动画：吉祥物、微交互、加载/欢迎/庆祝/点击动作、AI 生成的 3D 帧动画等。核心不是「会用某个 CSS 技巧」，而是**先看清环境约束，再选最合适的方案，用证据验收**。本 skill 的方法与工具选型不限于任何一个项目，可迁移到任意前端环境。

> 配套资源（按需查阅，不要一次全读）：
> - `references/technique-matrix.md` — 环境选型矩阵、各技术方案细节与代码骨架、无障碍降级
> - `references/asset-pipeline.md` — AI 帧序列/角色素材生成、绿幕抠图切帧、压缩与内联/按需策略
> - `references/verification.md` — 冻结逐帧、拼图查看、几何采样、回归清单
> - `references/lessons.md` — 踩坑与案例库（每次做完新任务可追加）
> - `scripts/split_sheet.py` — 绿幕雪碧图 → 连通域切帧 → 透明水平动画条（可复用的确定性脚本）

## 1. 心法（先读这 5 条）

1. **展示层优先**：动画是增强，不是主功能。不改布局尺寸、不抢点击热区、不碰数据/权限/保存逻辑；出问题能一键降级为静态。
2. **约束决定方案**：首屏体积预算、能否外链/CDN、接口延迟、目标设备性能、深色模式、`prefers-reduced-motion`——先问清/量清，再决定用 CSS、rAF、Canvas、WebGL 还是别的手段。
3. **保持开放视野**：不要只会上次用过的技巧。CSS / WAAPI / Canvas 2D / SVG / WebGL·Three.js / Lottie·Rive / 视频·WebM / View Transitions / 滚动驱动 / 生成式视频都值得评估；把更优的新做法写回本 skill。
4. **细节靠帧与节奏**：12 帧优于 8 帧；预备 → 动作 → 缓冲；逐帧变速；挤压拉伸 + 阴影/落地/尘团；多组随机、不连续重复、可打断。
5. **证据说话**：数据只能证明「动了」，好不好看必须**逐帧截图 + 拼图逐张看**；连点 ≥3 次、减弱动效、空闲状态、主功能回归缺一不可。

## 2. 工作流

### 第 1 步：定调性与验收
- 找 3–5 个同气质参考（Linear / Stripe / Raycast / Clerk / Vercel / Framer / Lusion / Apple 等），把用户的截图/录屏当验收基准。
- 写下 1 句话目标 + 验收标准（如「点击页头小人有 4 组随机 12 帧动作，不裁切、不遮字、空闲 0 动画」）。

### 第 2 步：看环境选型
按约束查 `references/technique-matrix.md` 的矩阵，选最简单且能达标的方案：
- 固定循环 / 轻微位移 / 指针跟随 / 光环 → **CSS keyframes**
- 固定节奏的帧循环（快跑、推车）→ **CSS `steps`/逐格平移帧条**
- 随机多组、逐帧变速、动作与阴影/粒子同步、可打断重播 → **JS rAF 驱动帧条 + 姿态曲线**
- 粒子/彩屑 → **Canvas 2D**；描线/图标变形 → **SVG**；真 3D / 体积光 → 普通 Web 才考虑 **WebGL/Three.js**；设计师资产 → **Lottie/Rive**（需库时注意约束）
- 选择理由写进文档（为什么不用另一个）。

### 第 3 步：素材与实现
- 写实角色优先**帧动画**：AI 生成单行绿幕雪碧图 → 连通域切帧 → 色度键去溢色 → 共享垂直带保留起跳高度 → WebP。细节/提示词模板/踩坑见 `references/asset-pipeline.md`，切帧直接用 `scripts/split_sheet.py`。
- 不要把单张 3D 渲染图拆四肢做骨骼（会撕裂、洋红线）；不要手绘仿写实 SVG。
- 实现要点：
  - 状态互斥用**状态类**（`is-act` / `is-wave` / `is-run`），同一时刻只显示一个图层；指针/定时器等并行逻辑要避让（比如动作播放时不写阴影/不抢 class）。
  - 帧条容器宽高比必须等于帧格宽高比（`background-size:100% 100%` 会拉伸人物）。
  - 小空间（如 52px 页头）用**姿态帧**表达跳跃/翻转，CSS 位移只做辅助；先量可用像素，必要时基准下移（如 +1.2px）并收敛幅度。
  - 交互要有回应：连点立即打断并重播；每组有随机但不连续重复；播完恢复待机与眨眼。

### 第 4 步：性能与降级
- **空闲必须真静**：`requestAnimationFrame` 自建任务有休眠（空闲 raf=0、任务表空）、运行中的 CSS/WAAPI 动画数 = 0。
- 大素材（多组帧条）从首屏移出，走**按需加载**：缓存优先 → 空闲预取（`setTimeout` + `requestIdleCallback`）→ 点击兜底（先播已有轻动画过渡，素材到达后自动补播）→ 失败重试有上限。细节见 `references/technique-matrix.md`。
- `prefers-reduced-motion: reduce`：不加载/不播放动画、隐藏动画层、显示静态图。
- 尊重暗色主题、窄屏、DPR；先测再声称「不影响性能」。

### 第 5 步：验证（不可跳过）
完整方法见 `references/verification.md`，最低要求：
1. **冻结逐帧**：CSS 用 `getAnimations({subtree:true}).forEach(a=>{a.pause();a.currentTime=T})`；JS 时间线把开始时间设为常量后手动传时间戳；逐帧截图。
2. **拼图逐张看**：放大 2–4 倍做 contact sheet，用看图工具逐张确认姿态、裁切、遮挡。
3. **几何采样**：对全时序 `getBoundingClientRect` 取 `minTop/maxBottom`，确认不顶出视口/页头、不遮文字。
4. **场景回归**：首次 + 连续 ≥8 次 + 快速连点打断 + 自然播完清理 + 减弱动效 + 主功能（列表/时间线/更新时间）+ Console 0 error。

### 第 6 步：交付与积累
- 文档写清：目标、方案选型理由、素材来源与切帧参数、实测数据（体积/耗时/minTop/动画数）、回归结果、遗留风险。
- 完成后把**新踩的坑/新手法**追加一行到 `references/lessons.md`（日期 + 场景 + 结论），让 skill 越用越强。

## 3. 必避的坑（速查）

- **CSS 动画重播陷阱**：`animation` 常驻再用 `animation-play-state: paused/running` 切换，第一次播完会停在 `finished` 末帧、第二次不动。修复：把 `animation` 声明只写在状态类上（类移除即销毁），或用 JS rAF 每次重置；WAAPI `cancel()` 后 CSS 动画也不会自动重启。
- **等分切帧**：多帧雪碧图角色会贴格边，等分会切手臂/串格；必须用连通域（帧数 = 连通域数，不符就报警重来）。
- **丢掉起跳高度**：逐帧各自紧裁会失去上下节奏；用所有帧的共享垂直带裁剪再统一缩放。
- **选择器优先级**：`.parent i` 才盖得过 `i:nth-child(n)` 里的 `animation` 速记；改完要看 computed style。
- **验证假象**：测试脚本里 `cancel()` 所有动画会破坏后续重播；验证重播要在新加载的页面。首次点击正常不代表第二次正常——必测连点。
- **截图 DPR**：Playwright 截图 clip 用 CSS 像素，但新浏览器会话可能 DPR=2，图片像素翻倍；裁剪拼图前先看图片实际宽度换算。
- **空闲残留**：未触发的循环动画仍可能处于 running 消耗资源；默认 `paused` 或只在状态类下声明动画。

## 4. 开放视野（持续更新）

- **更丰富的表现**：WebGL/Three.js/glTF 骨骼与物理、View Transitions、滚动驱动动画、WAAPI 统一时间线、弹簧物理、Rive/Spine/Live2D 骨骼网格、透明 WebM/视频、生成式视频与图生 3D。
- **更系统的设计**：给产品建「动效语气词典」（时长、缓动、弹跳幅度、随机规则、降级策略），新动画按词典做而不是每次拍脑袋。
- **更硬的指标**：记录首屏 HTML/CSS 体积、最大并发动画数、rAF 占空比、掉帧率，用数字守住性能。
- 本 skill 只是起点：遇到更好的工具、平台能力、生成模型或踩坑，按第 6 步写回 `references/lessons.md` / `references/technique-matrix.md`。
