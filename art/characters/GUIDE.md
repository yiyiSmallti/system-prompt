# 人物建模分工说明

《System Prompt》是一款校园 RPG，正在做成纯 3D 大世界，二次元三渲二。街上、学校里的每个人都用代码在 Blender 里从零做，不用任何外来模型。女主角已经做完并定稿，她就是标准：`preview/player_female-*.jpg`。二十多个云会话同时做其他人，每个会话一份零件，互不等待，最后由主会话组装、导进游戏。你在云端 Linux，没有 Unity。

## 开工

```bash
git fetch origin characters-kit && git merge --ff-only origin/characters-kit     # 工具包在这个分支；你自己的分支是从 main 切出来的，能快进
export GIT_LFS_SKIP_SMUDGE=1 && bash art/characters/setup.sh                       # 约两三分钟；以后用 ~/people-env/bin/python
git lfs pull --include="art/characters/preview/player_female-*"                        # 只取母版的四张预览图
git config user.name lcdt && git config user.email 75829890+yiyiSmallti@users.noreply.github.com
```

先读：本文、`README.md`、`kit/parts.py`、`kit/stage.py`、`kit/mesh.py`、`kit/body.py`、`looks/player_female.py`，看一遍 `preview/player_female-1-body.jpg` 和 `-2-head.jpg`，再看任务点名的参考图。衣服、头发、鞋的现成模块都上千行，只挑用得着的函数读，能 `import` 就 `import`，不要复制一份。

## 画风

- 明暗只有两层平涂，中间一条干净的分界，外面一圈细墨线。布纹、缝线、小褶子画在贴图里；大褶子、鼓起、垂坠做进网格，剪影要有起伏，不能是一根光管子。
- 衣服有厚度：领口、袖口、下摆、裤脚都翻边，看得见里子的地方做里子。缝合线、明线、扣子、口袋、罗纹这些细节要有，近看经得起。
- 贴图是固有色：亮面接近本色，折痕用同色系更深、偏冷偏紫的颜色画出形状利落的一片，不要灰蒙蒙的渐变，不要噪点。背光颜色写在 `Mat.shade`，偏冷偏紫，不要灰黑。
- 头发分大束、中束、细丝三层，发根收拢、发尾收尖，束与束之间有缝和影子，有天使环。
- 照着设定图做，不要自由发挥：配色、长短、位置、件数都要对得上。正面、两侧、背面都要能看，3/4 角度也要自查。
- 人物大多是高中生：身体平实，胸口和母版一样平；不做内衣，不做任何裸露的身体；裙子底下有安全裤（`skirt.py` 自带）。

## 坐标和接口

米，Z 向上，面朝 -Y，左手在 +X，脚底 z=0，T 姿。**一律在 1.62 米的母版身体上做**（`body.Body()` 的 `torso_at`、`arm_at`、`leg_at`、`neck_at` 给出皮肤表面加松量的点）；别人的身高体型由 `shape.py` 在组装时统一拉伸，`stage.show(who=...)` 预览时也会这么做，所以尺寸要按「母版穿上会是什么样」来定，再看拉伸后和设定图对不对得上。

每个模块一个文件 `kit/<名字>.py`：

```python
@dataclass(frozen=True)
class Style:            # 尺寸、颜色、开关全在这里；换个颜色、换个款式只改参数
    main: str = "#..."
def build(b=None, st=None) -> [Part]         # st 是 Style，不给用默认
def mats(texdir, st=None) -> {材质键: Mat}     # 贴图写进 texdir；材质键全局唯一，用模块名打头
```

