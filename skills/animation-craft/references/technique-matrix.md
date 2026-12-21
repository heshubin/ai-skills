# 技术选型矩阵与代码骨架

> 用法：先看 §1 环境画像，再看 §2 方案矩阵，按「最简且达标」原则选型；§3 给可直接照抄的代码骨架；§4 是按需加载与降级的通用模式。

## 1. 先画环境画像（动手前问自己 8 个问题）

| 问题 | 为什么重要 |
|---|---|
| 单页内联 / 多页 / 组件库？能否外链 CDN 或 npm 包？ | 决定 Lottie/Rive/Three.js 是否可用 |
| 首屏体积预算（HTML+CSS+JS 约多少 KB）？ | 决定大素材内联还是按需加载 |
| 有无后端 RPC？延迟多少（GAS 约 2–4s）？能缓存吗？ | 决定能否按需拉素材、是否要空闲预取 |
| 运行设备（PC/移动/低端 PDA）、浏览器版本？ | 决定 Canvas/WebGL/WAAPI/View Transitions 是否可用 |
| 是否在严格 CSP / sandbox iframe 中？ | 影响内联脚本、blob、`eval` 等 |
| 是否需要暗色、窄屏、多语言？ | 影响素材与布局 |
| 是否必须支持 `prefers-reduced-motion`？ | 几乎所有场景都应支持 |
| 动画是装饰还是要表达状态/反馈？ | 决定是否必须可中断、可重播、可靠降级 |

## 2. 方案矩阵

| 方案 | 最适合 | 优点 | 代价 / 注意 |
|---|---|---|---|
| CSS `@keyframes` / `transition` | 指针跟随、呼吸/漂浮、光环、弹跳、颜色/透明度 | 最轻、可走合成层、零依赖 | 复杂编排难；重播陷阱见下 |
| CSS 帧条（`steps` 或显式 `translateX` 关键帧） | 固定节奏循环：快跑、推车、挥手、待机 | 代码极少、纯合成层、稳定 | 帧时长固定；随机多组/打断/逐帧变速难；容器必须与帧格同宽高比 |
| JS rAF 驱动帧条 + 姿态曲线 | 随机多组动作、逐帧变速、位移/挤压/旋转/阴影同步、连点打断 | 完全可控、可冻结验证、可喂不同素材 | 自己管 rAF 休眠/清理；注意别让并行逻辑抢 style |
| Web Animations API（`element.animate`） | 需要暂停/拖动/改速/编排的过渡与微交互 | 合成层 + 可编程，比 rAF 省心 | 兼容性（Safari 旧版）与清理；`cancel()` 之后 CSS 动画不会自动恢复 |
| Canvas 2D | 彩屑、粒子、尘团、光效、需要大量小元素 | 灵活、性能可控 | DPR 缩放、离屏、销毁、独立 rAF；文本/矢量不如 DOM/SVG |
| SVG（SMIL/CSS/JS） | 描线光尾、图标 morph、路径动画 | 路径可 `getTotalLength`/`getPointAtLength`，清晰 | 节点多会掉帧；不适合写实角色 |
| WebGL / Three.js / R3F | 真 3D 角色、镜头、体积光、物理 | 表现上限最高 | 包体与复杂度高、移动端发热；自研/维护成本大，普通内联网页面慎用 |
| Lottie / Rive | 设计师矢量资产、状态机交互 | 体积小、交互动画强 | 需运行时库或 wasm；离线内联场景要评估体积；Rive 状态机非常适合"多组随机动作" |
| 视频 / 透明 WebM / APNG / GIF | 长序列、电影感镜头、复杂粒子 | 质量高、制作路径成熟 | 体积大、首帧与解码成本、不可按帧交互；GIF 色带/体积差 |
| View Transitions API / 滚动驱动 CSS | 页面级转场、滚动叙事 | 原生、声明式、渐进增强 | 浏览器支持差异，需要降级 |
| 生成式视频 / AI 帧序列 | 无实拍素材时的写实角色动画 | 风格一致、出图快 | 帧数不完全可控、需后处理；注意角色一致性与水印/版权 |

