# animals：镜原市的动物

九种带骨架和动作的小动物，全部由脚本生成：猫（四种毛色）、柴犬（赤、黑）、鸽子（灰、白）、乌鸦、麻雀、红嘴鸥、绿头鸭、锦鲤（红白、三色、黄金），彩蛋是一头 3 米长的半透明小鲸。

![几只猫在台阶上](preview/steps.jpg)
![按真实比例站在一起](preview/family.jpg)

| id | 三角面 | 宽×高×长（米） | 花色 | 三视图 | 动作条 |
|---|---|---|---|---|---|
| `cat` | 7044，项圈另 592 | 0.17×0.35×0.55 | calico、black、orange、white | [看](preview/cat.jpg) | [看](preview/cat_clips.jpg) |
| `dog` | 6886 | 0.24×0.54×0.62 | red、black | [看](preview/dog.jpg) | [看](preview/dog_clips.jpg) |
| `pigeon` | 2337 | 0.14×0.27×0.32 | grey、white | [看](preview/pigeon.jpg) | [看](preview/pigeon_clips.jpg) |
| `crow` | 2231 | 0.19×0.41×0.55 | | [看](preview/crow.jpg) | [看](preview/crow_clips.jpg) |
| `sparrow` | 2145 | 0.07×0.11×0.12 | | [看](preview/sparrow.jpg) | [看](preview/sparrow_clips.jpg) |
| `gull` | 2297 | 0.15×0.32×0.42 | | [看](preview/gull.jpg) | [看](preview/gull_clips.jpg) |
| `duck` | 2195 | 0.21×0.39×0.51 | | [看](preview/duck.jpg) | [看](preview/duck_clips.jpg) |
| `koi` | 1702 | 0.18×0.20×0.46 | kohaku、sanke、ogon | [看](preview/koi.jpg) | [看](preview/koi_clips.jpg) |
| `whale_sky` | 5988 | 2.15×1.15×2.91 | | [看](preview/whale_sky.jpg) | [看](preview/whale_sky_clips.jpg) |

另外还有：[夜里的台阶](preview/steps_night.jpg)、[夜空里的小鲸](preview/sky_night.jpg)、[俯视池塘](preview/pond_top.jpg)、[白模](preview/white.jpg)。

## 重建

```bash
python build.py                          # 九只从零重建，再出 animals.blend、全部预览、验收，约 6 分钟（4 核）
python build.py --only cat,dog --no-post # 只建其中几只
python build.py --only cat --anim --no-post   # 模型用缓存，只重做动作和导出，约 15 秒
python check.py                          # 验收，结果写进 report.json
python check.py --rebuild                # 验收，外加从零再建一遍逐文件比对
python preview.py --only cat --what sheet,clips --out /tmp/看图
```

需要 Python 3.13、`bpy==5.2.3 numpy scipy pillow` 和 Noto Sans CJK 字体。随机种子、FBX 时间戳和内部编号都固定，同一台机器重跑，FBX、贴图、json 逐字节一致（`animals.blend` 不比）。

| 脚本 | 内容 |
|---|---|
| kit.py | 有向距离场、网格化、对称布线、UV、按三维位置画毛羽、骨架和反向动力学、烘动作、导出 |
| quadruped.py | 猫和柴犬：外形、五官、权重、毛色、全部动作 |
| bird.py | 五种鸟：外形、两副翅膀、羽色、全部动作 |
| swimmer.py | 锦鲤和小鲸 |
| build.py / blend.py | 总入口 / 把九只并排放进 `animals.blend` |
| look.py / preview.py / check.py | 预览材质 / 出图 / 验收 |

## 交付文件

`game/Assets/SystemPrompt/Resources/World/animals/`

- `<id>.fbx`：一套骨架加网格，动作都在里面。`cat_far.fbx`、`dog_far.fbx`、`whale_sky_far.fbx` 是 283 面的远景模，骨架同名同位，可以直接套同一套动作。鸟和鱼是小件，没有远景模。
- `catalog.json`、`materials.json`、`tex/`（17 张，共 5.4 MB）。

`animals.blend` 里每只动物一个集合，动作名前面加了动物名（`cat_idle`），贴图是相对路径。

## 动作

30 帧/秒。循环动作的首帧和末帧相同，播放时末帧不要重复停留。位移由代码推，动作本身都在原地；走和跑的脚步按「前进速度」这一列对齐，实际速度变了就按比例调播放速度。

| 动物 | 动作（帧数，∞ 循环，1 单次） | 前进速度（米/秒） |
|---|---|---|
| cat | idle 120∞、sit 120∞、groom 72∞、sleep 90∞、walk 18∞、run 13∞、stretch 84·1、meow 42·1、pet 60∞ | walk 0.366、run 1.72 |
| dog | idle 120∞、sit 120∞、walk 22∞、run 14∞、wag 40∞、bark 36·1、sniff 80∞ | walk 0.44、run 2.58 |
| pigeon | idle 120∞、peck 72∞、walk 16∞、takeoff 26·1、fly 9∞、land 32·1 | walk 0.20 |
| crow | idle 120∞、peck 72∞、hop 15∞、takeoff 32·1、fly 14∞、land 38·1 | hop 0.525 |
| sparrow | idle 120∞、peck 64∞、hop 10∞、takeoff 20·1、fly 6∞、land 26·1 | hop 0.205 |
| gull | idle 120∞、peck 72∞、walk 18∞、takeoff 36·1、fly 20∞、land 42·1 | walk 0.216 |
| duck | swim 32∞、idle 120∞、dive 110·1 | swim 0.34 |
| koi | swim 64∞ | swim 0.571 |
| whale_sky | swim 90∞、breach 120·1 | swim 0.733 |

