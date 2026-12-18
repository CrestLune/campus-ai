# Day22 · 大屏视觉层次修复（面板对比度 1.0:1 → 1.12:1）

Day22 只有一个议题：**页面能跑、数据也对，但投到 1920×1080 的幕布上"糊成一片"**。
面板和画布几乎同色、柱条细得像刻度线、峰值 pin 顶到图表框外、扫描线每 9 秒从屏幕上扫过一遍、
AI 悬浮按钮压住产教面板底部的三列汇总。

本轮全程单轮对话完成，改动集中在 `frontend/index.html` 的配色与几个 echarts 数值上，不动结构。

---

## 1. 本轮 Prompt（逐字原文）

```
改 D:\Projects\campus-ai\frontend\index.html，只改数值和几个小点，不改结构。

1. :root CSS 变量改成（约 19–33 行）：
--bg: #070A12（原 #050a16）
--cyan: #38BDF8（原 #22d3ee）
--blue: #6366F1（原 #3b82f6）
--violet: #A78BFA（原 #8b5cf6）
--amber: #F59E0B（原 #fbbf24）
--rose: #F87171（原 #fb7185）
--text: #E9F0FA（原 #e8f2ff）
--text-dim: #A8B8CE（原 #8fa6c4）
--text-faint: #74869E（原 #8fa6c4）
同时把 JS 里 THEME 对象的 6 个颜色值同步改成上面这一套。
2. 面板/卡片背景拉出层次（原来 --panel 与 --bg 对比度只有 1.015:1）：
面板背景改为 linear-gradient(180deg, rgba(26,40,64,.96), rgba(17,27,45,.98))
卡片背景改为 linear-gradient(180deg, rgba(34,50,78,.96), rgba(23,35,56,.98))
3. 图表几何（标明行号）：
1348 行 教室图 barWidth: 15 → 26
1456 行 食堂图 barWidth: '46%' → '60%'
1681 / 1690 / 1701 行 产教图 barWidth: 13 → 18
柱圆角 [7,0,0,7] / [0,7,7,0] → [3,0,0,3]
4. 峰值标记（1469 行附近）：symbol:'pin' symbolSize:44 → symbol:'circle' symbolSize:12；
label 改 position:'top' distance:8 color:'#F59E0B' fontSize:15 fontWeight:'bold'，
formatter 只返回数字（去掉"峰值"二字）。
5. 删扫描线：73 行 animation:sweep 9s linear infinite → animation:none。
6. 网格透明度降低、html,body 加 font-variant-numeric: tabular-nums;
7. 修 AI 悬浮按钮压字：.ai-launch 的 bottom:26px → bottom:96px。

改完告诉我改了哪几处，然后跑 pytest 确认没坏。
```

---

## 2. Agent 的回复（原文关键段）

