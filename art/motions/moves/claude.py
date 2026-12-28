"""Claude：安静、爱看书，先看人再开口。动作小而准：推眼镜、指书页、写便签；左手不离书，紧张时捏书脊。"""
from k import *

# 立绘那副：两脚前后半步，书竖着贴在身前，左手绕过来扣着书脊，右手横过来兜着书的下沿，头往右歪一点。站着的都从这里起、回到这里，左手和书不动。
BOOK = replace(BOOK, at=(-.0147, -.0228, .0413))          # 书挪进左手的虎口里，下沿不往外翘
S = LEAD["claude"].but(head=(2, 5, 6), L=Arm("chest", (-.1108, -.2343, .1946), (1, -.80, -.15), (-.807, .5899, .0177), (.138, .217, -.966), Grip(.55, .60, .64, .68, .35, .75, -.60)),
                       R=Arm("chest", (.112, -.300, .186), (1, -.6, -.1), (-.96, -.20, -.10), (-.05, .30, -.96), Grip(.20, .24, .29, .36, .26, .50, -.55)))
OUT = Arm("chest", (.232, -.262, .195), (.7, -1, -.3), (-.45, .22, .86), (-.85, .20, -.48), Grip(.18, .24, .30, .36, .22, .40, -.50))      # 右手离开书、放回去都从这里过：往书前面、往右让开
UP = Arm("chest", (.245, -.115, .180), (.7, -1, -.35), (-.38, .80, .46), (-.88, -.12, -.46), Grip(.20, .30, .38, .46, .30, .55, -.48))          # 再往上：绕过左手的指尖


# 听人说话：抱着书站着；右手捏住书顶露出来的一张便签，拨开一点，低头看一眼；手放下来垂在身侧，单手抱着书抬眼看你，右脚退后半步；再把手放回去。
@move("Stand_claude", held=[BOOK])
def stand(b):
    peek = S.but(spine=(2, -1, -1.6), head=(15, 11, 4), R=Arm("chest", (.159, -.049, .124), (.6, -1, -.2), (-.889, .051, .455), (-.221, -.918, -.329), Grip(.42, .36, .40, .46, .44, .85, -.50), 1))
    open_ = peek.add(R=(.002, .006, .004)); beside = Arm("chest", (.250, -.250, .130), (.6, -1, -.5), (-.10, -.75, .65), (-.90, -.05, -.40), LOOSE)
    look = S.but(hips=(.004, -.006, .000), pelvis=(3, 2, -1), spine=(0, 2, .8), head=(2, 8, -4), R=Arm("shoulder", (.120, -.372, .048), (.35, 0, -1), (.04, -1, .16), (-1, .05, -.25), Grip(.18, .24, .30, .37, .22, .40, -.50)), r=Leg(.050, -.030, 14, 0, -.02))
    return Loop(12, [K(0, S), K(2.8, S.add(head=(-.4, 1, -.6))), K(3.25, S.but(R=OUT, head=(6, 6, 5)), go=True), K(3.60, peek.but(R=UP, head=(11, 8, 4)), go=True), K(4.05, peek), K(4.45, open_), K(6.0, open_.add(head=(1, 5, .5))),
                     K(6.25, open_.but(R=UP, head=(9, 9, 0)), go=True), K(6.52, step(open_, look, "r", .6, R=beside), go=True), K(6.95, look), K(8.9, look.add(head=(.6, -2, .8))), K(9.7, step(look, S, "r", .5, R=OUT), go=True), K(10.3, S)], alive(.6, 4))


