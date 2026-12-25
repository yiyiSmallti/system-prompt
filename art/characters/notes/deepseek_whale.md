# 鲸鱼连帽衫和鲸尾（kit/whale.py）
- `build(b, st)` / `mats(texdir, st)`。部件和材质：`whale_hoodie`（衣身、袖子、拉链、下摆尾鳍和带扣，材质同名）、`whale_collar`（帽领、抽绳、大臂鳍）和 `whale_hood`（戴着的帽子）共用材质 `whale_hood`、`whale_tail`（材质同名）。
- `Style` 主要参数：`wear=("hoodie", "hood", "tail")` 选要哪几件；`hood="up"/"down"`；`whale=False` 去掉鳍、眼睛、骨头坠子、带扣；`vent` 后摆给尾巴开的衩；`strings` 抽绳；`hem cuff over` 尺寸（厘米）；`main light deep line inside lining fin* white grey eye shade ink` 颜色；`tail=Tail(...)`。
- `Tail`：`form="drop"` 日常，`"trail"` 战斗服的大尾巴；`girth span chord` 粗细、尾叶宽、前后长；`galaxy` 给渐变色就撒星点。现成的 `whale.BATTLE_TAIL` 只出战斗服尾巴。

```python
closet.outfit(whale={}, cut_deepseek=dict(st=cut_deepseek.HOODED), charms_deepseek=dict(st=replace(charms_deepseek.HOODED, out=2.0)), ...)
Look(..., arms=25, ride=(("whale_hoodie", "skirt", 1.03, .93),), tuck=(("shirt", "whale_hoodie", 1.05),))
# 普通连帽衫：whale=dict(st=whale.Style(wear=("hoodie",), hood="down", whale=False, vent=False, main=..., light=..., deep=..., line=..., inside=..., shade=...))
# 战斗服尾巴：whale=dict(st=whale.BATTLE_TAIL)，不用 ride、tuck
```
- 衣身宽，按手臂张开 25 度设计，`arms=25` 不能省，不然袖子陷进衣身。尾巴从裙子外面、后摆开衩里出来，裙子后面在 z=.78 处不能超过 y=.165。帽子整件跟头走，帽领跟胸口走，中间空着约 2 厘米，左右转 45 度、低头 18 度不碰（抬头没有试）。
- 飘动链：`tail` 8 节（挂 Hips），`tailfin_l/r` 各 1 节（挂 `tail_7`，父骨名用 `BoneName`，因为 `shape.Fit` 不认挂在飘动骨上的链），`cord_l/r` 各 2 节。
- 面数：衣身 14.2k、帽领抽绳臂鳍 4.2k（合计 18.4k，外套上限 20k）；帽子 6.6k、尾巴 3.2k。`lint` 全部通过。

还差：
- 组装器报衬衫收进衣身后 17 个动作里还有 638 个点次在外衣外（每个动作十几到一百多个点，`guard` 最多），检查图的六个动作里看不出来，`guard` 没有单独出图。
- 战斗服的尾叶侧面是斜着垂的，设定图更平、往前后摊得更开；尾巴根部和蓬蓬裙的后片有一点重叠，从背后看尾巴压在外面。
- 尾巴在动作图里不模拟，跑步时尾叶会贴到后面那只鞋、坐下时伸到椅面以下，要靠引擎里的碰撞和坐姿处理。
- `cut_deepseek.HOODED` 的 `hair_wisp` 有一根翘出帽子后下沿（约 x=.025 y=.19 z=1.395），肩头也有两三处发梢贴着帽领冒出一点，要在发型那边收。
- 侧面看尾巴比设定图靠后 3–5 厘米：设定图里它从裙子里面出来，背面图又搭在裙子外面，这里按背面图做。
