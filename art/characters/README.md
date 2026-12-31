# 人物模型

大世界里的人全部用代码在 Blender 里从零做，不用外来模型。`kit/` 是工具和部件，`looks/` 每个文件是一个人的一身，`make.py` 把它做出来放进游戏。

```bash
python art/characters/make.py player_female                     # 导出到 Resources/World/People/player_female/
python art/characters/make.py player_female --sheet /tmp/a.jpg  # 只看多姿势检查图
```

`compare.py` 拿模型和立绘、设定图对着比，做法见 `LIKENESS.md`；分工见 `GUIDE.md`、`REFINE.md`，配角的设计见 `CAST.md`。

要一个装了 `bpy==5.2.*`、numpy、scipy、scikit-image、pillow 的 Python。部件算好后缓存在 `art/characters/.cache/`，改过源码的才重算。

## 工具包

| 文件 | 管什么 |
| --- | --- |
| `body.py` `shape.py` | 身体尺寸表和曲面；别的体型由同一套部件变形得到 |
| `head.py` `face.py` `ear.py` `hair.py` `hands.py` | 头、五官和表情、耳朵、头发、手和脖子 |
| `project.py` `trace.py` `portraits.py` `art/<人>/` | 把原画一层层贴成头发、发饰；立绘的取景 |
| `locks.py` `sheets/` | 没有原画的人用的手绘发片 |
| `wear.py` | 把原画里的布纹、折影烘到衣服贴图上 |
| `splat.py` `yarn.py` | 高斯丝：头发表面一根根的发丝，针织衣服上真按针法织的毛线 |
| `weave.py` | 平整的料子：按实际尺寸铺的织纹、顺着纱的反光、透肉的薄料子 |
| `strands.py` | 高斯丝写成引擎直接读的文件 |
| `shirt.py` `cardigan.py` `skirt.py` `legs.py` `shoes.py` | 衣服和鞋，尺寸和颜色都是参数 |
| `parts.py` `mesh.py` `look.py` | 部件和材质的定义、放样等网格工具、预览用的三渲二材质 |
| `rig.py` `poses.json` | 骨架、自动权重、从游戏动作里取出来的姿势 |
| `person.py` | 把部件装成一个人：权重、叠穿、剔除看不见的面、减面、导出 |
| `closet.py` | 部件缓存 |
| `stage.py` `lint.py` | 试衣台（和设定图并排渲染）、网格体检 |

## 约定

- 米，Z 向上，面朝 -Y，左手在 +X，脚底在 z=0，T 姿。导出后在 Unity 里面朝 +Z。
- 引擎只画正面，单层的面片必须朝外（Blender 预览两面都画，看不出来）。
- 描边是沿法线外推的壳，粗细看 `Part.ink` 和逐点的 `thin`；硬转角要有小倒角，不然会断。
- 盖在外衣里的布跟着外衣的权重走，谁盖住谁用手臂张开的姿势来定（`person.share`、`settle`）；开衫下摆跟裙子的飘动链走（`ride`）。
- 完全被盖住的面在组装时剪掉，剪完用 17 个动作姿势检查有没有露出洞。

## 人物资产格式

`Resources/World/People/<look>/` 里有 `<look>.fbx`、`<look>.json`、`tex/*.png`。有高斯丝的人另有 `Resources/World/Strands/<look>/*.bytes`；织纹放在 `Resources/World/Weave/<织法>.png`，大家共用。这两样不能放进 `People/`，那里的文字资源会被当成人物表整个读进来。

FBX：骨头用 `mixamorig:` 前缀，手指 30 根；飘动链的骨头叫 `<链名>_0…n`，末端 `<链名>_end`。网格 `Face`（带表情形态键）、`Hair`、`Body`，远处用 `Body_L1`、`Body_L2`（全身一张 `flat` 贴图）。顶点色 r 描边粗细，g 多容易落进影子（.5 居中），b 高光多少；发片（`cutout`）的 b 是被压在里面多深，越深越暗。第二套 UV 是把布摊平以后的横、竖坐标（米），织纹按它铺。

json：

| 字段 | 意思 |
| --- | --- |
| `look` `sex` `tags` | 名字、`f`/`m`、分类 |
| `height` `top` `eye` `hip` | 身高、最高点（呆毛、角都算）、眼睛、胯，米 |
| `arms` | 做衣服时试穿用：垂手时上臂至少离开身体几度。游戏里不用，动作是在本人身上摆出来的 |
| `grips` | 手指姿势 `relax`、`fist`：左手拇指到小指每指三节，每节一个相对上一节的四元数 xyzw；右手取 (x,-y,-z,w) |
| `materials[]` | `name` `kind`（skin face eye hair cloth leather metal flat）`tex` `base` `shade` `edge`（明暗交界）`soft` `ink` `inkWidth` `gloss` `blend`（opaque cutout blend）`order`。`under` 压在里面的发片乘的颜色，`through` 隔着刘海透出几成（眉毛、睫毛），`near` 比前后时往镜头挪几米（花、丝带）。布另有 `weave` `pitch`（一块织纹多宽，米）`grain` 织纹，`sheen` `sheenPower` `sheenNarrow` `sheenAcross` 反光，`sheer` 薄料子底下的颜色 |
| `strands[]` | 高斯丝：`name` 文件名、`material` 跟哪个材质的明暗走、`verts` `count` 顶点和节数、`wide` 最粗的一节、`soft` `relief` `yarn` `two` 怎么画、`bones` 骨头表。文件的格式写在 `kit/strands.py` 开头 |
| `gussets[]` | 腋下骨 `armpit_l`、`armpit_r`：抬手时把宽外套的袖窿往肩窝里收，不然袖子底下的布会从手腕连到腰。`bone` `shoulder` `hem`（袖窿离肩）`along`（上臂指向）都是站姿、Blender 坐标；`tight` `most` 收多紧。由 `kit/gusset.py` 自动加，只给衬衫外面还套着有袖子外套的人；式子和 `Scripts/World/FigureArmpits.cs`、`art/motions/k/see.py` 三处一致 |
| `springs[]` | 飘动链：`name` `kind` `parent` `bones` `stiff` `drag` `gravity` `radius` `limit`（最多偏几度），头发和丝带的 `gravity` 是多快回到梳好的样子；`hinge` 只在自己的竖直面里摆，`inner` 每节往身体里最多几度 |
| `colliders[]` | 飘动时要避开的身体：`bone` `world` `to`（空着是球）`radius`，T 姿的世界坐标 |
| `faces[]` | 表情名 → 形态键和权重；眨眼 `Blink`、口型 `A I U E O` 单独驱动 |
| `variants[]` | 换色：`name` 和要换的材质 `set[]` |

路人换色见 `kit/dyes.py`；五身周末便服见 `kit/casual_*.py`；九身夏季校服见 `notes/summer.md`；主角的居家便服见 `kit/lounge_player.py`（女款的短裤比设定图长；左耳后面扎的小辫在 `kit/tied_player.py`）。