# 说话：右手让出来，掌心朝上在身侧轻轻一摊；再用食指点两下书面，抬眼等你听懂；最后歪着头，手低低地又摊了一下。
@move("Talk_claude", held=[BOOK])
def talk(b):
    give = S.but(hips=(-.004, -.008, .006), pelvis=(3, 8, 2), spine=(-1, 3, -1.0), head=(0, 6, 5), R=Arm("chest", (.225, -.170, .190), (.30, -1, -.45), (.62, .34, .70), (-.62, .76, .15), Grip(.02, .06, .12, .20, .05, .15, -.55), 2))
    tap = S.but(spine=(4, -1, -1.6), head=(5, 5, 3), R=Arm("chest", (.154, -.069, .154), (.6, -1, -.2), (-.80, -.30, .52), (-.059, -.823, -.565), Grip(.30, .82, .92, 1.0, .45, .75, -.40), 1))
    low = S.but(hips=(-.004, -.008, .006), pelvis=(3, 4, 1), spine=(3, 1, .8), head=(3, 8, -4), R=Arm("chest", (.236, -.250, .200), (.35, -1, -.45), (.66, .10, .74), (-.44, .88, .16), Grip(.02, .06, .11, .18, .08, .20, -.50)))
    out, up = S.but(R=OUT), S.but(spine=(1, -1, -1.6), R=UP); off = tap.add(R=(.006, .012, .014), gripR=(-.08, 0, 0, 0, 0, 0, 0))
    return Loop(9, [K(0, S), K(.32, out, go=True), K(.80, give), K(1.05, give.add(R=(.004, -.014, .008), head=(2.4, 0, .4)), "out"), K(1.40, give.add(R=(.007, .002, 0))), K(1.75, give.add(R=(.008, -.002, 0), head=(-.4, .8, -.5))), K(2.08, out, go=True), K(2.43, S), K(2.66, S),
                    K(2.95, out, go=True), K(3.20, up, go=True), K(3.48, off), K(3.62, tap, "out"), K(3.76, off), K(3.90, tap, "out"), K(4.20, tap.add(head=(-2, 3, 1.5))), K(4.72, tap.add(head=(-1.6, 4, 1.5))), K(4.98, up, go=True), K(5.22, out, go=True), K(5.58, S), K(5.90, S),
                    K(6.20, out, go=True), K(6.62, low), K(6.90, low.add(R=(.004, -.010, .008), head=(2.6, 0, .4)), "out"), K(7.20, low.add(R=(.006, .002, 0))), K(7.70, low.add(R=(.007, -.002, 0), head=(-.4, .8, -.6))), K(8.05, out, go=True), K(8.45, S)], alive(.5, 3))


# 走路：抱着书，步子轻而小，上身稳；右手垂着，跟着步子小小地摆。
@move("Walk_claude", held=[BOOK])
def walk_(b):
    def upper(p, q):
        W = lambda late, k=1: math.cos(2 * math.pi * k * (q - late)); a, u = W(.03), W(.10, 2)
        return p.but(L=S.L.move(0, .003 * u, 0), R=Arm("shoulder", (.120, -.365 + .012 * a, .030 + .080 * a), (.35, 0, -1), (.04, -1, .16 + .18 * W(.11)), (-1, .05, -.25), Grip(.18, .24, .30, .37, .22, .40, -.50)))
    return pace(b, time=.98, speed=1.12, width=.036, yaw=2, lift=.032, strike=11, push=60, bob=.014, sway=.010, twist=4, drop=2, lean=1.5, chest=2.5, nod=.6, hips=-.010, head=(2, 0, 3), upper=upper)


# 推眼镜：右手从书前面绕上来，食指抵住中梁往上一推，手指还没离开，眼睛已经从镜框上面看过来了。
# 这段和下面两段只用右手，左手抱的书不登记：站着时书本来就在 Stand_claude 手里；坐着放，左手才会留在桌上、腿上那本上面。
# in_、out_ 也比平常长：坐着放时右手从桌沿直接抬起来、直接落回去，不先往站着时兜书的地方绕。
@move("Glasses", act="glasses", in_=.28, out_=.34, face="glasses")
def glasses(b):
    push = S.but(spine=(0, -1, -1.6), head=(6, 5, 7), R=Arm("head", (.067, -.048, .170), (.35, -1, -.15), (-.499, .798, -.339), (-.640, -.603, -.477), Grip(.04, .60, .72, .80, .55, .75, -.40))); near = push.but(head=(8, 4, 6), R=push.R.move(.004, -.016, .012))
    out, up = S.but(R=OUT), S.but(head=(4, 4, 6), R=UP)
    return Keys(K(0, S), K(.18, out, go=True), K(.35, up, go=True), K(.55, near), K(.68, push, "out"), K(1.10, push.add(head=(-.6, .6, .3))), K(1.30, up, go=True), K(1.47, out, go=True), K(1.66, S), K(1.70, S), lag=dict(arms=.01, grips=.02))


