# trousers、tie：长裤（连皮带、袜子）和领带

`kit/trousers.py` 裤腿、裤裆一张连续网格，沿裆弯垫布；皮带、裤襻、扣子、抽绳、贴袋都并在 `trousers` 一件里（单独成件会被当成穿在裤腰里面剪掉）。`kit/tie.py` 借用它的画图小函数。

- `trousers.build(b=None, st=None)` 返回 `trousers`，按款式还有 `trousers_leg`（露出来的小腿、脚踝）、`trousers_sock`；`mats(texdir, st=None)` 材质键同名。`tie.build` 返回 `tie`、`tie_knot`、`tie_loop`、`tie_back`，共用材质 `tie`。
- `trousers.WEAR` 36 个：任务点名的 26 个角色，加路人 `crowd_boy_a crowd_boy_b crowd_office_m crowd_casual_m crowd_mother crowd_granny crowd_grandpa crowd_kid_m crowd_staff_f crowd_staff_m`；`dyed(who)` 给路人的换色。`tie.WEAR` 9 个：`player_male crowd_boy_a crowd_boy_b band_bass gardener band_guitar club_ai_head teacher_homeroom crowd_office_m`。
- 裤子常改：`cut`（slacks slim cargo wide jogger tucked shorts）、`hem tilt`（裤脚高度，前高后低）、`loose hip trim`（胖瘦；女性 `trim=.02`）、`waist`、`press`、`fold slack`、`cloth`（twill denim cord linen knit）、`band`（belt button elastic）、`pockets cargo pleat`、`cuff`（hem turn rib）、`fade stitch stripe`、`sock sock_top skin skin_shade`、`fine`（主要角色）。换整套颜色用 `trousers.wear("#底色", …)`。
- 领带常改：`loose skew slide`（松几厘米、歪几度、结偏几厘米）、`tip`（尖端高度）、`width size`、`stripe=(颜色, 间距, 半宽)`、`clip`、`lift`；换色用 `tie.dye("#底色", …)`。
- 组装：`closet.outfit(hands={}, shirt=dict(st=shirt.Style(with_bow=False)), tie=dict(st=tie.WEAR[id]), trousers=dict(st=trousers.WEAR[id]), shoes={})`。不再放 `legs`，袜子、小腿都在裤子里；露小腿的把脸的肤色传给 `skin`、`skin_shade`，不传就用默认肤色。
- 外面套开衫：`arms=19`，`tuck=(("shirt", "cardigan", 1.05),)`，`ride=(("cardigan", "trousers", 1.03, .93),)`；开衫会报「戳出 2629 -> 718 处」，几个姿势看过没有露出来。只穿衬衫不用 `tuck`、`ride`。
- 裙腰和裤腰同高（1.020–1.054），衬衫不用改。衬衫抬高腰线时 `waist` 跟着抬。
- 靴子：`cut="tucked"`（gardener、ramen_uncle），裤脚在 .29–.33 米收紧，靴口要到 .33 米左右。凉鞋、拖鞋：`sock=None` 的 landlord、river_grandpa、boutique_staff 是光脚，脚没有分脚趾，露趾的鞋要自己带脚趾。
- 飘动链一条 `tie`，三节，挂 Spine1，手感 ribbon；裤子没有链。每个顶点最多两根骨。
- 三角面（剪藏面之前）：男主角裤 7736、袜 1680（长裤里的袜子组装时剪掉约七成）；配角西裤、牛仔裤 4372–4452，工装裤 4704，松紧带的 3046–3874，短裤 2086–2194 另加小腿 2592–3504；领带 604–652。
- `lint`：裤子 36 款全清；领带五款各剩一对点相距 1.1–1.2 毫米没焊，在结底下，是大片和结两层布叠着，看不到。
- 站、走、跑、坐、举手看过男主角全套，短裤、卷边裤、束脚裤、工装裤、宽裤、塞靴筒看过走跑坐，其余是同版型换色，有的只看过站姿，有的没单独出图。交付图用的全是乐福鞋。
- 和设定图的出入：腿宽、裤长、裤脚对得上；皮带比图上高约 3 厘米（跟着统一腰头）；图上双腿斜着分开站，母版站得直，叠影里腿对不齐。
- 还差：领带在衬衫上没有投影；皮带、扣环的反光是画的，不随灯走；领带按母版衬衫前胸摆，里面换厚衣服要加 `lift`；衬衫的绿色胸章所有人都有，校外的人写 `shirt.Style(with_bow=False, with_badge=False)`。
