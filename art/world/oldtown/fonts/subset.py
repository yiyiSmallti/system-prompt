"""把招牌、菜单上用到的字从原字体里裁出来放进本目录，重建时就不用装字体了。

只有改了文字、build.py 报“缺字”时才要重跑：python fonts/subset.py
要多装 fonttools 和 brotli；五款手写体来自 npm 的 @fontsource 包（路径见 art2d._SRC），黑体、宋体来自 fonts-noto-cjk。
"""
import json, os, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent; os.environ['OLDTOWN_FULL_FONTS'] = '1'; sys.path.insert(0, str(HERE.parent))
import art2d, mat
from fontTools import subset
from fontTools.ttLib import TTFont

if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as d: (Path(d) / 'tex').mkdir(); mat.build(Path(d) / 'tex', Path(d) / 'uv.json'); used = json.load(open(Path(d) / 'uv.json'))['used']
    base = set(chr(c) for c in range(32, 127)) | set('，。、：；！？·—…（）《》“”¥℃×'); chars = {}
    for k, s in used.items():
        p, i = art2d.source(k); f = TTFont(p, fontNumber=i) if p.endswith('.ttc') else TTFont(p); have = set(map(chr, f.getBestCmap())); t = (set(s) | base) & have; miss = set(s) - have
        if miss: print(k, '原字体也没有：', ''.join(sorted(miss)))
        o = subset.Options(); o.name_IDs = [0, 13, 14]; o.name_languages = ['*']; o.notdef_outline = True; o.layout_features = ['kern', 'liga', 'calt', 'ccmp', 'locl']
        z = subset.Subsetter(o); z.populate(text=''.join(sorted(t))); z.subset(f); f.flavor = None; f['head'].modified = f['head'].created; f.recalcTimestamp = False; f.save(HERE / f'{k}.ttf'); chars[k] = ''.join(sorted(t)); print(k, len(t), '字', round((HERE / f'{k}.ttf').stat().st_size / 1024), 'KB')
    json.dump(chars, open(HERE / 'chars.json', 'w'), ensure_ascii=False, indent=0, sort_keys=True)