# 小声说：先往另一边瞥一眼，再凑到右边的人跟前，右手拢在嘴边挡着，说两句退回来。
@move("Whisper", act="whisper", in_=.36, out_=.4, face="concerned")
def whisper(b):
    near = S.but(spine=(8, 16, 12), head=(6, 32, 9), R=Arm("head", (.060, -.100, .126), (.7, -1, -.1), (-.22, .97, .08), (-.55, .05, -.83), Grip(.18, .18, .20, .24, .22, .62, -1.0)))
    out = S.but(R=OUT); peep = out.but(spine=(-1, -3, -1.6), head=(3, -16, 1)); up = S.but(spine=(4, 8, 5), head=(4, 14, 5), R=UP)
    return Keys(K(0, S), K(.32, peep), K(.48, peep.add(head=(0, 1, 0))), K(.74, up, go=True), K(1.02, near), K(1.28, near.add(head=(2.4, 0, .5), spine=(.6, 0, .4))), K(1.50, near), K(1.78, near.add(head=(2.0, 1, .8), spine=(.5, 0, .4))), K(2.00, near.add(head=(0, -1, 0))),
                K(2.26, up, go=True), K(2.46, out, go=True), K(2.70, S), K(2.75, S), lag=dict(arms=.03, grips=.05))


# 松了口气：先提着一口气，两肩耸着，右手绕上来搂住书顶、按在胸口，把书抱紧；肩膀一沉，闭上眼睛笑了。
@move("Relief", act="relief", in_=.32, out_=.4, face=((0, "neutral"), (.86, "relief")))
def relief(b):
    hug = S.but(spine=(5, 0, -1.6), head=(9, 2, 9), R=Arm("chest", (.100, -.076, .156), (.45, -1, -.1), (-.94, .32, -.10), (-.12, 0, -.99), Grip(.10, .13, .17, .23, .20, .50, -.50)))
    held = hug.but(spine=(-4, 0, -1.4), head=(-3, 4, 3)).add(shrug=6); out, up = S.but(R=OUT), S.but(R=UP)
    return Keys(K(0, S), K(.20, out.but(spine=(-1, -1, -1.6), head=(0, 4, 5)), go=True), K(.40, up.but(spine=(-2, -1, -1.6), head=(-1, 4, 5)), go=True), K(.66, held), K(.82, held.add(spine=(-.6, 0, 0), shrug=1)), K(1.14, hug), K(1.72, hug.add(head=(.8, 0, .8), spine=(.5, 0, 0))),
                K(1.92, up.but(head=(6, 3, 8)), go=True), K(2.12, out.but(head=(4, 4, 7)), go=True), K(2.35, S), K(2.40, S), lag=dict(arms=.03, grips=.05))


# ---------------------------------------------------------------- 坐着
SIZE = 1.0673                                             # 她比 1.62 米的身材大多少。书、便签不跟着放大，照它们的米数摆手要除掉
SEAT = dict(hips=(0, -.377, -.058), l=Leg(-.050, .262, -12, 8, .10), r=Leg(.110, .290, 8, 0, -.30))                                    # 膝盖并着，两脚一起偏到右边，左脚收后半步
TABLE = Pose(pelvis=(2, 3, 0), spine=(5, -1, -1.2), head=(3, 5, 5), **SEAT, L=Arm("root", (.090, .778, .305), (.8, -.8, -.5), (-.70, -.03, .70), (-.06, -1, -.02), Grip(.04, .06, .08, .10, .18, .50, -.42)),
             R=Arm("root", (.170, .750, .235), (.7, -.9, -.4), (-.42, -.05, .90), (.02, -1, -.04), Grip(.10, .12, .15, .19, .26, .58, -.50)))      # 坐在桌前：左手平搭在书上，右手扶着桌沿
