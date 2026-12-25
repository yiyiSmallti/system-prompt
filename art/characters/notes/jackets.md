# jackets：帽衫、夹克、工装外套

`kit/jackets.py`。算法借 `cardigan.py`（垂手站姿里建形、权重反推回 T 姿势、折痕和描线），那份改接口要一起看。

- `build(b=None, st=None)` 返回部件 `jacket`，帽衫多一件 `jacket_cord`（抽绳，左右两条飘带，父骨 Spine2）。`mats(texdir, st=None)` 返回材质 `jacket`，一张 1024 贴图 `jacket.png`，抽绳共用。
- `WEAR`：`band_vocal`、`band_bass`、`clerk_day`、`clerk_night`、`phone_master`、`arcade_staff`、`courier`、`scrap_seller`、`crowd_casual_m`、`crowd_grandpa`。`ALT["band_bass"]` 是套头款：TASKS 写套头，三视图画的是敞开的拉链帽衫、露出领带，`WEAR` 跟图走。
- 版型参数（厘米）：`bottom hem hem_kind`（下摆高度、宽、rib / band / plain）、`wide bulk flare blouse`（宽、厚、外张、收口上鼓多少）、`drop`（0 正肩到 1 落肩）、`arm puff end cuff cuff_kind crush`（袖子粗细、袖口上的鼓包、袖长、袖口、堆褶）、`front`（zip / button / pullover）、`edge`（门襟离中线多远，按高度给点；0.4 就是拉上）、`pull`（拉头高度）、`collar collar_h fall`（hood / fold / stand / rib）。
- 细节参数：`pockets`（patch / flap / slim）、`welts`（cut / zip / flap）、`kangaroo raglan yoke front_yoke princess center pattern stripe heart elbow worn sleeve_pocket epaulet tag pen`。颜色 `main deep second second_deep trim inside metal cord_c button stitch`。
- 组装：`Look(arms=st.spread, tuck=((里层部件名, "jacket", 1.05),), ride=(("jacket", "trousers", .98, .90),))`，裙子写 `ride=(("jacket", "skirt", 1.02, .92),)`。里面每一件上衣都要写进 `tuck`。`spread` 默认 20，`band_bass` 24，不照它写手会插进衣摆。
- 里面穿什么：`band_vocal` 衬衫领加领结，衬衫要短袖或去掉袖子，小臂另配皮肤；`band_bass` 衬衫加 `tie`；`clerk_night` 用 `knit`；其余用 `tops`，立领、罗纹领、翻领里面配圆领或小翻领。
- 三角面（剪藏面之前）：scrap_seller 8555，phone_master 8150，band_bass 7878，band_vocal、crowd_casual_m 7874 到 7878，clerk_night 7876，clerk_day 7830，crowd_grandpa 7744，courier 7544，arcade_staff 7540，套头款 7260；抽绳另加 166。
- `lint`：九款全清。`clerk_night` 剩 1 对边缘点相距 1.15 毫米，是下摆里子和前门襟挂面在衣服里面交叠；`ALT["band_bass"]` 剩 2 对 0.6 毫米，在领口正中帽子压住的地方。两处都不是缝，外面看不到。
- 动作：十款看过走、跑、坐、举手；射线查过站、待机、走、跑、坐、举手，肩和前后身没有里层穿出来。没量过持武和拿东西的姿势。
- `arcade_staff` 的 `drop` 用 .2：调到 .35 以上，黑 T 恤会在右肩顶出一小块。
- 还差：手举过头时腋下会鼓成蝙蝠袖，和母版开衫同一套权重；帽子不能戴上，搭在背后时没和长发一起试过；`crowd_casual_m`、`crowd_grandpa` 没有三视图，按 CAST 的文字做。
- 不在这里做：手机臂包、工具包、便签本、耳机、项链、手套。
