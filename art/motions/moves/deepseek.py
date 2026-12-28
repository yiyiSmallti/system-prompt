"""DeepSeek：总是困，慢半拍，忽然又很快；嘴硬、爱顶嘴。手缩在长袖子里，只露指尖，说话全靠甩袖子。"""
from k import *

S = LEAD["deepseek"]                                      # 立绘那副：内八站正，头歪着，两只袖子往外张。站着的都从这里起、回到这里
TUCK = Grip(.55, .63, .70, .77, .45, .7)                  # 手蜷在袖口里，只露指尖
REST = Grip(.22, .28, .34, .40, .3, .5)                   # 软软地搁着
PAW = Arm("shoulder", (.215, -.040, .200), (.5, -.6, -.7), (.30, .80, .50), (-.2, -.5, .85), TUCK, 9)        # 袖子举起来
FLOP = Arm("shoulder", (.230, -.235, .180), (.5, -.6, -.7), (.60, -.10, .75), (-.2, -.95, 0), TUCK, 2)       # 袖子甩下去


# 站着打瞌睡：慢慢往下沉，两只袖子一前一后耷拉着，头点到胸口、眼睛合上了；猛地惊醒，右边袖子甩到肩高，踮了一下脚；瞄一眼旁边有没有人看见，又歪回去。
@move("Stand_deepseek", who="deepseek", face=((0, "sleepy"), (5.55, "asleep"), (6.02, "surprised"), (7.2, "sleepy")))
def stand(b):
    sink = S.but(hips=(.002, -.055, .016), pelvis=(10, 0, -.8), spine=(19, 2, -3), head=(12, -4, 16), r=S.r.but(knee=-.34), l=S.l.but(knee=-.42),
                 L=Arm("shoulder", (.095, -.360, .165), (.8, .1, -.7), (-.10, -1, .35), (-.80, -.2, -.5), Grip(.30, .38, .46, .54, .3, .5), -9), R=Arm("shoulder", (.185, -.320, .045), (.7, .1, -.8), (.45, -1, .10), (-.65, -.55, -.1), Grip(.26, .34, .42, .50, .3, .5), -6))
    nod = sink.but(hips=(.002, -.066, .020), spine=(23, 2, -3.5), head=(25, -4, 18))
    jolt = S.but(hips=(0, .012, -.006), pelvis=(1, 0, 0), spine=(-6, 0, 0), head=(-8, 3, -3), l=S.l.but(heel=20), r=S.r.but(heel=14),
                 L=Arm("shoulder", (.215, -.320, -.020), (.6, -.1, -.8), (.66, -.70, .29), (-.75, -.60, .26), Grip(.05, .08, .12, .20, .1, .5, .45), 9), R=Arm("shoulder", (.235, -.050, .120), (.5, -1, -.4), (.51, .70, .49), (-.30, -.75, .60), Grip(.25, .30, .36, .44, .25, .5, .25), 12))
    down = jolt.but(hips=(0, -.012, -.004), l=S.l, r=S.r); peek = S.but(hips=(.002, -.010, .002), spine=(1, -3, .4), head=(1, -20, 3), L=S.L.move(x=-.02, y=-.01), R=S.R.move(x=-.01))
    return Loop(13.4, [K(0, S), K(2.2, S.add(head=(1, 0, 1))), K(5.2, sink), K(5.82, nod, "in"), K(6.12, jolt, "out"), K(6.27, down, "in"), K(6.62, down.add(head=(1, 0, 0), R=(0, -.07, 0))), K(7.3, S.but(head=(1, 0, 1))), K(8.2, peek), K(9.3, peek.add(head=(1, 2, 1))), K(10.6, S)], alive(.7, 4.4))