SHUT, OPENED = Take("book_claude", "desk", at=(.045, .023, .40), turn=(-90, 180, 0)), Take("book_open", "desk", at=(.045, .003, .40), turn=(-90, 180, 0))      # 合着的书脊朝她右边，和摊开的中缝在一条线上，换过来对得上
HALF = replace(SHUT, at=(.020, -.004, .40), scale=.90)         # 底下那半本：沉下去一半、小一圈。手里另有一本叠在上面转，合起来还是一本那么厚
LEAF = Take("slip_paper", "desk", at=(-.0534, .0232, .3118), turn=(-93.5, 0, 180), scale=1.6)      # 铺在那半本上的一张纸，当摊开的书页，把封面和金角盖住
NIP = Arm("root", (.100, .778, .294), (.7, -.9, -.4), (-.08, -.34, .94), (-.88, -.43, -.23), Grip(.30, .42, .49, .61, .34, .91, -.45))         # 右手捏着书脊：拇指在封面上，四指贴着书脊
INDEX, PINCHED, NIB = (.148, .0275, .0086), (.092, .030, .040), (.102, .008, .074)      # 从右手腕到食指尖、到拇指食指捏住的地方、到笔尖：往指尖、往拇指、往掌心各多少米

def _put(part, at, f, p, grip, elbow=(.75, -.9, -.4)):
    """把右手的这一处放到桌上的 at。"""
    f = unit(V(*f)); p = unit(flat(V(*p), f)); return Arm("root", tuple(V(*at) - (f * part[0] + cross(p, f) * part[1] + p * part[2]) / SIZE), elbow, tuple(f), tuple(p), grip)
def _flap(deg, out, z, off, f):
    """右手贴着右半本书、一页纸的背面，跟着它绕书脊转：0 平躺在右边，90 竖着，180 合到左边。out 手腕离书脊多远，off 手离那一面多厚（米）。手心朝上时肘贴着腰，翻过去肘才让开。"""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg)); return Arm("root", (.045 + (c * out + s * off) / SIZE, .736 + (s * out - c * off) / SIZE, z), (.15 + deg / 360, -1, -.4), (c * f, s * f, 1), (-s, c, 0), Grip(.02, .04, .05, .06, .15, .45, -.45))
def _read(k, z, up=0):
    """看书：左手按着左页，右手食指点在右页前后 z 那一行，k 从 0 行头到 1 行尾，眼睛跟着走。"""
    return TABLE.but(pelvis=(3, 2, 0), spine=(7, k - .5, -.8), head=(14.5, 1 + 3 * k, 4), L=Arm("root", (.138, .803, .292), (.8, -.8, -.5), (-.45, -.09, .89), (-.12, -1, -.04), Grip(.05, .08, .10, .12, .16, .45, -.38)),
                     R=_put(INDEX, (.078 + .075 * k, .757 + .0265 * k + up, z - .045), (-.18 - .10 * k, -.50, .84), (-.35, -.80, -.48), Grip(.12, .80, .92, 1.0, .62, .80, -.40), (.45, -1, -.45)))
FREE = Arm("root", (.238, .752, .215), (1, -.6, -.6), (-.48, -.06, .88), (-.06, -1, -.02), Grip(.07, .10, .13, .16, .18, .50, -.42))          # 左手让到书边上，搁在桌沿


# 坐着：背直，膝盖并着，合着的书放在腿上，左手平搭在封面上，右手扶着书脊；听着听着往前倾一点，右手叠到左手背上，头歪到另一边。
@move("Sit_claude", seat=True, on=("chair",), held=[Held("book_claude", "hips", (.0627, .0451, .2397), (-87, 0, 177), .937)])
def sit(b):
    s = TABLE.but(pelvis=(-3, 3, 0), spine=(2, -1, -1.2), L=Arm("root", (.105, .635, .112), (.8, -.6, -.7), (-.70, -.05, .70), (-.08, -1, -.06), TABLE.L.grip), R=Arm("root", (.121, .612, .095), (.7, -.6, -.8), (-.11, -.38, .92), (-.85, -.44, -.28), Grip(.26, .47, .52, .59, .07, .55, -.45)))
    fold = s.but(spine=(9, 4, 1.6), head=(0, 6, -7), l=Leg(-.050, .262, -12, 18, .10), R=Arm("root", (.034, .664, .132), (.8, -.6, -.7), (-.90, -.10, .40), (-.10, -1, -.04), Grip(.08, .12, .16, .22, .24, .55, -.80)))
    over = way(s.R, fold.R, .4, (-.55, -.25, .80)).move(0, .035, 0); let = s.R.but(at=(.134, .652, .094), fingers=(-.22, -.16, .96), palm=(-.62, -.78, -.10), grip=SOFT)      # 手从书脊上抬起来，才往书面上绕
    return Loop(11, [K(0, s), K(3.4, s.add(head=(-.4, 1, -.6))), K(3.72, s.but(R=let, spine=(2.6, -.6, -.7), head=(3.5, 6, 3)), go=True), K(4.05, fold.but(R=over, spine=(4.5, 1, .2), head=(3.5, 6, -.5)), go=True), K(4.6, fold), K(7.8, fold.add(head=(.5, 1, .8))), K(8.25, s.but(R=over, spine=(4.5, 1, .2), head=(3, 6, -1)), go=True), K(8.62, s.but(R=let, spine=(2.8, -.4, -.6), head=(3.4, 6, 2.6)), go=True), K(9.0, s)], alive(.55, 3.7))


