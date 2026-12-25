# hair_boys：男学生和年轻男性的发型

模块 `kit/cuts_boys.py`。发束、贴图、飘动链都用 `hair.py` 的函数，这里只管剪法、外壳厚薄、发揪、寸头和配色。

- 用法：`closet.outfit(cuts_boys=dict(st=cuts_boys.WEAR["band_bass"]), ...)`；路人换发色用 `cuts_boys.recolor("crowd_boy_a", 0~2)`，颜色在 `COLORS`。不要写成 `hair=dict(st=...)`：灰鬓、推短的发茬、发揪只有本模块的 `build` / `mats` 认。
- 部件 `hair_cap`、`hair`，有呆毛的多 `hair_ahoge`，有飞丝的多 `hair_wisp`；材质键沿用 `hair`，一个人只有一份头发，不会撞。贴图 1024 一张。
- `Style` 继承 `hair.Style`，多 `grey`（鬓角灰）、`fade`（推短处的颜色）；`dye("#大面颜色")` 推出整套发色。`has_clip`、`has_ahoge`、`volume` 在这里不起作用。
- `Cut` 主要参数：`front`（bangs 放下来 / curtain 中分 / sweep 偏分 / side 露额侧分 / up 往上抓 / buzz 寸头）、`part` 分缝位置、`body` 两侧前后头顶的厚薄、`bangs` 刘海逐束落点、`temple` `ear` 左右鬓角和耳朵、`crown` `mid` `nape` 三层的高度和外翘、`over` 外翘短束、`wave` `rings` 卷、`bun` 小揪、`ahoge`、`seed`。
- `WEAR`：band_bass、band_guitar、club_ai_head、gardener、librarian、teacher_homeroom、boutique_staff、crowd_boy_a、crowd_boy_b、crowd_office_m、crowd_casual_m、crowd_staff_m。
- 三角面：band_bass 13.4k、band_guitar 13.5k、club_ai_head 13.9k、gardener 9.9k、librarian 12.3k、teacher_homeroom 11.7k、boutique_staff 11.4k、crowd_boy_a 12.7k、crowd_boy_b 10.0k、crowd_office_m 10.8k、crowd_casual_m 13.7k、crowd_staff_m 11.1k。`lint` 全部清零。
- 组装不用配 `tuck`、`ride`。飘动链最多 6 条（后面 2、两鬓 2、呆毛 2），名字以 hair、side、ahoge 开头；gardener、teacher_homeroom、crowd_boy_a、crowd_office_m、crowd_casual_m、crowd_staff_m 整头不飘。
- 眉毛颜色请脸那边取 `Style.dark`。预览用的是男主角的脸，只给 gardener 换了肤色，没戴眼镜。

还差：
- club_ai_head 的卷比设定图稀，头顶几个翘起来的钩偏尖；再密就超过 14k。
- 模型的头比设定图大一点，头发跟着头走，脸旁边露出的头发比图上窄。
- 没有和帽子、耳机、眼镜一起试穿；band_guitar 的揪子在脑后伸出约 5 厘米。
- librarian 按文字做浅栗色，比三视图里浅；从左前方看，左耳垂还会露一小条。
- 发旋处有针尖大的透光点：teacher_homeroom、crowd_office_m 从后上方看得到，crowd_boy_a、band_bass 平视头顶边上看得到；crowd_office_m 侧面看刘海中间有一道很细的缝。
- 飘动只试过 band_bass、band_guitar，是手动掰弯骨链加跑步姿势，没跑物理；librarian、club_ai_head、boutique_staff、crowd_boy_b 有链但没试。
