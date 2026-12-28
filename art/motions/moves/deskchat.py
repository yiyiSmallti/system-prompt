"""ChatGPT 和 Claude 坐着说话。各从自己坐着的那副起、回到那副，胯和腿脚一直不动，只动上身。
程序从 0、2.16、5.12 秒里随便挑一处开口，这三处两手都收着；中间三段比划，一段大两段小。"""
from k import *
from moves import chatgpt as gpt, claude


def _seat(sitting, b):
    """她自己坐着的那副。"""
    return sitting(b).keys[0].pose


# ChatGPT 坐在桌前说话：竖起食指「第一」，凑近些添上中指「第二」；掌心朝上往对方那边请一下；左小臂横到身前，右手食指点一下腕上的终端，手叠回去，直起身冲人笑笑。
@move("SitTableTalk_chatgpt", seat=True, desk=True, who="chatgpt", on=("chair", "desk"), face="smile")
def table_gpt(b):
    a = _seat(gpt.sit_table, b); rise = Arm("chest", (.135, -.085, .275), (.60, -1, -.40), (-.55, .25, .80), (-.80, -.30, -.50), Grip(.22, .30, .38, .46, .24, .40, -.50))
    up = lambda at, f, grip, spine, head: a.but(spine=spine, head=head, R=Arm("chest", at, (.30, -1, -.45), f, (-.30, -.10, .95), grip, 1))
    fist = up((.212, -.022, .172), (.02, 1, .18), Grip(.78, 1.0, 1.05, 1.08, .75, .70, -.4), (3, 2, .6), (0, 1, 4)); one = up((.215, -.008, .174), (.04, 1, .16), Grip(.03, 1.05, 1.08, 1.10, 1.0, 1.0), (2, 2, .6), (0, 2, 5)); two = up((.222, -.004, .186), (.10, 1, .14), Grip(.02, .05, 1.05, 1.08, 1.05, 1.0, .60), (11, 6, .5), (1, 6, -5))
    tick = lambda p: p.add(R=(.002, -.013, .013), head=(3.2, 0, 0), spine=(.8, 0, 0)); sink = lambda p: p.add(R=(.002, -.005, -.003), head=(.5, .5, .3))
    off = a.but(R=a.R.move(.018, .034, -.004).but(fingers=(-.88, -.06, .36), palm=(-.18, -1, .02)))
    flip = Arm("chest", (.185, -.065, .262), (.40, -1, -.45), (-.05, .35, .94), (-.98, .06, -.12), Grip(.18, .25, .33, .42, .20, .36, -.45))
    give = a.but(spine=(13, 4, .3), head=(2, 4, -5), R=Arm("chest", (.268, -.075, .185), (.10, -1, -.55), (.74, .52, .42), (-.50, .84, -.10), Grip(.06, .13, .22, .32, .14, .28, -.35)))
    wrist = Arm("chest", (.030, -.072, .255), (1, -.85, -.05), (-.90, .10, .42), (-.06, -.82, .56), Grip(.08, .12, .17, .23, .20, .50, -.65)); tap = Arm("chest", (.106, -.008, .200), (1, -.82, -.31), (-.74, -.45, .49), (-.43, -.24, -.87), Grip(.05, .78, .90, .98, .85, .85, -.40))
    touch = a.but(spine=(4, -5, 1.6), head=(10, -7, 7), L=wrist, R=tap); look = touch.but(head=(8, -7, 7), R=tap.move(.012, .028, -.004)); half = wrist.move(.030, -.050, .002)
    lift = Arm("chest", (.185, -.040, .225), (.80, -.85, -.36), (-.55, .10, .83), (-.76, -.22, -.48), Grip(.22, .55, .62, .68, .45, .50, -.40)); aside = a.R.move(.075, .066, -.012).but(fingers=(-.80, -.02, .58))
    smile = a.but(spine=(2, -4, .9), head=(-.5, 3, 6.5))
    return Loop(8, [K(0, a), K(.10, off, go=True), K(.25, a.but(R=rise, head=(1, -1, 5)), go=True), K(.47, fist), K(.60, tick(one), "out"), K(.77, one), K(1.02, sink(one)), K(1.17, tick(two), "out"), K(1.36, two), K(1.60, sink(two)), K(1.84, a.but(R=rise, spine=(7, 3, .6), head=(1, 1, 0)), go=True), K(2.00, off, go=True), K(2.13, a), K(2.30, a),
                    K(2.42, off, go=True), K(2.65, a.but(R=flip, spine=(8, 3, .5), head=(2, 0, 1)), go=True), K(3.00, give), K(3.20, give.add(R=(.004, -.013, .008), head=(2.6, 0, .4)), "out"), K(3.46, give.add(R=(.005, .002, 0))), K(4.16, give.add(R=(.006, -.002, 0), head=(-.4, .8, -.6))), K(4.56, a.but(R=flip, spine=(8, 3, .5), head=(2, 0, 0)), go=True), K(4.83, off, go=True), K(5.03, a), K(5.24, a),
                    K(5.36, off, go=True), K(5.56, a.but(R=lift, L=a.L.move(.003, .012, -.006), head=(5, -5, 4)), go=True), K(5.78, a.but(R=tap.move(.050, .034, .008), L=half, spine=(4.5, -2, .7), head=(8, -7, 5)), go=True), K(6.02, look), K(6.16, touch, "out"), K(6.32, look, "out"), K(6.50, look.add(R=(.004, .004, 0), head=(-.6, .6, .3))),
                    K(6.68, look.but(R=lift, L=half, spine=(3.4, -3.6, .9), head=(5, -4, 6)), go=True), K(6.88, smile.but(R=aside, L=a.L.move(0, .001, 0), spine=(2.8, -3.8, .9), head=(2.5, -1, 6.2)), go=True), K(7.12, smile), K(7.60, smile.add(head=(-.4, .6, .4)))], alive(.5, 3.7))


