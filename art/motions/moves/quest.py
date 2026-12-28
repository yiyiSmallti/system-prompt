"""委托里才用得上的几样动作。"""
from dataclasses import replace
from k import *
from moves.street import CAM, put, CUP
from moves.gesture import knocks

GIRL, BOY = "player_female", "player_male"


# 用影山借的老相机拍一张：从身前端到右眼前头，左手兜着镜头，歪头眯着看准了，按下去；放低，拇指扳一下过片，抬头看看拍的那边。
# 那台没有握柄，右手捏着机身右头：手里的位置从单反那一套换算过来，机身薄一截，手指多弯一点。
def _spot(at, turn_, g): return tuple(round(float(x), 4) for x in V(*at) - turn(euler(*turn_), V(*g)))
FILM_GRIP = Grip(.34, .46, .54, .60, .22, .62, -.10)
FILM = Held("camera_film", "R", _spot(CAM.at, CAM.turn, (.052, .153, -.011)), CAM.turn)

def _hold(b, on, at, front, top, R, L, grip=FILM_GRIP):
    """at 是右手捏着的那一点，front、top 是镜头和机顶朝哪；左手从左下兜住镜头。"""
    q = look(V(*front), V(*top)); o = lambda *v: turn(q, V(*v)); r = lambda v: tuple(round(float(x), 4) for x in v * (-1, 1, 1))
    return dict(R=put(b, CAM, on, at, front, top, R, grip), L=Arm(on, r(o(-.078, -.092, -.030) + at), L, r(o(.42, .52, .74)), r(o(.30, .80, -.52)), CUP))

@move("PhotoFilm", sex="fm", who=(GIRL, BOY), act="photo_film", held=[FILM], hit=(.9,), face=((0, "neutral"), (.45, "focus"), (1.5, "smile")))
def photo_film(b):
    s = b.stand; k = 1 if b.f else -1
    def eye(up=0):
        u = math.radians(up); f = V(0, math.sin(u), math.cos(u)); t = cross(f, X)
        return _hold(b, "head", tuple(V(.040, .064, .092) + f * .040 + X * .044 - t * .030), tuple(f), tuple(t), (-.2, -1, .1), (.25, -1, .1))
    low = lambda at, tilt: _hold(b, "chest", at, (0, -tilt, 1), (0, 1, tilt), (.5, -1, -.4), (.2, -1, -.2))
    way = s.but(spine=(2, 2, 0), head=(5, 0, 1), **low((.090, -.070, .245), .15))
    aim = s.but(hips=(0, -.006, .006), spine=(4, 5, .5 * k), head=(2, 3, 4), **eye())
    shot = aim.add(hips=(0, -.004, 0), head=(1, 0, 1))
    wind = s.but(spine=(4, 2, 0), head=(17, -3, 3), **low((.072, -.110, .235), .42))
    see_ = wind.but(head=(-1, -4, -3 * k), spine=(2, 0, 0))
    return Keys(K(0, s), K(.25, way, go=True), K(.6, aim), K(.9, shot), K(1.3, shot.add(head=(0, 0, 1))), K(1.6, way.but(head=(10, 1, 2)), go=True), K(1.9, wind), K(2.35, wind.add(head=(1, 0, 0))), K(2.75, see_), K(3.1, see_.add(head=(0, -1, 0))), K(3.6, s),
                layers=[pulse(.9, .14, gripR=(.16, 0, 0, 0, 0, 0, 0)), pulse(2.1, .3, gripR=(0, 0, 0, 0, .35, -.3, 0))], lag=dict(arms=0, grips=0, head=.02))


# 只敲一下：笃。手还搁在台面上，抬头看人，然后才收。
@move("KnockOnce", sex="fm", who=("crowd_girl_b", "crowd_boy_a"), act="knock_once", on=("counter",), hit=[.5])
def knock_once(b):
    s, via, up, _, hit, see_ = knocks(b)
    return Keys(K(0, s), K(.2, hit.but(R=via), go=True), K(.4, up), K(.5, hit), K(.633, hit.add(R=(0, .004, 0))), K(.9, see_), K(1.1, see_.add(head=(0, -1, -1))), K(1.267, s.but(head=(0, -2, -2), R=via), go=True), K(1.567, s), lag=dict(arms=0, spine=0, grips=.04, head=.02))
