# 店铺、神社、干活的家什（hand_work）

33 件拿在手里的小道具。吃喝：noodle_strainer、cook_chopsticks、ladle_soup、spatula、kettle_drip、dripper_set、tray_round、cup_paper、mug、mug_empty（擦杯子用的空杯）、cloth_wipe、dango_stick、icecream_cone、bento_wrapped、dough。神社和铺子：broom_bamboo、lot_box、lot_stick、crystal_ball、paper_fan_shop、watering_hose、flashlight、parcel_box、tweezers、loupe_eye、watch_open。下雨天：umbrella_clear（透明长柄）、umbrella_navy、umbrella_rose、umbrella_kid（小朋友的）、umbrella_paper（老街和神社的油纸伞）、umbrella_stars（沈望舒的，里子是冬天的星空）；站员的 pocket_watch。

`items.py` 建模，每件的贴图就画在它旁边；`build.py` 出图集、FBX、`catalog.json`、`materials.json` 和目录图，再重新导入验收。工具全用 quest_items 的 `kit.py`、`parts.py`、`paint.py`、`raster.py`、`finish.py`，这里没有副本。

    export SP_PROP_KIT=<quest_items 的 art 文件夹>   # 不设就找同级的 ../quest_items
    export SP_SETS=<sets 文件夹>                     # 不设就写进游戏的 Resources/World/hand_work
    python build.py                                  # 约一分钟；只试几件用 --only mug,lot_box --out <别处>

## 拿的时候
- 原点就是手握的地方，`catalog.json` 的 `hold` 照抄给 `Held(id, hand, at, turn)`，手型写 `Grip(*fingers)`；`grip` 是最接近的现成手型，凑近看会松一点或陷一点。换一只手：`at` 的 x、`turn` 的后两个数变号。
- 两只手的：broom_bamboo 左手用镜像的拿法，握在原点上方 21 厘米；lot_box 左右手镜像着捧；parcel_box 挂 `chest`，两手掌心朝上托在箱底 x = ±0.11、离靠身那边 0.10 处。
- 摆桌上的 dripper_set、crystal_ball、dough 原点在底面中心，`hold` 是端起来时用的。cloth_wipe 的底比原点低 1.5 厘米。watering_hose 的原点离地 1 米，后半截正好拖在地上。
- 漏勺、汤勺、锅铲、手电的柄尾朝手腕，袖口宽的人会戳进袖口；便当垂手提着时手腕离身体远一点，免得碰裙子。
- 玻璃用 `kind: glass` 的材质，`art/motions` 的预览画成不透明的，看不见壶里的咖啡和球里的星云，游戏里才对。
- 伞都是撑开的，伞边比握点高 0.62 米（黄伞 0.45 米）。`hold` 里伞柄朝上、弯头和正面朝前；手放在右胸前、离身子二十来厘米，人站直时伞杆在肩膀前面。想多遮住后背，就把手收近一点或让伞往后仰几度。黄伞透明的两片朝前；星空的猎户座也在前头那两根骨当中，参宿四是橘色的。
- pocket_watch 平躺在右手掌心，链子是死的：照「掌心朝上、表盘朝自己仰 16 度、十二点朝前」垂下来，手歪得多了链子会斜。
- 伞和怀表的贴图单放一页 `hw_print1.png`。往 `paint`、`glow` 两页里加东西、往 `COLORS` 里加颜色，会让老的那些件 UV 全变；新东西画在 print1 这页就不会。伞里子用 `M_HW_Lining`，背光色浅，像布透着光。
- cook_chopsticks 已经有动作在用，别挪原点。扫帚的随机种子是挑过的，改了枝条要重看验收有没有共面。
