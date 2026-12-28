"""魏叔，门卫：花白短发、八字胡，深蓝大檐帽；灰蓝保安短夹克配肩章，白衬衫深蓝领带，右胯挂一串黄铜钥匙。"""
import dress


def make():
    return dress.person("guard", "cuts_man hands tops tailored tie trousers footwear headwear gear", drop=("tie_loop",), cut=dict(tops=13), crop=dict(tie=126.5, tie_back=126.5), keep={"tailored": 1}, tags=("staff",),
                        tuck=(("tops", "tailored"),))