**不推荐的路线**：从单张 3D 渲染图切四肢做骨骼（接缝撕裂/洋红线）；手绘 SVG 仿写实角色（易失真）；把大 base64 图片常量全塞首屏（拖慢首屏）。

## 3. 代码骨架

### 3.1 CSS 帧条（固定循环，可反复重播）

```css
/* 只在状态类下声明 animation：类移除动画即销毁，再次加类从第 1 帧重播 */
.mascot-run { width: 49px; height: 43px; overflow: hidden; opacity: 0; }
.mascot-run .strip { position: absolute; left: 0; top: 0; width: 800%; height: 100%;
  background: var(--mascot-run) no-repeat 0 0 / 100% 100%; transform: translateX(0); }
.is-run .mascot-run { opacity: 1; }
.is-run .mascot-run .strip { animation: strip8 .72s linear infinite; }
@keyframes strip8 {
  0%, 12.4% { transform: translateX(0); }
  12.5%, 24.9% { transform: translateX(-12.5%); }
  /* ...每格 1/8 宽，末段 -87.5% ... */
}
/* 不要这样写：.strip { animation: strip8 ... paused } + .is-run .strip { play-state: running }
   第一次播完停在 finished 末帧，第二次点击不会重播。 */
```

### 3.2 JS rAF 驱动帧条 + 姿态关键点（推荐用于多组随机动作）

```js
const ACT = { active: false, group: null, start: 0, endTimer: null };
const GROUPS = [{
  key: 'spin', bg: 'var(--act-a)', frames: 12, w: 38.8, h: 44, duration: 1250,
  framesMs: [80, 185, 270, /*...*/ 1250],            // 逐帧变速：每帧结束时刻
  keys: [                                            // [t, y, sx, sy, rot, shadowScale, shadowOpacity]
    [0, 0, 1, 1, 0, 1, 1],
    [185, 1, 1.05, .92, 0, 1.08, 1],
    [655, -3.5, 1.01, .99, 0, .64, .55],
  ]
}];
function poseAt(g, t) { /* 找所在区间，smoothstep 插值 6 维 */ }
function frameIdx(g, t) { for (let i = 0; i < g.framesMs.length; i++) if (t < g.framesMs[i]) return i; return g.frames - 1; }
function start(g) {
  Object.assign(ACT, { active: true, group: g, start: 0 });
  fig.style.width = g.w + 'px'; fig.style.height = g.h + 'px'; fig.style.backgroundImage = g.bg;
  strip.style.width = g.frames * 100 + '%'; stage.classList.add('is-act');
  wake('act', frame); clearTimeout(ACT.endTimer); ACT.endTimer = setTimeout(end, g.duration + 70);
}
function frame(ts) {
  if (!ACT.active || document.hidden) return;
  if (!ACT.start) ACT.start = ts;
  const t = Math.min(ACT.group.duration, ts - ACT.start);
  strip.style.transform = `translateX(${-frameIdx(ACT.group, t) * 100 / ACT.group.frames}%)`;
  const p = poseAt(ACT.group, t);
  fig.style.transform = `translate(-50%,-50%) translateY(${p.y}px) scale(${p.sx},${p.sy}) rotate(${p.rot}deg)`;
  shadow.style.transform = `scale(${p.sh})`; shadow.style.opacity = p.op;
}
function end() { ACT.active = false; stage.classList.remove('is-act'); /* 清 inline style、休眠 rAF、恢复定时器 */ }
```
要点：随机抽组且不与上次重复；点中即重播（打断）；结束清 inline 样式；`document.hidden` 停帧；减弱动效直接不启动。

### 3.3 共享 rAF 调度器（推荐）

