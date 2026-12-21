# 动画验证方法论（冻结逐帧 + 拼图 + 几何 + 回归）

> 目标：把「看起来还行」变成可复现的证据。数据证明动了，拼图证明好看，回归证明不出事。

## 1. 冻结逐帧

### 1.1 CSS 动画（含帧条）

```js
// 在页面/iframe 内执行，T = 毫秒
const el = document.getElementById('hdr-mascot');
el.getAnimations({ subtree: true }).forEach(a => { a.pause(); a.currentTime = T; });
// 截图后，若要继续自然播放需 reload 页面；cancel() 会杀死 CSS 动画且不会自动重建
```
- 先 `classList.add('is-act')` 或触发对应交互，再暂停；逐个 T 截图。
- `getAnimations({subtree:true})` 含暂停态动画，统一设 `currentTime` 最稳。

### 1.2 JS 时间线（欢迎/引导类）

```js
// 先停调度器并固定 start，再手动传时间
mascotSleep_('welcome');
MASCOT_WELCOME.start = 100000;
mascotWelcomeFrame_(100000 + T);
```
- 取完所有 T 后调用最终时刻触发收尾逻辑，检查 DOM 清理。
- 需要「第 k 帧」时刻时对缓动函数求逆（如 `floor(easeInOut(u)*N)=k`）。

### 1.3 JS rAF 动作（点击动作组）

```js
mascotPlayAct_(groupIndex);                 // 启动（可指定组）→ 内部置 active 并 wake rAF
mascotSleep_('act');                        // 停 rAF，切手动驱动
clearTimeout(MASCOT_ACT.endTimer);          // 防止定时收尾把状态清掉
MASCOT_ACT.start = 100000;
mascotActFrame_(100000 + T);                // 任意 T 冻结
// 结束后：mascotActEnd_()
```

### 1.4 验证重播必须用新页面
- 测试脚本对整棵子树 `cancel()` 所有动画后，后续 CSS 动画不会自动重启（除非重新加类/换 animation-name），会误判「不重播」。
- 测「连点重播」应：加载页面 → 等稳定 → 点击 → 等结束 → 再点击，观察 class / strip transform / 实际运行中的动画名与 currentTime。

## 2. 截图与拼图

- 截图：Playwright `page.screenshot({ clip: {x,y,width,height}, path })`，clip 用 CSS 像素。
- **DPR 陷阱**：新会话 DPR 可能为 2，截图实际像素是 clip 的 2 倍；裁剪坐标要乘 `k = img.width / clipWidth`。先打印图片尺寸再裁。
- 拼图：PIL 裁剪每个时刻的关键区域 → 放大 2–4 倍（LANCZOS）→ 网格排列 → 左上角黑底白字标注「时刻/动作名」。
- **逐张 Read 看图**：确认姿态序列正确（蓄力/腾空/翻转/落地/挥手）、无绿边、无裁切、无遮挡文字、不同组动作明显不同。
- 视口/元素位置：不要写死 clip 坐标，先读 `mascot.getBoundingClientRect()` 再算（窄屏/页头布局会变）。

## 3. 几何与状态采样

```js
// 全时序采样裁切：每 20ms 调一次帧函数，记录边界
let minTop = 999, maxBottom = -999;
for (let t = 0; t <= d; t += 20) {
  frameFn(base + t);
  const b = el.getBoundingClientRect();
  minTop = Math.min(minTop, b.top);
  maxBottom = Math.max(maxBottom, b.bottom);
}
// 判据：minTop >= 0（不被视口顶部裁切），maxBottom <= 页头/容器底（不压到下方内容）
```
- 同时记录：`strip.style.transform` 与帧号对应、`fig.style.transform`、shadow transform/opacity、`className`、`MASCOT_ACT.loaded/active`、`raf`、`tasks`、`getAnimations().filter(a=>a.playState==='running').length`。
- 若元素接近顶部，把动作基准下移（如 +1.2px）并收敛上跳幅度，直到全篇 `minTop > 0`。

## 4. 交互与回归清单

**交互**
- [ ] 首次点击/触发：正确进入状态、帧条推进、姿态/阴影变化
- [ ] 连续 ≥8 次：多组均出现、无连续重复（随机规则）、每次结束干净
- [ ] 快速连点（300ms 内再点）：打断并从第 1 帧重播（`strip=translateX(0%)`）
- [ ] 自然播完：class 清干净、inline style 清干净、恢复待机
- [ ] 二次挥手/二次循环：不因 `finished` 停末帧

**性能 / 降级**
- [ ] 空闲：`raf=0`、`tasks` 空、running animations = 0
- [ ] `prefers-reduced-motion: reduce` 重载：不播放欢迎/不加载动作素材/不注入样式/点击无动作/静态图可见
- [ ] 按需加载：冷启动就绪时 `loaded=false`、无样式注入；预取完成时间与缓存大小；缓存重载同步注入；未加载时点击走兜底
- [ ] 主功能：列表/时间线项数、数据更新时间、关键按钮正常
- [ ] Console：`0 errors`（记录既有 warning 数量）
- [ ] 窄屏（如 1038 宽）与 1440 宽都检查几何

**素材**
- [ ] 拼图逐张看过：每组动作序列连贯、肢体清楚、无绿边
- [ ] 体积：首屏 CSS/HTML 变化量、单条 WebP 大小

## 5. 报告里必须写的数据

- 动作组：名称、帧数、时长、显示尺寸、素材源
- 首屏体积（前后对比）、按需缓存大小、预取耗时
- `minTop / maxBottom`、帧条 transform 抽样、连点顺序与重复检查
- 回归结论（减弱动效/idle/主功能/Console）
