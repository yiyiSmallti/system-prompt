# 乐器、运动、玩的和路人的手机（hand_play）

18 件拿在手里的小道具。乐器：guitar_electric、bass_electric、drumstick、mic_hand。运动：basketball、shuttle_racket、fishing_rod。玩的：glowstick、glowstick_pink、chess_knight、gamepad、knitting、megaphone、camera_dslr、balloon_dog。路人的手机：phone_case_a（猫耳奶白）、phone_case_b（深蓝）、phone_case_c（樱花粉）。

`items.py` 建模、画贴图、写拿法；`build.py` 出图集、FBX、`catalog.json`、`materials.json` 和目录图，再重新导入检查。画图集、建模、导出用的都是 quest_items 那套工具，这里没有副本。

    export SP_PROP_KIT=<quest_items 的 art 文件夹>   # 不设就找同级的 ../quest_items
    export SP_SETS=<sets 文件夹>                     # 不设就写进游戏的 Resources/World/hand_play
    python build.py                                  # 约一分钟，重跑逐字节一致；只做几件用 --only mic_hand --work <别处>

## 拿的时候
- 原点就是手握的地方，`catalog.json` 的 `hold` 照抄给 `Held(id, hand, at, turn)`，手型女生用 `fingers`、男生用 `fingers_m`。只写了右手的，换左手时 `at` 的 x、`turn` 的后两个数变号。
- 两只手的（basketball、gamepad、fishing_rod、knitting、camera_dslr）另一只手照 `other`；东西只挂在 `hand` 那只手上，另一只手跟着它走，分开了就飘。
- 吉他、贝斯挂 `chest`，原点是上胸骨的关节。左手按 1、3、5、7、12 品，右手弹弦，在胸口坐标里的位置写在 `frets`、`strum`；手腕、手指、掌心的朝向写在 `left`、`right`（男生 `left_m`、`right_m`）。换把位：左手腕加上那一品减 3 品的差。
- 钓竿的线是子物体 `A_line`，转轴在竿尖；浮漂是 `A_float`，转轴在它自己正中。竿子抬 40 度时线正好竖直，别的角度由游戏里的 `FishingLine` 转回竖直，水面高低不同就拉长缩短线、浮漂留在水面上。
- 手机的大小、原点、朝向和 gear 的 phone_player 一样，同一副拿法通用。