# 说话：先懒懒地把一只袖子甩两下；被顶了一句忽然来劲，两只袖子一上一下飞快地扑腾，往身后一甩，下巴一抬扭过头去；最后摊开袖子，歪着头，随你怎么想。
@move("Talk_deepseek", who="deepseek", face=((0, "sleepy"), (2.85, "angry"), (5.6, "sleepy"), (6.75, "smug"), (8.3, "sleepy")))
def talk(b):
    lazy = S.but(hips=(.002, -.014, .004), spine=(3, -2, .2), head=(2, -4, 5), R=PAW.move(x=.005, y=-.050, z=-.005)); flick = lazy.but(spine=(4, -3, .2), head=(5, -2, 3), R=FLOP)
    one = S.but(hips=(.002, -.004, .002), spine=(-1, 1, .2), head=(-2, 2, 4), L=FLOP.move(y=.020), R=PAW); two = S.but(hips=(.002, -.014, .004), spine=(2, -1, .2), head=(1, -2, 6), L=PAW.move(y=-.020), R=FLOP)
    huff = S.but(hips=(.002, -.004, -.004), spine=(-5, -9, .3), head=(-12, -26, -6), L=Arm("shoulder", (.200, -.310, -.150), (.6, .1, -.6), (.57, -.82, -.04), (-.81, -.57, .11), TUCK, 6), R=Arm("shoulder", (.275, -.190, -.015), (.6, .1, -.6), (.40, -.80, .42), (-.96, -.26, -.03), TUCK, 8))
    open_ = Grip(.10, .16, .22, .28, .1, .5, .3)
    so = S.but(spine=(0, 2, -.4), head=(3, 5, -13), L=Arm("shoulder", (.225, -.225, .115), (.1, -1, -.3), (.84, -.37, .39), (.02, .75, .67), open_, 10), R=Arm("shoulder", (.240, -.100, .100), (.1, -1, -.3), (.95, .06, .29), (-.23, .76, .61), open_, 13))
    return Loop(9, [K(0, S), K(.45, S.add(head=(3, 0, -1))), K(.95, lazy), K(1.27, flick), K(1.60, lazy.add(R=(0, -.02, 0))), K(1.90, flick), K(2.43, S), K(2.85, S.add(spine=(3, 0, 0), head=(5, 0, -3))), K(3.10, one, "out"), K(3.36, two), K(3.62, one), K(3.88, two), K(4.14, one), K(4.50, huff, "out"),
                    K(5.15, huff.add(head=(1, 1, 1))), K(5.76, S), K(6.35, S.add(spine=(3, 0, 0), head=(4, 0, -4), shrug=-2)), K(6.85, so, "out"), K(7.75, so.add(head=(1, -1, -1))), K(8.45, S.add(head=(2, 0, 0)))], alive(.6, 4.5))

# 坐着：缩成一团，两只袖子一里一外叠在腿上，脚尖碰着脚尖；头越垂越低，眼睛合上了，惊一下，右边袖子弹到胸前，又歪到另一边接着困。
@move("Sit_deepseek", seat=True, who="deepseek", on=("chair",), face=((0, "sleepy"), (3.15, "asleep"), (3.52, "surprised"), (4.2, "sleepy")))
def sit(b):
    s = b.sit.but(hips=(0, -.378, -.050), pelvis=(-4, 0, 0), spine=(16, 0, -1), head=(5, -3, 10), l=Leg(.030, .300, -20, 0, -.10), r=Leg(.034, .280, -16, 0, -.08),
                  R=Arm("root", (.030, .640, .165), (1, .15, -.60), (-.76, -.21, .62), (.16, -.98, -.13), TUCK, 7), L=Arm("root", (.030, .635, .275), (1, .05, -.70), (-.35, -.71, .61), (.36, -.70, -.62), Grip(.30, .38, .46, .54, .35, .7), 7))
    low = s.but(spine=(22, -1, -1.5), head=(17, -6, 16)); other = s.but(spine=(15, 2, .5), head=(2, 7, -6))
    jolt = s.but(spine=(8, 0, 0), head=(-6, 0, 2), l=s.l.but(heel=8), r=s.r.but(heel=5),
                 L=Arm("root", (.120, .690, .225), (1, -.10, -.70), (-.40, -.62, .67), (.22, -.78, -.59), TUCK, 13), R=Arm("root", (.185, .905, .170), (.6, -1, -.3), (-.15, .80, .55), (-.55, -.35, .75), Grip(.20, .26, .32, .40, .3, .5, .2), 14))
    return Loop(9.6, [K(0, s), K(2.9, low), K(3.35, low.add(head=(8, 0, 1)), "in"), K(3.60, jolt, "out"), K(4.2, s.but(spine=(15, 0, 0), head=(1, 1, 1))), K(5.3, other), K(7.3, other.add(head=(3, 1, -1))), K(8.5, s)], alive(.7, 4.8))

