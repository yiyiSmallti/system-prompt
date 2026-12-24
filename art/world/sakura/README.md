# sakura · 樱花道街区

镜原市中心南北向的上学路，世界中心 (0,0)，局部 ±73 米。南口望到北口是一条樱花拱廊，尽头正好框住校门方向。

## 重建

```bash
python art/world/sakura/build.py      # 贴图 → 网格 → 碰撞、简模 → .blend → FBX → layout / materials → 验收
python art/world/sakura/check.py      # 单独验收（含一次从零重建对比），写 report.json
python art/world/sakura/preview.py    # 12 张预览
```

需要 Python 3.13、`bpy` 5.2、numpy、scipy、pillow，以及 Noto CJK 字体（招牌用字）。随机数全部按名字取种子，两次重建逐字节一致（`.blend` 除外）。

## 文件

| 文件 | 内容 |
| --- | --- |
| `plan.py` | 平面：大道、水渠中心线、横街、草坡高度、坐标工具 |
| `kit.py` | 几何库：倒角盒、车削件、管、环、片、顶点 AO、自动错开共面 |
| `atlas.py` `paint*.py` | 图集分区、材质表、手绘贴图、招牌 |
| `fac.py` `furnish.py` | 墙窗门阳台雨篷屋面；店内陈设、花、栅栏 |
| `street.py` `town.py` `park.py` `green.py` | 大道与水渠；五家店与十栋住宅；公园、田、围边；草坡、凉亭、野花 |
| `block.py` `layout.py` `collide.py` | 总装；布局数据；碰撞体和远景简模 |
| `stage.py` `trees.py` `preview.py` | 只给预览用：两段平涂、道具替身、校门剪影 |
| `check.py` `lint.py` | 验收和网格体检 |

产物在 `game/Assets/SystemPrompt/Resources/World/sakura/`：`sakura.fbx`（按约 48 米分九块 `V_列_行`，加 14 个 `A_` 活动件）、`sakura_col.fbx`、`sakura_far.fbx`、`layout.json`、`materials.json`、`tex/`。

## 接进 Unity 时注意

- `M_Leaf`、`M_Blossom` 是单层片，**要双面渲染（Cull Off），背面不要翻法线**，法线已经按树冠和草地朝向给好。
- 大道、水渠、草地上的树都是 `layout.json` 里的公共道具（sakura_a/b/c 等）。`sakura.fbx` 里另有伸到路中间的花枝（离地 4.2 米以上），两侧大树的树冠和它们接起来才是完整的花拱，所以大树的 `yaw` 和 `scale` 请照用。
- 出入口和门：`doors` 的 `pos` 是门槛中点，`yaw` 朝门外。`spots` 的 `pos` 是玩家站的位置，`yaw` 是面朝的方向；`sit` 的高度是坐面。
- 咖啡店、面包房的门各两扇，转轴在铰链，向里开（`movers` 里 on=near）。钟柱四面八根指针 `A_clock_*`，绕各自的表心转。秋千两座，绕横梁摆。
- 灯串、灯笼是模型自带的，没有再写 `string_lights`。`wifi_beacon` 只留了位置（口袋花园的 `wifi_sakura`，半径 1 米内是空地），没有写道具。
- 水面在 -1.2 米；三座桥和横街可以过人，亲水台阶能走到水边。

## 自查记录

每轮都渲人眼高度的图，挑三处最丑的改。

**第一轮**
1. 花没有搭成拱，树替身像碎纸片插木棍 → 大树各伸一根弯枝到路中间，挂花枝和垂片，中间留一线天；预览里的树按公共道具的真实尺寸和配色重做。
2. 草地和草坡空，麦田和花田从上往下看只剩土 → 作物片斜着长；所有路缘、墙根、栏杆脚下长草边；野花成片铺；草坡加汀步、矮石墙、绕树环椅、野餐桌、彩旗；西边加一块带木栏的麦田、草捆和一座八角凉亭。
3. 细看有闪面和悬空：线脚转角同向共面 3166 处，悬空件 112 处 → 构建时自动把叠在同一平面的件往里收 4 毫米，直到为 0；悬空的逐个补上支架、底面、灯绳、车轴、货架侧板。
