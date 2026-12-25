# 帽子、头巾、头盔、发夹、面具（kit/headwear.py）

- 函数：`build(st=)` 出部件，`mats(目录, st=)` 出材质（`headwear` 布、`headwear_hard` 漆面塑料、`headwear_leather` 皮、`headwear_metal` 金属，共用一张 1024 贴图），`wear(帽子部件, 头发部件, st)` 让头发和帽子互相让位，返回 (帽子, 头发)。
- 每个人的款在 `WEAR`，21 个都有；路人换色在 `COLORS`（鸭舌帽爷爷 3 色）。
- `Style` 主要参数：`kind` 款式（cap peaked flatcap bowl chef helmet kerchief towel lamp loupe straw cone mask star moon clock paper）；`main trim dark metal glow` 颜色；`rim` 帽口前后离下巴多高；`room` 给头发留多厚（前、侧、后、顶，厘米）；`grow` 整体再大多少；`turn` 反戴；`visor` 帽檐；`brim` 一圈檐的宽和垂；`has` 附件；发夹和侧戴面具用 `at spin tip lift scale`；背在背后的用 `who`（按谁的体型）和 `away`（背后、胸前衣服多厚，厘米）。
- 组装：`outfit(headwear=dict(st=headwear.WEAR[id]), …)`，拿到头发部件后**一定再调一次 `headwear.wear`**：帽子会把头发压平、去掉藏着的面，箍带在头发上勒出槽，发夹和面具贴到真头发上。发型换了就重新调；换到更厚的头发先加 `room` 或 `grow`。
- 不用写 `tuck`、`ride`。头上的跟 `Head`，草帽、斗笠、背后的面具跟 `Spine2`。飘动链三条：面包师头巾角 `bow_scarf`，拉面大叔毛巾两根尾巴 `bow_towel_l`、`bow_towel_r`。
- 背后的东西会自己按体型往外推到不进背；换了更厚的外套把 `away` 加大。人还没定衣服时先按现在的数。
- 帽绳、头盔带贴着圆脸小孩和骑手的脸量的（`CHEEK`），换到腮更宽的脸要重量。
- 面数：厨工帽 1834，保安帽 2162，站务帽 2486，反戴帽 1668，瓶盖帽 2346，小黄帽 1548，圆帽 2012，鸭舌帽 1256，头盔 3072，头巾 1400，毛巾 1408，草帽 2376，斗笠 2600，头灯 1044，目镜 964，侧戴面具 1360，缺耳面具 2502，星 240，月 278，钟 380，符 112。头盔超 2500 是因为 13 个孔都是真凹进去的，斗笠多在两根搓绳和蝴蝶结。
- 体检全部没有问题。组装和站、跑、坐姿看过面包师、园丁、拉面大叔三人。
- 不足：头盔带和帽绳跟头走，说话张嘴时不会跟着下巴动；草帽、斗笠跑起来不晃；走失的小孩是配 T 恤看的，还没配上连衣裙，裙子到位后要看一眼红绳和 `away`；缺耳面具的断口近看是平涂的陶土色。