# 趴在桌上睡：脸侧着枕在交叠的胳膊上，朝着镜头那边，背随呼吸起伏；睡到一半手指动一下，脸在袖子上蹭一蹭。
def _nap(b):
    return b.sit.but(hips=(0, -.372, -.062), pelvis=(22, 0, 0), spine=(56, -3, 4), head=(8, -22, 62), l=b.sit.l.but(x=.045, z=.24, yaw=-12), r=b.sit.r.but(x=.05, z=.33, yaw=-16, heel=0),
                     L=Arm("root", (.030, .760, .440), (1, .15, -.10), (-1, -.05, .10), (0, -1, .06), REST, 6), R=Arm("root", (.020, .812, .425), (1, -.35, -.10), (-1, -.10, .25), (-.10, -1, .10), Grip(.18, .24, .30, .36, .3, .5), 5))

@move("SitNap", pose="sit_nap", seat=True, desk=True, who="deepseek", on=("chair", "desk"), face="asleep")
def nap(b):
    def breath(t, T): w = wave(t, T, 2); return dict(pelvis=(-5 * w, 0, 0), spine=(1.5 * w, 0, 0), shrug=5 * w)
    return Loop(9.6, _nap(b), breath, pulse(6.3, 1.1, head=(1, 4, -3)), pulse(6.0, .6, gripR=(.22, .20, .18, .16, .1, 0, 0)))

# 被点名：手指先动一下，头抬起来一点又沉回去，第二次才撑着桌子坐直；眼睛闭着，拿袖口揉一揉，手落回桌上还愣着，头歪在一边。
@move("Wake", act="wake", upper=False, seat=True, desk=True, who="deepseek", on=("chair", "desk"), face=((0, "asleep"), (.80, "sleepy"), (1.40, "asleep"), (2.05, "sleepy"), (3.40, "asleep"), (4.30, "sleepy")), in_=.25, out_=.4)
def wake(b):
    p = _nap(b); try_ = p.but(spine=(48, -2, 3), head=(8, -10, 34))
    lift = p.but(hips=(0, -.375, -.080), pelvis=(14, 0, 0), spine=(32, 2, 5), head=(16, -6, 26), r=b.sit.r.but(x=.04, z=.33, y=.035),
                 L=Arm("root", (.130, .752, .345), (1, .05, -.75), (-.60, -.08, .85), (-.05, -1, .05), Grip(.06, .10, .14, .20, .2, .3, .25), 11), R=Arm("root", (.205, .752, .440), (1, -.10, -.55), (-.35, -.05, 1), (-.05, -1, .02), REST, 3))
    up = b.table.but(pelvis=(-1, 0, 0), spine=(11, 1, 1.5), head=(8, -5, 18), l=b.sit.l.but(x=.064, z=.27, yaw=-4, y=.030),
                     L=Arm("root", (.150, .752, .340), (1, -.05, -.60), (-.45, -.05, 1), (-.05, -1, .05), REST, 1), R=Arm("shoulder", (.060, -.170, .215), (1, -1, -.2), (-.48, -.16, .86), (-.62, -.63, -.47), Grip(.66, .72, .78, .84, .5, .8), 3))
    rub = up.but(l=b.table.l, spine=(11, 3, 0), head=(9, 6, 14), R=Arm("head", (.080, -.004, .156), (1, -1, .2), (-.40, .92, 0), (-.1, 0, -1), Grip(.78, .82, .86, .90, .6, .9), 6)); there = rub.add(R=(-.022, -.008, 0), head=(2, 0, -5))
    down = up.but(l=b.table.l, R=b.table.R.but(at=(.110, .750, .290), fingers=(-.70, -.10, .70)), head=(6, 2, 13))
    return Keys(K(0, p), K(.30, p.add(gripR=(.25, .24, .22, .2, .1, 0, 0), head=(0, 1, -1))), K(1.05, try_, "out"), K(1.60, p.add(spine=(-2, 0, 0), head=(0, 1, -3)), "in"), K(2.35, lift), K(2.95, up, "out"), K(3.45, rub), K(3.68, there), K(3.91, rub.add(R=(.006, .003, 0))), K(4.14, there),
                K(4.75, down), K(5.4, b.table.but(head=(3, 0, 7))), lag=dict(head=.08, arms=.02))