这些数都在 `catalog.json` 的 `clips` 和 `pace` 里。单次动作还带时刻（秒）：`takeoff.leave` 离地、`land.touch` 触地、`dive.under / up` 头入水和出水、`breach.leave / apex / splash` 出水、最高点、落水，用来触发上升位移、水花和声音。`next` 是接着播的动作，衔接处姿势相同。

## 接进游戏要知道的

- **朝向**：动物面朝 Blender −Y，进 Unity 后面朝 +Z。原点在脚底正中，根骨 `root` 在原点。FBX 里的动作名就是上面的英文名，不带前缀。
- **换花色**：`catalog.json` 的 `variants` 按材质槽顺序列出每种花色用哪几个材质，整组换掉即可，网格和骨架不变。
- **项圈**：猫的第二个网格 `Collar`，蒙皮跟脖子走，不想要就隐藏。
- **鸟有两副翅膀**：收拢的和展开的都在同一个网格里，各跟自己的骨头，起飞落地时用骨骼缩放互换。导入时要保留缩放曲线。
- **飞行高度**：`fly` 时根骨仍在地面位置，身体离根骨的高度和站着差不多。起飞从 `leave` 那一刻开始由代码抬升，落地要在 `touch` 之前降到地面。
- **鸭子**：水面是 z=0（`waterline: 0`），脚伸到水面以下 0.13 米。`dive` 是头朝下倒立觅食，尾巴留在水面上。
- **锦鲤**：原点在肚皮下面，放进水里时整条都要在水面以下，模型高 0.2 米。
- **小鲸**：`breach` 从 z=0 以下跃出，再落回 z=0 以下，把 z=0 放在水面或云面。身体材质是 `glass`，多了一个 `rim: #7FD8FF`，表示边缘按视线角度发这个颜色的光；鳍缘、嘴、喉褶和体内的星座是真的几何，材质 `M_whale_sky_glow`（`lamp`）。眼睛是单面的，要剔除背面，否则从另一侧会透出第二只眼。
- **描边**：网格是给「反壳描边」准备的，预览里就有。眼睛、胡须和小鲸不要描边。
- **剔除背面**：预览和 `Toon.shader` 的默认设置一致，所有面朝向都查过，不需要双面。
- **眨眼**：猫、狗、鸟的眼皮是单独的网格片，睁眼时藏在头里，由 `lid_L / lid_R` 两根骨头转下来；小鲸是压扁眼睛那根骨头；锦鲤不眨眼。

## 每轮最丑的三处

每轮都把渲染拼成联系表看一遍，写下最丑的三处再改。

1. **猫、狗初版**：胸毛像一圈围兜；比例太写实，不可爱；脸颊毛像獠牙、眼睛瞪着人。→ 头放大、身体变短变圆，重画五官。
2. 眼线成了黑三角；柴犬像狐狸；猫不够圆。→ 眼线贴着眼眶画，柴犬加宽脸颊和嘴筒。
3. 闭眼时像戴了护目镜；走路时腿够不着地；睡觉时尾巴绕反了方向。→ 眼皮重做，步幅按腿长算，尾巴改绕到身前。
4. 耳尖有小疙瘩；脚离地 3–15 毫米；嘴像涂了口红。→ 耳尖固定布线，脚底按接触面反算高度。
5. 耳尖被削平；半闭的眼睛显得很凶；柴犬的嘴是一条直线。→ 眼皮改成弧线，嘴角上翘。
6. 脚趾陷进地里 15–23 毫米；蹬地时打滑；肚皮被前臂拖着走。→ 脚掌改成滚动接触，肘和膝附近重算权重。
7. 睡着的猫还昂着头；三花尾根和黑柴腿上有白点；橘猫闭眼有一圈白。→ 睡姿把头放到前爪上，毛色边界重画。
8. **鸽子初版**：翅膀和身体互相穿插；啄食时脖子折进胸口；眼皮像粗眉毛。→ 收拢和展开的翅膀分开建，脖子改用三段反算。
9. 乌鸦是一团黑；麻雀像蒙着眼罩；鸽子翅斑、鸭子翼镜像闪电。→ 乌鸦改蓝黑两层色，斑纹沿羽毛排布。
10. **锦鲤、小鲸初版**：鳍缘的光线飘在鳍外；锦鲤的鳍低于原点；麻雀的黑下巴流到肚子上。→ 光线吸附到真实网格上再平滑。
11. 柴犬张嘴时嘴角露出橙色三角；胸口有个小黑勾；猫的项圈被脸颊吞掉。→ 口腔外圈直接抄嘴唇的权重，项圈半径把脸颊算进去。
12. 麻雀和白鸽的翅斑还是像闪电；乌鸦的嘴正面看不见；鸭子两翅之间有条沟。→ 斑纹改成平滑弧线，嘴加厚加高光。
13. 闭眼旁边有紫色月牙；乌鸦落地时尾巴插进地里 65 毫米；合影没有影子，动物像飘着。→ 眼窝用平滑法线，尾巴离地太近就自动抬起。
14. 按游戏的设置剔除背面后，四种鸟的翼尖都有破面和开口；锦鲤花斑的边像马赛克；小鲸头上透出另一只眼睛。→ 翼尖重排并收拢，花斑只向鳞片靠一半，鲸眼改单面。同一轮还修了拍翅到最高点的顿挫、柴犬叫时甩头过快，并把朝向检查写进验收。