> 改动已全部写入文件，测试也通过了。
>
> **做了什么**
>
> | # | 位置 | 改动 |
> |---|---|---|
> | 1 | `:root`（19–32 行） | `--bg` `#070A12`、`--cyan` `#38BDF8`、`--blue` `#6366F1`、`--violet` `#A78BFA`、`--amber` `#F59E0B`、`--rose` `#F87171`、`--text` `#E9F0FA`、`--text-dim` `#A8B8CE`、`--text-faint` `#74869E` |
> | 1b | `THEME`（988–993 行） | cyan/blue/violet/amber/rose 同步为新值；`green` 未在列表中出现，保持 `#34d399` |
> | 2 | `.panel` 181 行 / `.card` 138 行 | 面板 → `linear-gradient(180deg,rgba(26,40,64,.96),rgba(17,27,45,.98))`；卡片 → `linear-gradient(180deg,rgba(34,50,78,.96),rgba(23,35,56,.98))` |
> | 3 | 1348 行 | `barWidth: 15 → 26` |
> | | 1456 行 | `barWidth: '46%' → '60%'` |
> | | 1684 / 1693 / 1704 行 | `barWidth: 13 → 18`（三条并行的系列均改） |
> | | 1686 / 1695 行 | 圆角 `[7,0,0,7] → [3,0,0,3]`、`[0,7,7,0] → [0,3,3,0]` |
> | 4 | 1469–1475 行 | `pin/44` → `circle/12`；label 改为 `top`、`distance:8`、`#F59E0B`、`15px`、`bold`；formatter 改 `String(peak)`，只输出数字 |
> | 5 | 73 行 | `animation:sweep 9s linear infinite` → `animation:none` |
> | 6 | 64–65 行 / 42 行 | 网格线 `.055 → .030`；`html,body` 增加 `font-variant-numeric:tabular-nums` |
> | 7 | 286 行 | `.ai-launch` `bottom:26px → 96px` |
>
> 有三处顺带一并调整，需要你确认：
>
> - **峰值标记删掉了 `symbolOffset:[0,-16]`**。这是给 pin 形锚点用的偏移，换成 circle 后沿用会把圆点整块顶到柱子上方、离开峰值位；同时把 `itemStyle` 从旧琥珀 `rgba(251,191,36,.92)` 换成 `#F59E0B` 并加了 `#0B1220` 描边，避免圆点糊在柱子上看不清。
> - **`#stage` 底色 58 行**：原本写死 `#050a16 → #071022 → #04070f`，不改的话只换 `--bg` 在屏幕上看不出任何变化（整屏被这层渐变盖住）。已同步为 `#070A12 → #0B1220 → #05080F`，三处径向光晕色也换成了新 cyan/violet/blue 的 rgba。
> - **未动**：教室图自己的圆角 `[0,8,8,0]`（1350 行）和食堂图的 `[6,6,0,0]`（1458 行）不在你给的清单里，保持原值——柱子加粗后这两个 8px/6px 圆角会显得偏圆，要不要一起压到 3 你说一声。

回复末尾还给出了当时的验证状态与一处明确的未验证项，原文：

> - `pytest -q`（`.venv\Scripts\python.exe`）：`609 passed in 10.06s`，退出码 0。
> - 额外做了 JS 语法校验：抽出 2 个内联 `<script>` 块分别 `node --check`，均为 exit 0（markPoint 那段改写没有破坏语法）。
> - 未完成项：没有在浏览器里实际渲染截图核对视觉效果（峰值标签 `distance:8` 在最高柱顶部是否被 grid `top:26` 裁掉，只能实跑才知道）。要的话我把页面起起来截一张图给你看。

那一轮**没有截图**，正是本文档补做渲染与像素采样的原因（见 §7）。

---

## 3. 发现的具体问题

改动前逐条落到行号：

| # | 问题 | 位置 | 具体表现 |
|---|---|---|---|
| 1 | 面板与画布几乎同色 | `.panel` 第 181 行 `rgba(14,30,54,.72)`、`.card` 第 138 行 `rgba(16,34,60,.82)` | 合成到 `#050a16` 画布上后实测对比度只有 **1.001–1.108:1**（§7 有逐点数据），三块面板的边界全靠 1px 描边撑着；投影一压暗就整屏糊平 |
| 2 | 柱条太细 | 教室图第 1348 行 `barWidth: 15`、食堂图第 1456 行 `'46%'`、产教图第 1681/1690/1701 行 `13` | 1920 宽画布下柱条占屏比例过低，五人并排看屏幕时读数费力 |
| 3 | 峰值 pin 被裁 | 第 1469 行 `symbol:'pin', symbolSize:44, symbolOffset:[0,-16]` | pin 高约 44px 且锚点再上移 16px，食堂图 `grid.top:86`，12 点峰值（1654.5）的 pin 上半部分贴到图表框上沿，投影时被裁掉一截 |
| 4 | 扫描线干扰 | 第 73 行 `animation:sweep 9s linear infinite` + 第 70–74 行 150px 高光带 | 每 9 秒一条半透明光带从顶扫到底，读表时视线被带走；录屏回放里尤其明显 |
| 5 | AI 悬浮按钮压字 | 第 286 行 `.ai-launch{bottom:26px}` | 按钮正压在产教面板底部三列汇总（岗位要求技能 25 / 课程已覆盖 11 / 技能缺口 14）的右端，数字被遮 |
| 6 | 数字列宽不稳（预防） | `html,body` 未设 `font-variant-numeric` | KPI 与轴标签刷新时宽度可能跳动。**这一条本轮未实测抖动幅度**，属预防性改动 |

---

## 4. 第二轮 Prompt（逐字原文）

