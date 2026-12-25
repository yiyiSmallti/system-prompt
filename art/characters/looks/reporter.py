"""闻风，新闻部：亚麻棕高马尾，耳朵上夹圆珠笔；校服外面卡其多口袋背心，左臂红袖标，胸前挂小相机，灰跑鞋。"""
import dress
import shirt


def make():
    return dress.person("reporter", "cuts_girl hands shirt tops skirt footwear gear", shirt=dict(st=shirt.Style(shoulder=1.2)), tuck=(("shirt", "tops", 1.05),),
                        line=((66, 59.8), (104, 97.8), (124, 124), (130, 130)))                    # 背心、裙子比母版低六厘米
