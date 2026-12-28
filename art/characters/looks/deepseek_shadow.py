"""影子 DeepSeek：本人校服那一身的冷白色复制品，在海底从灯塔的光里走出来。没有尾巴，没有表情，眼睛是两块发光的方屏幕。"""
import deepseek
import shadow_deepseek


def make():
    return shadow_deepseek.turn(deepseek.make())
