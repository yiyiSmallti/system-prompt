"""图集登记表：每张贴图里哪一块是什么、代表多少米。画贴图（paint.py）和贴 UV（kit.py）都从这里取数。
像素坐标以左上角为原点；UV 以左下角为原点，换算在 Region 里做一次。"""

# ---------------------------------------------------------------- 材质表（顺序就是材质序号）
SHADE = '#BDB2E2'           # 白底贴图的背光色：偏冷偏紫，和规格示例 F3EADB→B5A6C6 的比例一致
MATERIALS = {
    'M_Avenue': dict(kind='ground', color='#FFFFFF', shade='#C6BCE6', tex='avenue.png', night=0),
    'M_Pave':   dict(kind='ground', color='#FFFFFF', shade='#C6BCE6', tex='pave.png', night=0),
    'M_Grass':  dict(kind='ground', color='#FFFFFF', shade='#A3BCE0', tex='grass.png', night=0),
    'M_Wall':   dict(kind='opaque', color='#FFFFFF', shade=SHADE, tex='wall.png', night=0),
    'M_Roof':   dict(kind='opaque', color='#FFFFFF', shade='#A9A3DA', tex='roof.png', night=0),
    'M_Paint':  dict(kind='opaque', color='#FFFFFF', shade='#B7ACE0', tex='paint.png', night=0),
    'M_Sign':   dict(kind='sign',   color='#FFFFFF', shade='#F1E4EA', tex='sign.png', night=1.1),
    'M_Window': dict(kind='window', color='#FFFFFF', shade='#A9AFE2', tex='window.png', night=1.4),
    'M_Glass':  dict(kind='glass',  color='#EDF7FF', shade='#D3E3FA', alpha=0.10, night=0),
    'M_Lamp':   dict(kind='lamp',   color='#FFFFFF', shade='#E4CFE2', tex='lamp.png', night=2.4),
    'M_Leaf':   dict(kind='cutout', color='#FFFFFF', shade='#AFA6E0', tex='leaf.png', night=0),
    'M_Blossom': dict(kind='cutout', color='#FFFFFF', shade='#E9C6E4', tex='leaf.png', night=0),   # 同一张图，樱花专用：暗面偏藕荷，和公共樱花树一致
    'M_Water':  dict(kind='water',  color='#8FD0DE', shade='#6C93C8', tex='water.png', night=0),
}
MAT_NAMES = list(MATERIALS)
MI = {n: i for i, n in enumerate(MAT_NAMES)}

