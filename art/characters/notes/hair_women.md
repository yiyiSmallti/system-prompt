# hair_women：成年女性的发型一

- 模块 `kit/cuts_woman.py`，自带 `build(b, st)`、`mats(texdir, st)`，写成 `closet.outfit(cuts_woman=dict(st=cuts_woman.WEAR[id]))`；不要塞给 `hair=`，它不走 `Style.cut`。
- 部件 `hair_cap`、`hair`、`hair_wisp`、`hair_tie`（皮筋或白纸带），材质键 `cuts_woman_hair`（1024）、`cuts_woman_tie`（256）。换色 `COLORS[id]`：三个 crowd_* 各三套，写进 `variants`。
- `Style` 继承 `hair.Style` 的颜色。款式参数：`fringe` 选刘海（sweep、soft、heavy、side、even、loose、curtain，`flip` 左右对调），`temple` 两鬓的宽和左右长度，`front` 搭到胸前的长发，`back` 选后面（tail、bun、braid、bob、long），`half` 半扎加小揪，`knot`、`axis`、`out`、`girth` 是束发点和马尾的走向、粗细，`fall`、`curl`、`wave`、`spread` 管长短、发尾、波浪、铺开多宽。
- 谁是哪款：nurse 左侧低马尾搭到胸前；clerk_day 左侧短低扎；clerk_night 背后松低扎；cafe_owner 齐下巴短发，左边掖在耳后；miko 背后长低束加白纸带；accessory_owner 半扎长卷；fortune 大波浪；crowd_office_f 低髻；crowd_casual_f 齐肩外翘；crowd_mother 右侧麻花辫。

组装：
- 不用写 `tuck`、`ride`。搭在胸前的（nurse、clerk_day、crowd_mother）按外套外面留的量，里面别再加厚领子。
- cafe_owner 的小钟发夹由 `headwear` 做，要用 `headwear.wear(发夹, 头发部件, headwear.WEAR["cafe_owner"])` 贴到真的发面上，直接拼会埋进头发。
- fortune 后面的头发专门收薄了，给 `capes` 的披巾让位；不披披巾也能单独看。
- 飘动链：`hair_tail` 3–6 节，`side_l`、`side_r` 2–5 节，披发、短发后面 `hair_0…5` 2–5 节；搭在胸前的马尾自带较硬的 `feel`。每人 2–8 条。

三角面：nurse 9088，clerk_day 9348，clerk_night 10342，cafe_owner 9746，miko 10664，accessory_owner 13980，fortune 13700，crowd_office_f 7098，crowd_casual_f 10098，crowd_mother 8534。`lint` 全部清零。

还差：
- 静止时离衣服多在 1 厘米以上，最近的是 fortune 后背到披巾约 0.8 厘米（收尾微调前量的）。预览里飘动链不模拟，跑步前倾时背后的长发会穿进后背（见第 4 张），要靠引擎里的碰撞，进游戏后重点看 miko、accessory_owner、fortune。
- 长波浪受面数限制，拐弯处近看略有折角；背后发尾的圈卷没有设定图那么圆。