# 坐在桌前听人说：左手搭在书上，右手扶着桌沿；有点紧张，身子往前探，右手捏住书脊，捏紧了两下，脸上还是好好地看着你。
@move("SitTable_claude", seat=True, desk=True, on=("chair", "desk"), held=[SHUT])
def sit_table(b):
    nip = TABLE.but(pelvis=(2, 4, 0), spine=(9.5, 4, .4), head=(1, 10, -4), L=TABLE.L.but(at=(.112, .778, .296), fingers=(-.62, -.03, .78)), R=NIP); over = way(TABLE.R, NIP, .5, (-.30, -.25, .92)).move(.022, .030, 0)
    return Loop(11, [K(0, TABLE), K(3.0, TABLE.add(head=(-.4, 1, -.6))), K(3.45, nip.but(R=over, spine=(5.5, 1, -.4), head=(6, 6, 1)), go=True), K(4.0, nip), K(7.4, nip.add(head=(.6, -1, .8))), K(7.9, TABLE.but(R=over, head=(4, 6, 2)), go=True), K(8.5, TABLE)],
                alive(.5, 3.7), pulse((5.1, 5.9), .45, gripR=(.10, .10, .10, .10, .22, 0, 0), shrugR=4, head=(3, 0, 0), spine=(1.2, 0, 0)))


# 看书：左手按着页，右手食指顺着一行一行往下走；读到一处停下，指节抵着下巴想一会儿；手伸到页角底下，把这一页翻过去，从头再读。
PAGE = Held("slip_paper", "R", (.0577, -.0388, .009), (0, 0, 5.71), 1.5, when=(8.58, 9.10))      # 翻起来的那一页，空白面朝外；四指贴在它背后，拇指从外沿搭过来
@move("SitBook", pose="sit_book", seat=True, desk=True, on=("chair", "desk"), held=[OPENED, PAGE])
def sit_book(b):
    think = _read(.5, .434).but(spine=(6, 2, -.8), head=(11, -3, -4), R=Arm("head", (.048, -.064, .110), (.8, -1, .15), (-.30, .94, -.15), (-.80, -.25, -.55), Grip(.55, .66, .76, .85, .40, .70, -.45)))
    leaf = lambda deg, head=(13, 2, 3), L=FREE: _read(.5, .43).but(head=head, L=L, R=_flap(deg, .140, .285, .019, -.10).but(grip=Grip(-.02, -.02, -.02, -.02, .15, .45, -.45)))
    press = _read(0, .47).L; flat_ = _read(.5, .43).but(head=(12, -2, 4), L=FREE, R=_flap(163, .120, .285, .019, -.10))
    up = _read(.6, .42).but(head=(12, 0, 0), R=Arm("root", (.150, .900, .230), (.8, -1, 0), (-.35, .45, .82), (-.75, -.45, -.30), Grip(.36, .50, .60, .70, .36, .60, -.42)))
    side = _read(1, .40).but(R=Arm("root", (.258, .775, .245), (.25, -1, -.4), (-.25, -.10, .96), (-.78, .62, -.14), Grip(.14, .18, .24, .30, .20, .40, -.42))); under = leaf(8, L=press); under = under.but(R=under.R.move(.0364, .0034, 0).but(elbow=(0, -1, -.4)))
    return Loop(12, [K(0, _read(0, .470)), K(1.70, _read(1, .470)), K(1.90, _read(.5, .461, .014), go=True), K(2.10, _read(0, .452)), K(3.75, _read(1, .452)), K(3.95, _read(.5, .443, .014), go=True), K(4.15, _read(0, .434)), K(5.00, _read(.55, .434)), K(5.45, _read(.55, .434)),
                     K(5.80, up, go=True), K(6.25, think), K(7.55, think.add(head=(1.5, 2, 1))), K(7.90, up, go=True), K(8.20, side, go=True), K(8.50, under), K(8.66, leaf(60, L=press), go=True), K(8.80, leaf(98), go=True), K(8.93, leaf(135), go=True), K(9.10, leaf(158, (12, -2, 4)), "out"),
                     K(9.24, flat_), K(9.40, flat_.add(head=(.5, -1, 0), R=(-.010, 0, -.004))), K(9.85, _read(.3, .43, .05).but(L=press), go=True), K(10.35, _read(0, .470, .012)), K(10.70, _read(0, .470))], alive(.4, 4), lag=dict(arms=0, grips=.03))


