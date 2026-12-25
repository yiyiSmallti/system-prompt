# capes 斗篷披肩、jewels 首饰

- `capes.build(st=capes.WEAR[id])`、`capes.mats(texdir, st=)`；`jewels.build(st=jewels.WEAR[id])`、`jewels.mats(texdir, st=)`。组装直接写进 `closet.outfit(capes=dict(st=…), jewels=dict(st=…))`。
- 布是平裁的版型在站姿里解算垂下来的（同一次运行里只算一回），`Under` 描述里面穿了多厚：躯干、手臂、裙子、头、后发各留几厘米。换里面的衣服就换 `under`（现成 CLOAK、CARDIGAN、VEST、DRESS），布会自己重新垂。
- `Style`：`cut` 扇形或长方，`length`/`span`/`width`/`open` 尺寸和前面敞开多少，`waves`/`ripple` 褶数和深浅，`bend` 软硬，`collar`/`roll`/`clasp`/`fringe` 立领、翻边、搭扣、流苏，`print_` 花样，`main/light/deep/edge/inside` 颜色。
- 部件和材质键：occult_head `cape`＋`cape_clasp`（材质 `cape`、`cape_metal`）7816＋396 面；astro `blanket` 7612；cat_granny `shawl` 8784；fortune `veil` 8944。
- 飘动链 `hem_cape_b/l/r`：后摆和两角，头巾的两角挂在上臂，别的都挂在 Spine2。
- 组装参数：
  - occult_head：`tuck=(("shirt","cape",1.05),)`，衬衫带蝴蝶结。
  - astro：`arms=19, ride=(("cardigan","skirt",1.03,.93),), tuck=(("shirt","cardigan",1.05),)`；开衫不要再 tuck 进 `blanket`，袖口会被扯坏。
  - cat_granny：`tuck=(("tops_over","shawl"),)`，马甲后背不会顶出来。fortune：不用 tuck。
- 首饰 `WEAR`：fortune 大圈耳环＋双腕镯子 3132 面，accessory_owner 一星一月 1296，mask_seller 圆耳环 828，teacher_homeroom 表 718，band_guitar 手绳＋拨片项链 2448，phone_master 防静电手环 1228，boutique_staff 腕上针插 966。
- 首饰一个部件 `jewels`，项链另成 `jewels_neck`（跟脖子皮肤取同样的权重），材质键都是 `jewels`，512 贴图。耳环各一节链 `ear_l`、`ear_r`；手腕上的锁在小臂，按光手腕做的，长袖要压住袖口就把 `SKIN` 加大。
- 出图前要先调 `look.game_normals`，不然 Blender 会在肩头画出一块游戏里没有的圆形暗斑。
- 不足：手举过头时布跟着手臂转成一大片圆扇，真布会滑下来，剧情里要举手得另做；头巾的后发很厚，运行时后发的飘动链要压住或去掉，不然会顶穿；奶奶走路时袖肘偶尔从披肩侧缝露一小条。
