# 清明上河图 · 北宋汴京三维世界

用 Blender 4.5 程序化重建张择端《清明上河图》的汴河虹桥段：河道、虹桥、两岸街市、城门与城楼、船只、植被、郊野。
全场景为一个可从任意机位拍摄的真实三维空间，无人物，但保留大量"刚刚有人活动过"的生活痕迹（开门店铺、货堆、停靠船、招幌酒旗、灶火炊烟、暖灯、晾衣）。

## 目录

```
blend/qingming-shanghe-tu.blend   完整工程（约 16 万面 / 1.9 万对象 / 7 机位 / 水-布-船-烟动画；不随仓库分发，见下方下载）
scripts/build_all.py              一键生成整个场景并保存 .blend
scripts/render_film.py            成片渲染（Cycles CPU + OIDN，断点续渲）
scripts/render.py                 单帧/区间渲染
scripts/preview_cycles.py         七机位预览图（Cycles）
scripts/preview_all.py           七机位预览图（EEVEE）
scripts/lib/                      场景库：地形/虹桥/建筑/道具/船舶/植被/城镇/环境/镜头/材质
scripts/export_web.py             把 .blend 烘焙成单个 GLB（给浏览器实时版用，只读加载）
research/history_research.md      原画与北宋形制考据（尺寸、招牌、器物、光线、布局）
docs/iteration_log.md             每轮迭代的关键改进与多 Agent 评审记录
renders/preview/                  各轮预览图
renders/film/                     成片帧序列（960×540 PNG）
renders/realtime/                 实时三维版截图（无头 Chromium 实拍，960×540）
index.html                        网页展示页（成片播放器 + 七镜图集 + 工程文件）
realtime.html                     WebGL 实时三维页（Three.js，可自由转视角）
viewer/main.js                    实时版主程序：机位/材质/水面/风动旗帜/船摇/炊烟/走位
viewer/three.module.js + jsm/     Three.js 0.160 本地化（无外网依赖）
web/qingming-shanghe-tu.glb       烘焙出的场景（约 51 MB，128 万顶点 / 69 万面）
video/                            最终成片 mp4（4k / 1080p / web 版）与 poster/contact sheet
```

## 下载工程文件

完整的 `.blend` 工程（137 MB，Blender 4.5.17 LTS 打开）超过 GitHub 单文件 100 MB 限制，不随仓库分发，从 Release 下载：

<https://github.com/elliotchen40/3d-scene/releases/download/qingming-shanghe-tu-v1/qingming-shanghe-tu.blend>

## 场景布局（1 BU = 1 m，Z 向上）

- X 沿汴河向东，虹桥位于 x=0、y∈±16 横跨河面（桥面中线 `deck_z(y)=1.8+(7.0-1.8)·cos²(πy/32)`）。
- 汴河宽 22 m，水位 z=0，河床 −2.6 m；两岸 2 m 宽条石驳岸 + 木桩护岸。
- 南岸 y>0：13.4–21.4 m 宽夯土街道，两侧店铺/民居，x=96 处东水门城墙（门洞 + 重檐歇山城楼），城内街道延至 x≈170。
- 北岸 y<0：十千脚店一侧街市。
- x<−60 郊野：农舍、草垛、篱笆、柳林、田垄、芦苇；远景起伏地形与树线。
- 7 个镜头（timeline marker 切机位）：Shot01 郊野晨曦 / Shot02 跟船向虹桥 / Shot03 桥面俯视 / Shot04 桥下穿拱 / Shot05 街上横移 / Shot06 升向城门 / Shot07 拉升全景。24 fps × 1440 帧 = 60 s。

## 重建与渲染

```sh
# 生成场景（约 20 s）
blender -b --factory-startup -P scripts/build_all.py -- --samples 8 --no-merge
# 七机位预览图
blender -b blend/qingming-shanghe-tu.blend -P scripts/preview_cycles.py -- --res 960x540 --samples 6
# 成片帧序列（可断点续渲）
blender -b blend/qingming-shanghe-tu.blend -P scripts/render_film.py -- \
    --start 1 --end 1440 --res 960x540 --samples 3 --out "renders/film/f_####.png" --resume
```

## 实时三维（WebGL）

`realtime.html` 是不进 Blender、直接在浏览器里转这座城的版本。场景由 `scripts/export_web.py` 从 `.blend` 烘焙成单个 `web/qingming-shanghe-tu.glb`：

```sh
blender -b blend/qingming-shanghe-tu.blend -P scripts/export_web.py -- --out web/qingming-shanghe-tu.glb
# 需先起静态服务（GLB 走 fetch，file:// 打不开）
node server.mjs   # 仓库根 → http://localhost:8002/scenes/qingming-shanghe-tu/realtime.html
```

- 导出：删灯光/相机/烟雾；去 Wave 修改器、应用 Bevel/Solidify、文字转网格；56 个程序化节点材质重写为纯色 Principled（色值取原节点平均值，窗光/灯笼/灶火保留自发光）；船只按 root 合并成 16 个网格、14 面旗独立，其余 1.5 万个静态网格合并成一个 `StaticWorld`（52 个材质）；全场景 128.8 万顶点 / 68.6 万面，页面实测 162 draw call。
- 运行时：ACESFilmic 曝光 0.62、Preetham `Sky` 散射 + PMREM 环境光、4096 太阳阴影（跟随视点收窄包围盒）、指数雾；材质用 `onBeforeCompile` 注入世界空间三平面噪声做斑驳；程序化法线贴图水面（流动 + 高光）；布旗顶点风动；16 艘船横摇/纵摇/升沉；5 处炊烟 sprite；七机位 60 秒自动走位与 1.3 s 缓动切镜。
- 交互：拖拽旋转、滚轮缩放、右键平移；`1–7` 切机位、空格播/停走位、`Esc` 自由视角；底栏可切阴影与画质（高/中/低 = DPR 2/1.25/0.8、阴影 4096/2048/关）；URL 参数 `?q=low|mid|high&shot=1..7`。
- 与成片的差距（如实）：**没有贴图**，砖缝/瓦纹/木纹/树叶细节都没有，靠纯色 PBR + 噪声逼近；无体积光；软件渲染（llvmpipe/SwiftShader）约 15–21 fps，独显会流畅得多；GLB 51 MB 首次加载需等几秒；需 WebGL2。

## 备注

本机无 GPU，EEVEE Next 走 llvmpipe 软件光栅且在多对象场景下极慢，因此预览与成片均使用 Cycles CPU + OpenImageDenoise。
成片帧序列为 960×540，最终 4K mp4 为 lanczos 上采样 + 轻锐化版本；详细说明与每轮改进见 `docs/iteration_log.md`。
