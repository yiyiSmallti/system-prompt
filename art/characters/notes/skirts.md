# 裙子和连衣裙（kit/skirts.py）

- 函数：`build(b, st)` 出 `skirts`，按款式再加 `skirts_shorts`（安全裤）和 `skirts_top`（上身或背带前片）；`mats(texdir, st)` 只有一个材质键 `skirts`，一张 1024 图。`WEAR` 十个人都在。
- 组装：`outfit(skirts=dict(st=skirts.WEAR[id]))`。换款用 `dataclasses.replace(skirts.WEAR[id], main=..., hem=...)`；直筒从 `PENCIL` 起，长裙从 `LONG` 起。
- 常用参数：`waist`、`hem`、`hem_r`（下摆半宽、半深）、`flare`；`folds`（soft、box、knife、none）、`count`、`depth`、`uneven`；`tiers` 分层；`band`、`pocket`；`main`、`dark`、`deep`、`shade`、`ink`、`print` 配色和印花；`top=Top(neck, sleeve, cuff, collar, front...)` 连上身。
- 三角面：nurse 3016，crowd_office_f 2824，accessory_owner 5344，baker 4824，crowd_casual_f 3960，cat_granny 6144，fortune 9864，lost_child 4628，crowd_kid_f 7264，landlord 5312。体检全部为零。
- `lost_child`：里面的 T 恤写 `tuck=(("T 恤的部件名", "skirts_top", 1.05),)`，收在背带前片底下。
- `landlord`：罩衫自带袖子和领子，下面配长裤，外面配敞开的背心，不再要衬衫。
- `fortune`、`crowd_kid_f`：连上身，不要衬衫。`fortune` 袖子到手肘，小臂的皮肤要另外给。
- `nurse`、`crowd_office_f` 是直筒裙，没有飘动链，直接跟大腿。白大褂要用 `ride` 跟着它走，不然迈步时下摆会穿。`baker` 的围裙写法见 aprons.md。
- 长裙没有安全裤，底下的腿要一直有皮肤到短袜：`legs.Style` 把 `sock` 调低以后小腿那几圈不够，要补 `skin_rows`。
- 预览：`person.sheet` 不算链子。摆好姿势后调 `skirts.drape(arm, res["chains"], body)`，它把裙摆算到停稳。
- 引擎要补一条：链子的 `feel` 带 `wrap` 时，大腿抬平以后每一节沿着腿走，过了膝盖换成沿小腿，离腿有上限；腿后面的一节会伸过膝盖就提前拐到小腿后面；小腿往后甩平时，后片搭在小腿背上。算法在 `drape` 的 `around` 和 `kick`。`FigureSprings` 不认它的时候，长裙坐下前片会平着伸出去。
- 还差：长裙跑步时，后腿收到最高那一两帧，小腿会从后片穿出来，`cat_granny` 最明显，`fortune`、`accessory_owner`、`crowd_casual_f` 也有。直筒裙迈大步时膝盖会碰到下摆边。
- 还差：`cat_granny` 坐下时裙摆拖到地面，侧面的褶有两处翻出深色里子；背面下摆比前面低。
- 预览里的头发、衬衫、袜子、鞋都是代用的，只看裙子。
