# footwear：配角和路人的鞋袜

`kit/footwear.py`。除乐福鞋和跑鞋借 `shoes.py` 的形体，其余都是一整张鞋面从大底翻到鞋口，再加大底、鞋带、搭带、扣子。

- `build(b=None, st=None, socks=None)` 出部件，`mats(texdir, st, socks)` 出材质；`wear(id, legs=True)` 直接给 `closet.outfit` 用；`court(颜色, 条纹)` 出板鞋，`knit`、`tights` 出短袜和丝袜，`BARE` 是光脚。
- `WEAR` 51 人（含 7 个穿棕色乐福鞋的学生），`SOCKS` 同样 51 人；`VARIANTS` 是路人换色。河边大爷和穿木屐的看 `zori.py`。
- 部件和材质键：`footwear_<kind>`、`footwear_<kind>_lace`、`leg_skin`、`leg_sock`（丝袜没有 `leg_skin`，光脚没有 `leg_sock`）。
- 常改的参数：`base cap trim lace solec thread` 颜色；`rim throat` 鞋口线；`ridge` 脚背高低；`wide point` 胖瘦、尖圆；`sole`（welt cup lug slab wood）；`open` 敞后跟；`collar`；`laces straps lines studs zipper flower`；`paint gloss scuff worn`。
- 穿裙子、露腿：`closet.outfit(footwear=footwear.wear(id), …)`，不再写 `legs={}`、`shoes={}`。
- 穿长裤、短裤：`closet.outfit(trousers=dict(st=trousers.WEAR[id]), footwear=footwear.wear(id, legs=False), …)`，袜子、小腿用裤子自带的；袜色想跟 `SOCKS` 走就留 `legs=True`，藏住的面组装时会剪掉（cap_kid、boutique_staff 只能用 `legs=False`）。
- gardener、ramen_uncle 的裤子用 `cut="tucked"`，靴筒在外。都不用 `tuck`、`ride`；老人、胖子、小孩按 `shape=cast.SHAPE[id]` 自动跟着缩放。
- 及膝袜、短袜要经 `build(socks=…)`：`legs.build` 在膝盖到大腿中段没有环线，直接给它矮袜子，膝盖会变成直筒。
- 三角面（一双）：布鞋 2788，拖鞋 2940，低跟鞋 3064，木屐鞋 3108–3356，靴子 3440–3548，胶鞋 3512，德比鞋 3570，魔术贴 3778，板鞋 3786，雨靴 3816–4216，帆布鞋 3890/4322，登山鞋 4390，工装靴 4454，凉鞋 4468/4852，乐福鞋 4478，跑鞋 4538。超过 4000 的是鞋带、搭带多的几款。
- `lint` 只剩「边缘点靠得很近却没焊上」：鞋带交叉、搭带压鞋面、敞口鞋边插进大底，都是分开的两件叠着，不能焊；翻面、零面积、权重、贴图坐标全清。
- 看过：51 人全部站姿；18 种鞋跑和跪；8 人配裤子或裙装腿走、跑、跪。没有穿模、裂口。里子只翻进去 2.6 厘米以内，再深，脚趾一弯就从鞋面里顶出来。
- 和设定图的出入：boutique_staff、fortune、landlord 图上露脚趾，做成包头；跟最高约 3 厘米，低跟鞋、粗跟靴、木跟鞋比图上矮，因为母版的脚是平放的；跑鞋大底比 reporter、clerk_night 图上厚；courier 塌掉的后跟不明显。
- crowd_grandpa 任务写布鞋、CAST 写运动鞋，`WEAR` 给布鞋，`VARIANTS` 里有运动鞋。courier 的裤子自带白袜，图上是光脚踝，配 `legs=True` 是黑短袜。
