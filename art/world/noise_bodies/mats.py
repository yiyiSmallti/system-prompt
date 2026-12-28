# -*- coding: utf-8 -*-
"""全部材质。颜色是 sRGB；shade 是背光面颜色，偏冷偏紫。map：grad 按高度取共用渐变，print 用手工 UV，tile 按边长平铺。"""
MATS = {}


def M(name, kind, color, shade=None, tex=None, night=0, alpha=None, map=None):
    d = {'kind': kind, 'color': color, 'shade': shade or color}
    if tex: d['tex'] = tex
    if alpha is not None: d['alpha'] = alpha
    d['night'] = night; d['map'] = map or ('print' if tex and tex != 'grad.png' else 'grad'); MATS['M_' + name] = d


def body(name, color, shade, ao=1.0): M(name, 'opaque', color, shade, 'grad.png'); MATS['M_' + name]['ao'] = ao
def glow(name, color, night=2.4): M(name, 'lamp', color, None, None, night)
def printed(name, tex, shade='#B3A8DA'): M(name, 'opaque', '#FFFFFF', shade, tex)


# 头目共用的弱点核心：品红晶体、白环
glow('CoreA', '#FF2E86', 3); glow('CoreB', '#FF86BD', 3); glow('CoreC', '#FFD6EA', 3); M('CoreRing', 'opaque', '#FFFFFF', '#C8A9DC', 'grad.png')

# 水军型：黑影、消息红
body('spam_ghost_Body', '#51478C', '#2B2159', 0.8); body('spam_ghost_Trim', '#FFFFFF', '#B7AEDD'); printed('spam_ghost_Print', 'spam_ghost.png')
glow('spam_ghost_GlowA', '#FF4D6D'); glow('spam_ghost_GlowB', '#C9D2FF', 1.6)
# 钓鱼型：粉色包装、金丝带、深紫口腔
body('phish_lure_Body', '#FF4F92', '#B02D88'); body('phish_lure_Ribbon', '#FFCB3D', '#D98533'); body('phish_lure_Mouth', '#64258C', '#3F1668', 0.7)
body('phish_lure_Gum', '#FF86B6', '#C0468F'); body('phish_lure_Tooth', '#FFF6E2', '#D9BEDC', 0.25); body('phish_lure_Tongue', '#FF5C7E', '#C2357F', 0.5); body('phish_lure_Steel', '#EAF0FC', '#8E9ACB', 0.4)
printed('phish_lure_Print', 'phish_lure.png', '#B88CCB'); glow('phish_lure_GlowA', '#FFE15A', 2.8); glow('phish_lure_GlowB', '#FF5FC0')
# 幻觉型：三层玻璃壳
M('mirage_GlassA', 'glass', '#B39BFF', '#6E50E0', None, 0.6, 0.22); M('mirage_GlassB', 'glass', '#FF86C6', '#C4509F', None, 0.6, 0.42); M('mirage_GlassC', 'glass', '#7CF5E6', '#3FA9C4', None, 0.8, 0.34)
body('mirage_Body', '#F6F1FF', '#AC98E6', 0.6); body('mirage_Trim', '#6A48D8', '#3E278F'); printed('mirage_Print', 'mirage.png'); glow('mirage_GlowA', '#A45CFF'); glow('mirage_GlowB', '#2FE9DA')
# 弹窗型：奶白窗框、墨色四肢
body('popup_Body', '#FFF4DF', '#C7A9CC'); body('popup_Limb', '#3D2E63', '#221843'); body('popup_Glove', '#FFFFFF', '#BDB2E6', 0.6); body('popup_Shoe', '#FF5F2E', '#AE3150')
printed('popup_Print', 'popup.png', '#B9A2D0'); glow('popup_GlowA', '#FFD93B'); glow('popup_GlowB', '#FF7A2F')
# 验证型：白壳蓝框
body('captcha_Body', '#F4F7FF', '#A8B1E0'); body('captcha_Trim', '#4A86F7', '#2C49BC'); body('captcha_Dark', '#263056', '#151A38'); body('captcha_Brass', '#FFCB57', '#CC7F45')
printed('captcha_Print', 'captcha.png', '#A9AEDC'); glow('captcha_GlowA', '#4DB1FF'); glow('captcha_GlowB', '#3CF08A'); glow('captcha_Red', '#FF4B4B')
# 缓冲型：青绿胖子
body('buffer_Body', '#4FD3B9', '#2A93A8', 0.8); body('buffer_Belly', '#F1FFF5', '#A5D5DC', 0.7); printed('buffer_Print', 'buffer.png', '#9BAFD6')
M('buffer_Glass', 'glass', '#D6FCFF', '#8FC4E0', None, 0.4, 0.3); glow('buffer_GlowA', '#66FFC9'); glow('buffer_GlowB', '#FFF07A')

