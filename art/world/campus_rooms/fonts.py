"""从完整字体里挑出贴图用到的字，存进 fonts/。平时用不着，改了文字、发现缺字时才要重跑：
  export CR_FONTS=放完整字体的目录 CR_USED=随便一个空目录
  python build.py textures      先照完整字体画一遍，顺手把用到的字记进 CR_USED
  python fonts.py               再按记录裁字体
完整字体的文件名见 WHO；授权都是 SIL OFL 1.1，原文在 fonts/ 里。"""
import json, os
from pathlib import Path
from fontTools import subset

WHO = dict(kai='WenKai', kaib='WenKaiBold', brush='MaShan', happy='KuaiLe', hand='LongCang', xiao='XiaoWei')


def main():
    src, out, use = Path(os.environ['CR_FONTS']), Path(__file__).resolve().parent / 'fonts', {}
    for f in sorted(Path(os.environ['CR_USED']).glob('*.json')):
        for k, v in json.loads(f.read_text(encoding='utf-8')).items():
            use.setdefault(k, set()).update(v)
    out.mkdir(exist_ok=True)
    for k, nm in WHO.items():
        o = subset.Options()
        o.hinting, o.legacy_kern, o.notdef_outline, o.recalc_timestamp = True, True, True, False
        o.layout_features, o.name_IDs, o.name_languages = ['*'], ['*'], ['*']
        font = subset.load_font(str(src / f'{nm}.ttf'), o)
        s = subset.Subsetter(o)
        s.populate(text=''.join(sorted(use.get(k, ()))) + '□ \u3000')                 # 记录里没有空格，漏了会画成方框
        s.subset(font)
        for r in font['name'].names:                                    # 裁过的算改动版，按 OFL 不能再叫原来的名字
            if r.nameID in (1, 3, 4, 6, 16, 18, 20, 21):
                r.string = f'CampusRooms{nm}' if r.nameID == 6 else f'CampusRooms {nm}'
        subset.save_font(font, str(out / f'{nm}.ttf'), o)
        print(nm, len(use.get(k, ())), '字', (out / f'{nm}.ttf').stat().st_size // 1024, 'KB')


if __name__ == '__main__':
    main()