# 合上书：左手让开，右手手心朝上从书边滑到右半本底下，托着它翻过来合上，身子跟着往下一按；左手搭上去，右手回到桌沿，抬头转过来。
# 剧本同一刻就把姿势换成 SitTable_claude：in_ 短到一帧，不然头几帧桌上会先闪出合着的那本；身子的过渡换姿势时自己会做。
@move("CloseBook", act="close_book", upper=False, seat=True, desk=True, on=("chair", "desk"), in_=.02, out_=.4,
      held=[replace(OPENED, when=(0, .56)), Held("book_open", "R", (.1477, .0343, -.0011), (-1.67, -16.92, -5.46), when=(.56, .68)), Held("book_claude", "R", (.1376, .0354, .0353), (0, 180, 5.71), when=(.68, 1.10)), replace(HALF, when=(.68, 1.10)),
            Held("slip_paper", "R", (.0379, -.0384, .0696), (0, 0, -5.71), 1.5, when=(.68, 1.05)), replace(LEAF, when=(.68, 1.10)), replace(SHUT, when=(1.10, 9))])
def close_book(b):
    r = _read(0, .470); shut = lambda deg, head: r.but(spine=(7, -1, -.8), head=head, L=FREE, R=_flap(deg, .125, .275, .0441, .10)); flat_ = shut(180, (10.5, -1, 3)); under = shut(17, (12, 4, 3)).add(R=(0, .0095, 0), gripR=(0, 0, 0, 0, -.10, -.45, 0))
    side = r.but(head=(11, 5, 3), L=way(r.L, FREE, .6, (-.36, -.10, .93)).move(.010, .016, 0), R=Arm("root", (.262, .748, .262), (.20, -1, -.4), (-.30, -.02, .95), (-.80, .58, -.05), Grip(.08, .10, .14, .18, .18, .40, -.45)))
    lay = TABLE.but(spine=(6, 0, -1), head=(7, 5, 4), L=way(FREE, TABLE.L, .5, (-.55, -.13, .83)).move(0, .054, 0), R=way(flat_.R, TABLE.R, .45, (-.30, -.20, .93)).but(palm=(-.05, -1, -.10)).move(0, .055, 0))
    return Keys(K(0, r), K(.14, r.but(head=(12.5, 2, 4), R=_read(0, .470, .02).R)), K(.35, side, go=True), K(.45, under.add(R=(.066, 0, -.010)), go=True), K(.55, under), K(.73, shut(45, (12, 3, 3)), go=True), K(.85, shut(92, (11, 1, 3)), go=True), K(.97, shut(142, (10, -1, 3)), go=True),
                K(1.12, flat_), K(1.22, flat_.add(head=(1.5, 0, 0), spine=(3, 0, 0), shrugR=4)), K(1.34, flat_.add(head=(-1.5, 1, 0), spine=(.8, 0, 0))), K(1.66, lay, go=True), K(2.00, TABLE.but(spine=(5, 1, -1), head=(2, 11, 5))), K(2.4, TABLE), lag=dict(arms=0, grips=.03))


