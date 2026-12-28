"""每日小委托里才用得上的几样：抱着小熊、用羽毛球拍从下往上发球。"""
from k import *
from .carry import feet

# 把小熊搂在怀里：两条胳膊交叉着压在它肚子上，下巴搁在它头顶；左右晃一晃，低头拿脸蹭蹭它，一使劲抱紧了，踮一下脚。走起来接着抱。
# 小熊挂在胸前会跟着身材缩小，抱它的都是孩子，先放大三成，缩完差不多还是原来那么大。
BEAR = Held("teddy_bear", "chest", (0, -.235, .185), (6, 0, 0), 1.3)
@move("HugBear", sex="fm", who=("crowd_girl_a", "crowd_boy_a"), pose="hug_bear", walks=True, talk="hug_bear", held=[BEAR], face=((0, "gentle"), (3.0, "relief"), (5.2, "happy"), (7.4, "gentle")))
def hug_bear(b):
    s = b.stand.but(hips=(0, -.004, .004), pelvis=(1, 0, 0), spine=(1, 0, 0), head=(6, 2, 4), l=Leg(.052, .010, 2, 0, -.05), r=Leg(.052, .000, -2, 0, -.05),
                    R=Arm("chest", (.030, -.165, .305), (1, -.55, -.10), (-.96, .20, -.10), (-.05, .08, -1), Grip(.14, .18, .23, .29, .2, .35, -.5), 4),
                    L=Arm("chest", (.020, -.225, .300), (1, -.70, -.05), (-.96, .10, -.12), (-.08, .10, -1), Grip(.10, .13, .18, .24, .25, .5, -.5), 4))
    left = s.but(hips=(.014, -.006, .004), pelvis=(1, 4, 1.4), spine=(1, 4, -1), head=(7, 4, 7), r=Leg(.052, .000, -2, 12, -.12))
    right = s.but(hips=(-.014, -.006, .004), pelvis=(1, -4, -1.4), spine=(1, -4, 1), head=(7, -4, -3), l=Leg(.052, .010, 2, 12, -.12))
    rub = s.but(hips=(0, -.010, .006), spine=(4, 0, .5), head=(15, -8, 11), R=s.R.move(-.004, .006, -.006).but(shrug=10), L=s.L.move(-.004, .006, -.006).but(shrug=10))
    tight = s.but(hips=(0, .012, .008), pelvis=(0, 0, 0), spine=(-2, 0, 0), head=(8, 3, 7), l=s.l.but(heel=16), r=s.r.but(heel=18), R=s.R.move(-.010, .004, -.012).but(shrug=14), L=s.L.move(-.010, .004, -.012).but(shrug=14))
    return Loop(9, [K(0, s), K(1.0, left), K(2.0, right), K(2.8, rub), K(3.2, rub.add(head=(0, 7, -5))), K(3.7, rub), K(4.4, rub.add(head=(1, 3, -2))), K(5.1, s.add(hips=(0, -.012, 0), spine=(2, 0, 0))), K(5.5, tight, "out"), K(6.3, tight.add(head=(0, -2, 1))), K(6.9, s), K(7.8, s.add(head=(-6, 10, -3))), K(8.6, s.add(head=(-5, 8, -3)))], alive(.7), lag=dict(arms=0))


