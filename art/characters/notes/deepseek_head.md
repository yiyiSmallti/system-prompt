# deepseek_head：DeepSeek 的头发、脸、鳍耳
- `kit/cut_deepseek.py`：`build(b, st) -> [hair_cap, hair, hair_ahoge, hair_wisp]`，`mats(texdir, st)`，材质键 `hair_deepseek`（2048）。现成的三套 `LOOSE`（不戴帽子）、`HOODED`（戴帽子）、`BATTLE`（不戴帽子，颜色更亮，对战斗服那张图）。
  `Style`：`hooded` 头顶后脑勺收薄；`tuft=(x, d, z)` 呆毛的根，单位厘米、下巴尖 z=0、d 朝前，不给就用 `TUFT`；`tuft_size`；`front` 胸前两缕再往前推几厘米；`ramp` 高度到本色的渐变；`gloss line shade bang_tip ink`；`chains` 背后几条链。
- `kit/who_deepseek.py`：`FACE`（`face.Style`）、`TONE`（`hands.Tone`）。
- `kit/charms_deepseek.py`：`build -> [fin_ears, fin_frills, fin_bows, fin_ribbons]`，材质键 `charms_deepseek`（1024）。`HOODED` 整套往外挪 1.3 厘米；`out`、`up` 微调位置，`has_bow`、`has_ribbon` 可关，颜色都是参数。

组装：
```python
w = closet.outfit(cut_deepseek=dict(st=cut_deepseek.HOODED), charms_deepseek=dict(st=charms_deepseek.HOODED), hands=dict(mats=dict(tone=who_deepseek.TONE)), ...)
Look("deepseek", w.parts, w.mats, fingers=w.joints, style=who_deepseek.FACE, shape=stage.DEEPSEEK, ...)
```
- 不要再放 `hair={}` 和 `ear={}`。脸自带的人耳朵关不掉，由鬓角和 `ear_l/r` 两束头发盖住，正面、侧面、仰视都看不到。
- 不用 `tuck`、`ride`。袜子、裤子露皮肤时肤色传 `FACE.skin`、`FACE.skin_shade`。
- 帽子要留的空间（头的厘米，下巴尖 z=0）：头顶到 z 22.9；z 12 处半宽 10、前 11.5、后 14；z 0 处半宽 12、后 16.5；帽子下沿以下往外散，z -20 处半宽 22、后 23。蝴蝶结中心 (12.6, -3.3, 12.0)，鳍耳从 (10.6, -3.6) 往外、往后，要从帽檐外面或侧缝伸出来。呆毛根 (2.7, 1.5, 25.3)，要在帽顶下面一点点。
飘动链 15 条：背后 `hair_0..7` 各 6 节（戴帽子时帽子里那截跟头），胸前 `side_l/r` 3 节，`ahoge_big` 3 节，`ear_l/r`、`ribbon_l/r` 各 3 节。三角面：头发 43.4k–43.5k（底帽、呆毛、飞丝都算上），小件 5.2k（鳍 952、白边 1176、蝴蝶结 2320、丝带 720）。`lint.report` 全清。

还差：
- 帽子、战斗服还没和头发一起试过；领子厚的衣服肩后可能擦到最里层，先调 `front`，再看背后。
- 背后正中靠近发尾有一道窄缝，会透出裙子；发尾的卷比设定图细碎一些，图里是几大片缎带一样的卷。
- 飘动没有在引擎里实跑，预览 4 里跑步、摆头的头发是把链上每节手动转几度摆出来的，只说明一束不会被撕开。
- 装配器给非母版体型重算法线，头发会丢掉柔化过的明暗。`Strands` 自己把法线补了回去，公共模块修好以后这一段可以删。
预览：1 不戴帽子（`BATTLE` 配色）和战斗服设定图叠影，2 `HOODED` 和校服设定图叠影，3 表情和近景（`LOOSE`），4 动作。
