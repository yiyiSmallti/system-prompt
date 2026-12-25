# claude_charms
`kit/who_claude.py`：`FACE`（`face.Style`）、`TONE`（`hands.Tone`）；`build`、`mats` 出腿和及膝袜，用 `closet.outfit(who_claude=dict(st=legs.Style(sock=…)))` 代替 `legs`（`legs` 的皮肤在膝盖上没有分段，短袜一弯腿会拉成一片膜）。眼睛比女主角窄、眼尾略高，橙琥珀虹膜，睫毛多一根尖，嘴角平。
`kit/charms_claude.py`：
- `build(st=WEAR[id])`、`mats(texdir, st=WEAR[id])`。`st` 是 `Style` 出一整套，是 `Glasses` 只出眼镜；单独要用 `glasses(Glasses(...))`、`flower(st)`、`earrings(st)`、`bracelet(st)`。
- `Style`：各处颜色；`flower_at`、`flower_r`、`face_to` 花的位置、大小、朝向；`room` 头发比 `ROOM` 那张表蓬出几厘米，花和丝带整体往外让；`wrist` 手链位置；`with_flower / with_earrings / with_bracelet`；`glasses`（给 `None` 就不戴）。
- `Glasses`：`at`、`half`、`square`（2 圆、4–5 方）、`wire` 框粗、`plastic` 板材框、`top` / `bottom` 上下半圈粗细（给 0 就是半框）、`lens` + `clear` 镜片颜色深浅、`glare` 反光、`push` 推到头顶、`face` 戴在谁脸上。镜片前后位置按 `face` 的脸颊、鼻梁和各表情的睫毛自动算，**配角换了脸要把他的 `face.Style` 传进来**：`replace(WEAR[id], face=FACES[id])`。
- `WEAR`：claude、teacher_homeroom（细黑方框）、club_ai_head（黑粗框）、record_owner（茶色圆墨镜）、landlord（推在头顶）。
材质：`charms_claude`、`charms_claude_gold`、`glasses`（金属框 metal，板材框 leather）、`glasses_lens`（透明，flat）。
组装：
- `closet.outfit(charms_claude=dict(st=charms_claude.WEAR["claude"]), hands=dict(mats=dict(tone=who_claude.TONE)), ...)`，`Look(style=who_claude.FACE, ...)`。不需要 `tuck`、`ride`。
- 设定图的袖口在手腕上面，衬衫要 `shirt.Style(cuff_end=52.5)`，手链才露得出来；用默认的 56.6 手链会藏在袖口里。
- 飘动链 4 条：`ribbon_a`、`ribbon_b` 各 3 节，`tassel_l`、`tassel_r` 各 2 节，手感写在 `FEEL`。
三角面：眼镜 1038 + 镜片 144，花 1386，丝带 1504，耳环 860，手链 976，合计 5908。配角的眼镜连镜片：板材框 1856，record_owner 1182。
核对过：`lint` 全清；19 个表情里镜片离睫毛最近 2.9 毫米（Wide），离皮肤最近 1.3 毫米（Pout）；镜腿不进皮肤和耳朵；流苏离领子 9 毫米。
还差：
- 花别在辫子起头的地方，靠前的几瓣有意压进辫子一点，头发改了蓬度就调 `room`。
- 设定图里正、侧、背三面都画成整朵朝外的花，立体上做不到，取了朝前 42 度，正面看是侧着的半朵多，背面看到花背。
- landlord 的眼镜按母版头发的头顶放的，短烫发做好以后调 `push`（往前、高、仰角）。
- 侧面刘海和鬓发会盖住眼镜和耳环多少，由发型决定。