# 硬撑着：头一点，惊一下抬回来；再点得更深，右边胳膊往前滑出去，抬得更少；第三回没再抬起来，慢慢趴下去，脸在胳膊上蹭一下，睡了。
@move("DozeOff", act="doze_off", upper=False, seat=True, desk=True, who="deepseek", on=("chair", "desk"), face=((0, "sleepy"), (.50, "asleep"), (.78, "surprised"), (1.30, "sleepy"), (1.62, "asleep"), (1.98, "sleepy"), (2.55, "asleep")), in_=.3, out_=.1)
def doze_off(b):
    s, p = b.table, _nap(b)
    nod1 = s.but(pelvis=(5, 0, 0), spine=(15, 0, 1), head=(22, -8, 15)); up1 = s.but(pelvis=(0, 0, 0), spine=(5, 1, 0), head=(-6, -3, -4), L=s.L.but(shrug=6), R=s.R.move(x=.010, y=.045, z=-.020).but(shrug=9))
    nod2 = s.but(hips=(0, -.376, -.075), pelvis=(10, 0, 0), spine=(31, -1, 3), head=(30, -14, 26), R=s.R.but(at=(.150, .752, .350), fingers=(-.45, -.10, .90))); up2 = nod2.but(pelvis=(7, 0, 0), spine=(18, 0, 1.5), head=(7, -9, 12))
    fall = s.but(hips=(0, -.373, -.082), pelvis=(17, 0, 0), spine=(43, -2, 4), head=(17, -18, 45), L=p.L.move(x=.015, y=.004, z=-.055), R=p.R.move(x=.016, y=.004, z=-.060), l=s.l, r=b.sit.r.but(x=.04, z=.33, y=.035))
    return Keys(K(0, s), K(.62, nod1, "in"), K(.82, up1, "out"), K(1.15, up1.but(R=s.R.but(shrug=5)).add(head=(4, 0, 2))), K(1.80, nod2, "in"), K(2.03, up2, "out"), K(2.80, fall, "in", go=True), K(3.40, p.but(l=b.sit.l.but(x=.064, z=.27, yaw=-4, y=.030)).add(spine=(2, 0, 0), head=(2, 3, -4))), K(3.95, p), lag=dict(head=.04, arms=0, grips=.04))

# 坐在台阶上吃饭：左手托着比脸还大的一盒白米饭，右手筷子插进饭山里夹一口、张嘴送进去，筷子停在下巴边，闭着眼睛笑眯眯地嚼；第三口嚼着嚼着，含着筷子就忘了，抬头发了会儿呆。
_STICKS = Held("cook_chopsticks", "R", (-.014, .006, .032), (35.9, -11.3, 5.1), .66)
_CHOP = Grip(.40, .46, .62, .74, .42, .75)
_BITES = (0, 2.4, 4.6, 8.2)                               # 四口各从第几秒开始
_BITE = Held("rice_bite", "R", (-.0397, .1087, .1027), (35.9, -11.3, 95.1))     # 筷子头夹着的一口饭，跟着上面那双筷子
def _box(id): return Held(id, "L", (-.0355, .0429, .0279), (-73.7, 115.7, 81.8))
def _eat(b):
    """返回：筷子悬在饭上、插进饭里、送到嘴边、嚼着。"""
    s = b.sit.but(hips=(0, -.378, -.055), pelvis=(-3, 0, 0), spine=(13, 0, -1), head=(12, 0, 5), l=Leg(.038, .285, -14, 6, -.13), r=Leg(.042, .302, -9, 0, -.10),
                  L=Arm("root", (.112, .681, .200), (.6, -1, -.5), (-.36, .04, .93), (-.31, .95, -.04), Grip(.03, .05, .07, .11, 0, -.2, -.4), 2), R=Arm("root", (.237, .867, .141), (.6, -1, -.2), (-.42, .45, .79), (-.49, -.83, .20), _CHOP))
    bite = s.but(spine=(15, 0, -1), head=(7, -2, 3), R=Arm("head", (.219, -.114, .175), (1, -.90, .15), (-.71, .65, .27), (-.60, -.35, -.72), _CHOP, 5))
    return s, s.but(R=s.R.move(x=-.011, y=-.047, z=-.003)), bite, bite.but(spine=(11, 0, .5), head=(8, 1, 5), R=bite.R.but(at=(.223, -.147, .150), fingers=(-.66, .62, .42), palm=(-.62, -.40, -.67)))