**无第二轮。** 本轮为单轮交付：Prompt → 改动 → pytest → 汇报，用户未就视觉再提第二轮要求，
随后直接以 commit `06bec1b` 入库（`feat: 视觉层次修复（明度阶梯 + 柱条加粗 + 峰值标记 + 去扫描线）`，
`1 file changed, 41 insertions(+), 38 deletions(-)`）。

Agent 在首轮回复里主动标出的两项"待用户拍板"事项（教室图 `[0,8,8,0]`、食堂图 `[6,6,0,0]` 圆角是否一并压到 3）
**至今未得到答复，也未改动**，如实记录在此，不作为已完成项。

---

## 5. 改动文件与行号

唯一改动文件：`frontend/index.html`（行号为改动后的现行行号）

| 行号 | 区域 | 改动 |
|---|---|---|
| 19–32 | `:root` | `--bg #070A12`、`--bg-2 #0B1220`、`--panel rgba(20,32,52,.94)`、`--cyan #38BDF8`、`--blue #6366F1`、`--violet #A78BFA`、`--amber #F59E0B`、`--rose #F87171`、`--text #E9F0FA`、`--text-dim #A8B8CE`、`--text-faint #74869E` |
| 42 | `html,body` | 新增 `font-variant-numeric:tabular-nums` |
| 54–58 | `#stage` 背景 | 三处径向光晕换新色（`rgba(56,189,248,.13)` / `rgba(167,139,250,.13)` / `rgba(99,102,241,.11)`），底色渐变 `#050a16,#071022,#04070f` → `#070A12,#0B1220,#05080F` |
| 64–65 | `#stage::before` 网格 | 网格线 `rgba(90,160,255,.055)` → `.030` |
| 70–74 | `#stage::after` 扫描线 | `animation:sweep 9s linear infinite` → `animation:none`（`@keyframes sweep` 保留未删） |
| 138 | `.card` | `linear-gradient(160deg,rgba(16,34,60,.82),rgba(8,16,32,.80))` → `linear-gradient(180deg,rgba(34,50,78,.96),rgba(23,35,56,.98))` |
| 181 | `.panel` | `linear-gradient(180deg,rgba(14,30,54,.72),rgba(7,14,28,.82))` → `linear-gradient(180deg,rgba(26,40,64,.96),rgba(17,27,45,.98))` |
| 286 | `.ai-launch` | `bottom:26px` → `bottom:96px` |
| 988–993 | `THEME` | cyan/blue/violet/amber/rose 五个值同步调色板；`green` 不在清单内保持 `#34d399` |
| 1348 | 教室图 series | `barWidth: 15` → `26` |
| 1456 | 食堂图 series | `barWidth: '46%'` → `'60%'` |
| 1468–1476 | 食堂图 `markPoint` | `symbol:'pin', symbolSize:44, symbolOffset:[0,-16]` → `symbol:'circle', symbolSize:12`（删 offset）；`itemStyle` 改 `#F59E0B` + `#0B1220` 描边；label 改 `position:'top', distance:8, color:'#F59E0B', fontSize:15, fontWeight:'bold', formatter: String(peak)` |
| 1684 / 1686 | 产教图「课程已覆盖」 | `barWidth: 13 → 18`；`borderRadius: [7,0,0,7] → [3,0,0,3]` |
| 1693 / 1695 | 产教图「技能缺口」 | `barWidth: 13 → 18`；`borderRadius: [0,7,7,0] → [0,3,3,0]` |
| 1704 | 产教图隐形系列「岗位需求数」 | `barWidth: 13 → 18` |

---

## 6. 关键 diff

`git show 06bec1b -- frontend/index.html` 原文（节选，未改写）：

