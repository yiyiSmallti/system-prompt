# battle_deepseek：DeepSeek 潜空间战斗装

- `kit/battle_deepseek.py`（`Style`、`build(b, st)`、`mats(tex, st)`、`bare(parts)`），`_tool`（布片、荷叶边、金边、蝴蝶结、金属件和贴图画笔）、`_skirt`（外裙、格裙、荷叶裙、安全裤、围裙、吊牌、腰后蝴蝶结）、`_top`（上衣、束腰、斗篷、兜帽领、领结、手套、头箍）、`_boots`（过膝袜、腿环、及膝靴）。
- `Style`：`navy lining blue cyan plaid* white* gold* gem boot* shorts` 等颜色；`skin skin_shade skin_ink` 手臂和大腿肤色；`sock` 袜口高、`puff` 泡泡袖大小；`headwear`、`hair_bow` 开关头箍和脑后蝴蝶结；`head_shell` 头发外壳，`head_off`、`bow_off` 离外壳多远。
- 材质键：`battle_deepseek_navy / white / metal / boot`（2048，metal 512）、`_shirt _skin _leg _sock`。
- 组装：
  `w = closet.outfit(battle_deepseek={}, hands={}, 头发、鳍耳、尾巴…)`，`parts = battle_deepseek.bare(w.parts)`（手套已经是整只手，光手和指甲去掉，脖子留着），
  `Look("deepseek_battle", parts, w.mats, fingers=w.joints, style=who_deepseek.FACE, shape=stage.DEEPSEEK, arms=31, cull=False)`。
- `arms=31`：裙子大，手臂不张开手会陷进裙摆。`stand`、`up` 两个静态姿势不吃这个值，交付图里手动补了 `rig.spread`。
- `cull=False`：自动剔除会把斗篷盖着的束腰金边、斗篷扣、围裙上沿当成看不见的面删掉，露出底下的布。被挡住的身体和上衣下半截在件里已经裁好。
- 不用 `tuck`、`ride`；不再配 `shirt skirt legs shoes`，都在这一件里。
- 飘动链 19 条：`skirt00–11`（同 skirt.py）、`cape_b cape_l cape_r`、`bow_neck_l/r`、`bow_head_l/r`。
- 尾巴从腰后蝴蝶结的结底下（z≈1.05 m）出来，两条垂带已经往两边让开；尾巴自己绕开后裙摆。
- 三角面共 95,008：裙 10424、荷叶裙 8640、围裙 3612、腰后蝴蝶结 1916、吊牌 2440、腰间金饰 2380、束腰 1728、斗篷 5492、兜帽 4900、金边背带 8440、泡泡袖 3120、荷叶边 9240、胸前和斗篷金饰 2164、头箍 4752、上衣领子 3956、手臂 1040、手套 5540、靴 11672、腿袜 3552。
- `lint` 全部通过。站、走、跑、坐、举手看过；坐姿裙子在预览里按大腿碰撞抬起，引擎里由飘动链做。
- 还差：头发、脸、鳍耳借别的模块看效果，发型再改要核对 `bow_off`；母版的腿比设定图粗，靴筒和袜子也宽一圈；举手时斗篷一侧整片翻起，能看见里子；面数偏多，要省先减荷叶边的 `cols`。