```js
const FX = { raf: 0, tasks: {} };   // tasks[name] = fn(ts)
function wake(name, fn) { FX.tasks[name] = fn; if (!FX.raf && !document.hidden) FX.raf = requestAnimationFrame(tick); }
function sleep(name) { delete FX.tasks[name]; if (!Object.keys(FX.tasks).length && FX.raf) { cancelAnimationFrame(FX.raf); FX.raf = 0; } }
function tick(ts) {
  FX.raf = 0;
  if (document.hidden) return;
  Object.keys(FX.tasks).forEach((k) => FX.tasks[k] && FX.tasks[k](ts));
  if (Object.keys(FX.tasks).length) FX.raf = requestAnimationFrame(tick);
}
document.addEventListener('visibilitychange', () => {
  if (document.hidden) { if (FX.raf) { cancelAnimationFrame(FX.raf); FX.raf = 0; } }
  else if (!FX.raf && Object.keys(FX.tasks).length) FX.raf = requestAnimationFrame(tick);
});
```
验收口径：空闲时 `FX.raf === 0 && Object.keys(FX.tasks).length === 0`。

### 3.4 Canvas 彩屑（要点）

- `canvas.width = cssW * dpr`、`ctx.scale(dpr, dpr)`；播放结束清空并移除 canvas / 取消 rAF。
- 粒子数量按面积估算（几十个足够）；用简单重力 + 阻力 + 旋转，颜色取品牌色。
- 不要每帧重建渐变/阴影，避免重排。

### 3.5 按需加载大素材（通用模式）

```
首屏：仅内联关键素材（静态图、循环动画条）
大素材（多组动作条）：服务端常量/接口，或静态站点独立 .json/.css 文件
前端：
  1) 同步查 sessionStorage/localStorage 缓存 → 命中直接注入 <style> 或解码
  2) 未命中：首屏稳定后 delay 1.2s + requestIdleCallback(timeout 2s) 预取
  3) 点击兜底：素材未到达 → 先播已有轻动画（如挥手）+ 立刻发起加载 → 到达后 6s 内自动补播
  4) 失败重试有上限（如 2 次）；弱网/隐私模式缓存失败忽略
  5) prefers-reduced-motion：不加载、不注入、点击无动作
缓存键带版本：ob.mascot.acts.v1，素材变更时换版本
```
GAS 场景：`google.script.run` 单次 2–4s，所以不要「点击才首次请求」；空闲预取 + 点击兜底体验最好。若产品坚持严格按需，可去掉预取，但接受首次点击延迟。

## 4. 按环境的典型打法

| 环境 | 建议 |
|---|---|
| Google Apps Script 单页看板（内联、零外链、RPC 2–4s） | 关键素材 base64 内联 CSS；动作条放服务端 `.js` 常量 + `api*` 接口（`requireViewer_` 鉴权，不打开表格）；sessionStorage 缓存 + 空闲预取 + 点击兜底；无库 |
| 普通 React/Vue 站点（有构建、可 npm） | 优先 CSS/WAAPI；复杂吉祥物可上 Rive/Lottie（按需 import）；真 3D 用 R3F；用 `React.lazy`/动态 import 分包 |
| 静态单 HTML / 报告 / 演示 | 全内联小体积；SVG 描线 + CSS；大帧条可 base64 放 `--var`；提供减弱动效 |
| React Native / App | `Animated`/Reanimated 做位移与手势；序列帧用 `Image` + `source` 数组或 `expo-image`；注意内存与旧机帧率 |
| 低端机/公共大屏 | 减少帧数与并发动画；只用 transform/opacity；必要时降低帧率或改成静态轮播 |

## 5. 无障碍与降级

```css
@media (prefers-reduced-motion: reduce) {
  .anim-layer, .anim-layer * { animation: none !important; transition: none !important; }
  .anim-frame-layer, .anim-speed { display: none !important; }
  .anim-static { display: block !important; }
}
```
JS：`matchMedia('(prefers-reduced-motion: reduce)').matches` 时直接跳过动作与预取；不要只靠 CSS 隐藏，JS 动画也要跳过。
