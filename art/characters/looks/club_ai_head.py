"""程一行，AI 研究部部长：深灰绿乱卷发，黑粗框方眼镜；衬衫下摆跑出来半截，领带歪着，灰背心，挂绳上一枚 U 盘，室内拖鞋。"""
from dataclasses import replace

import dress
import knit


def make():
    return dress.person("club_ai_head", "cuts_boys hands tops knit tie charms_claude trousers footwear gear", knit=dict(st=replace(knit.WEAR["club_ai_head"], badge=None, hem=94.0, main="#605E69")),
                        tuck=(("tops", "knit_vest"),))
