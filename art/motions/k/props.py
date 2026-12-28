"""道具目录：东西在哪个文件夹、怎么拿。拿法（目录里的 hold）是做道具的人在手里试好的，动作这边只叫名字，不抄数。"""
import glob, json, os
from functools import lru_cache
from pathlib import Path

BONE = ("hand_study", "hand_story")      # 这两组的拿法是对着真手骨试的，别的都是在动作预览里试的，差三毫米，见 save.py 的 SLIP
SETS = os.environ.get("SP_SETS", str(Path(__file__).resolve().parents[3] / "game/Assets/SystemPrompt/Resources/World"))


@lru_cache(None)
def _all():
    out = {}
    for p in sorted(glob.glob(SETS + "/*/World/catalog.json") + glob.glob(SETS + "/*/catalog.json")):
        for k, v in json.loads(Path(p).read_text()).items(): out.setdefault(k, (Path(p).parent, v))
    return out


def find(id):
    """这件道具的 (文件夹, 目录里那一条)。"""
    if id not in _all(): raise SystemExit(f"道具目录里没有「{id}」")
    return _all()[id]


def bone(id):
    d = find(id)[0]; return d.name in BONE or d.parent.name in BONE


def hold(id):
    h = find(id)[1].get("hold")
    if not h: raise SystemExit(f"「{id}」在目录里没有写怎么拿（hold），自己用 Held 摆")
    return h