# 压折痕：右手捏住书脊，低头看见那道折痕，拇指顺着按过去一遍；左手也撑起指尖压住封面，身子压上去，使劲再按一遍；松开手歪着头看看，还是没平，手收回桌沿。
@move("Crease", act="crease", upper=False, seat=True, desk=True, on=("chair", "desk"), in_=.25, out_=.35, face=((0, "neutral"), (.34, "concerned"), (2.3, "neutral")))
def crease(b):
    nip = TABLE.but(pelvis=(2, 4, 0), spine=(6.5, 1, -.8), head=(15, 9, 2), R=NIP.move(0, .002, -.012)); over = way(TABLE.R, NIP, .5, (-.30, -.25, .92)).move(.022, .030, 0); end = nip.add(R=(0, 0, .058), head=(.5, -1, 0))
    again = nip.add(head=(1, 0, 0)).but(spine=(12, 2, -.4), L=Arm("root", (.080, .824, .318), (1, -.6, -.4), (-.74, -.34, .58), (-.28, -.94, -.08), Grip(.14, .15, .16, .18, .18, .50, -.45), 5),
                                                       R=nip.R.move(0, .002, .012).but(elbow=(1, -.6, -.3), shrug=6, grip=Grip(.36, .48, .55, .67, .46, .91, -.45))); done = again.add(R=(0, 0, .040), spine=(.6, 0, 0), head=(.5, -1, 0))
    off = nip.add(head=(-1, 0, 8), spine=(-1.4, 0, 0)).but(R=Arm("root", (.176, .751, .262), (.7, -.9, -.4), (-.52, -.05, .85), (.02, -1, -.04), TABLE.R.grip)); let = off.but(R=way(done.R, off.R, .4, (-.24, -.22, .94)).but(palm=(-.55, -.82, -.15)).move(.012, .030, 0), spine=(8.5, 2, -.6))
    return Keys(K(0, TABLE), K(.20, TABLE.but(R=over, head=(8, 7, 4), spine=(6, 0, -1)), go=True), K(.42, nip), K(.56, nip.add(gripR=(.06, .06, .06, .06, .04, 0, 0))), K(.95, end), K(1.20, again), K(1.52, done), K(1.68, done.add(head=(.5, 0, 0))), K(1.80, let, go=True),
                K(1.96, off), K(2.20, off.add(head=(.6, 0, 1), spine=(.6, 0, 0))), K(2.65, TABLE), lag=dict(arms=.01, grips=.02))


# 写便签：从桌肚里摸出笔和便签，便签放在手边写一行（落笔时手盖着纸，趁这一刻换成写好的那张，字从手底下露出来）；笔还夹在手里，撕起便签，左手捏住书口掀开一条缝，把它贴在页上，合好，在封面上按一下，笔放回桌肚。
NOTE, SLIP = Take("sticky_small", "desk", at=(.118, .002, .385), turn=(-90, 180, 0)), Held("sticky_small", "R", (-.003, .0708, .0205), (17.55, -158.89, 24.94))      # 桌上的、手里捏着的；没写字之前空白的那面朝上
LIFT = Arm("root", (.177, .784, .296), (.9, -.7, -.4), (-.114, -.375, .92), (-.853, -.438, -.284), Grip(.28, .41, .50, .58, .40, .87, -.45)); RAISED = LIFT.but(at=(.1504, .8501, .296), fingers=(.0075, -.3919, .92), palm=(-.6759, -.6802, -.284))      # 左手捏住书口；连封面带半本书页掀起十八度
@move("WriteNote", act="write_note", upper=False, seat=True, desk=True, on=("chair", "desk"), in_=.25, out_=.35, face=((0, "neutral"), (.5, "focus"), (3.3, "gentle")),
      held=[Take("pen", when=(.32, 3.88)), replace(SHUT, when=(0, 2.52)), replace(SLIP, at=(-.0312, .0027, .0311), turn=(-17.55, 21.11, 155.06), when=(.32, .69)), replace(NOTE, at=(.118, .002, .318), turn=(105, 180, 0), when=(.69, 1.00)), replace(NOTE, when=(1.00, 2.18)), replace(SLIP, when=(2.18, 3.24)), replace(NOTE, at=(-.0522, .0216, .3494), turn=(-86.19, 131.82, 42.37), when=(3.24, 3.62)),
            replace(HALF, when=(2.52, 3.62)), replace(LEAF, when=(2.52, 3.62)), Held("book_claude", "L", (.1062, .0645, .1824), (22.02, 118.19, -7.06), when=(2.52, 3.62)), replace(SHUT, when=(3.62, 9))])
