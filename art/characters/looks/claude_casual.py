"""Claude，周末便服：荷叶边奶白衬衫，焦橙灯芯绒背带长裙，白色系带短靴，右肩一只印花帆布包。
头发、脸、眼镜照校服版；发饰换成大一圈的花和全橙的丝带。"""
import casual_claude
import charms_claude
import closet
import splat
import stage
import weave
import who_claude
from person import Look

CLOTH = {("charms_claude", "claude_ribbon"): weave.Cloth("satin", .5e-3, .05, sheen=("#FFFFFF", .20, 10), mat="claude_ribbon"),
         "blouse": weave.Cloth("plain", .8e-3, .045)}


def make():
    w = closet.outfit(cut_claude={}, charms_claude=dict(st=charms_claude.WEAR["claude_casual"]), hands=who_claude.HANDS,
                      casual_claude=dict(st=casual_claude.Style()), footwear=casual_claude.boots())
    w.parts = [casual_claude.kept(p, [f for f in p.f if p.v[list(f)][:, 2].min() > .19]) if p.name == "leg_skin" else p for p in w.parts]      # 靴子里的脚不要：跟高了，脚掌会从鞋弓底下露出来
    casual_claude.carry(casual_claude.locks(w))
    weave.dress(w, CLOTH)
    return Look("claude_casual", w.parts, w.mats, fingers=w.joints, sex="f", style=who_claude.FACE, shape=stage.WHO["claude"].shape,
                arms=22, tuck=(("blouse", "casual_top"),), solid=("casual_frill", "casual_cuff_l", "casual_cuff_r", "footwear_laceup_lace", "casual_skirt"), strands={"claude_hair": splat.Style()})
