"""两间房共用的材质表，导出成 materials.json。shade 都偏冷偏紫；玻璃和灯不参与明暗。"""
import json

_ = lambda kind, color, shade, tex='', night=0, **k: dict(kind=kind, color=color, shade=shade, tex=tex, night=night, **k)

MATS = {
    # 主角家
    'M_home': _('opaque', '#FFFFFF', '#C2BEE2', 'home.png'),            # 调色板 + 海报、书脊、包装……
    'M_surf': _('opaque', '#FFFFFF', '#D3D5EF', 'surf.png'),            # 墙纸、瓷砖、布料
    'M_wood': _('opaque', '#FFFFFF', '#C4C0DE', 'wood.png'),
    'M_floor': _('ground', '#FFFFFF', '#C8BAD6', 'floor.png'),
    'M_ceil': _('opaque', '#FFFFFF', '#F1ECF7', 'surf.png'),            # 天花板朝下，背光面要亮一点，不然发紫
    'M_sheer': _('glass', '#FFFFFF', '#E4E2F6', 'home.png', alpha=0.66),
    'M_glass': _('glass', '#CFEAFA', '#BFD4EE', '', alpha=0.14),
    'M_screen': _('sign', '#FFFFFF', '#FFFFFF', 'screen.png', 1.3),
    'M_lamp_ceiling': _('lamp', '#FFFFFF', '#FFF3DC', 'home.png', 2.2),  # 每盏灯一个材质，游戏里能单独开关
    'M_lamp_desk': _('lamp', '#FFFFFF', '#FFF3DC', 'home.png', 2.6),
    'M_lamp_bed': _('lamp', '#FFFFFF', '#FFF3DC', 'home.png', 2.0),
    'M_lamp_floor': _('lamp', '#FFFFFF', '#FFF3DC', 'home.png', 1.8),
    'M_lamp_string': _('lamp', '#FFFFFF', '#FFF3DC', 'home.png', 2.0),
    'M_city': _('opaque', '#FFFFFF', '#FFFFFF', 'city.png'),            # 窗外背景板：明暗同色，等于不受光
    'M_city_win': _('window', '#FFFFFF', '#FFFFFF', 'city.png', 1.6),
    # 电车
    'M_train': _('opaque', '#FFFFFF', '#D2D0EA', 'train.png'),
    'M_train_in': _('opaque', '#FFFFFF', '#E3E2F2', 'home.png'),        # 车厢内装：满车厢都是灯，背光面只暗一点点
    'M_ads': _('opaque', '#FFFFFF', '#E3E3F3', 'ads.png'),
    'M_lamp_train': _('lamp', '#FFFFFF', '#F6F2FF', 'home.png', 2.0),
    'M_window_scroll': _('opaque', '#FFFFFF', '#FFFFFF', 'window_scroll.png', 0.25),
}
SOFT = {'M_sheer', 'M_glass', 'M_city', 'M_city_win', 'M_window_scroll'}  # 不挡光、不算 AO


def dump(path, used=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('{\n' + ',\n'.join(' %s: %s' % (json.dumps(k), json.dumps(v, ensure_ascii=False)) for k, v in MATS.items() if used is None or k in used) + '\n}\n', encoding='utf-8')
