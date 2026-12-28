# 书本文具和包（hand_study）

20 件拿在手里的小道具：book_open、book_claude（橙发少女的书，摊开 / 合着）、pen、pencil、chalk、brush_paint、sticky_small、palette、sketchbook、clipboard、newspaper_open、flyer、flyer_stack、magnifier、bag_school、briefcase（公文包，提手和书包一样）、backpack_kid、backpack_teen、bag_paper、bag_shopping。

`items.py` 建模，`prints.py` 画贴图（皮面、书页、报纸、画稿），`build.py` 出图集、FBX、`catalog.json`、`materials.json` 和目录图，做完自己重新导入验收。工具全用 quest_items 的 `kit.py`、`paint.py`、`parts.py`，这里没有副本。

    export SP_PROP_KIT=<quest_items 的 art 文件夹>   # 不设就找同级的 ../quest_items
    export SP_SETS=<sets 文件夹>                     # 不设就写进游戏的 Resources/World/hand_study
    python build.py                                  # 约一分半；--only pen,chalk 只重做几件，--jobs 5 开五个进程

## 拿的时候
- 原点就是手握的地方，`catalog.json` 的 `hold` 照抄给 `Held(id, hand, at, turn)`，手型用 `grip`。男学生（crowd_boy_a、crowd_boy_b）的手大一号，用 `at_boy` 换掉 `at`，角度不变；男主角的手和女生一样大，照旧用 `at`。数是照真的手骨量的，和游戏里挂道具的办法一样；改了模型或手型要重新量，差几毫米就会穿手。
- 左右对称的（笔、粉笔、便签、传单、放大镜、三个包）换到另一只手：`at` 的 x、`turn` 的后两个数变号。
- 看的那面朝 +z。flyer 和 flyer_stack 是正面朝外给别人看，sticky_small 是字朝着自己。
- 写字时小指侧搁在纸上，笔杆跟纸面成 55° 左右。在桌上写：手指朝 (−.28, −.42, .86)，掌心朝 (−.74, −.48, −.47)。
- 三个包攥成 FIST，`turn` 按指尖垂直朝下算；指尖往前摆几度，第三个数就加几度，包才垂直。包厚 10 厘米，手要比平时垂手再离开身体 5 厘米。
- newspaper_open 挂在右手上，左手照右手镜像，两手捏在道具的 x = ±0.28；原点离手 31 厘米，`turn` 抄全一位小数，差半度就偏 3 毫米。
- palette 的拇指从孔里穿上来，板子搁在掌心和手指上，大的那头朝拇指和指尖那边伸出去，不搭小臂。
- 两个双肩包挂 `chest`，`scale` 取 身高 ÷ 1.25（kid）、身高 ÷ 1.6（teen）；外套厚的再大 5%–10%。
- 塑料袋和放大镜的透明部分是 `kind: glass` 的材质，不会画半透明的预览里会看成白的。
