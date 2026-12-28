"""把包装上用到的字从开源字体（全部 SIL OFL 1.1）里抠出来，做成小子集。

build.py 只读这里已经生成好的字体，平时不用跑；包装文字换了新字才重跑：
    apt-get install -y fonts-noto-cjk fonts-noto-cjk-extra
    npm pack @fontsource/<名字>，解包到 <npm目录>/<名字>/package/
    python make_fonts.py <npm目录>
"""
import sys, glob, os, tempfile
from fontTools.ttLib import TTFont
from fontTools import subset, merge

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = ['zcool-kuaile', 'ma-shan-zheng', 'zcool-qingke-huangyou', 'zcool-xiaowei', 'long-cang']
NOTO = {'noto-sans-black': 'NotoSansCJK-Black.ttc', 'noto-sans-bold': 'NotoSansCJK-Bold.ttc', 'noto-sans-medium': 'NotoSansCJK-Medium.ttc',
        'noto-serif-black': 'NotoSerifCJK-Black.ttc'}
DROP = ('GSUB', 'GPOS', 'GDEF', 'vhea', 'vmtx', 'VORG', 'DSIG', 'gasp', 'meta', 'STAT', 'BASE')


def wanted():
    chars = set(chr(c) for c in range(32, 127))
    for p in glob.glob(os.path.join(HERE, '..', '*.py')):
        chars |= {c for c in open(p, encoding='utf-8').read() if ord(c) > 0x7f}
    return chars


def cut(font, chars):
    opt = subset.Options()
    opt.layout_features, opt.hinting, opt.notdef_outline = [], False, True
    s = subset.Subsetter(opt)
    s.populate(unicodes=[ord(c) for c in chars])
    s.subset(font)
    font.flavor = None
    for t in DROP:
        if t in font:
            del font[t]
    return font


def main(root):
    want = wanted()
    for name, ttc in NOTO.items():
        f = TTFont('/usr/share/fonts/opentype/noto/' + ttc, fontNumber=2)
        miss = want - {chr(c) for c in f.getBestCmap()}
        cut(f, want - miss)
        f['head'].created = f['head'].modified = 0
        f.recalcTimestamp = False
        dst = os.path.join(HERE, name + '.otf')
        f.save(dst)
        print(name, os.path.getsize(dst) // 1024, 'KB 缺', ''.join(sorted(miss)))
    for name in WEB:
        parts, left = [], set(want)
        for p in sorted(glob.glob(f'{root}/{name}/package/files/*-400-normal.woff2')):
            font = TTFont(p)
            hit = left & {chr(c) for c in font.getBestCmap()}
            if not hit:
                continue
            left -= hit
            tmp = os.path.join(tempfile.gettempdir(), f'_{name}_{len(parts)}.ttf')
            cut(font, hit).save(tmp)
            parts.append(tmp)
        out = merge.Merger().merge(parts)
        out['head'].created = out['head'].modified = 0
        out.recalcTimestamp = False
        dst = os.path.join(HERE, name + '.ttf')
        out.save(dst)
        for p in parts:
            os.remove(p)
        print(name, os.path.getsize(dst) // 1024, 'KB 缺', ''.join(sorted(left)))


if __name__ == '__main__':
    main(sys.argv[1])