# 从下往上轻轻发一个球：左脚往前迈小半步，左手捏着球送到身前；拍子往后一引，拍面早早翻朝前，整条胳膊像钟摆一样往前一兜，球走了；
# 拍子顺着甩到左肩前面，手心朝着自己（胳膊不拧，是甩上来的），抬头看着它飞，看够了才放下来，脚收回来。
RACKET, BALL = Take("shuttle_racket"), Held("shuttlecock", "L", (0, .070, .020), (0, 0, 90), 1, (.12, .74))
@move("RacketServe", sex="fm", who=("crowd_girl_b", "crowd_boy_a"), act="racket_serve", held=[RACKET, BALL], hit=(.7333,), upper=False, face=((0, "focus"), (.85, "excited"), (1.7, "surprised")))
def racket_serve(b):
    g = b.grip("shuttle_racket"); f = b.f; k = 1 if f else 1.06
    down = Arm("shoulder", (.140, -.354, .037) if f else (.170, -.362, .036), (.4, 0, -1), (-.03, -1, .05), (-1, 0, -.12), g, -4)
    s = b.stand.but(R=down); d = 0 if f else -.014      # 男生腿直，胯再低一点，前脚才踩得到
    fore = s.l.but(z=s.l.z + (.105 if f else .090), yaw=0, knee=s.l.knee + .03)
    pinch = Grip(.40, .52, .66, .76, .35, .8, -.4)
    ready = s.but(hips=(.004, -.020 + d, .004), pelvis=(1, 9, 0), spine=(3, 8, 0), head=(5, -10, 2),
                  L=Arm("chest", (.050, -.200 * k, .290 * k), (.8, -1, -.1), (-.22, .02, .97), (-.86, .48, -.20), pinch, 3), R=Arm("shoulder", (.175, -.330 * k, -.100), (.5, .1, -1), (.04, -.93, -.36), (-.80, .18, .56), g, -2))
    back = ready.but(hips=(.004, -.026 + d, -.010), pelvis=(1, 14, 0), spine=(4, 13, .5), head=(6, -16, 2), R=Arm("shoulder", (.205, -.265 * k, -.200), (.6, .3, -1), (.14, -.70, -.70), (-.55, .54, .62), g, 1))
    low = ready.but(hips=(.002, -.026 + d, .008), pelvis=(1, 4, 0), spine=(3, 3, 0), head=(4, -7, 1), R=Arm("shoulder", (.150, -.355 * k, .020), (.35, 0, -1), (.02, -1, .02), (-.64, .02, .77), g, 0))
    hit = ready.but(hips=(.000, -.016 + d, .026), pelvis=(1, -4, 0), spine=(2, -5, 0), head=(1, -2, 1), R=Arm("shoulder", (.075, -.315 * k, .205), (.25, -.2, -1), (-.08, -.72, .69), (-.66, .50, .56), g, 2),
                    L=Arm("chest", (.090, -.180 * k, .275 * k), (.9, -1, -.2), (.02, .10, .99), (-.86, .50, -.03), Grip(.10, .14, .20, .26, .10, .3), 2))
    rise = hit.but(hips=(.000, -.010 + d, .034), pelvis=(0, -8, 0), spine=(-1, -9, -.3), head=(-5, 2, -1), R=Arm("chest", (.010, -.075, .335), (.6, -.7, -.4), (-.34, .22, .91), (-.80, .45, -.40), g, 4))
    thru = hit.but(hips=(.000, -.006 + d, .036), pelvis=(0, -11, 0), spine=(-3, -12, -.5), head=(-11, 6, -2), R=Arm("chest", (-.050, .035, .265), (.9, -.7, 0), (-.58, .72, .38), (-.62, -.10, -.78), g, 5), L=Arm("chest", (.165, -.225 * k, .190 * k), (1, -.9, -.4), (.15, -.25, .95), (-.86, .48, .10), LOOSE, 1))
    watch = thru.but(hips=(.000, -.008 + d, .030), spine=(-4, -8, 0), head=(-20, 6, -2), R=Arm("chest", (.010, -.050, .245), (.9, -1, -.1), (-.50, .78, .38), (-.66, -.06, -.75), g, 3), L=Arm("shoulder", (.140, -.335 * k, .055), (.5, 0, -1), (0, -1, .1), (-1, 0, .1), LOOSE))
    lower = s.but(hips=(0, -.010, .006), head=(-6, 3, -1), R=Arm("shoulder", (.120, -.285 * k, .190), (.7, -.2, -1), (-.16, -.66, .73), (-.97, .15, -.08), g, -1))
    steps = feet(s, ("l", .10, .40, fore), ("r", .30, .53, s.r.but(yaw=s.r.yaw + 12)), ("r", .66, 1.06, s.r.but(yaw=s.r.yaw - 2, heel=26)), ("l", 2.36, 2.70, s.l), ("r", 2.30, 2.62, s.r))
    return Keys(K(0, s), K(.32, ready, go=True), K(.50, back), K(.64, low, go=True), K(.7333, hit, go=True), K(.84, rise, go=True), K(1.04, thru), K(1.42, watch), K(2.10, watch.add(head=(-2, 1, 0))), K(2.50, lower, go=True), K(2.9, s), layers=(steps,), lag=dict(arms=0, grips=0, head=.03))
