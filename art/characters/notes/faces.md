# faces：配角和路人的脸

`kit/faces.py`，54 个人，18 个底子（少女 3、少年 3、成年女 2、成年男 4、中年女 1、老人 3、小孩 2），每人在底子上再改眼、眉、鼻、嘴、脸型。

- `FACES[id]`：脸，`face.Style` 的子类；`WEAR` 是同一张表。`TONES[id]`：手和脖子的肤色（`hands.Tone`）。
- `bearded(id)`：脸加上 `beard.py` 的胡子，guard、record_owner、photographer、river_grandpa 用它。
- `marks(id, expr=None)`：单独取出皱纹、胡茬、痣、黑眼圈、雀斑、面粉、小虎牙，只供查看；没有的人是空表。
- `mold(id, 底子, 改动…)`：做新脸，参数见函数说明。`Style` 多出的字段：`marks`、`nose3`（鼻翼宽、鼻尖低、前伸、驼峰）、`ear`、`jowl`、`sag`、`square`、`short`、`lipw`、`fang`、`beard`。

## 组装

```python
import faces, cast
w = closet.outfit(hands=dict(mats=dict(tone=faces.TONES[id])), ...)
Look(id, w.parts, w.mats, style=faces.bearded(id), shape=cast.SHAPE[id], sex=cast.sex(id), ...)
```

- 记号已经是脸的一件（部件 `face_marks`，材质 `face_marks`，透明、平涂），形态键自动带上，**不要再把 `marks(id)` 加进 parts**，加了会叠两层、而且不跟表情走。小虎牙是 `face_fang`，材质借 `face_teeth`。
- 导入本模块会给 `face.build`、`face.mats` 套一层，只对这里的脸起作用；母版和主角的脸不变。不需要 `tuck`、`ride`。
- 所有表情都能走。皱纹画在贴图上，跟着皮肤拉伸，但不会因为笑而变深。
- 小眼睛的人睁大、笑眼、生气的幅度按眼睛大小收小了，不然会吓人。

## 面数和贴图

不带胡子每张脸 12.0k–14.0k 三角面，其中记号 0–2.0k（胡茬最多），其余和母版同一套布线。记号贴图按实际占地裁，64–1024；脸皮贴图沿用 `face.mats` 的默认 2048，路人想省就传 `size=1024`。

## 体检

`lint` 只剩「边缘点靠得很近却没焊上」一种：都在闭着的嘴缝、眼睑边和唇线、睫毛、双眼皮这些本来就分开的薄条上，母版的脸同样报。胡茬、黑眼圈的记号有七个人也报几对，同样是跨着嘴缝或眼睑的两边，不是漏缝；band_vocal 的小虎牙是两端收尖的薄片。

## 还差什么

- 和设定图比：老人的脸颊没有图里那么瘦削，皱纹也少几道；成年男人眼睛偏柔。都能用 `hollow`、`marks`、`eye` 接着调。
- 头顶和颧骨以上没有改（头发按那几圈找头皮），所以胖瘦主要在下半张脸；guard、ramen_uncle 的脖子粗细要在 `cast.py` 里加。
- 小虎牙张嘴（A、Grin）时清楚，闭着嘴时只露一小点，近看才看得见。
- 预览里 crowd_staff_f 借用了 clerk_day 的头发；眼镜、墨镜还没戴。
