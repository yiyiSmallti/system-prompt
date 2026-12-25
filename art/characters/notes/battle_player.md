# battle_player：男女主角的战斗装

- `kit/battle_player.py` 总入口：`Style(sex, coat, inner, low, with_coat)`、`build(st=)`、`mats(tex, st)`、`wear(sex)`、`LOOK[sex]`。分件在 `_coat`（风衣）、`_inner`（马甲、衬衫领、领带、徽章、手套）、`_legs`（靴子、长裤、腿包、裙子），`_tools` 是裁片、皮带、扣件、图集。每件都有 `FEMALE`、`MALE` 两套 `Style`。

```python
w = closet.outfit(**BP.wear("f"), hair={}, ear={})       # 男款 "m"；头发、脸另给，手可换成 who_player_male.HANDS（同一只手）
Look("player_female_battle", w.parts, w.mats, fingers=w.joints, shape=stage.WHO["player_female_battle"].shape, **BP.LOOK["f"])
```
- `LOOK` 里的 `arms`（女 31、男 27）不能省，手臂不张开手指会陷进衣摆；`stand`、`up` 两个静态姿势不吃这个值，预览里另外补了 `rig.spread`。
- 不需要 tuck、ride：马甲、衬衫、领带和风衣同一套权重。裙子、安全裤、靴子已经包在里面，别再给 `skirt`、`shoes`、`shirt`；女款的袜子由 `wear` 带上 `legs=dict(st=battle_player_legs.LEGS)`。手和手套要同一只，换手就改 `battle_player_inner.Style.hand`。
- 风衣参数（厘米）：`vent` 后开衩高、`vent_open` 张开多少、`vent_trim` 开衩滚边、`slit` 侧面缝线、`room` / `room_low` 门襟在裙子和腿包前面往外让多少、`wave` 衣摆波浪、`piping` 滚边离边多远，其余是颜色。马甲 `low` 是下摆离身体多远；靴子 `top` 筒高、`laces` 鞋带排数。
- 材质键：`bp_coat bp_strap bp_vest bp_shirt bp_glove bp_boot bp_leg skirt` 有贴图，`bp_badge`（小贴图）和 `bp_neon` 是 flat，`bp_metal` 纯色。风衣贴图 2048。
- 飘动链 10 条：`hem0_l…hem4_l` 和右边，从后中排到门襟，每条 4 节，`kind="skirt"`。裙子沿用 `skirt` 自己的链。
- 三角面（剪掉藏着的面以后，女 / 男）：风衣布 14006 / 14104，皮带 2157 / 2217，荧光边 877 / 983，金属 2354 / 2448，合计 19394 / 19752；马甲 1496 / 1450，衬衫领带 1366 / 1428，手套 3616，靴子 9224 / 7816，裤子和腿包 4314，大腿环 300，裙子 2946、安全裤 456、裙边 212，小金属件 1000 左右。
- 体检剩下的“靠得很近没焊上”（风衣 45、皮带 40–44、靴子 596 / 370、衬衫 4、马甲 1、荧光边 4 和 6 对）是叠在布上的贴片、鞋带、皮带离底布不到 1.2 毫米，本来就是两层；`bp_coat_neon_in` 的 4 条边是领子内侧滚边的转角。特写和动作里没看到露缝。
- 荧光边拆成 `bp_coat_neon` 和 `_in` 两个部件：`person.seen` 按部件判里外，混在一起会把整条滚边当成藏在衣服底下剪光。
- 女款站、走、跑、坐、鞠躬、举手，男款站、走、跑、冲刺、坐、举手、抱臂看过，没有穿帮；衣摆是按引擎飘动算法算到稳的静止样子，还没进引擎跑。
- 没对齐的：后开衩站着时透出两腿之间的背景，设定图能看到里子；侧面看门襟比设定图靠前两三厘米；男款设定图侧面有真开叉，这里只画了缝线；右腿袜口比左腿高，`legs.Style` 做不到左右不一样；坐着时衣摆往下垂，会穿过椅面。
- 预览：1 设定图和成品对照（正、侧、背），2 女款特写，3 男款特写，4 动作。