- `Part`、`Mat` 的字段看 `kit/parts.py`。单层面片必须朝外（引擎只画正面，Blender 预览两面都画，看不出来）；两面都看得见的薄片（丝带、翅膜、裙里）做两层。硬转角留 1–3 毫米小倒角，不然墨线会断。UV 接缝处拆顶点，但拆开的两个点位置要完全一样。
- 权重：贴身的衣服不写，自动从身体搬；要锁在某几根骨头上用 `only`；硬物（发饰、眼镜、角、鞋）用 `bones={"Head": 全 1}`。每个顶点最多 4 根骨。衣服盖在另一件外面时，里外两层由组装器处理（`person.share`、`settle`、`ride`），在说明里写清楚要 `tuck`、`ride` 哪两件。
- 会飘的东西给 `springs`：`{"name","parent","points":[根到梢],"w":{第几节: 每顶点权重},"feel":{...}}`。名字以 hair bang side ahoge skirt hem bow 开头的有现成手感（`person.FEEL`），别的自己给 `feel=dict(kind="hair|skirt|coat|ribbon|tail", stiff, drag, gravity, radius, limit)`。左右对称的链用 `_l`、`_r` 结尾。静止时不能碰到身体和别的衣服。
- 头发：`hair.Style(cut=你的函数)`，写法见 `hair.py` 文件头和 `wolf_bob`；超出头部的长发自己在发型文件里写自由悬垂的发束，`hair.solid`、`paint_lock`、`pack`、`chains`、`springs` 都能单独用。脸：`face.Style`、`head.Face`、`head.Eye`，不改拓扑，所有表情自动跟着走。

## 面数和贴图

| | 三角面上限 | 贴图 |
| --- | --- | --- |
| 主要角色：长发 / 外套 / 上衣或裤子 / 角翼尾合计 / 小饰品合计 | 45k / 20k / 10k / 16k / 6k | 2048 |
| 配角和路人：头发 / 外套 / 上衣、裤子、裙子 / 鞋 / 帽子和小件每件 | 14k / 9k / 6k / 4k / 2.5k | 1024 |

飘动链：长发不超过 14 条、每条不超过 7 节；尾巴 1 条不超过 9 节；其他小件每件 1–2 条、2–3 节。

## 看效果

```python
import sys; sys.path[:0] = ["art/characters/kit", "art/characters/looks"]
import closet, lint, stage
w = closet.outfit(hands={}, legs={}, shoes={}, trousers={})        # 缓存好的现成部件，没改过的不重算
lint.report(w.parts)                                               # 漏缝、翻面、坏面、UV 越界，都要清零或说明理由
stage.show(w.parts, w.mats, "/tmp/a.jpg", who="player_male", fingers=w.joints, body=False, blend=True, w=420, h=760, center=(0,0,.86), size=1.9)
```

`who` 有 `player_female player_male claude chatgpt deepseek player_female_battle player_male_battle deepseek_battle`：第一排是模型，第二排是设定图同比例取景，第三排是叠影，轮廓要压得住。`center`、`size` 调小就是特写；`yaws=(30, 330)`、`ref=False` 看 3/4。衣服要看站、走、跑、坐、举手：

```python
import person; from person import Look
r = person.assemble(Look("t", w.parts, w.mats, fingers=w.joints, shape=stage.WHO["player_male"].shape))
person.sheet(r, "/tmp/m.jpg", kinds=("stand", "walk1", "run1", "sit", "up"), yaws=(0, 90, 180), w=300, h=540)
```

看这几样：剪影和设定图对得上、褶子像布不像塑料、墨线不断、没有漏洞和闪面、坐下和跑起来不穿不裂、两侧对称的地方对称。先对大形，再做细节，最后画贴图。

## 省着用

所有会话共用一个账号的额度。脚本一次写完整再跑；几个角度拼成一张图看一次，图宽 1600 以内；不要反复看同一张参考图；不开子代理；渲染不超过 40 次。两小时左右交付，到点还有不满意的地方就写进说明，不要无止境地磨。

## 交付

- 你的模块文件，任务里点名的那几个；别的文件一律不改。发现公共模块有毛病或缺能力，在自己文件里绕开，写进说明。
- `art/characters/preview/<任务 key>-1.jpg` 起，最多 4 张，每张 700 KB 以内：正侧背连同设定图、特写、动作。
- `art/characters/notes/<任务 key>.md`，二十行以内：有哪些函数和 `Style` 参数、怎么组装（`tuck`、`ride`、裙子鞋子要配什么参数）、各部件三角面数、还差什么。
- 注释、说明写中文，只写不看代码想不到的原因，不写「更新了、修复了」这类过程。
- 做完一次推送到你自己的分支（带图的推送不超过两次），不开 PR，不建别的分支。提交信息一句中文说清做了什么。推完用一两句话说明结果就结束。