# Claude 坐在桌前说话：左手一直搭在合着的书上。右手从桌沿翻开，掌心朝上轻轻一摊；食指在封面上点两下，点完抬眼看着你；推一下眼镜，再搭回桌沿。
@move("SitTableTalk_claude", seat=True, desk=True, who="claude", on=("chair", "desk"), held=MOVES["SitTable_claude"]["held"], face="neutral")
def table_claude(b):
    a = _seat(claude.sit_table, b); roll = a.but(spine=(5.5, .5, -1), head=(3, 6, 4), R=Arm("root", (.215, .785, .235), (.35, -1, -.45), (.08, .20, .97), (-.98, .10, -.12), Grip(.10, .15, .21, .28, .16, .40, -.48)))
    give = a.but(spine=(9, 4, -.5), head=(1.5, 7.5, 3.5), R=Arm("root", (.250, .790, .215), (.10, -1, -.55), (.72, .42, .55), (-.46, .88, -.05), Grip(.05, .10, .17, .26, .10, .22, -.45)))
    point = lambda up, f=(-.60, -.38, .70), **k: a.but(R=claude._put(claude.INDEX, (.008, .7725 + up, .460), f, (-.30, -.88, -.38), Grip(.14, .80, .92, 1.0, .62, .80, -.40), (.8, -1, -.35)), **k)
    off, tap = point(.026, (-.60, -.22, .74), spine=(12.5, -2, -.8), head=(10, 2, 2)), point(0, spine=(12.5, -2, -.8), head=(12, 2, 2)); over = a.but(R=Arm("root", (.175, .830, .290), (.7, -1, -.4), (-.36, -.10, .93), (-.22, -.95, -.20), Grip(.14, .40, .48, .55, .35, .65, -.45)), spine=(8.5, 0, -1), head=(8, 3, 3))
    push = a.but(spine=(1.5, 0, -1.4), head=(5, 5, 7), R=max((k.pose.R for k in claude.glasses(b).keys if k.pose.R.on == "head"), key=lambda r: r.at[1])); near = push.but(head=(7, 4, 6), R=push.R.move(.004, -.016, .012)); up = a.but(R=claude.UP, spine=(3, 0, -1.3), head=(4, 4, 6))
    return Loop(8, [K(0, a), K(.30, roll, go=True), K(.66, give), K(.88, give.add(R=(.003, -.010, .006), head=(2.2, 0, .4)), "out"), K(1.15, give.add(R=(.004, .001, 0))), K(1.55, give.add(R=(.005, -.002, 0), head=(-.4, .8, -.5))), K(1.84, roll, go=True), K(2.10, a), K(2.28, a),
                    K(2.54, over, go=True), K(2.80, off), K(2.93, tap, "out"), K(3.08, off), K(3.21, tap, "out"), K(3.56, point(0, spine=(11.5, -2, -.6), head=(4, 6, 3))), K(4.30, point(0, spine=(11, -1.4, -.6), head=(.6, 7.8, 3.9))), K(4.62, over.but(head=(3, 6, 4)), go=True), K(5.03, a), K(5.24, a),
                    K(5.52, up, go=True), K(5.84, near), K(5.97, push, "out"), K(6.75, push.add(head=(-.8, .8, .3))), K(7.08, up, go=True), K(7.42, a.but(R=a.R.move(.012, .030, -.004).but(fingers=(-.42, .06, .90)), spine=(4.5, -.6, -1.2), head=(3.6, 4.6, 5)), go=True), K(7.70, a)], alive(.5, 3.7))