# ---------------------------------------------------------------- 色板 paint.png：16×16 格，每格 32 px
PALETTE = {
    # 白、米
    'white': '#FBF9F4', 'cream': '#F7ECD9', 'ivory': '#EFE2CC', 'warm': '#FFF4E0', 'paper': '#FFFDF6', 'linen': '#E8DCCB',
    # 灰
    'lgray': '#DDDDE6', 'mgray': '#B0B2C4', 'dgray': '#767A92', 'slate': '#5A6080', 'ink': '#3C4158', 'iron': '#3E4C5C',
    'iron_l': '#5B6E80', 'steel': '#C6CEDA', 'black': '#2B2E3C', 'concrete': '#CFCBD0',
    # 绿
    'cafe': '#33685A', 'cafe_l': '#4C8874', 'cafe_d': '#264F46', 'mint': '#C3E8D6', 'sage': '#93B79E', 'moss': '#7FA06C',
    'leaf': '#7FBF6B', 'leaf_d': '#4F9263', 'leaf_l': '#B0DC7E', 'term': '#3FBF7F', 'pine': '#3C7560',
    # 木、土
    'wood': '#BE8A60', 'wood_l': '#DDB083', 'wood_d': '#80594A', 'oak': '#CDA06F', 'soil': '#80604F', 'bark': '#7B586D', 'bark_l': '#9C7C92',
    'walnut': '#5F4540', 'cork': '#D9B78C',
    # 黄
    'wheat': '#F4C868', 'wheat_l': '#FBE5AA', 'wheat_d': '#DDA646', 'gold': '#DDAE4E', 'brass': '#CDAA62', 'butter': '#FFEDBE',
    'lemon': '#FBE16A', 'sun': '#FFD257',
    # 红、橙
    'brick': '#CB6E54', 'brick_d': '#A9563F', 'red': '#DB5A55', 'vermil': '#D95F45', 'coral': '#F29582', 'orange': '#F4A85C',
    'maroon': '#8E4350',
    # 粉
    'sakura': '#F6C6D6', 'pink': '#FADFE8', 'pink_d': '#E89DB5', 'rose': '#DF7391', 'rose_d': '#B9577A', 'blush': '#F5D6D0',
    # 蓝
    'sky': '#9CC8EE', 'sky_l': '#D3E8F8', 'sky_d': '#5F9FD8', 'navy': '#3A4C78', 'navy_d': '#2B385C', 'denim': '#7690C2',
    'pale': '#E3EDF6', 'teal': '#43939A', 'teal_d': '#2E6169', 'aqua': '#A9DDE2',
    # 紫
    'lilac': '#CBB0EA', 'violet': '#9678CC', 'plum': '#6E5490',
    # 石
    'stone': '#DAD4D0', 'stone_d': '#B4ADB8', 'stone_l': '#EFE9E2', 'granite': '#A39FB0', 'sand': '#F0DDB2', 'sand_d': '#DCC393',
    # 面包
    'bread': '#DE9E58', 'bread_l': '#F2C98A', 'bread_d': '#AE6E3E', 'choco': '#6F4A3A', 'icing': '#FFE9EF', 'berry': '#C94A66',
    # 儿童乐园
    'rub_b': '#A9CFEC', 'rub_g': '#BFE3C8', 'rub_y': '#FBE7A9', 'rub_p': '#F8D2DC', 'whale': '#6FA8DC', 'whale_d': '#4E86C0',
    # 车、杂
    'tire': '#34364A', 'card': '#D8B48C', 'skin': '#F6D9C4', 'water': '#8FD0DE', 'water_d': '#6FB3CC', 'bed': '#5E8E9C',
}
PAINT_N, PAINT_CELL = 16, 32
PAINT_INDEX = {n: i for i, n in enumerate(PALETTE)}
assert len(PALETTE) <= PAINT_N * PAINT_N

# ---------------------------------------------------------------- 横向可重复的长条 wall.png / roof.png
# 名字: (像素高, 条带代表的米高, 2048 或 1024 像素代表的米宽)
WALL = [
    ('cream',   192, 3.4, 33.0), ('whitep', 192, 3.4, 33.0), ('bluep',  176, 3.4, 33.0), ('pinkp', 144, 3.4, 33.0),
    ('yellowp', 144, 3.4, 33.0), ('siding', 176, 3.2, 30.0), ('brick',  144, 1.6, 22.0), ('canal', 224, 1.70, 14.0),
    ('plinth',   88, 0.60, 14.0), ('trim',   88, 0.60, 14.0), ('panel',  136, 1.20, 12.0), ('deck',  128, 1.00, 16.0),
    ('plank',    72, 0.56, 16.0), ('tile',  144, 1.60, 22.0),
]
WALL_SIZE = 2048
assert sum(w[1] for w in WALL) == WALL_SIZE
ROOF = [('navy', 256, 4 * 0.36, 8.0), ('red', 256, 4 * 0.36, 8.0), ('green', 256, 4 * 0.36, 8.0), ('teal', 256, 4 * 0.36, 8.0)]
ROOF_SIZE = 1024
COURSE = 0.36               # 一层瓦的坡面长度
ROOF_ROWS = 4

