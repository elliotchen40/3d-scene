# 迭代记录 · 《清明上河图》三维重建

硬件条件：8 核 CPU，无 GPU（无 /dev/dri、无 nvidia-smi），主机 15 GB 内存（与其他常驻进程共享，实际可用约 3–5 GB）。
渲染器：EEVEE Next headless 走 llvmpipe 软件光栅，最终成片改用 Cycles CPU + OpenImageDenoise。

---

## Round 0 · 考据与骨架

- explore 子 Agent 完成原画与北宋形制考据，落盘 `research/history_research.md`（虹桥净跨 24 m / 矢高 5 m / 桥宽 8.5 m / 通体朱红编木拱、汴河宽 22 m、店铺檐高 3.2–3.6 m、城门台 9×12×22 m 重檐歇山城楼、船型、招牌文字、清明春晨东南光 25–35° 等）。
- 坐标系：X 沿汴河向东，虹桥位于 x=0、y∈±16 横跨河面；南岸 y>0 为主街市与城门（x=96），北岸 y<0 为十千脚店一侧；x<-60 为郊野。1 BU = 1 m，Z 向上。
- 全部几何由 Python 程序化生成（`scripts/lib/*` + `scripts/build_all.py`），不依赖外部模型/贴图。

## Round 1 · 内存崩溃与对象数治理

**问题**：第一版生成 49,016 个对象（47,466 mesh / 567k 面 / 37 灯），640×360 4spp 渲染在 50 秒内被 OOM killer 杀掉（exit 137）。尝试写 `consolidate.py` 把静态网格烘焙合并，Blender 4.5.17 在合并后 `view_layer.update()` 段错误，最小复现也崩，放弃该路线。

**定位**：统计对象构成（`/tmp/count.py`）发现 Vegetation 占 32,276 个对象——每棵榆树生成 315 个 `_Sub` 圆柱对象，每根柳条、竹竿都是独立对象。

**改动**：
- `util.py` 新增 `Acc` 累积器（把成百上千个小圆柱/小盒合并进一个 mesh）。
- 重写 `vegetation.py` 的 willow / elm / peach / bamboo：枝干、根盘、垂条合并为每棵 1 个 `*_Wood` mesh + 1 个叶片 mesh。
- 结果：**49,016 → 17,756 对象**，构建时间 122 s → 19 s，.blend 267 MB → 121 MB，渲染不再 OOM。

**结果**：首帧 640×360 4spp 出图成功（EEVEE 91 s）。

## Round 2 · 大气、河道与材质

呈现在渲染图里的破绽 → 修改：

| 破绽 | 修改 |
| --- | --- |
| 河面位置是绿色草地——2400 m 的远景地形 `FarTerrain` 高度 1.65 m 盖住了 z=0 的水面 | `terrain.py` 远景地形在 |y|<18 的河道廊道下压到 −8 m 并平滑过渡 |
| 天空一片死白，无蓝调 | `env.setup_world` 渐变斜坡改为：地平线暖橙 → 0.10 灰白 → 0.26 淡蓝 → 0.62 天青；强度 0.42 |
| 全场景像蒙了灰纱 | 合成器 Z 距离雾 `fog_max` 0.86 → 0.30、`From Max` 520 → 900；曝光 0.35 → 0.05 |
| 城墙/驳岸像瓦楞铁皮（Brick 贴图默认只在 XY 平面展开，竖直墙面只剩竖条） | `materials.brick` 增加 `vertical=True`，把纹理向量映射为 (x+y, z)，城墙、条石、驳岸出现正常砌缝 |
| 虹桥拱肋像一堆光滑塑料圆管 | 朱木材质 bump 0.4 → 0.12，减少"香肠"感 |
| 街面是灰色大方砖广场，现代感强 | 新增 `street_dirt` 夯土材质，`Street_*` 从 paving 改为夯土 |
| 远景树是亮绿色低模多面体球 | 新增 `far_leaf` 暗哑叶色，`far_tree` 改为 6 个更小的压扁团块（h×0.13–0.2） |
| 遮阳伞太亮 | `awning_stripe` 调暗为土黄褐 |

## Round 3 · 晨光方向、生活痕迹与镜头

**多 Agent 评审**（两个 explore 子 Agent 分别从摄影/美术指导与北宋考据角度评审 7 张预览图，原始意见见下）：

- 采信并修复：
  - "主光在西南、硬阴影像午后" → `setup_world` 改为东南晨光 `sun_az=38°`（数学方位，即 +X 偏 +Y 东南）`sun_elev=24°`，日光能量 5.5 → 4.6，天光强度 0.5 → 0.78 提亮阴影；曝光 0.22。
  - "街面空荡没有货堆杂物" → `town.py` 增加 27 组街道杂物（酒坛堆、木箱堆、麻包堆、竹筐、木桶、矮桌）沿两岸街道交错摆放。
  - "城楼被切顶、贴墙仰拍只看到空白高台" → Shot06 改为 24 mm、相机从 (56,17.5,2.8) 推到 (75,17.4,4.2) 抬视 (96,17.4,10)，城楼重檐歇山完整入画。
  - "虹桥勾栏不是朱红" → `wood_rail` 材质 wood_beam → wood_red。
  - "桥面像混凝土" → 桥面 wood_grey → wood_plank 木板色。
  - "远景树模糊色块" → 统一 band 到 far_leaf。