# ChatGPT 坐着说话，手从腿上叠着的地方起：右手按一下胸口，点个头；右手往右摊开「一方面」，左手再抬高些往左摊开「另一方面」，头跟着从这边歪到那边；两掌在胸前轻轻一合「那就这么定了」，叠回去。
@move("SitTalk_chatgpt", seat=True, who="chatgpt", on=("chair",), face="smile")
def lap_gpt(b):
    a = _seat(gpt.sit, b); off = a.but(R=a.R.move(.016, .048, .004).but(fingers=(-.80, -.28, .44), palm=(-.24, -.62, -.72)))
    near = a.but(spine=(1, .5, .7), head=(2, -1, 5), R=Arm("chest", (.112, -.185, .205), (.85, -.85, -.35), (-.78, .22, .55), (-.28, -.25, -.92), Grip(.16, .22, .28, .35, .22, .48, -.50)))
    mine = a.but(spine=(-1, 0, .8), head=(3, 0, 5), R=Arm("chest", (.076, -.074, .137), (1, -.75, -.25), (-.82, .57, -.02), (-.02, -.05, -1), Grip(.12, .18, .25, .33, .20, .50, -.5), 2))
    side = Arm("chest", (.180, -.180, .225), (.40, -1, -.45), (0, .36, .93), (-.96, .16, -.10), Grip(.16, .22, .28, .34, .22, .32, -.45)); openR, openL = Grip(.06, .13, .22, .32, .14, .28, -.35), Grip(.08, .16, .25, .34, .16, .32, -.35)
    one = a.but(spine=(2, 8, .6), head=(1, 8, -4), R=Arm("chest", (.262, -.120, .185), (.25, -1, -.50), (.74, .46, .48), (-.42, .80, -.05), openR, 1))
    two = a.but(spine=(6, -5, .6), head=(1, -7, 5), R=Arm("chest", (.255, -.210, .160), (.14, -1, -.58), (.74, .20, .62), (-.42, .90, .08), openR), L=Arm("chest", (.245, -.055, .135), (.18, -1, -.50), (.50, .80, .33), (-.84, .48, -.05), openL, 2))
    palm = Grip(.02, .02, .03, .04, .12, .28, -.75); shut = a.but(spine=(4, -1, .8), head=(1, -2, 8), R=Arm("chest", (-.008, -.048, .156), (.6, -1, -.35), (-.310, .852, .422), (-.949, -.308, -.074), palm), L=Arm("chest", (.039, -.057, .152), (.6, -1, -.35), (.310, .852, .423), (-.948, .246, .200), palm))
    soft = Grip(.10, .13, .17, .22, .16, .30, -.55); lead = Arm("chest", (.070, -.040, .185), (.6, -1, -.38), (-.12, .84, .53), (-.98, -.12, -.10), soft); trail = Arm("chest", (.105, -.085, .180), (.6, -1, -.38), (.16, .74, .65), (-.96, .24, .02), soft)      # 合之前、分开以后：右手高一些，早到半拍
    return Loop(8, [K(0, a), K(.10, off, go=True), K(.30, near, go=True), K(.60, mine), K(.84, mine.add(head=(4, 0, .6), spine=(1, 0, 0), R=(0, -.004, 0))), K(1.10, mine), K(1.52, mine.add(head=(-.6, 1, 0))), K(1.80, near, go=True), K(2.00, off, go=True), K(2.13, a), K(2.28, a),
                    K(2.40, off, go=True), K(2.62, one.but(R=side, spine=(1.5, 3, .6), head=(1, 1, 1)), go=True), K(2.94, one), K(3.12, one.add(R=(.004, -.014, .008), head=(2.4, 0, .4)), "out"), K(3.36, one.add(R=(.006, .001, 0), head=(0, -1, .6))),
                    K(3.60, two.but(R=one.R.move(0, -.040, -.006), L=side, spine=(3, 1.5, .6), head=(1, 0, 1)), go=True), K(3.92, two), K(4.10, two.add(L=(.004, -.014, .008), R=(.001, -.004, .002), head=(2.4, 0, -.4)), "out"), K(4.36, two.add(L=(.006, .001, 0), R=(.002, 0, 0), head=(-.3, .8, .4))),
                    K(4.58, two.but(R=two.R.move(-.010, .016, .010), L=side.move(-.010, -.020, .006), spine=(4, -3, .6), head=(1, -4, 4.4)), go=True), K(4.76, a.but(R=side.move(-.010, -.010, .008), L=a.L.move(.012, .018, .008), spine=(2.4, 0, .6), head=(1, -2.4, 4)), go=True), K(4.91, a.but(R=off.R.move(.022, .022, .010)), go=True), K(5.05, a), K(5.24, a),
                    K(5.35, off, go=True), K(5.52, a.but(R=lead.move(.050, -.090, .025), L=a.L.move(.012, .016, .008), spine=(1.8, 0, .7), head=(1, -1, 4)), go=True), K(5.72, shut.but(R=lead, L=trail.move(.030, -.075, .030), spine=(2.6, -.5, .8), head=(0, -1, 5)), go=True), K(5.86, shut.but(R=lead.move(-.040, -.004, -.014), L=trail, spine=(3.4, -.8, .8), head=(0, -1.6, 6.5)), go=True), K(6.02, shut), K(6.18, shut.add(head=(3, 0, .4), R=(0, -.006, .002), L=(0, -.006, .002)), "out"), K(6.40, shut), K(6.86, shut.add(head=(-.5, 1, 1))),
                    K(7.06, shut.but(R=lead, L=trail, spine=(3, -1, .8), head=(0, -2, 4)), go=True), K(7.26, a.but(R=side.move(-.020, .020, 0), L=a.L.move(.030, .040, .020).but(fingers=(-.60, -.12, .79)), spine=(2, 0, .7)), go=True), K(7.44, a.but(L=a.L.move(.002, .004, .002), R=off.R.move(.034, .032, .010)), go=True), K(7.60, off, go=True), K(7.77, a)], alive(.55, 3.7))


