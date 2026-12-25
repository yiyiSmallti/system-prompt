# chatgpt_dragon：ChatGPT 的脸、龙角、尖耳朵、蝠翼、尾巴、饰品

- `who_chatgpt.py`：`FACE`（`face.Style`）、`TONE`、`HANDS`（直接给 `outfit(hands=HANDS)`）。头形没改，发型按母版头皮做即可。睫毛按设定图是深紫褐，只有两头化成藕紫；要更白改 `lash`、`lash_tip`。
- `dragon.py`：`build(b, st, face=)`、`mats`。`Style`：`horns ears wings tail` 开关；`pale lilac deep line film film_low shade ink` 颜色；`ridges ridge` 角的棱；`spikes spike fins` 背脊的刺和两侧小刺；`wing` 翅膀大小；`chain` 尾巴节数。形状在 `HORN`、`TAIL`、`WING` 三张表。
- `charms_chatgpt.py`：`Style` 有 `rose earrings bracelet` 开关，`at face radius` 是玫瑰的位置、朝向、大小，`pierce` 耳洞，`wrist` 手链位置（袖口到 54.0，它在 55.3，手腕最细处）。

组装：

    w = closet.outfit(hands=who_chatgpt.HANDS, dragon=dict(build=dict(face=who_chatgpt.FACE)), charms_chatgpt={},
                      skirt=dict(st=skirt.Style(hem_r=(.212, .182), hem_y=.010, ...)), cut_chatgpt={}, blouse={}, legs={}, shoes={})
    Look("chatgpt", ..., style=who_chatgpt.FACE)

- 耳朵：`dragon.ears()` 和 `ear.build` 同接口，部件名也叫 `ear_L`、`ear_R`，材质是自己的 `dragon_ear`（肤色、背光色同脸）。人耳由 `who_chatgpt.Pointed` 关掉，用 `FACE` 组装就不会出四只耳朵。换肤色时 `dragon.Style.skin / skin_shade` 跟着改。
- 裙子：尾巴在裙摆高度（0.768 米）的背面到 y=0.178，刺从裙摆以下开始，后摆要到 0.192，就是上面那组 `hem_r`、`hem_y`；再窄会顶穿。都不用 `tuck`、`ride`。
- 飘动链：`tail` 8 节挂 Hips；`wing_l/_r` 各 2 节挂 Spine2，很硬；`earring_l/_r` 2 节、`charm_rose` 1 节挂 Head；`charm_wrist` 2 节挂 LeftHand。
- 走跑时尾巴不能只跟着骨盆：后腿会扫进来，要靠链子和腿的碰撞（半径 0.045）把它挤到一边，动作图是按这个规则模拟的。坐着用 `dragon.pose_tail(arm)`（角度在 `SIT`），否则尾巴插进地里。

三角面：角 3040、翅膀 5472、尾巴 3020、刺 580，合计 12112；耳朵 2088；饰品 4540。贴图：尾巴 2048，角、翅膀、耳朵 1024，饰品 512。

还差：尾巴贴地那个弯比设定图靠后约 5 厘米（图里从两脚之间穿过去，立体里会穿腿）；`walk2`、`run1` 尾巴根和大腿后侧还有几个点擦碰；玫瑰朝左前方，从正后方只看得到背面的银托；没做战斗服那对张开的大翅膀。
