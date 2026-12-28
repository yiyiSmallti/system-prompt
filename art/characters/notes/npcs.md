# npcs：四十二位配角

`looks/<id>.py` 一人一个，只写穿哪几件、怎么套；尺寸和颜色在各模块的 `WEAR[id]`，脸在 `faces._CAST`，体型在 `cast.SHAPE`。导出用 `python make.py <id>`。

- 学生以外的人，衣服不减面（`dress.WHOLE`）：口袋、里子一层叠一层，减面时贴图会抄到底下那层，画面就碎了。要减的件，贴图拼缝上的点锁住（`dress.seam`）。
- `dress.person` 的几个开关：`cut={部件: 13}` 剪掉离中线 13 厘米外的袖子（写成 `(15, 47)` 只剪中间一段，留袖口）；`crop={部件: 126.5}` 只留这么高以上，扣着外衣的领带用；`drop` 整件去掉；`solid` 不剪藏面，草帽檐这类薄片用；`prep` 挪腰线前先改部件表，围裙过 `aprons.fit` 用。
- 扣到顶的衬衫配领带：`tie.Style(knot=135.2, lift=-.2)`，再 `drop=("tie_loop",)`。
- 男性的腰线 `dress.LOW` 从脚底写起：只从 60 厘米写的话，下面会被带弯，袜子从鞋底漏出来。
- 胸腰的碰撞尺寸（`person.torso`）连着素体一起量，背包、挂在背后的帽子不算。
- 出图时摆好姿势要过一遍 `look.game_normals`，不然肩头、腋下会冒出游戏里没有的硬边黑斑。
- 出图时还要调 `gusset.follow(arm, res["gussets"])`：腋下骨在引擎里每帧算，预览里不摆它，袖窿那圈布停在 T 姿，会看到满腋下的假碎褶。
- 路人换色写在各人的 `DYES`，做法见 `kit/dyes.py`：布料能去色的几套共用一张贴图，有领子、花纹的另画一张。一人四套，头一套是本来的样子。
- 导出后查一遍：每个 fbx 要有 Face、Hair、Body、Body_L1、Body_L2 五个网格，都绑着骨头。组装以后不要再新建 `rig.Skin`，会把 Body_L2 的绑定弄丢，远处就变成一个张着手的白影子。

没解决的：
- 外套袖窿最底下有一道一厘米左右的小缝，抬手从斜前方才看得到。
- librarian 的开衫只能敞着，设定图扣了两颗；fortune 的长发全在披巾里；record_owner 的毛衣塞进了裤腰，设定图放在外面。
- phone_master 的刺头立不起来；gardener、librarian、boutique_staff、crowd_office_m、crowd_casual_m、crowd_staff_m 和 `cuts_man.py`、`cuts_woman.py`、`cuts_elder.py` 里的头发还是实心发束。
- `crowd_*` 没有三视图，只照 `CAST.md` 做。