@move("EatBox", pose="eat_box", seat=True, who="deepseek", on=("step",), held=(_box("lunchbox_rice"), _STICKS, *(replace(_BITE, when=(round(t + .60, 2), round(t + 1.24, 2))) for t in _BITES)), face=[(round(t + d, 2), n) for t in _BITES for d, n in ((0, "neutral"), (.85, "excited"), (1.40, "relief"), (2.15, "distant" if t == 4.6 else "neutral"))])
def eat_box(b):
    s, dig, bite, chew = _eat(b); away = bite.but(spine=(8, -2, 0), head=(-2, -13, 8), R=bite.R.but(at=(.219, -.122, .154), fingers=(-.69, .64, .35), palm=(-.61, -.38, -.70))); keys = []
    for t in _BITES:
        keys += [K(t, away.add(head=(1, -1, 1)) if t == 8.2 else chew), K(t + .32, s), K(t + .50, dig, "in"), K(t + .66, dig.add(R=(-.010, .003, -.010))), K(t + 1.12, bite), K(t + 1.32, bite.add(head=(2, 0, 0))), K(t + 1.66, chew, "out")] + ([K(6.70, chew), K(7.25, away)] if t == 4.6 else [])
    return Loop(10.4, keys, alive(.5, 5.2), pulse([t + d for t in _BITES for d in (1.84, 2.10)] + [7.30, 7.58], .16, head=(1.5, 0, 0)), lag=dict(arms=0, head=0, spine=0))

# 最后一口：送进嘴，闭着眼嚼完，肩膀一松，筷子搭到空饭盒的角上，右手松开、落回腿上；头慢慢抬起来，看着远处发呆。筷子 1.90 秒从右手换到饭盒上，挂在托盒子的左手里跟着走。
@move("LastBite", act="last_bite", seat=True, upper=False, who="deepseek", on=("step",), held=(_box("lunchbox_empty"), replace(_BITE, when=(0, .57)), replace(_STICKS, when=(0, 1.90)), Held("cook_chopsticks", "L", (-.0834, .0764, .1124), (46.7, 170.9, 53.9), .66, (1.90, 9))),
      face=((0, "neutral"), (.20, "excited"), (.72, "relief"), (1.75, "neutral"), (2.9, "distant")), in_=.25, out_=.6)
def last_bite(b):
    s, _, bite, chew = _eat(b); lap = Arm("root", (.150, .660, .105), (.9, -.1, -.5), (-.66, -.26, .70), (-.05, -.96, -.28), Grip(.34, .40, .46, .54, .4, .6), -4)
    lay = s.but(spine=(10, 0, 0), head=(13, -4, 3), R=Arm("root", (.138, .782, .225), (.6, -1, -.2), (-.219, .320, .922), (-.712, -.698, .073), _CHOP)); let = lay.but(R=lay.R.but(grip=REST))
    far = s.but(pelvis=(-5, 0, 0), spine=(3, -4, -.5), head=(-9, -16, 6), L=s.L.move(y=-.012).but(shrug=-4), R=lap)
    return Keys(K(0, s), K(.45, bite), K(.65, bite.add(head=(2, 0, 0))), K(.98, chew, "out"), K(1.35, chew.add(head=(1, 0, 0))), K(1.80, lay), K(2.00, let), K(2.20, let.add(R=(.034, .030, -.035)), go=True),
                K(2.44, let.but(R=lap.but(at=(.205, .740, .130), fingers=(-.10, -.10, 1))), go=True), K(2.74, lay.but(head=(10, -6, 4), R=lap)), K(3.30, far), K(4.5, far.add(spine=(1, 0, 0), head=(-1, -1, 1))), layers=(pulse((.92, 1.18, 1.44), .16, head=(1.6, 0, 0)),), lag=dict(arms=0, grips=0))