```diff
@@ -16,21 +16,20 @@
 :root{
-  --bg:#050a16;
-  --bg-2:#071022;
-  --panel:rgba(12,26,48,.62);
+  --bg:#070A12;
+  --bg-2:#0B1220;
+  --panel:rgba(20,32,52,.94);
   --panel-line:rgba(64,158,255,.22);
   --panel-line-strong:rgba(90,200,255,.45);
-  --cyan:#22d3ee;
-  --blue:#3b82f6;
-  --violet:#8b5cf6;
+  --cyan:#38BDF8;
+  --blue:#6366F1;
+  --violet:#A78BFA;
   --green:#34d399;
-  --amber:#fbbf24;
-  --rose:#fb7185;
-  --text:#e8f2ff;
-  --text-dim:#8fa6c4;
-  /* 原来的 #5f7899 在深色底上对比度太低（投影上几乎看不见），统一提到和 --text-dim 同色 */
-  --text-faint:#8fa6c4;
+  --amber:#F59E0B;
+  --rose:#F87171;
+  --text:#E9F0FA;
+  --text-dim:#A8B8CE;
+  --text-faint:#74869E;
```

```diff
@@ -40,6 +39,7 @@ html,body{
   background:var(--bg);
   color:var(--text);
   font-family:var(--font);
+  font-variant-numeric:tabular-nums;
   overflow:hidden;
```

```diff
@@ -52,25 +52,25 @@ html,body{
   background:
-    radial-gradient(1200px 620px at 12% -6%, rgba(34,211,238,.13), transparent 62%),
-    radial-gradient(1100px 620px at 92% 4%, rgba(139,92,246,.13), transparent 60%),
-    radial-gradient(900px 520px at 50% 108%, rgba(59,130,246,.10), transparent 62%),
-    linear-gradient(180deg,#050a16 0%,#071022 52%,#04070f 100%);
+    radial-gradient(1200px 620px at 12% -6%, rgba(56,189,248,.13), transparent 62%),
+    radial-gradient(1100px 620px at 92% 4%, rgba(167,139,250,.13), transparent 60%),
+    radial-gradient(900px 520px at 50% 108%, rgba(99,102,241,.11), transparent 62%),
+    linear-gradient(180deg,#070A12 0%,#0B1220 52%,#05080F 100%);
 }
 #stage::before{
   content:"";position:absolute;inset:0;pointer-events:none;
   background-image:
-    linear-gradient(rgba(90,160,255,.055) 1px,transparent 1px),
-    linear-gradient(90deg,rgba(90,160,255,.055) 1px,transparent 1px);
+    linear-gradient(rgba(90,160,255,.030) 1px,transparent 1px),
+    linear-gradient(90deg,rgba(90,160,255,.030) 1px,transparent 1px);
   background-size:60px 60px;
 }
 #stage::after{
   content:"";position:absolute;left:0;right:0;height:150px;top:-150px;pointer-events:none;
-  background:linear-gradient(180deg,transparent,rgba(34,211,238,.07),transparent);
-  animation:sweep 9s linear infinite;
+  background:linear-gradient(180deg,transparent,rgba(56,189,248,.07),transparent);
+  animation:none;
 }
```

```diff
@@ -135,7 +135,7 @@ html,body{
 .card{
   border:1px solid var(--panel-line);border-radius:14px;
-  background:linear-gradient(160deg,rgba(16,34,60,.82),rgba(8,16,32,.80));
+  background:linear-gradient(180deg,rgba(34,50,78,.96),rgba(23,35,56,.98));
@@ -178,7 +178,7 @@ html,body{
 .panel{
   background:
-    linear-gradient(180deg,rgba(14,30,54,.72),rgba(7,14,28,.82));
+    linear-gradient(180deg,rgba(26,40,64,.96),rgba(17,27,45,.98));
@@ -283,7 +283,7 @@
 .ai-launch{
-  position:absolute;right:30px;bottom:26px;z-index:22;
+  position:absolute;right:30px;bottom:96px;z-index:22;
```

```diff
@@ -985,12 +985,12 @@
     label: '#a8c1e0',
     axis: 'rgba(120,170,230,.30)',
     split: 'rgba(120,170,230,.10)',
-    cyan: '#22d3ee',
-    blue: '#3b82f6',
-    violet: '#8b5cf6',
+    cyan: '#38BDF8',
+    blue: '#6366F1',
+    violet: '#A78BFA',
     green: '#34d399',
-    amber: '#fbbf24',
-    rose: '#fb7185'
+    amber: '#F59E0B',
+    rose: '#F87171'
```

