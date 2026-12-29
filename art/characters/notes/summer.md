# summer：九身夏季校服

`looks/{player_female,player_male,claude,chatgpt,deepseek,crowd_girl_a,crowd_girl_b,crowd_boy_a,crowd_boy_b}_summer.py`。短袖衬衫都是 `kit/blouse.py` 的 `sleeve="short"`，头发、脸、裙子、鞋沿用春秋那身。
路人女生丙和轻音部、天文部、新闻部这些有名字的社员没有另做：女生丙本来就是短袖，社员各有自己的外套。

- `kit/tied_deepseek.py`：DeepSeek 系在腰上的鲸鱼连帽衫。先量裙子的外形再往外铺，权重用 `ride` 跟裙子走；后摆中间留口给尾巴。换裙子时把新的 `skirt.Style` 传进去就行。
- DeepSeek 不戴帽子的头发是 `casual_deepseek.Style("hair_down")`。
- `who_deepseek` 可以传 `(衬衫, 腿和袜子)` 换掉默认那套。
- 女主角没有开衫的下摆盖着，裙子比春秋那身长三厘米（设定图没这么长）。

游戏里什么时候穿：`Scripts/World/Outfits.cs`。五月过渡期学生陆续换，伙伴一日就换；主角看日子穿，也能在家里的衣柜前指定。

## 合身（全部人物）

- `kit/slim.py`：每件上衣、裤子都按离身体的远近往里收，里层 `base`、外层 `over`、裤子 `legs` 各有各的空当。本来就要宽的写进 `slim.LOOSE`（DeepSeek 的周末连帽衫）；她的战斗服不收。
- `kit/shirt.py` 的 `PAD`（垫肩留几成）和 `CALM`（折痕留几成）管所有衬衫、短袖和 T 恤。
- 夏季的 DeepSeek 体型单给（`looks/deepseek_summer.py` 的 `THIN`）：春秋那身的体型是配大外套的。
- `deepseek_battle` 没有重新导出：工程里那份的脸比工具包画得细。DeepSeek 三身的大腿碰撞体要在 json 里改回 0.081。
- 没解决的：`crowd_staff_m` 跑起来膝盖会从长围裙里顶出一小点。
