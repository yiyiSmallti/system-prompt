# 接手一个角色

你在做校园 RPG《System Prompt》的人物。游戏正在做成纯 3D 大世界，二次元三渲二，人物全部在 Blender 里用代码从零做，不用外来模型。用户否掉过两次：实心发带的头发（质量太差），以及只对剪影、不像原画的人物。之后先把 Claude 一个人做到像，现在几个会话同时精修其他人，各管各的文件：`chatgpt`、`deepseek`、`deepseek_battle`、`player_female`、`player_male`、`students`。开你的那句话里写了你的 key。

目标：你的人物和原画放在一起像同一个人。合格线是 `preview/claude-1.jpg`（立绘角度对比）、`-2.jpg`（全身四面）、`-3.jpg`（头部四面）。主会话在本地收尾 Claude、把头发和毛线换成高斯细丝、做 Unity 端、最后合并分支，所以你只交 Blender 端的模型、贴图和预览。

## 开工

```bash
git fetch origin characters-kit && git merge --ff-only origin/characters-kit
export GIT_LFS_SKIP_SMUDGE=1 && bash art/characters/setup.sh        # 以后用 ~/people-env/bin/python
git lfs pull --include="art/characters/kit/sheets/**,art/characters/preview/claude-*,art/characters/kit/art/<key>/**,game/Assets/SystemPrompt/Resources/Art/Portraits/<人>*"
git config user.name lcdt && git config user.email 75829890+yiyiSmallti@users.noreply.github.com
```

`<人>` 是 `chatgpt`、`deepseek`、`player_female`、`player_male`；`students` 只取 `sheets` 和 `claude-*`。

依次读：`GUIDE.md`，整份 `LIKENESS.md`（做法、次序、坑都在里面），`REFINE.md` 开头的共同要求和你那一节（`sed -n '/^## 你的key$/,/^## /p' art/characters/REFINE.md`）。样板是 `kit/cut_claude.py`、`kit/art_claude.py`、`kit/who_claude.py`、`kit/charms_claude.py`、`kit/wear.py`。分层原画在 `kit/art/<key>/`，窗口和毛病看里面的 `windows.json`、`LAYERS.md`。

## 边界

- 只改 `REFINE.md` 你那一节点名的文件，加上 `kit/stage.py`、`kit/portraits.py` 里自己那一段、那一行。别的会话同时在改别的人物，碰公共文件会打架；公共文件有毛病就在自己文件里绕开，写进说明。
- 提交只用上面的 noreply 身份，提交说明不加署名行；只推自己的会话分支，不碰 `main` 和 `characters-kit`，不开 PR。仓库是公开的，文件和提交里不写任何个人信息。
- 额度紧：不开子代理；先用 `compare.py` 的 `width`、`fit`、`color` 数字调，数字对了再看图；全程看图 60 张左右；两到三小时交付，到点把没做完的写进说明。每做完一大步推一次（带图的推送不超过四次），会话中断也不会丢。
- 人物是高中生：胸口和母版一样平（设定图侧面胸口的起伏不照做），不做内衣和裸露的身体，裙子底下有安全裤，走跑坐下摆不翻。

## 交付

- `preview/<key>-1..4.jpg`：立绘角度、全身四面、头部四面、3/4 四面，都和原画并排，格式同 `claude-1..4.jpg`。`player_female`、`player_male` 再加一张 `preview/<key>_battle-1.jpg`：战斗服四面对照设定图。`students` 的四张是一人一格，模型和三视图并排。
- `notes/<key>.md`：做法，量出来的剩余误差（`width`、`fit`、`color` 的数字），剔除后的面数，`lint` 结果，没解决的毛病。
- `person.sheet` 走、跑、坐、举手各看一格，穿帮的修掉。
- 最后回一段话：分支名、最后一次提交、哪些地方和原画还有差距。没验证的就写没验证。