# ---------------------------------------------------------------- 纵向可重复的长条 pave.png：横向是米宽，纵向 2048 px = 14.4 m
PAVE = [('side', 560, 4.0), ('street', 490, 3.5), ('park', 210, 1.5), ('lane', 210, 1.5), ('bank', 330, 3.0), ('soil', 100, 0.72), ('sand', 148, 1.06)]
PAVE_SIZE, PAVE_LEN = 2048, 14.4
assert sum(w[1] for w in PAVE) == PAVE_SIZE
AVENUE_SIZE, AVENUE_M = 2048, 9.0      # 整张 = 9 m × 9 m，纵向可重复
GRASS_SIZE, GRASS_M = 1024, 8.0
WATER_SIZE, WATER_M = 512, 6.0

# ---------------------------------------------------------------- 图块图集：名字 → (x, y, w, h)
SIGN_SIZE = 2048
SIGN = {
    'bd_cafe': (0, 0, 1024, 320), 'bd_bakery': (1024, 0, 1024, 320),
    'bd_florist': (0, 320, 1024, 320), 'bd_station': (1024, 320, 1024, 320),
    'bd_photo': (0, 640, 1024, 320),
    'sg_cafe': (1024, 640, 1024, 112), 'sg_bakery': (1024, 752, 1024, 128), 'sg_florist': (1024, 880, 1024, 128),
    'sg_station': (1024, 1008, 1024, 120), 'sg_photo': (1024, 1128, 896, 128),
    'cl_3am': (0, 960, 256, 256), 'dial': (256, 960, 256, 256), 'bl_bakery': (512, 960, 256, 256), 'bl_florist': (768, 960, 256, 256),
    'v_photo': (0, 1216, 128, 512), 'v_station': (128, 1216, 128, 512),
    'mn_cafe': (256, 1216, 192, 256), 'mn_bakery': (448, 1216, 192, 256), 'mn_florist': (640, 1216, 192, 256), 'mn_photo': (832, 1216, 192, 256),
    'notice': (256, 1472, 384, 256), 'parksign': (640, 1472, 384, 192),
    'pl_a': (640, 1664, 128, 64), 'pl_b': (768, 1664, 128, 64), 'pl_c': (896, 1664, 128, 64), 'lens': (1920, 1128, 128, 128),
    'st_sakura': (1024, 1800, 320, 96), 'st_school': (1344, 1800, 320, 96), 'st_canal': (1664, 1800, 320, 96),
    'books': (0, 1728, 640, 96), 'goods': (0, 1824, 640, 96), 'open': (640, 1728, 160, 80), 'number': (800, 1728, 96, 64),
    'tactile': (896, 1728, 128, 64), 'slogan': (640, 1808, 384, 96), 'cafe_win': (1024, 1896, 512, 128), 'bakery_win': (1536, 1896, 512, 128),
    'terrace': (640, 1904, 384, 128), 'tag_a': (0, 1920, 160, 96), 'tag_b': (160, 1920, 160, 96), 'tag_c': (320, 1920, 160, 96), 'tag_d': (480, 1920, 160, 96),
}
SIGN.update(ph3=(1408, 1256, 128, 160), ph7=(1920, 1256, 128, 160), pl_8=(1536, 1256, 384, 96), tag_8=(1536, 1352, 192, 64))    # 咖啡店墙上两张照片；「镜原八景」小牌、「第八景」标签
for i in range(7):                                         # 镜原八景的七张照片
    SIGN[f'v8_{i}'] = (1024 + 192 * i, 1256, 192, 160) if i < 2 else (1024 + 192 * (i - 2), 1416, 192, 160)
for i in range(6):
    SIGN[f'po{i}'] = (1024 + 160 * i, 1576, 160, 224)

