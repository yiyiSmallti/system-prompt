"""服装店店员：中分浅发。"""
import dress


def make():
    # line 两头钉住：LOW 外面的一段会跟着弯，脚从鞋底下掉出来；胳膊那个高度不动，手腕才接得上；裤子不减面，减了裤脚的贴图会花
    return dress.person("boutique_staff", "cuts_boys hands tops trousers footwear jewels gear",
                        line=((0, 0), (55, 55), (60, 60), (78, 81), (104, 97), (116, 113.5), (123.5, 123.5), (131, 131), (160, 160)), keep={"trousers": 1}, tags=("staff",))
