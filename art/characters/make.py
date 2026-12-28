"""做人物：python art/characters/make.py player_female [更多名字] [--out 目录] [--sheet 图片.jpg]

用装了 bpy 5.2、numpy、scipy、scikit-image、pillow 的 Python。默认写进游戏的 Resources/World/People/<名字>/，
高斯丝写到旁边的 Strands/<名字>/，织纹写到 Weave/；--sheet 只渲染一张多姿势检查图，不导出。
"""
import argparse
import importlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE + "/kit", HERE + "/looks"]
PEOPLE = os.path.join(HERE, "../../game/Assets/SystemPrompt/Resources/World/People")

if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("looks", nargs="+")
    a.add_argument("--out", default=PEOPLE)
    a.add_argument("--sheet")
    a = a.parse_args()
    import person
    for name in a.looks:
        r = person.assemble(importlib.import_module(name).make())
        if a.sheet:
            person.sheet(r, a.sheet, kinds=("stand", "idle", "walk1", "run1", "run3"), yaws=(0, 90, 160))
        else:
            person.export(r, os.path.abspath(f"{a.out}/{name}"))
            print(name, "写好了")