# Claude 坐着说话：左手把合着的书压在腿上，一直不动。右手离开书脊，低低地摊开；指节抵着下巴，歪过头去想，想好了转回来看着你，手从下巴底下翻开；拇指食指捏成一个圈，轻轻点两下「准确地说」，再搭回书脊。
@move("SitTalk_claude", seat=True, who="claude", on=("chair",), held=MOVES["Sit_claude"]["held"], face="neutral")
def lap_claude(b):
    a = _seat(claude.sit, b); off = a.but(spine=(2.5, -.4, -1), head=(3.4, 5.6, 3.6), R=Arm("root", (.150, .650, .108), (.7, -.8, -.6), (-.12, -.16, .98), (-.86, -.50, -.10), Grip(.20, .30, .36, .43, .16, .45, -.45)))
    give = a.but(spine=(5, 4, -.6), head=(1, 7, 3), R=Arm("chest", (.225, -.215, .215), (.30, -1, -.45), (.58, .22, .78), (-.40, .90, .08), Grip(.05, .10, .17, .26, .10, .22, -.45)))
    out = a.but(spine=(3, 1.5, -.8), head=(2, 5, 4), R=claude.OUT); up = out.but(R=claude.UP)
    think = a.but(spine=(7, 1, -.6), head=(7, -14, -10), R=next(k.pose.R for k in claude.sit_book(b).keys if k.pose.R.on == "head").move(0, -.010, 0).but(elbow=(.45, -1, .25)))
    tell = a.but(spine=(4, 3, -.8), head=(1, 4, 3), R=Arm("chest", (.250, -.070, .160), (.15, -1, -.50), (.46, .78, .42), (-.62, .62, -.05), Grip(.08, .16, .25, .34, .14, .28, -.45)))
    fine = a.but(spine=(6, 1, -.6), head=(2.5, 6, -4), R=Arm("chest", (.205, -.070, .185), (.25, -1, -.50), (.10, .98, .18), (-.96, .06, .26), Grip(.46, .16, .10, .05, .37, 1.0, -.12)))
    tick = fine.add(R=(.002, -.016, .012), head=(2.6, 0, 0), spine=(.6, 0, 0))
    return Loop(8, [K(0, a), K(.18, off, go=True), K(.40, out, go=True), K(.72, give), K(.92, give.add(R=(.003, -.012, .008), head=(2.2, 0, .4)), "out"), K(1.18, give.add(R=(.005, .001, 0))), K(1.52, give.add(R=(.006, -.002, 0), head=(-.4, .8, -.5))), K(1.76, out, go=True), K(1.95, off, go=True), K(2.12, a), K(2.28, a),
                    K(2.44, off, go=True), K(2.60, out, go=True), K(2.78, up, go=True), K(3.08, think), K(3.60, think.add(head=(.6, -2, -.8))), K(4.00, tell.but(head=(1.5, 0, 1))), K(4.42, tell.add(R=(.004, -.004, .002), head=(-.4, .8, .5))), K(4.67, out, go=True), K(4.87, off, go=True), K(5.05, a), K(5.24, a),
                    K(5.40, off, go=True), K(5.60, out, go=True), K(5.90, fine), K(6.03, tick, "out"), K(6.22, fine), K(6.36, tick, "out"), K(6.60, fine.add(head=(-1.6, 0, .6))), K(7.02, fine.add(head=(-1.8, .8, 1), R=(.001, -.003, 0))), K(7.30, out, go=True), K(7.52, off, go=True), K(7.72, a)], alive(.55, 3.7))