# ================================================================ 头目
# 无限排队：奶白号票纸、墨紫空心、藏青制服、金杆绿带、琥珀 LED
body('boss_queue_Paper', '#FFF6E4', '#B9A5DA', 0.8); M('boss_queue_Strip', 'opaque', '#FFFFFF', '#B7A6DE', 'boss_queue_strip.png'); printed('boss_queue_Print', 'boss_queue.png', '#B7A6DE')
body('boss_queue_Dark', '#3A2D68', '#1D153F'); body('boss_queue_Gold', '#FFC747', '#CC7442'); body('boss_queue_Mint', '#38CD9F', '#1F8391'); body('boss_queue_Navy', '#3D4C92', '#232863'); body('boss_queue_Glove', '#FFFFFF', '#BFB3E8', 0.6)
M('boss_queue_Screen', 'sign', '#FFFFFF', '#E6D6F4', 'boss_queue.png', 2.2); glow('boss_queue_GlowA', '#FF9A2E'); glow('boss_queue_GlowB', '#3FF0B4')
# 目录守卫：胡桃木、黄铜、书皮六色、烛火橙
M('boss_index_Wood', 'opaque', '#B36A45', '#5F3150', 'boss_index_wood.png', map=('tile', 0.9)); M('boss_index_WoodDark', 'opaque', '#6E3C3E', '#371D3A', 'boss_index_wood.png', map=('tile', 0.9))
body('boss_index_Brass', '#F7BE4F', '#B4643F', 0.9); body('boss_index_Paper', '#FFF3DA', '#BCA4CC', 0.8); body('boss_index_Dark', '#30223F', '#180F28'); body('boss_index_Ribbon', '#E23A52', '#8A1F55'); printed('boss_index_Print', 'boss_index.png', '#B09BCB')
for n, c, s in (('A', '#218F92', '#18536F'), ('B', '#B0364E', '#5F1E4B'), ('C', '#3A4C9A', '#212665'), ('D', '#D2942F', '#864B40'), ('E', '#7450A8', '#3E2769'), ('F', '#33694F', '#1D3A4B')): body('boss_index_Cov' + n, c, s)
M('boss_index_Glass', 'glass', '#D8F4FF', '#97B8E0', None, 0.3, 0.28); glow('boss_index_GlowA', '#FF9A4D'); glow('boss_index_GlowB', '#FFE08A')
# 压缩巨兽：钢蓝、旧电脑米黄、警戒黄黑、四色分类桶、荧光绿
body('boss_compactor_Steel', '#6485AE', '#38457A'); body('boss_compactor_SteelDark', '#435586', '#262D5B'); body('boss_compactor_SteelLight', '#C3D1E5', '#828BBC', 0.8); body('boss_compactor_Beige', '#EFE3C6', '#AE99BF', 0.8); body('boss_compactor_Dark', '#262A48', '#141632')
M('boss_compactor_Hazard', 'opaque', '#FFFFFF', '#B08BB8', 'boss_compactor_hazard.png', map=('tile', 0.62)); body('boss_compactor_BinA', '#3585E8', '#2350A6'); body('boss_compactor_BinB', '#3BB46E', '#20716B'); body('boss_compactor_BinC', '#EC5151', '#972D5C'); body('boss_compactor_BinD', '#97A0B9', '#5F6596')
printed('boss_compactor_Print', 'boss_compactor.png', '#AEA2D2'); M('boss_compactor_Screen', 'sign', '#FFFFFF', '#DCD6F6', 'boss_compactor.png', 2.0); glow('boss_compactor_GlowA', '#7CFF9B'); glow('boss_compactor_GlowB', '#FFB52E')
# 死循环：深紫鳞甲、荧光青柠
body('elite_loop_Plate', '#6B5BE6', '#3A2E9E'); body('elite_loop_PlateDark', '#4A3CB0', '#291F76'); body('elite_loop_Edge', '#B6A9FF', '#7565D8'); body('elite_loop_Dark', '#251C4C', '#130D2E'); body('elite_loop_Tooth', '#F7F3FF', '#B9A9E6', 0.4)
printed('elite_loop_Print', 'elite_loop.png', '#A99BDD'); glow('elite_loop_GlowA', '#C6FF3D'); glow('elite_loop_GlowB', '#A27BFF')
