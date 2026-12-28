"""衣柜：部件按源码和参数做缓存，同一件衣服换个人穿、换个发型重做，都不用再算一遍。

    w = outfit(hair={}, skirt=dict(st=skirt.Style(main="#333")))   # 部件名 -> 传给它的参数
    w.parts, w.mats, w.joints

参数里的 st（或 style）同时给 build 和 mats；只给其中一个的写成 build=dict(...)、mats=dict(...)。
缓存在 art/characters/.cache（不入库），部件自己、它引用的 kit 模块和画、参数里带的函数（发型的 cut）改过就重算。
"""
import glob
import hashlib
import importlib
import inspect
import os
import pickle
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, is_dataclass

KIT = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get("SP_KIT_CACHE") or os.path.join(os.path.dirname(KIT), ".cache")
AT_ONCE = 3


@dataclass
class Worn:
    parts: list
    mats: dict
    joints: dict = None


def _sources(name, seen=None):
    """这个模块和它引用到的 kit 模块。"""
    seen = {} if seen is None else seen
    path = f"{KIT}/{name}.py"
    if name in seen or name == "splat" or not os.path.exists(path):                  # 细丝是出图时才长的，部件不靠它
        return seen
    text = seen[name] = open(path, encoding="utf-8").read()
    for a, b in re.findall(r"^\s*(?:import\s+([\w, ]+)|from\s+(\w+)\s+import)", text, re.M):
        for m in (re.sub(r"\s+as\s+\w+", "", a).split(",") if a else [b]):
            _sources(m.strip(), seen)
    return seen


def _pictures(name):
    """模块用到的画：locks 用 sheets/ 里的发束表，art_某某 用 art/某某/ 里的原画。"""
    at = "sheets" if name == "locks" else "art/" + name[4:] if name.startswith("art_") else None
    return sorted(glob.glob(f"{KIT}/{at}/**/*.png", recursive=True)) if at else []


def _homes(x):
    """参数里带着的函数（如发型的 cut）写在哪些模块里。"""
    if callable(x) and not isinstance(x, type):
        return {x.__module__}
    if is_dataclass(x) and not isinstance(x, type):
        x = [type(x), *vars(x).values()]
    elif isinstance(x, dict):
        x = x.values()
    elif isinstance(x, type):
        return {x.__module__}
    elif not isinstance(x, (list, tuple)):
        return set()
    return set().union(*map(_homes, x))


def _folder(name, spec):
    h, src = hashlib.md5(), _sources(name)
    for m in sorted(_homes(spec)):
        _sources(m, src)
    for k, text in sorted(src.items()):
        h.update(k.encode() + text.encode())
        for f in _pictures(k):
            h.update(open(f, "rb").read())
    h.update(re.sub(r" at 0x[0-9a-f]+", "", repr(sorted(spec.items(), key=lambda q: q[0]))).encode())      # 函数的内存地址每次都变
    return f"{CACHE}/{name}_{h.hexdigest()[:14]}"


def _given(fn, spec, own):
    names = inspect.signature(fn).parameters
    out = dict(spec.get(own) or {})
    st = spec.get("st")
    if st is not None:
        out["st" if "st" in names else "style"] = st
    return out


def _sew(name, spec, folder):
    m = importlib.import_module(name)
    tmp = f"{folder}.{os.getpid()}"
    os.makedirs(tmp + "/tex")
    parts = m.build(**_given(m.build, spec, "build"))
    mats = m.mats(tmp + "/tex", **_given(m.mats, spec, "mats"))
    for q in mats.values():
        if q.image:
            q.image = "tex/" + os.path.relpath(q.image, tmp + "/tex")
    joints = m.joints(**(spec.get("joints") or {})) if hasattr(m, "joints") else None
    with open(tmp + "/worn.pkl", "wb") as f:
        pickle.dump((parts, mats, joints), f)
    if os.path.exists(folder):
        shutil.rmtree(tmp)
    else:
        os.rename(tmp, folder)


def outfit(**specs):
    """把一身部件凑齐。没做过的同时开几个进程做。"""
    jobs = {k: _folder(k, s) for k, s in specs.items()}
    todo = [k for k, f in jobs.items() if not os.path.exists(f + "/worn.pkl")]
    os.makedirs(CACHE, exist_ok=True)
    while todo:
        now, todo = todo[:AT_ONCE], todo[AT_ONCE:]
        run = []
        for k in now:
            p = subprocess.Popen([sys.executable, os.path.abspath(__file__)], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, cwd=KIT)
            pickle.dump((k, specs[k], jobs[k]), p.stdin)
            p.stdin.close()
            run.append((k, p))
        for k, p in run:
            e = p.stderr.read().decode()
            if p.wait():
                raise RuntimeError(f"{k} 没做出来：{e[-1500:]}")
    w = Worn([], {})
    for k, f in jobs.items():
        with open(f + "/worn.pkl", "rb") as fh:
            parts, mats, joints = pickle.load(fh)
        for q in mats.values():
            if q.image:
                q.image = f"{f}/{q.image}"
        w.parts += parts
        w.mats.update(mats)
        w.joints = joints or w.joints
    return w


if __name__ == "__main__":
    sys.path.insert(0, KIT)
    _sew(*pickle.load(sys.stdin.buffer))