# 鼓着脸：两只袖子往胸前一抱，跺一下脚，头一甩扭过去；憋不住偷看一眼，被看见了又扭回去。
@move("Pout", act="pout", upper=False, who="deepseek", face=((0, "pout"), (.84, "angry"), (1.60, "pout"), (2.10, "angry"), (2.75, "pout")))
def pout(b):
    pre = S.but(spine=(5, 0, 0), head=(6, 4, 4), L=S.L.move(x=.010, y=.03, z=.05), R=S.R.move(x=.010, y=.04, z=.05))
    huff = S.but(hips=(.002, -.006, -.006), pelvis=(2, 8, -.4), spine=(-6, 12, .5), head=(-11, -36, -7), L=Arm("chest", (-.060, -.185, .170), (1, -.75, -.05), (-1, .10, -.25), (.05, -.45, -1), TUCK, 11), R=Arm("chest", (-.130, -.122, .131), (1, -.50, .60), (-1, .16, -.45), (.05, -.32, -1), Grip(.24, .28, .34, .42, .45, .65, .05), 12))
    hug = huff.but(hips=(.002, -.018, 0), pelvis=(3, 4, -.4), spine=(3, 2, .3), head=(6, -2, 3)); peek = huff.but(spine=(-1, 7, .5), head=(4, -6, 6))
    lift = hug.but(hips=(-.012, -.010, 0), l=S.l.but(y=.058, z=S.l.z - .02, heel=24, knee=-.12)); cross = lambda p: p.but(L=huff.L.but(at=(.000, -.185, .180), fingers=(-.90, .05, .35), palm=(-.10, -.75, -.65)), R=huff.R.but(at=(.000, -.110, .235), fingers=(-.85, .05, .45), palm=(-.10, -.75, -.65)))      # 右袖从前面绕过左袖
    return Keys(K(0, S), K(.16, pre), K(.42, cross(hug)), K(.58, lift), K(.74, hug, "in"), K(.96, huff, "over"), K(1.42, huff.add(spine=(1, 0, 0), head=(2, 1, 0), shrug=-2)), K(1.66, peek, "out"), K(1.96, peek.add(head=(1, 1, 1))), K(2.14, huff.add(head=(-1, -4, -1)), "out"), K(2.42, huff), K(2.66, cross(huff.but(head=(-4, -20, -2)))), K(3.10, S))

# 站起来拍裙子：左手绕到身后拍两下，扭头看看拍干净没有；低头看见身前还沾着饭粒，右边袖子在裙子上拂两下，直起来，完事又困了。
@move("PatSkirt", act="pat_skirt", upper=False, who="deepseek", face=((0, "neutral"), (1.75, "sleepy")))
def pat_skirt(b):
    g = Grip(.10, .14, .20, .26, .3, .5); back = Arm("hips", (.176, .078, -.147), (1, .10, -.80), (-.15, -.97, -.22), (-.84, -.05, .53), g, 2); off = Arm("hips", (.350, .085, -.070), (.7, -.2, -.8), (.70, -.75, -.10), (-.65, -.70, .20), g, 6)
    left = S.but(hips=(0, -.020, .012), pelvis=(15, -10, 0), spine=(17, -20, 1), head=(4, -36, 9), L=off)
    front = S.but(hips=(-.004, -.026, -.010), pelvis=(18, 1, -.6), spine=(25, 3, -1.5), head=(15, 0, 6), R=Arm("hips", (.085, .095, .245), (1, .1, -.5), (-.50, -.90, .25), (-.10, .30, -1), g, 2))
    flick = front.but(spine=(23, 4, -1.5), head=(13, 0, 6), R=Arm("hips", (.290, .115, .215), (1, .1, -.5), (.60, -.85, .35), (-.55, -.40, -.7), g, 5))
    return Keys(K(0, S), K(.30, left, "out"), K(.42, left.but(L=back), "in"), K(.56, left), K(.68, left.but(L=back), "in"), K(.84, left.add(head=(1, -4, 1))), K(1.16, front, "out"), K(1.34, flick), K(1.50, front), K(1.70, flick.add(spine=(-3, 0, 0), R=(.030, .050, -.015), shrugR=3), "out"), K(2.25, S), lag=dict(arms=0, grips=0))

# 「完毕。」下巴一收，手刀往下一劈，停住，自己觉得挺利落。左边的袖子不动。
@move("Done", act="done", who="deepseek", face=((0, "neutral"), (.63, "smug")))
def done(b):
    blade = Grip(.03, .04, .06, .09, .55, .85, -.7)
    up = S.but(hips=(.002, -.004, -.004), spine=(-3, 6, .2), head=(-8, 2, 4), R=Arm("shoulder", (.175, .110, .170), (.8, -1, -.2), (-.20, 1, .15), (-.80, -.10, -.55), blade, 9))
    cut = S.but(hips=(.002, -.022, .006), spine=(9, -8, .2), head=(9, -1, 6), R=Arm("shoulder", (.000, -.110, .285), (1, -.35, .40), (-.90, -.15, .42), (-.44, -.20, -.88), blade, 3))
    return Keys(K(0, S), K(.32, up), K(.52, cut, "in"), K(.63, cut.add(R=(0, .012, 0), head=(-2, 0, 0))), K(1.02, cut.add(R=(0, .006, 0), head=(-1, 0, 2))), K(1.52, S), lag=dict(arms=0, head=.02))

