# 开放世界资产规格 v1

《System Prompt》：AI 拟人校园 RPG，正在改成纯 3D 大世界（镜原市）。Unity 6000.0.85f1，Built-in 管线，Gamma 空间，二次元三渲二。二十多个云会话各做一件，互不等待，最后由主会话接进游戏。你在云端 Linux，没有 Unity，只交 Blender 产物。

## 环境
- 先 `apt-get install -y git-lfs && git lfs install --skip-smudge && export GIT_LFS_SKIP_SMUDGE=1`（没装 git-lfs 就提交，二进制会混进普通 Git）。LFS 流量有限：绝不整仓 `git lfs pull`，只按需 `git lfs pull --include="<单个文件>"`。
- 二十多个会话共用一个账号的额度：脚本一次写完整，少来回；每轮的渲染拼成一张联系表看一次，不要逐张反复看大图；不开子代理。
- Python 3.13 venv 装 `bpy==5.2.3 numpy scipy pillow`（没有 3.13 就 `uv python install 3.13`）。渲染先 `apt-get install -y libegl1 libegl-mesa0 libgl1-mesa-dri libxkbcommon0 libxi6 libxxf86vm1 libxfixes3 libxrender1 libsm6 libice6 fonts-noto-cjk`。没有 GPU，EEVEE 走软件渲染，预览 1280×720、采样 8–16 就够。
- 动手前读 `assets/scenes/cache_sea_deep/` 的 README.md、export_fbx.py，FBX 的 SETTINGS 原样照抄。

## 坐标
1 单位 = 1 米。Unity x 东、y 上、z 北；朝向 yaw 0 朝北(+z)，90 朝东(+x)。
- 【场景件】（街区、道路、室内、迷宫、远景）：Blender (x,y,z) = Unity (x,z,y)，即 Blender 里 +Y 是北。导出前每个网格的世界矩阵左乘绕 Z 转 180°（照抄 export_fbx.py 的 scene=True）。
- 【单件】（道具、树、车、动物、怪物）：不转，正面朝 Blender -Y，原点在底面中心、贴地。
- 每个 FBX 一个原点处的根 Empty，网格直接挂它下面，变换已应用、已三角化。layout.json 里的坐标一律写 Unity 坐标，相对本件原点。

## 城市布局（世界坐标 x,z）
九个街区，每块内部 146×146 米，中心在 x、z ∈ {-160, 0, 160}，整城范围 x、z ∈ [-233, 233]；块与块之间是 14 米宽的路（车道 8 + 两侧人行道各 3），路中线在 x=±80（z 从 -233 到 87）和 z=±80（x 从 -233 到 233），由 roads 做。路面 y=0，人行道和街区地面在边界处 y=0.12。
```
北 z=160   shrine 神社后山     campus_main 教学区     campus_sports 运动区
   z=0     residential 住宅区  sakura 樱花道          riverside 河堤公园
南 z=-160  oldtown 老街夜市    shopping 站前商店街     station 镜原站
```
campus_main 例外：x 从 -87 到 87，与两侧直接相接。街区四边中点（局部 (0,±73)、(±73,0)）是口子，净宽至少 6 米，正对斑马线。整城范围以外由 city_edge 做：东边是河（水面 y=-3，x 从 245 到 310，riverside 可以越界到 x=248 做亲水台阶），南边是铁路和海湾（双线，轨道中心 z=-235 和 z=-239，轨面 y=0.3，x 在 87 到 233 的一段连同站台归 station，站台边缘 z=-233.4、面高 y=1.4），北边是山，西边是远郊。人高 1.5–1.8 米，门高 2.1–2.3，台阶高 0.15–0.17、深 0.28 以上，步行道净宽至少 2 米，坡不超过 35°。