LEAF_SIZE = 2048
LEAF = {
    'drift_a': (0, 0, 512, 512), 'drift_b': (512, 0, 512, 512), 'scat': (1024, 0, 512, 512),
    'strip_a': (1536, 0, 512, 256), 'strip_b': (1536, 256, 512, 256),
    'grate': (0, 512, 512, 512), 'fence': (512, 512, 512, 256), 'lattice': (512, 768, 512, 256),
    'bush_a': (1024, 512, 256, 256), 'bush_b': (1280, 512, 256, 256), 'ivy_a': (1536, 512, 256, 256), 'ivy_b': (1792, 512, 256, 256),
    'wist_a': (1024, 768, 128, 256), 'wist_b': (1152, 768, 128, 256), 'wist_l': (1280, 768, 256, 256),
    'rose': (1536, 768, 256, 256), 'hydr': (1792, 768, 256, 256),
    'tu_pink': (0, 1024, 256, 256), 'tu_yel': (256, 1024, 256, 256), 'tu_wht': (512, 1024, 256, 256), 'tu_red': (768, 1024, 256, 256),
    'wheat': (1024, 1024, 256, 256), 'grass_a': (1280, 1024, 256, 128), 'grass_b': (1280, 1152, 256, 128),
    'daisy': (1536, 1024, 128, 128), 'clover': (1664, 1024, 128, 128), 'dandy': (1792, 1024, 128, 128), 'violet': (1920, 1024, 128, 128),
    'fern': (1536, 1152, 256, 128), 'lettuce': (1792, 1152, 256, 128),
    'fl_mix': (0, 1280, 512, 192), 'fl_pink': (512, 1280, 512, 192), 'fl_blue': (1024, 1280, 512, 192), 'fl_warm': (1536, 1280, 512, 192),
    'boq_a': (0, 1472, 256, 256), 'boq_b': (256, 1472, 256, 256), 'boq_c': (512, 1472, 256, 256), 'boq_d': (768, 1472, 256, 256),
    'hang': (1024, 1472, 256, 256), 'rail': (1280, 1472, 512, 128), 'reed': (1792, 1472, 256, 256),
    'pad': (1280, 1600, 128, 128), 'float': (1408, 1600, 384, 128),
    'clus_a': (0, 1728, 256, 256), 'clus_b': (256, 1728, 256, 256), 'clus_c': (512, 1728, 256, 256), 'bough': (768, 1728, 512, 256),
    'mead_a': (1280, 1728, 256, 256), 'mead_b': (1536, 1728, 256, 256), 'azal': (1792, 1728, 256, 256),
    'fringe': (0, 1984, 1024, 64), 'fringe_fl': (1024, 1984, 1024, 64),
}
for i, n in enumerate(('warm', 'mint', 'sky', 'butter', 'paper', 'oak')):          # 店内墙面用的素色块：跟招牌一样夜里会亮
    SIGN['in_' + n] = (1024 + 128 * i, 2027, 120, 18)
INK = (1984, 1584, 10, 6)     # 店内小色板：左上角、每格像素、每行几格。店里的东西用它取色，跟招牌一个材质
WINDOW_SIZE = 1024
WINDOW = {f'w{i}': ((i % 4) * 256, (i // 4) * 256, 256, 256) for i in range(16)}
PETALS = {'drift_a', 'drift_b', 'scat', 'strip_a', 'strip_b', 'float', 'clus_a', 'clus_b', 'clus_c', 'bough'}
LAMP_SIZE = 512
LAMP = {'paper': (0, 0, 384, 256), 'pinkl': (0, 256, 384, 256), 'bulb': (384, 0, 128, 128), 'cool': (384, 128, 128, 128),
        'shade': (384, 256, 128, 128), 'glass': (384, 384, 128, 128)}

TEXTURES = {'avenue.png': 2048, 'pave.png': 2048, 'grass.png': 1024, 'wall.png': 2048, 'roof.png': 1024, 'paint.png': 512,
            'sign.png': 2048, 'window.png': 1024, 'lamp.png': 512, 'leaf.png': 2048, 'water.png': 512}


def strip_rows(table):
    """名字 → (上沿像素, 像素高, 米高, 米宽)"""
    y, out = 0, {}
    for name, px, hm, wm in table:
        out[name] = (y, px, hm, wm)
        y += px
    return out


def strip_cols(table):
    x, out = 0, {}
    for name, px, wm in table:
        out[name] = (x, px, wm)
        x += px
    return out


WALL_ROWS, ROOF_ROW, PAVE_COLS = strip_rows(WALL), strip_rows(ROOF), strip_cols(PAVE)
