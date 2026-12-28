# 剧情里递到手里的东西和四块投影屏（hand_story）

| 名字 | 是什么 | 宽 × 高 × 深（厘米） | 面数 |
| --- | --- | --- | --- |
| slip_paper | 手写的单子 | 10 × 15 × 1.7 | 724 |
| rice_seedlings | 一小把秧苗 | 9.4 × 22.1 × 12.2 | 2928 |
| bread_loaf | 老酵母圆面包 | 19.8 × 10.6 × 19.8 | 990 |
| pot_clay | 小砂锅 | 25.3 × 11 × 20.5 | 2916 |
| news_packet | 报纸包的盐 | 9 × 9 × 2.5 | 1360 |
| hoe_small | 小锄头 | 11 × 38.8 × 13.6 | 1554 |
| screwdriver | 修表的小螺丝刀 | 1 × 10.5 × 1 | 856 |
| rice_bag | 一袋米 | 12.5 × 17.3 × 6.8 | 2766 |
| rice_bite | 一口白饭 | 3 × 2.4 × 2.6 | 692 |
| holo_list | 光屏：放学检查清单 | 24 × 32 | 2 |
| holo_file | 光屏：评测日程文件 | 24 × 32 | 2 |
| holo_contact | 光屏：联络方式 | 24 × 32 | 2 |
| holo_record | 光屏：转学档案 | 24 × 32 | 2 |

`items.py` 建模，每件的贴图就画在它旁边；`screens.py` 画四块屏；`build.py` 出图集、FBX、`catalog.json`、`materials.json` 和预览，再重新导入验收。工具全用 quest_items 的 `kit.py`、`paint.py`、`parts.py`、`raster.py`、`finish.py`，这里没有副本。

    export SP_PROP_KIT=<quest_items 的 art 文件夹>   # 不设就找同级的 ../quest_items
    export SP_SETS=<sets 文件夹>                     # 不设就写进游戏的 Resources/World/hand_story
    python build.py                                  # 约 20 秒；只试几件用 --only pot_clay,holo_list --out <别处>

## 拿的时候
- 原点就是手握的地方，别挪。`catalog.json` 的 `hold` 照抄给 `Held(id, hand, at, turn)`，手型写 `Grip(*fingers)`。男学生的手大一号，用 `at_boy` 换掉 `at`，角度不变。改了模型要重新试，差几毫米就会穿手。
- `palm` 是平放在摊开的手掌上：砂锅、面包、米袋立正，别的躺平。写法和 `hold` 一样，手型用递东西那个动作（Give）的。
- 面包、砂锅、米袋托着拿：前两件的原点在底面中心，米袋的在底面往上 1.2 厘米。单子和秧苗捏着，单子正面朝自己。锄头攥着，头朝前。螺丝刀像拿笔那样，拇指、食指、中指捏着木柄中段，刀头朝前朝下。
- 往手腕那边挪面包和砂锅，宽袖口会戳进锅里。
- 一口白饭的原点在饭团正中。`hold` 是夹在筷子尖上，只配动作里缩到 0.66 倍的那双 `cook_chopsticks`：筷子挪了，饭团的 `at` 是筷子的 `at` 加上筷子坐标里的 (0, 0.127, 0)，`turn` 是筷子的 `turn` 第三个数加 90。`other` 是左手拇指食指捏着（战斗里吃一口）。

## 光屏
- 四页一样大，都是一片四边形，正面朝 +z，原点在正中，0.24 × 0.32 米。动作里四页用同一组位置（左手，`at` 0.026, 0.111, 0.151，`turn` 24, -50, -91），换页时屏不跳；目录里 holo_list、holo_file 的 `hold` 还是早先占位的数，别照抄。材质要写 `alpha: 1`，不写游戏当 .3，字就看不清。
- 字只用 `NotoSansSC` 里有的，缺字会直接停下报出来。四条边上一定全透明，贴图是平铺的，边上有东西会从对面渗过来。
- 米袋的塑料膜也是 `kind: glass`，不会画半透明的预览里会看成白的。
