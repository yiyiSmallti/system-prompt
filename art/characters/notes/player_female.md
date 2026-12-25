# player_female：女主角（校服、战斗服）

- 组装：`person.assemble(player_female.make())`、`person.assemble(player_female_battle.make())`，不用另给参数。对照图 `preview/player_female-1..4.jpg`、`preview/player_female_battle-1.jpg`。
- 头发：`kit/art_player_female.py` 把 `kit/art/player_female/` 的几张画拆成层（刘海、鬓角、侧面、后翘的大尖、背面），`kit/cut_player_female.py` 把每一层贴到离开头皮的壳上再照画剪边：`up_* low_* back_*` 是外层，`lock_*` 垂到胸前，`temple_*` 贴脸，头顶一整张盖住各片上沿；`swept_*` 只当底层，后颈那截罩在衬衫领子外面。战斗服用 `Style(collar=True)`，后面和两边收进高领。飘动链 11 条，贴图 4096×2048。
- 脸：`kit/who_player_female.py`，照立绘 `fit` 的，`IRIS` 灰褐、`AWAKE` 战斗服的青绿。发夹、徽章在 `kit/wear_player_female.py`，两个套着的方框。站姿在 `kit/stage.py`（`GIRL_ARMS`、`GIRL_BATTLE_ARMS`）。
- `cardigan.Style` 只加了字段：`sleeve wrist slide heap pile near fade back tilt tone melt knit puff`，默认值都等于没加。默认款新旧各做一遍，点、法线、UV、骨头权重逐位相同，贴图有 1 个像素差 1 级。
- 男主角的开衫要留意：默认的 `fade` 在肩头有 3 个面回 T 姿时折翻，侧面看是一块黑，给 `fade=(7, 10, 8, 11, 3.5, 5)` 就没有了；默认值没动。
- 战斗服：`battle_player_coat.Style.cuff`、`battle_player_inner.Style.edge` 是新加的参数。`battle_player_inner.py` 里原来少传了 `st`，男女两身战斗服都做不出来，已修，男款也重做过一遍（只看了能做出来，没看图）。

## 剩余误差

- `width` 校服正面（不算头发，左 / 右，厘米，正的是模型更宽）：肩到腰 0–0.3，袖口上面 +1.3 / +1.5，袖口 -0.4，腿 +0.3–1.1，指尖短 1–2。侧面差得多：躯干和大腿比设定图靠后 1–2，腰和下摆的前沿少 3–6（画里远侧的衣襟往前敞着）。
- `width` 战斗服正面：多数在 ±1.5 内，腰（z 100）+2.4 / +2.2，小腿 +1.5 / +2.1。
- `fit`（立绘角度，厘米）：瞳孔 0.21、0.30，鼻子 0.21，嘴 0.08 以内，下巴 0.23。
- 颜色中位数（画 / 模型）：头发正面 #3B3A40 / #3B3940，亮部 #595761 / #5E5D66，后颈 #403F47 / #38363D；开衫 #515056 / #504F57；裙子 #3B3E50 / #3C3F51；领结 #9ABDF8 / #9ABDF4；风衣 #323236 / #36353B。
- 剔除后三角面：校服 75744（脸 12944、头发 21678、身体 41122），战斗服 84212（身体 49590）。
- `lint`：头发 `player_hair_side` 39 对（战斗服 60）、`player_hair_back` 战斗服 1 对，是几片头发的边挨得近，不是裂缝；其余是原来就有的：衬衫 4、乐福鞋 82、风衣 45、皮带 40、靴子 596 等。衬衫收进开衫后各动作还剩 593 处戳点，走、跑、坐、举手的图里看不出来。

## 没解决的

- 公用文件：`person.trim` 剪面时没跟着剪 `drawn`，脖子画了死影子的人组装会报错，我用 `WHO.mended` 绕开；`rig.pose` 没有手臂前后摆的角度，设定图侧面的手往后摆约 15 度，做不出来。
- 侧面看，开衫前襟只收到贴着衬衫，露出的衬衫和裙子约是画里的一半。飘在外面的细丝大多剪掉了，也没做立绘的蓝紫轮廓光；耳朵前后的剪边有些碎。眼睛照立绘，比设定图圆而睁；立绘的低马尾没做，头发照设定图。
- 风衣侧面没有画里那片往前飘的远侧下摆；后开衩从正面看是一道空的，画里是连着的绿里子；靴底比画里厚。
- 没验证：进 Unity 的效果、飘动链真正跑起来的样子、战斗服头发换完以后的表情。