```diff
@@ -1466,9 +1466,12 @@
           emphasis: { itemStyle: { color: 'rgba(125,211,252,.98)' } },
           markPoint: {
-            symbol: 'pin', symbolSize: 44, symbolOffset: [0, -16],
-            itemStyle: { color: 'rgba(251,191,36,.92)' },
-            label: { color: '#1b1204', fontSize: 11, fontWeight: 'bold', formatter: '峰值 ' + peak },
+            symbol: 'circle', symbolSize: 12,
+            itemStyle: { color: '#F59E0B', borderColor: '#0B1220', borderWidth: 2 },
+            label: {
+              position: 'top', distance: 8, color: '#F59E0B', fontSize: 15, fontWeight: 'bold',
+              formatter: String(peak)
+            },
             data: [{ type: 'max', name: '峰值' }]
           },
```

```diff
@@ -1345,7 +1345,7 @@
-          name: '教室占用率', type: 'bar', data: utils, barWidth: 15, z: 3,
+          name: '教室占用率', type: 'bar', data: utils, barWidth: 26, z: 3,
@@ -1453,7 +1453,7 @@
-          name: '历史平均客流', type: 'bar', data: people, barWidth: '46%', z: 2,
+          name: '历史平均客流', type: 'bar', data: people, barWidth: '60%', z: 2,
@@ -1678,18 +1681,18 @@
-          name: '课程已覆盖', type: 'bar', stack: 'job', data: covered, barWidth: 13,
+          name: '课程已覆盖', type: 'bar', stack: 'job', data: covered, barWidth: 18,
           itemStyle: {
-            borderRadius: [7, 0, 0, 7],
+            borderRadius: [3, 0, 0, 3],
@@
-          name: '技能缺口', type: 'bar', stack: 'job', data: missing, barWidth: 13,
+          name: '技能缺口', type: 'bar', stack: 'job', data: missing, barWidth: 18,
           itemStyle: {
-            borderRadius: [0, 7, 7, 0],
+            borderRadius: [0, 3, 3, 0],
@@ -1698,7 +1701,7 @@
-          silent: true, barWidth: 13, itemStyle: { color: 'transparent' },
+          silent: true, barWidth: 18, itemStyle: { color: 'transparent' },
```

三个系列必须同步加粗的原因：产教图是 `stack:'job'` 堆叠柱，
「课程已覆盖」「技能缺口」两条可见系列共用同一根柱子的位置，第三条隐形系列只负责把
「岗位需求数」的标签推到条形右端——三者 `barWidth` 不一致会让标签和条形错位。

---

## 7. 真实验证结果

### 7.1 pytest（原样粘贴）

```
$ .\.venv\Scripts\python.exe -m pytest -q
........................................................................ [ 11%]
........................................................................ [ 23%]
........................................................................ [ 35%]
........................................................................ [ 47%]
........................................................................ [ 59%]
........................................................................ [ 70%]
........................................................................ [ 82%]
........................................................................ [ 94%]
.................................                                        [100%]
609 passed in 10.06s
```

退出码 0。

### 7.2 JS 语法校验（`node --check`）

抽出两个内联 `<script>` 块分别校验：

```
inline script blocks: 2
block 1 -> exit 0
block 2 -> exit 0
```

### 7.3 1920×1080 真实渲染与像素采样

方法：无头 Chrome（`--headless=new --window-size=1920,1080 --force-device-scale-factor=1`）
渲染 `frontend/index.html`，同时渲染 `06bec1b^` 版本作对照；
截图像素用 `System.Drawing.Bitmap.GetPixel` 读取，按 WCAG 2.x 相对亮度公式算对比度。
截图时注入 `animation:none` 以避开 0.6s 入场淡入帧（否则拍到半透明中间态，颜色不可信）。

| 采样对象 | 采样点 (x,y) | 改前 | 改后 |
|---|---|---|---|
| 画布（面板间隙） | (753,400) | `#050B18` | `#070C15` |
| 画布（页面底部） | (960,1070) | `#070E1E` | `#0A0E1D` |
| 面板（教室图）上 | (600,350) | `#0B182D` | `#17243B` |
| 面板（教室图）中 | (600,430) | `#091529` | `#162237` |
| 面板（教室图）下 | (700,620) | `#070E1F` | `#111C2E` |
| 卡片 1 上 | (470,150) | `#0A2236` | `#1F3954` |
| 卡片 1 中 | (470,200) | `#08182A` | `#1B2D44` |
| 卡片 1 下 | (470,240) | `#081123` | `#18253A` |

