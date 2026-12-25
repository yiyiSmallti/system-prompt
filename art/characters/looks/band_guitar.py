"""罗叙：衬衫敞着领口、袖子卷到手肘，领带松松垮垮，手绳和拨片项链。"""
from dataclasses import replace

import dress
import tie


def make():
    return dress.person("band_guitar", "cuts_boys hands tops tie jewels trousers footwear", tie=dict(st=replace(tie.WEAR["band_guitar"], tip=98.0)))