## 只写这两个目录
- `art/world/<key>/`：build.py（一条命令从零重建所有产物，随机种子固定）、README.md、<key>.blend（不超过 20 MB）、preview/*.jpg、report.json。
- `game/Assets/SystemPrompt/Resources/World/<key>/`：FBX、layout.json、materials.json、tex/*.png。
不写 .meta，不改别的文件，不开 PR，不建别的分支。

## 网格
- 场景件：`<key>.fbx` 按约 48 米见方切块，同一块里按材质合并成一个网格，对象名 `V_<列>_<行>`，每块材质槽不超过 12。会动的东西单独成对象，名字 `A_*`，原点放在转轴上（自动门、钟的指针、风扇、旗子）。
- `<key>_col.fbx`：看不见的碰撞体，不超过 8000 面：地面、楼体、墙、栏杆、大件；楼梯做成斜坡。必须封得住，人不会掉出去，也不会卡进缝里。会挡路的活动件（闸门、推拉门）单独给一个 `C_<同名>` 碰撞体，不和静态的合并；其余合成一个 `C_static`。公共道具不用管，游戏里会自动加。
- 街区再交 `<key>_far.fbx`：远看用的简模，不超过 6000 面。
- 面数上限（三角面）：街区 30 万，迷宫 35 万，室内每间 6 万，单件见任务。
- 【单件】每个 id 一个 `<id>.fbx`，再给 `<id>_far.fbx`（不超过 300 面，小件不用），另交 `catalog.json`：`{"<id>":{"size":[宽,高,深],"collider":"box|cylinder|none","sits":[{"pos":[],"yaw":0}],"lamps":[{"pos":[],"color":"","range":0}]}}`，没有 layout.json。
- 硬边倒角 1–5 厘米。不要有共面重叠、反面、悬空件、穿插露馅。
- UV0 给贴图；顶点色（byte color，名字 `Col`）：R = 环境光遮蔽（1 亮，角落和檐下 0.55–0.8），G = 随风摆动量（只有植物、布料，根部 0），B = 每扇窗、每块招牌一个随机数（夜里决定亮不亮），A = 1。

## materials.json
`{"M_名字": {"kind": "opaque", "color": "#F3EADB", "shade": "#B5A6C6", "tex": "wall.png", "night": 0}}`
kind：opaque、ground（地面）、cutout（叶子、铁丝网，alpha 0.5）、glass（加 "alpha"）、window（夜里按 B 随机亮灯）、sign（招牌，夜里自发光）、lamp（灯）、water。color 是 sRGB，会乘到贴图上；shade 是背光面颜色，偏冷偏紫，不要灰黑；night 0–3 是夜里的发光强度；glass 里名字带 beam 的太阳光柱写 -1，外面有多少太阳它就有多实，夜里没有。贴图边长是 2 的幂且不超过 2048，每件合计不超过 12 MB；小图合成图集。不用法线、金属度、粗糙度贴图。

## layout.json（没有的字段给空数组）
```
{"key":"","version":1,
 "spawns":[{"id":"","pos":[x,y,z],"yaw":0}],
 "doors":[{"id":"","name":"","pos":[],"yaw":0,"width":1.6}],          门槛中点，yaw 朝门外
 "spots":[{"id":"","kind":"talk|shop|sit|look|item|photo|stall|board|cat|wifi|phone","name":"","pos":[],"yaw":0}],
 "stands":[{"pos":[],"yaw":0,"pose":"stand|sit|lean|phone|queue|work|chat","who":"student|adult|elder|child|staff|any"}],
 "walk":{"nodes":[[x,y,z]],"edges":[[i,j,宽度]]},                      路人走的路网，要连通，并接到每个口子的边界中点
 "props":[{"id":"bench_wood","pos":[],"yaw":0,"scale":1}],
 "lamps":[{"pos":[],"color":"#FFD9A0","range":7,"kind":"street|lantern|neon|indoor"}],
 "sounds":[{"kind":"street|park|river|station|school|shrine|indoor","pos":[],"radius":25}],
 "movers":[{"object":"A_名字","kind":"slide|turn","axis":[x,y,z],"amount":米或度,"seconds":1.2,"on":"near|switch|loop"}],
 "areas":[{"name":"","center":[x,z],"size":[w,d]}]}
```
sit 的 pos 是坐面高度、yaw 是坐着面朝的方向。每个街区至少给 25 个 stands、12 个 spots（含 1 个 kind=wifi 的信标位，空地上，直径 2 米内无遮挡）。

## 室内（自己的坐标系）
一个会话做多间：每间一套 `<房间id>.fbx`、`<房间id>_col.fbx`、`<房间id>.json`（格式同 layout.json），共用一个 materials.json。原点在正门门槛中点，进门往 +z 走，门洞外留 1.5 米的门廊底。天花板单独一个对象 `Ceiling`（相机太近时会藏掉），净高 3 米以上，主活动区净宽 6 米以上，相机在人背后 3–4 米也放得下。窗外放一张明亮的渐变背景板。街区里通往室内的门，doors 的 id 就用房间 id。
房间 id：教学楼 corridor_2f（2 楼走廊）、classroom_2c、council（学生会室）、library、infirmary（保健室）；学校其它 canteen（食堂）、gym、club_music（轻音部）、club_ai（电脑部）；店铺 conbini（便利店）、bookshop、phone_shop、homeware（家居用品）、accessory（饰品）、boutique（服装）、cafe、arcade（电玩）、ramen（拉面）、bakery（面包房）；住处 player_home（主角家）、train_inside（电车车厢）。

## 迷宫（自己的坐标系，原点在入口，北是深处）
- 占地不超过 140×140 米，可以有 2–3 层高差，用坡道或楼梯相连。主通路净宽 5–7 米，净高 7 米以上或露天（第三人称相机在人背后 7 米、高 2–4 米）；隔墙高 4.5 米以上、不透视。
- 三个区，每区一处一眼记得住的地标；主路线跑步（4.6 米/秒）约 6–8 分钟；至少 3 个回环、6 条死路（尽头给宝箱或字条）、3 条从里侧打开的近路、2 种贴主题的机关；最后一间是直径 26 米以上的头目厅。
- layout.json 另加：`"beacons":[{"id","pos"}]`（灯塔信标，每区 1–2 座，模型自带）、`"chests":[{"id","pos","yaw","tier":1}]`（1–3 档，共 10–14 个，只留位置）、`"enemies":[{"id","zone":1,"route":[walk 节点号]}]`（巡逻路线，共 14–20 个）、`"switches":[{"id","kind":"lever|plate|terminal","pos","yaw","opens":["A_闸门名"]}]`、`"notes":[{"id","pos","yaw","text"}]`（可读字条 8–12 张，要写得有味道）、`"boss":{"pos","yaw","radius"}`。
- 交一张平面图 preview/plan.png；用脚本证明机关能按顺序解开、怎么走都不会卡死、近路全开后入口到头目厅不超过 90 秒。

## 公共道具（别人做，你只在 props 里写 id；预览里用同尺寸方块代替）
宽×深×高：vending_a / vending_b 1.15×0.75×1.83，bench_wood 1.6×0.6×0.8，bench_stone 1.8×0.5×0.45，bins 1.2×0.5×1，mailbox 0.5×0.5×1.35，phone_booth 0.95×0.95×2.3，bike_a / bike_b 0.55×1.7×1.05，bike_rack 2.5×0.8×0.9，bus_stop 3.6×1.4×2.6，lamp_street 高 6.5，lamp_retro 高 3.8，utility_pole 高 9，road_mirror 高 2.8，guard_rail 2×0.15×0.8，bollard 高 0.8，planter 1.2×0.45×0.6，pots 0.9×0.5×0.6，a_board 0.6×0.6×0.9，flag 高 2.4，cone 高 0.7，ac_unit 0.8×0.35×0.6，notice_board 1.8×0.2×2，fountain_drink 0.4×0.4×0.95，crates 0.9×0.6×0.9，boxes 1×0.8×0.8，lantern_red 0.35×0.35×0.5（挂着，原点在顶），string_lights 长 4（原点在一端），cafe_set 1.6×1.6×0.75，parasol_set 2.2×2.2×2.4，gacha 1.2×0.45×1.3，claw_machine 1×1×1.95，wifi_beacon 0.8×0.8×3.2。
树：sakura_a / sakura_b / sakura_c 高 6–7.5、冠径 6–7，sakura_young 高 4，tree_green_a / tree_green_b 高 7，pine 高 8，ginkgo 高 7，bamboo 高 6，bush_round 1×1×0.8，hedge 2×0.7×0.9，flowers_a / flowers_b 1×1×0.3，grass 0.6×0.6×0.3。
车：car_kei、car_sedan、car_taxi、car_van、truck_small、bus_city、scooter、train_car、train_head。

## 画风
现代二次元游戏的城市场景：晴朗春天，干净、明快、有生活气。形体圆润利落，大色块清楚，细节靠模型和手绘感贴图，不要照片贴图、噪点、脏污 PBR。墙面暖白、奶油、浅灰蓝，屋顶藏青、砖红、灰绿，点缀招牌的亮色；全城的主题色是樱花粉 #F6C6D6、天蓝 #9CC8EE、终端绿 #3FBF7F。不烘焙阳光和投影，光照由游戏实时算。文字用简体中文，可夹少量英文，字要写对；品牌全部虚构。
预览材质用两段平涂：N·L 硬边分亮暗，亮 = color×贴图，暗 = shade×贴图，再乘顶点色 R。

## 质量底线（用户对画面要求很高，之前的成品被批评过粗糙）
- 不许出现光秃秃的方盒子。每栋楼至少三层进退（基座、墙面、线脚或阳台），窗有窗框、窗台和内缩，门有把手和门槛，屋顶有女儿墙、水箱、管线，墙上有空调外机、雨水管、电表、招牌支架。
- 人眼高度（1.6 米）看过去要成画面：有前景、中景、远景，有视觉焦点，有空的地方。重复件要有变化。
- 至少做四轮「渲染 → 自己挑毛病 → 改」：每轮在人眼高度渲至少 6 张，逐张看图，写下最丑的三处并改掉，记进 README。每轮再单独查一遍比例、穿插、悬空、贴图拉伸、错字。
- 最终预览：白天人眼高度 8 张、夜景 2 张、俯视 1 张、白模 1 张。

## 验收（写成脚本，结果进 report.json）
重新导入每个 FBX 核对坐标、面数、材质名（都要在 materials.json 里）、UV、顶点色；layout 里每个点都在地面上且不在碰撞体里；路网连通；从出生点做 0.4 米半径的可达性检查，能走到每扇门、每个口子和每个 spot；贴图尺寸合规；build.py 从零重跑产物一致。

## 提交
在本会话自己的分支上提交并推送，提交信息用中文、写清 key，不加署名行。二进制最多推 3 次（成型、精修、终稿），脚本随时推。终稿推完后，用一段话说清做了什么、哪里没做到。