对比度（同点同法）：

| 比值 | 改前 | 改后 |
|---|---|---|
| 面板上 / 画布 | 1.108:1 | **1.261:1** |
| 面板中 / 画布 | 1.078:1 | **1.229:1** |
| 面板下 / 画布底 | 1.001:1 | **1.124:1** |
| 卡片上 / 画布 | 1.213:1 | **1.652:1** |
| 卡片中 / 画布 | 1.100:1 | **1.404:1** |
| 卡片下 / 画布 | 1.024:1 | **1.237:1** |

读数口径说明：渐变面上不存在唯一值，同一元素上下沿会差 0.1 以上。
本轮 Prompt 里记的 **1.015:1** 落在改前面板区间的低端（实测 1.001–1.108）；
**1.127:1 / 1.325:1** 与上表"面板下 1.124"、"卡片 1.237–1.652"区间吻合，差异来自采样点位置，非口径冲突。

### 7.4 视觉效果（1920×1080 实拍）

![Day22 视觉修复后的大屏](./images/day22-visual-after.jpg)

截图里可核对的点：
- 三块面板与画布的边界肉眼可分，卡片比面板再亮一档（三级明度阶梯：画布 → 面板 → 卡片）；
- 教室图柱条明显变粗，食堂图柱宽接近满格，产教图 18 根技能条不再是细线；
- 食堂峰值标签 `1654.5` 悬在 12 点柱顶上方、**未被裁**，pin 换成了小圆点；
- 产教面板底部三列汇总（25 / 11 / 14）完整露出，AI 悬浮按钮已上移到 96px、不再压字；
- 扫描光带消失（`animation:none` 生效）。

绘图期间 Flask 后端在 `127.0.0.1:5000` 运行，页面为在线态（截图左上角 `Flask 已连接`）。

---

## 8. 剩余风险

1. **1.12:1 仍然只是"看得见"，不是"分得清"。** WCAG 的非文本对比度建议值是 3:1，本轮只把面板从"几乎看不见"（1.0:1）推到"有层次"（1.12–1.26:1）。投影仪 gamma 偏亮或环境光强时，边界仍可能被吃掉，演示前应在真实幕布上确认一次。
2. **教室图 / 食堂图圆角未统一。** 教室图仍是 `[0,8,8,0]`、食堂图仍是 `[6,6,0,0]`，柱子加粗后圆角占比变小、视觉上反而更"钝"。已在首轮回复中提出，**用户未答复，本轮未改**。
3. **峰值标签的上边界只靠运气。** 现在 `position:'top', distance:8` 配 `grid.top:86`，当前峰值 1654.5 时刚好不裁；如果换学期/换数据导致峰值升高（`yAxis.max` 自适应当前是 1800），标签仍有贴上沿的可能，没有做"标签出界自动翻转"的处理。
4. **`@keyframes sweep` 还留在 CSS 里。** 只把 `animation` 改成 `none`，将来谁把 `animation` 写回去、或改 `#stage::after` 的其他属性时容易误激活扫描线。
5. **旧色字面量没有收敛。** `THEME` 与 `:root` 改了，但 JS/CSS 里仍有大量硬编码 `rgba(34,211,238,…)`、`rgba(251,191,36,…)` 用于渐变、`box-shadow`、`border-color`。后续再换主色仍需逐处搜索，存在同屏两代色并存的风险（当前肉眼差异很小，未处理）。
6. **`tabular-nums` 的实际效果未实测。** 主数字字体本就是 JetBrains Mono / Cascadia Mono 这类等宽字体，本来就不跳；加这条主要是给回退到「Microsoft YaHei」时兜底，本轮没有构造字体回退场景去验证。
7. **截图非首屏原貌。** 为保证颜色可信，截图注入了 `animation:none`，跳过了面板/卡片的 0.6–0.7s 入场动画；真实打开页面时会有一次淡入+上移。
8. **`.ai-launch` 只是"抬走了"，不是"消失了"。** 96px 后它落在产教面板右下角的空白处，该位置目前没有元素；如果产教图将来在右下角加图例或数据标签，仍会二次重叠。
