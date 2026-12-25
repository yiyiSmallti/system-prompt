# aprons：围裙，食堂的短外套和套袖

`kit/aprons.py`。衣身权重和短外套的网格取自 `shirt.py`，改它的 `_half`、`Form`、`_girdle` 要一起看。

- `build(b=None, st=None)` 返回 `apron`（面子和所有小件）、`apron_in`（里子）；`coat=True` 的另有 `aprons_coat`、`aprons_collar`、`aprons_sleeves`、`aprons_arms`（露出来的胳膊肘）。`mats(texdir, st=None)` 返回 `aprons`、`aprons_in`，食堂的另有 `aprons_coat`、`aprons_skin`。
- `WEAR`：`canteen_aunt`、`homeware_boss`、`cafe_owner`、`baker`、`mask_seller`、`gardener`、`ramen_uncle`、`crowd_staff_f`、`crowd_staff_m`。
- `Style` 常改的：`gap`（胸、腰、胯离身体多远）、`waist drop`（腰带高度、前面低多少）、`hem hem_r edge`（下摆高度、大小、围到哪）、`back`（另有后片，侧面开衩）、`bib`（护胸，空着就是半身的）、`straps fix`（halter / cross / straight，扣子或日字扣）、`bow loop tail tie_w`、`pockets tools`、`pattern weave dash`、`lap`（坐下时前面、两侧高出大腿多少，裤子厚就加）、`main dark deep inside tape thread`。
- 组装前必须过一遍 `parts = aprons.fit(parts, st)`：按里面实际穿的衣服把围裙撑开，把宽松的上衣勒进腰带。部件要先凑齐再调，不调厚衣服会顶出来。
- `tuck`：食堂 `(("aprons_coat", "apron"),)`；`homeware_boss` 用 `knit_top`，`baker` 用 `blouse`，`gardener`、`crowd_staff_m` 用 `tops`，`ramen_uncle` 用 `wafuku`，都收进 `apron`。`cafe_owner`、`crowd_staff_f`、`mask_seller` 不写；`mask_seller` 写了前襟会翻到腰带外面。
- `ride`：只有 `baker`，写 `(("apron", "skirts", 1.02, .95), ("apron_in", "skirts", 1.02, .95))`。它自己不带下摆的链子，不配长裙就要把 `chains` 打开。
- 食堂的不要再配衬衫；胳膊肘的肤色用 `replace(st, skin=(tone.skin, tone.shade))` 换成本人的，`tone` 取自 `faces.TONES`。鞋子随意，长裤、长裙都行。
- 飘动链：下摆按宽窄 6 到 10 条，短的 3 节、到膝盖的 4 节，另有两条飘带。到膝盖的链子 `feel` 里带 `wrap`，和 `skirts` 的长裙是同一条规矩：坐下时搭过大腿、从膝盖垂下来。
- 三角面（剪藏面之前，面子加里子）：canteen_aunt 7252（外套、立领、套袖、胳膊另 9636），homeware_boss 8336，cafe_owner 5740，baker 6736，mask_seller 3880，gardener 9232（手套和小铲在内），ramen_uncle 3440，crowd_staff_f 3408，crowd_staff_m 7124。贴图 1024，食堂两张。
- `lint` 九款全清，站、走、跑、坐都看过。
- 还差：引擎的 `FigureSprings` 还不认 `wrap`，接上之前长围裙坐下时前片会平着伸出膝盖，预览是用 `skirts.drape` 算的。短围裙坐下时前沿离膝盖两三厘米，`ramen_uncle` 最明显。持武姿势弯腰深，`mask_seller` 的前襟在胯前露出一小块，`ramen_uncle` 的裤子在大腿上顶出一角；`canteen_aunt`、`gardener`、`crowd_staff_m` 等还有一二十个点贴着护胸穿出来。
