# blouse：无袖衬衫配分体长袖、夏装短袖、泡泡袖上衣、系带领衬衫

`kit/blouse.py`。版型、领子、门襟、扣子、领结、折痕画法沿用 `shirt.py`，只换袖子、袖窿、腰线、折痕表和颜色。`shirt.py` 改了接口或常量名，这里要一起看。

- `build(b=None, st=None)` 返回 `blouse`（衣身，连着的袖子也在里面）、`blouse_collar`，按款式还有 `blouse_sleeves`（分体袖连袖章）、`blouse_bow`、`blouse_badge`、`blouse_skin`；`mats(texdir, st=None)` 返回 `blouse`、`blouse_bow`。肩膀和手臂用手的 `skin` 材质，一身里必须有 `hands`。
- `WEAR`：`chatgpt`、`student_summer_f`、`student_summer_m`、`crowd_girl_c`、`baker`、`accessory_owner`。男款没有领结，配 `tie={"st": tie.WEAR["player_male"]}`，试穿过，贴得住。
- `Style` 常改的：`sleeve`（long / short / apart）、`puff`（袖子离手臂多远的表）、`reach`（短袖袖口位置）、`lift`（腰线抬高几厘米）、`strap back`（无袖袖窿走向）、`armband`、`rim`（分体袖上口包边颜色）、`tie`（bow / ribbon）、`tail`、`gathers`、`darts`、`fine`（False 给配角）、`cloth crease seam`（布色）；`with_bow`、`ease`、`pouch`、`buttons` 等同 `shirt.Style`。
- 组装：`closet.outfit(hands={}, blouse={"st": blouse.WEAR[id]}, skirt={"st": skirt.Style(waist=(1.020 + lift/100, 1.054 + lift/100))}, …)`。ChatGPT 的 `lift` 是 7，裙腰必须是 (1.090, 1.124)，否则中间露出一截；其他款是 0，用默认裙腰。裙子另外抬高时把 `lift` 改成同样的数。
- 单穿不用 `tuck`、`ride`；外面套衣服时 `tuck=(("blouse", 外衣名, 1.05),)`，围裙的里层也写 `blouse`。
- 塞进裙腰那截的权重按抬高前的高度算，全归胯，所以弯腰、坐下时衣摆不会从裙腰里翻出来。肩膀皮肤和衣身用同一套布线和权重，举手时袖窿里看到的是皮肤。
- 袖章并在分体袖同一件里：单独成件会被组装时的「去掉藏在里面的面」当成被袖子盖住，剪掉一半。
- 三角面（剪藏面之前）：chatgpt 15500（衣身 4960、分体袖 5160、领 1364、领结 2372、皮肤 1644），student_summer_f 11484，student_summer_m 9160，crowd_girl_c 9360，accessory_owner 9198，baker 6944。超过上衣 1 万、配角 6 千的限额：领子和领结是 `shirt.py` 的固定件，占 3736；短袖和分体袖还带着手臂皮肤。要再省先关领结。
- `lint` 六款全清；站、走、跑、坐、举手看过 chatgpt 和 student_summer_f，其余看过跑或举手（crowd_girl_c 只看了站姿，和 student_summer_f 同版）。
- 飘动链是领结的 `bow_` 开头几条，父骨和手感同校服领结。
- 和设定图的出入：分体袖上口到肩头、没有黑边，是照设定图；要黑边写 `rim="#23242E"`。袖章图案简化成白月牙，设定图是带龙形的徽记。设定图腰更细，母版体型更直，衬衫跟着体型走。
- 还差：举手时腋下包边略有毛糙；分体袖肩头那道口离皮肤有几毫米台阶；泡泡袖上衣的领子还是衬衫尖领，没有另做小圆领。