def write_note(b):
    g = b.grip("pen"); lean = TABLE.but(spine=(11, -4, -1.2), head=(16, 9, 3)); down = TABLE.but(spine=(6, 0, -1.2), head=(9, 8, 4), R=Arm("root", (.205, .705, .105), (.7, -.9, -.6), (-.15, -.88, .45), (-.80, -.10, -.55), g))
    rise = down.but(R=Arm("root", (.195, .815, .152), (.75, -.9, -.5), (-.25, -.50, .83), (-.75, -.45, -.48), g)); back = Arm("root", (.195, .785, .080), (.7, -.9, -.6), (-.30, -.30, .90), (-.45, -.80, -.38), Grip(.50, .55, .60, .66, .35, .60, -.45)); slide = TABLE.R.move(.006, .022, -.055)
    pen = lambda x, y=.7125: lean.but(R=_put(NIB, (x, y, .354), (-.28, -.42, .86), (-.74, -.48, -.47), g, (.75, -.9, -.35)))
    pinch = lambda at, f, head, L=TABLE.L: TABLE.but(spine=(9, 0, -1.2), head=head, L=L, R=_put(PINCHED, at, f, (-.25, -.95, -.35), Grip(.45, .50, .44, .46, .50, .70, -.45), (.75, -.9, -.35)))
    peel = pinch((.118, .7325, .323), (-.40, -.30, .86), (16, 8, 3)); up = pinch((.105, .775, .308), (-.40, -.30, .86), (13, 6, 3), LIFT); side_ = pinch((.060, .800, .240), (-.40, -.30, .86), (14, 4, 3), RAISED); carry = pinch((-.035, .762, .222), (-.45, -.24, .86), (14.5, 2, 3), RAISED); tuck = pinch((-.045, .749, .275), (-.50, -.24, .83), (15, 1, 3), RAISED)
    over = way(TABLE.L, LIFT, .5, (-.42, -.20, .88), Grip(.16, .20, .24, .28, .30, .70, -.45)).but(palm=(-.45, -.88, -.14)).move(.014, .032, 0)      # 左手抬起来才从封面挪到书口，回来也是
    def scribble(t, T):
        k = max(0, min(1, (t - 1.0) / .1, (1.78 - t) / .1)) * (.35 + .65 * abs(math.sin((t - 1.0) * 2.6 * math.pi))); return dict(R=(.0030 * k * math.sin(t * 38), 0, .0050 * k * math.sin(t * 47)))
    return Keys(K(0, TABLE), K(.08, TABLE.but(head=(4, 6, 5), R=slide), go=True), K(.18, down.but(head=(6, 7, 5), R=back), go=True), K(.32, down, go=True), K(.46, rise, go=True), K(.66, peel), K(.82, pen(.098, .726), go=True), K(.98, pen(.088)), K(1.80, pen(.146), "lin"), K(1.98, peel.add(R=(.012, .014, .010)), go=True), K(2.18, peel), K(2.34, up.but(L=over, R=way(peel.R, up.R, .4, (-.40, -.30, .86), peel.R.grip)), go=True), K(2.52, up), K(2.70, side_, go=True), K(2.88, carry), K(3.10, tuck), K(3.24, tuck.add(R=(0, 0, .012))),
                K(3.42, tuck.add(R=(.045, .040, -.030)), go=True), K(3.62, TABLE.but(spine=(7, 0, -1.2), head=(10, 4, 4), L=LIFT, R=rise.R.move(0, .010, -.030))), K(3.74, down.but(head=(9, 6, 4.5), L=over, R=way(rise.R, down.R, .4, (-.20, -.70, .68), g).move(0, .004, -.030)), go=True), K(3.88, down.but(head=(8, 4, 5), L=TABLE.L.move(0, .002, 0))),
                K(4.04, TABLE.but(spine=(8.5, 0, -1.2), head=(9, 4, 5), L=TABLE.L.move(0, -.003, 0), R=back).add(shrugL=-5), go=True), K(4.17, TABLE.but(head=(6, 4.5, 5), spine=(6.5, 0, -1.2), R=slide), go=True), K(4.34, TABLE.add(head=(1, 0, 0))), K(4.60, TABLE), layers=[scribble], lag=dict(arms=0, grips=.02))
