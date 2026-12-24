# 字体

三款手写风字体，都是 SIL Open Font License 1.1（见 OFL.txt），这里只留了贴图用到的字，并改了名：

| 文件 | 原字体 | 用在哪 |
| --- | --- | --- |
| HomeRoomsPop.ttf | ZCOOL KuaiLe（站酷快乐体） | 招牌、广告标题 |
| HomeRoomsPen.ttf | Long Cang（龙藏体） | 便利贴、手写字 |
| HomeRoomsBrush.ttf | Ma Shan Zheng（马善政楷体） | 门帘、毛笔字 |

其余文字用系统里的 Noto Sans CJK / Noto Serif CJK（同样是 OFL）。
要加新字：从原字体重新取子集。字不在字体里时，paint.py 会自动改用 Noto，不会出现空框。
