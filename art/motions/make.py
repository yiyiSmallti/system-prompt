"""K 动作的命令行。用带 bpy 的 Python 跑。
  python make.py list [组]
  python make.py check 动作,动作|组 [who=look]
  python make.py see 动作 out.jpg [n=10] [v=qs] [t=0,.3,.6] [who=deepseek] [size=230x380] [zoom=bust|hands|feet] [over=Stand_claude]
  python make.py video 动作 out.mp4 [who=…] [v=q]
  python make.py save 动作,动作|组|all [to=…/Motions/People]     导出 .bytes，不写 to 放在 out/
  python make.py table motions.json            写运行时的登记表
"""
import importlib, sys, traceback
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.dont_write_bytecode = True
from k.clip import MOVES


def main(a):
    cmd, a = a[0], a[1:]; opt = dict(x.split("=", 1) for x in a if "=" in x); a = [x for x in a if "=" not in x]
    for f in sorted((Path(__file__).parent / "moves").glob("*.py")):
        if f.stem.startswith("_"): continue
        try: importlib.import_module("moves." + f.stem)
        except Exception: print(f"!! moves/{f.name} 读不进来：{traceback.format_exc().strip().splitlines()[-1]}")
    def pick(s):
        out = []
        for n in s.split(","):
            hit = list(MOVES.values()) if n == "all" else [m for m in MOVES.values() if m["group"] == n] or ([MOVES[n]] if n in MOVES else [])
            if not hit: raise SystemExit(f"没有「{n}」这个动作或者组")
            out += hit
        return out
    if cmd == "list":
        for m in MOVES.values():
            if not a or m["group"] == a[0]: print(f"{m['group']:10} {m['name']:22} {'pose' if m['pose'] else 'act' if m['act'] else 'by name'}  {' '.join(m['pose'] or m['act'])}")
        return
    from k import see, check, save
    if cmd == "check":
        for m in pick(a[0]): check.check(m, see.body(opt.get("who") or m["who"]))
    elif cmd == "see":
        size = tuple(map(int, opt.get("size", "230x380").split("x"))); see.sheet(pick(a[0])[0], a[1], int(opt.get("n", 10)), opt.get("v", "qs"), [float(x) for x in opt["t"].split(",")] if "t" in opt else None, opt.get("who"), size, opt.get("zoom"), pick(opt["over"])[0] if "over" in opt else None)
    elif cmd == "video": see.video(pick(a[0])[0], a[1], opt.get("who"), opt.get("v", "q"))
    elif cmd == "save":
        for m in pick(a[0]): save.save(m, see.body(opt.get("who") or m["who"]), Path(opt.get("to", save.OUT)))
    elif cmd == "table":
        from k.styles import STYLES, MIXES, BOTH, STIFF
        save.table(a[0], STYLES, MIXES, BOTH, STIFF)
    else: raise SystemExit(__doc__)


if __name__ == "__main__":
    if len(sys.argv) < 2: raise SystemExit(__doc__)
    main(sys.argv[1:])