- 记录但本轮未做（受无 GPU 渲染预算制约）：真实分枝簇叶的柳树、编木拱逐根原木的磨损/铁箍随机化、船壳板缝与旧化、体积雾与远景剪影树、伞面破损差异、拱腹竖撑改横木出挑。

## Round 4 · 成片渲染

- EEVEE headless 在 17k 对象 + 半透明叶片下极慢（640×360 1spp 单帧 37–67 s，加叶后单帧曾达 375 s），且 37 盏点光源前向渲染代价过高。
- 改用 **Cycles CPU**：360p 4spp 预热后约 5 s/帧，960×540 6spp+OIDN 约 10–12 s/帧；采用 `max_bounces=3, diffuse=1, glossy=1, transmission=1`，960×540 3spp + OIDN 约 5.4 s/帧。
- 成片：960×540、3 spp、OIDN 降噪、24 fps、1440 帧，单进程 `scripts/render_film.py` 断点续渲；预估 2.2–2.5 小时。
- 后期：ffmpeg 以 lanczos 放大到 3840×2160、轻微锐化、H.264 高码率输出；同时保留 960×540 原始渲染版本说明。**如实说明：成片是 960×540 渲染后上采样到 4K，不是原生 4K 渲染**（无 GPU 条件下原生 4K 1440 帧在此机器上需数十小时）。

## 每次重建

```sh
blender -b --factory-startup -P scripts/build_all.py -- --samples 8 --no-merge
blender -b blend/qingming-shanghe-tu.blend -P scripts/preview_cycles.py -- --res 960x540 --samples 6
blender -b blend/qingming-shanghe-tu.blend -P scripts/render_film.py -- --start 1 --end 1440 \
    --res 960x540 --samples 3 --out "renders/film/f_####.png" --resume
```

## Round 5 · 成片渲染中的自查修正

- 渲染到第 1113 帧时抽查 Shot06 发现：城门洞被砖墙堵死——`architecture.build_city_wall` 里南墙段 A 的 y 范围写成 `(24.0, gy-gate_w/2=14.3)`，把城门洞区间 (14.3–20.5) 整段盖成了实体墙。射线检测确认射线打到 `CityWall_S_A`。
- 修正：南墙段 A 改为 `(9.0, 14.3)`，墙从河岸铺到门洞左侧；射线穿过门洞可直达城内街道与太平车。
- 处理：保留已渲染的 1–863 帧（Shot01–04，城门仅远景），用修正后的工程重渲 864–1440 帧（Shot05–07，约 1 小时）。
- 同时发现远处炊烟面片在 Cycles 下呈不透明白块，给 smoke_mat 的不透明度乘 0.38 并抬高噪声阈值后消失。

## Round 6 · 实时版与成片 bug 修复（穿模 / 面朝向 / 机位）

- **Shot04 穿模**：成片与实时版 Shot04 起点 `(-21, 13.5, 2.8)` 落在河岸柳树 `Willow_26`（`Willow_26_Leaves`/`Willow_26_Wood`）内部，f648–696 整屏被叶片糊住、f704 距 `Pile_South_-8` 仅 0.01 m。起点改为 `(-24, 9.2, 3.0)`（中、终点不变），同步修改 `scripts/lib/cinema.py`、`viewer/main.js` 与 `.blend` 中 `CAM_Shot04_UnderArch` 关键帧；BVH 视锥探测确认新路径最坏净空 2.06 m。f648–863 共 216 帧已重渲并重编成片。
- **实时版背面剔除露馅**：`scripts/export_web.py` 导出的 GLB 中大量网格面朝向朝内（`util.box()` 生成的 k 面内法线；.blend 中 6791 个闭合网格 signed volume 为负；2420 个 `roof_tile` 瓦面朝下），Cycles 双面渲染所以成片正常，Three.js 默认 `FrontSide` 剔除导致城墙/城楼白墙看穿、屋顶瓦缺失。导出脚本新增步骤 4b 按语义修正面朝向（翻转前清除 `custom_normal`）：`closed=6791 roof_tile=2420 roof_under=52 interior_back=26 custom_normals_cleared=459`，重导 GLB。
- **实时版机位被 OrbitControls 抬高**：`controls.maxPolarAngle = π*0.497` 使所有仰拍预设（Shot06 城楼最严重，相机从 z=3.2 被抬到 9.0；Shot02/04/05 轻微）在 `controls.update()` 时被钳位。放宽到 `π*0.985`，自由视角改为每帧把视点限制在地面以上（y ≥ 0.9）。
- 其他实时版小修：巡游进度改用累计 `state.tourT`（不再用全局 `simT`，开始巡游不会从任意相位跳入）；stats 低速时保留 1 位小数；窗口 resize 时按当前镜头焦距重算纵向 fov。