# 听见「胖」字：头先弹起来，左手一拍桌子坐直，右手指过去，气鼓鼓停住，慢慢收回来。
@move("Hey", act="hey", upper=False, seat=True, desk=True, who="deepseek", on=("chair", "desk"), face=((0, "surprised"), (.38, "angry")), hit=[.40], in_=.08)
def hey(b):
    s = b.table; slap = Arm("root", (.175, .744, .335), (1, -.05, -.6), (-.12, -.06, 1), (-.05, -1, 0), Grip(.02, .04, .07, .12, .1, .1, .5), 7)
    perk = s.but(hips=(0, -.366, -.075), pelvis=(-2, 0, 0), spine=(-3, 5, 0), head=(-8, 2, -4), L=Arm("root", (.170, .985, .300), (1, -.40, -.5), (-.15, .60, .8), (-.1, -1, .4), OPEN, 7), R=Arm("root", (.165, .860, .290), (1, -.8, -.4), (-.45, .30, .85), (-.50, -.85, .05), SOFT, 5))
    bang = s.but(hips=(0, -.368, -.062), pelvis=(6, 0, 0), spine=(12, 5, 0), head=(4, 0, 0), L=slap, R=Arm("shoulder", (.120, -.120, .190), (.8, -1, -.2), (-.05, .60, .80), (-.75, -.35, .30), FIST, 6))
    point = s.but(hips=(0, -.366, -.060), pelvis=(6, -5, 0), spine=(14, -13, 1), head=(-3, 6, -7), L=slap, R=Arm("shoulder", (.300, .060, .260), (.17, -1, -.14), (.65, .42, .64), (-.15, -.59, .79), Grip(0, .95, .97, .97, .7, .95), 7))
    return Keys(K(0, s), K(.24, perk, "out"), K(.40, bang, "in"), K(.65, point, "out"), K(1.30, point.add(spine=(-1, 0, 0), R=(0, -.008, -.006))), K(2.00, s), layers=(shake(.68, 1.25, 8, head=(.7, 0, 0)),), lag=dict(arms=0, head=0, grips=0))

# 走路：脚拖着地，慢吞吞的，背塌着，头歪着；两只袖子还是往外张着，跟着步子一前一后地晃。
@move("Walk_deepseek", who="deepseek", face="sleepy")
def shuffle(b):
    def sleeves(p, q):
        def arm(a, ph, up): w, late = math.cos(2 * math.pi * (q + ph)), math.cos(2 * math.pi * (q + ph - .16)); return a.but(at=(a.at[0] - .005, a.at[1] + up, .055 + .072 * w), fingers=(.55, -1, .20 + .50 * late), shrug=-3 + .8 * w)
        return p.but(L=arm(S.L, .46, 0), R=arm(S.R, -.04, .025))
    return walk(b, time=1.2, speed=1.0, stance=.68, width=.054, yaw=-7, knee=-.16, lift=.020, strike=2, push=24, bob=.010, sway=.014, twist=5, drop=2.5, lean=4, chest=3, nod=2.5, hips=-.024, head=(7, 0, 9), spine=(9, 0, 0), upper=sleeves, drag=.6)

# 快跑：腿短步子碎，一颠一颠的，身子往前扑；两只长袖子跟着步子前后甩，肘张得比别人开，后面那只甩得老高。
@move("Run_deepseek", who="deepseek")
def run(b):
    from .run import stride, RUN, KNOT
    legs = ((.08, -20, 42, 70), (.16, -13, 72, 78), (.26, 0, 98, 80), (.39, 18, 108, 76), (.53, 34, 104, 62), (.67, 47, 86, 36), (.79, 48, 58, 13), (.90, 40, 36, 0))
    return stride(b, **{**RUN, "time": 16 / 30, "speed": 3.9, "land": .17, "leave": -.40, "bob": 1.0, "leg": legs}, width=.042, yaw=-3, lean=(14, 24), twist=9, head=(-8, 0, 0),
                  arm=dict(size=(.190, .186), reach=(34, 60), bend=(62, 96), out=24, inn=(-10, 10), grip=KNOT))
