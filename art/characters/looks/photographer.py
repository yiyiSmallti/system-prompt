"""照相馆老板。"""
import dress


def make():
    # line 两头钉住：LOW 外面的一段会跟着弯，脚从鞋底下掉出来，袖子和手对不上；裤子不减面，减了裤脚的贴图会花
    return dress.person("photographer", "cuts_man hands tops trousers footwear gear",
                        line=(*dress.LOW, (131, 131), (160, 160)), keep={"trousers": 1}, tags=("staff",))
