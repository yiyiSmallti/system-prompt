# boy_head：男主角的头发、脸、手、脖子

- `kit/cut_boy.py`：`boy(sh)` 发型，`STYLE` 交给 `hair`，`SHELL_BOY` 是照男主角设定图量的外壳；`tuck_in(sh, locks)` 把从上层戳出一点头的发尖压回去，别的短发也能用。颜色、天使环、底帽改 `hair.Style` 的老参数；`volume` 对它不起作用，要更蓬就改表。
- `kit/who_player_male.py`：`FACE`（脸）、`TONE`、`HAND`、`NECK`，`HANDS` 是拼好的手和脖子的参数。

```python
w = closet.outfit(hair=dict(st=cut_boy.STYLE), hands=who_player_male.HANDS, shirt=dict(st=shirt.Style(with_bow=False)), cardigan={}, ...)
Look("player_male", w.parts, w.mats, fingers=w.joints, style=who_player_male.FACE, shape=shape.SHAPES["boy"], arms=19, tuck=(("shirt", "cardigan", 1.05),))
```
头发、脸不需要 tuck、ride；配女主角的裙子试过站、跑、坐，头发和领子、开衫不碰。
- 三角面：头发 37582 + 底帽 1000 + 呆毛 216 + 飞丝 1392，手 5540 + 指甲 640，脖子 1152。贴图 2048 两张（hair、skin_body），脸照旧。
- 飘动链五条：后脑 `hair_0..3`、呆毛 `ahoge_big`。鬓角短，归在刘海层里跟着头走，所以没有 side 链。
- 体检：头发、手、脖子、耳朵清零。脸上剩的几条“没焊上”是闭着的唇缝、唇线和睫毛、眉毛的窄边，本来就是分开的，母版的脸报同样几条。
- 19 个表情逐个看过，没有破面、漏眼白、睫毛穿出来的。

和设定图对不齐、不在这份零件里的：
- 设定图的头整个比身体中轴靠前约 4 厘米，侧面叠影要把 `Who.axis` 从 (213, 202) 挪到 (191.8, 223.2) 才对得上，预览就是这样取景的。
- 耳朵的位置在 `ear.py` 里定死，比设定图低约 1.5 厘米、靠前约 1.5 厘米，正侧面耳朵因此露得比设定图完整。
- 男生体型的领口比设定图低约 2 厘米，后颈多露一截；发尾已经放长 1 厘米左右，再长就是中长发了。要对齐得改 `shape.py` 里 boy 的脖子长度（现在 1.02）。
- 正侧面看，眼睛有一半被眼尾那束刘海挡住（设定图是全露的）；让开它，正面就盖不住外眼角。
