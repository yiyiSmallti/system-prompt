# tops：衬衫变体、T 恤、POLO、多口袋背心、针织背心、露出来的手臂

- 用法：`closet.outfit(hands={}, tops=dict(st=tops.WEAR["teacher_homeroom"]))`；`build(b, st)` 出部件，`mats(tex, st)` 出材质；只要手臂用 `tops.arms(start=34, brawn=0, hand=None)`，材质 `tops.arm_mats(tex, tone, brawn)`。
- 部件：`tops`、`tops_collar`，外面再套一件时多 `tops_over`、`tops_over_collar`，手臂 `arm_l`、`arm_r`。材质键：`tops`、`tops_over`、`tops_arm`。
- 预设：LONG 长袖、ROLLED 卷袖、TEE、POLO、CARGO 多口袋背心、KNIT 针织背心、UNDER 垫在别的上衣里的圆领。改款用 `dataclasses.replace`。
- Style 常用参数：`main`/`accent`/`accent_on` 颜色和撞色部位；`neck`、`vee`、`scoop` 领窝；`collar`（point/round/polo/camp/band/rib/trim）、`spread` 敞开多少、`lift` 外面要套背心时把领面抬高；`front`、`gap` 前襟；`sleeve`（long/roll/short/None）、`end` 袖口离中线几厘米、`roll` 卷边宽、`mess` 卷得多乱、`slack` 袖子松量；`ease`/`loose`/`boxy` 衣身松量；`hem`（tuck/out/half）、`hem_z`、`tail`；`pockets`、`zips`；`fold` 折痕轻重、`vary` 0 到 3 换一副折痕；`over` 外面再套一件；`bare` 手臂从哪里露起（0 不出手臂）；`tone`、`brawn` 肤色和粗细。单位厘米，按母版身体写。
- WEAR 24 人：teacher_homeroom、librarian、band_guitar、club_ai_head、gardener、cafe_owner、photographer、reporter、boutique_staff、clocksmith、scrap_seller、cap_kid、lost_child、phone_master、arcade_staff、book_owner、cat_granny、crowd_casual_m / staff_f / staff_m / kid_m / granny / grandpa / mother。

组装：
- photographer、boutique_staff、cat_granny 自带两层，`tuck=(("tops", "tops_over", 1.05),)`。
- reporter 只有背心，里面配校服衬衫 `shirt=dict(st=shirt.Style(shoulder=1.2))`，`tuck=(("shirt", "tops", 1.05),)`，再配裙子和腿。
- 外面套别的模块的开衫、夹克、围裙：`tuck=(("tops", "<外衣部件名>", 1.05),)`。不用 `ride`。塞腰的款配有腰头的裤或裙，衣服在 1.05 米处收进去。
- gardener 的手和脸要同一个肤色：`hands=dict(mats=dict(tone=tops.WEAR["gardener"].tone))`，脸的皮肤色也照这个调。
- 袖子藏在外衣里的（scrap_seller、arcade_staff、crowd_mother、crowd_casual_m、crowd_grandpa）不带手臂；外衣是短袖或挽袖就给 `bare`，phone_master 给的是 33。

面数（三角）：单件 3096 到 5564；两层的 photographer 8972、boutique_staff 8492、cat_granny 8160，装配时会剪掉藏在里面的；reporter 背心 3916。
还差的：塞腰衬衫的正面折痕是同一副改出来的四种；boutique_staff 的 T 恤没做袖子，不能单独穿；跑步时后背育克下面的明暗交界有点锯齿。
