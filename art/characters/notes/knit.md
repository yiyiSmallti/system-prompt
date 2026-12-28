# knit：麻花针织背心，配角的毛衣、高领、背心，钟表匠的布马甲

`kit/knit.py`。衬衫壳的权重、折痕和描线画法用 `shirt.py`，量边长用 `cardigan.py`，这两份改接口要一起看。

- `build(b=None, st=None)` 返回一个部件：背心叫 `knit_vest`，套头衫和高领叫 `knit_top`。`mats(texdir, st=None)` 返回材质 `knit`。
- `WEAR`：`claude`、`club_ai_head`（灰背心，胸标）、`book_owner`（墨绿，贴袋）、`landlord`（麻花长背心，敞开）、`nurse`（浅灰罗纹高领）、`clerk_night`、`record_owner`（黑高领）、`homeware_boss`（酒红圆领）、`crowd_girl_b`（藏青背心）、`crowd_casual_f`（粉圆领）、`clocksmith`（深灰布马甲）。
- `SHIRT`：背心里面配的衬衫，`claude`、`crowd_girl_b`、`club_ai_head`、`book_owner`、`clocksmith`。主要是 `shirt.Style(shoulder=1.2, ease=1.25, pouch=.45, with_pocket=False, with_badge=False, bow_size=.74)`；肩和松量放回默认会从袖窿顶出来，领结放回默认会挡住 V 领尖。`landlord` 用 `SHIRT["book_owner"]` 换个 `white` 颜色就行。
- `Style` 常改的：`kind`（vest / pullover）、`neck`（v / crew / turtle）、`stitch`（cable 麻花 / plain 平针 / rib 罗纹 / argyle 菱形格 / cloth 布）、`back`（后背另用一种针法）、`main accent trim`（本色、菱形格第二色、罗纹边颜色，其余阴影色自己推）、`ease loose puff`（合身到宽松）、`hem rib`（下摆高度、罗纹宽，厘米）、`vee`（V 领尖高度）、`sleeve cuff cuff_end`、`open`（敞开多宽）、`tucked`（塞进腰里）、`cables`（麻花的左右位置）、`dense`（网格密度）。
- 组装：`closet.outfit(hands={}, shirt={"st": knit.SHIRT[id]}, knit={"st": knit.WEAR[id]}, …)`，背心必须写 `tuck=(("shirt", "knit_vest"),)`，漏了衬衫会戳出来。
- 配裙子不用 `ride`，罗纹下摆正好盖住默认裙腰。配裤子写 `ride=((部件名, 裤子部件名, 1.07, 1.00),)`，裤腰要到 1.03 以上。`nurse` 塞进腰里，不写 `ride`，裙腰或裤腰要到 1.04 以上。
- 三角面（剪藏面之前，剪完再少几十到两百）：claude 6416，landlord 5480，homeware_boss、crowd_casual_f 5204，record_owner 5380，clerk_night 5288，nurse 4920，club_ai_head 3494，book_owner 3464，crowd_girl_b 3260，clocksmith 3156。贴图 claude 2048，其余 1024。
- `lint` 十一款全清。动作看过站、走、跑、坐、举手（claude），其余看站、跑、坐。衬衫收完后 claude 站走跑坐举手零处穿出，持武和拿东西的姿势剩 15 个点，这两个姿势没有渲染看过；宽体型的背心举手剩 10 到 13 个点。
- 和设定图的出入：正面肩宽、下摆、V 领尖对得上；侧面胸口比设定图平，母版胸型如此，没有在衣服上另垫。麻花的明暗比设定图重一档，远看才认得出来；嫌重就把 `CLAUDE` 的 `soft deep` 调浅。
- 还差：`landlord` 坐下时前摆和口袋在大腿上会挤皱，长下摆没有做坐姿修正；侧面的明暗交界随折痕走，近看略有台阶；黑高领折痕很淡，要显出来把 `main` 提亮。配裤子的效果是用临时的筒裤试的，换成真裤子后要再看一眼腰和坐姿。
