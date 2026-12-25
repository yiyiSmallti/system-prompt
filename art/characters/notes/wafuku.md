# wafuku、zori：和服、作务衣、半缠、草履

- `wafuku.WEAR`：miko、ramen_uncle、mask_seller、river_grandpa；`zori.WEAR`：miko、mask_seller、river_grandpa，另有 `zori.GETA`（木屐，暂时没人穿）。`build(b, st)`、`mats(texdir, st)` 都收 `st`。
- `wafuku.Style`：`cut` 选版型（kosode、samue、rolled、hanten，尺寸在 `CUTS`，厘米）；`main light deep line inside band thread` 管颜色；`roll` 袖口外卷，`quilt` 绗缝，`pocket pockets` 贴袋，`tie*` 系带；`collar` 内襟、`vest` 汗衫、`pants` 束脚裤、`hakama` 袴、`arms` 胳膊从哪露出来，给了才做；`sway` 大袖的链子。
- `zori.Style`：`kind` zori / waraji / geta，`weave` 鞋底花样，`strap*` 带子，`tabi` 足袋颜色（不给就光脚），`height` 脚做到多高（厘米），`leg` 足袋上接的小腿，`old` 脚背的筋，`tris` 一只脚的面数。
- 部件：wafuku、wafuku_collar、wafuku_vest、wafuku_arms、wafuku_pants、wafuku_hakama、wafuku_obi；zori_foot、zori、zori_leg。材质键：wafuku、wafuku_in、wafuku_skin、wafuku_pants、wafuku_hakama；zori、zori_tabi、zori_skin。
- 肤色写在 `skin`，和 `faces` 里这个人的脸同一个值；换脸色时两边一起改。脚和胳膊自己做，不用再穿 `legs`。
- 组装，都是 `closet.outfit(hands=wafuku.hands_for(id) 再加 tone, wafuku=dict(st=…), zori=dict(st=…))`：
  - miko：`arms=19, tuck=(("wafuku", "wafuku_hakama", 1.06),)`。
  - mask_seller：`arms=19, ride=(("wafuku", "wafuku_pants", .98, .86),)`，围裙用 aprons。
  - ramen_uncle：`arms=22, ride=(("wafuku", "trousers", .98, .86),)`，配 trousers、footwear、aprons、gear 的毛巾、headwear 的头巾。
  - river_grandpa：`arms=22, ride=(("wafuku", "trousers", 1.02, .91),)`，配 trousers、headwear、beard。`hands_for` 会把胸口皮肤加长；trousers 自带的 `trousers_leg` 要去掉，小腿和脚用 zori_foot。
- 飘动链：大袖 `sode_l/r`、袴 `skirt_hakama0-2_l/r`、腰带垂带 `bow_hakama0/1`、腰侧系带 `bow_wafuku0/1`。
- 三角面：miko 13656（上衣 7294、袴 4698、腰带 1040）+ 鞋脚 3454；mask_seller 11476（上衣 7684、裤 3056）+ 3432；ramen_uncle 9300（上衣 8404）；river_grandpa 9354（半缠 7986、汗衫 864）+ 3996；木屐 3216。
- 上衣 7–8 千面，按外套的 9 千上限算；里子、领子、系带都在同一件里。
- 还差：袴跑起来和坐下时，膝盖附近偶尔露出一两道褶沟的小暗缝；半缠坐下时，前襟下摆在大腿根陷进裤子，留两个小尖角。
- 木屐是低齿的：脚的高度跟着骨架，做高齿要整个人抬高。
