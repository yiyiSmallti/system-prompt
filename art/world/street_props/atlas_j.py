"""图集 J：「会说谎的售货机」的印刷面：机器上的字条和屏幕、瓶盖的笔记本、瓶盖里外两面、汽水的标签。写法同 atlas_e。
只重画这张：PYTHONHASHSEED=0 python build.py --job atlas --ids J"""

SIZE, FILE = (512, 512), "street_ghost.png"
CELLS = []  # (名字, 宽, 高, 画法, 附加信息)，由 atlas.py 登记
INK = "#2C3350"


def reg(name, w, h, **meta):
    def deco(fn):
        CELLS.append((name, w, h, fn, meta))
        return fn

    return deco


def lcd(words):
    def fn(c):
        c.rect(0, 0, 112, 32, "#1F3B36")
        c.text(56, 16, words, 19, "#8CF7C0", "black", sp=2 if len(words) < 3 else 0)

    return fn


reg("gh_back", 112, 32)(lcd("欢迎回来"))
reg("gh_broken", 112, 32)(lcd("故障"))


@reg("gh_honest", 300, 96, edge="blue")
def _(c):  # 印得一本正经的塑料牌
    c.grad(0, 0, 300, 96, "#FFFFFF", "#DDEBFA")
    c.rr(5, 5, 295, 91, 8, None, ol="#2B58A2", w=3)
    c.whale(40, 50, 21, "#3E7ED2", "#EAF3FF", spout=False)
    c.text(178, 41, "本机从不说谎", 33, "#1E3F7C", "black")
    c.text(178, 73, "请放心购买　请不要怀疑", 14.5, "#3E6FB8", "bold")


@reg("gh_free", 160, 120, edge="paper")
def _(c):  # 学生会的人用红笔写的
    c.rect(0, 0, 160, 120, "#FFF9E8")
    c.wash(0.04, 4)
    c.text(80, 45, "今日免费", 35, "#D0342C", "kaim", rot=2)
    c.wline([(18, 70), (80, 67), (142, 71)], "#D0342C", 2.6, 1.1)
    c.text(80, 93, "每人一罐", 21, "#2A3A78", "kaim", rot=-1)
    c.tape(24, 7, 34, 11, -14)
    c.tape(136, 8, 34, 11, 12)


@reg("gh_council", 160, 108, edge="paper")
def _(c):
    c.rect(0, 0, 160, 108, "#FFFFFF")
    c.rect(0, 0, 160, 23, "#3FBF7F")
    c.text(80, 12, "学生会赞助", 14.5, "#FFFFFF", "black")
    c.text(13, 43, "第一，限每人一罐。", 13.5, INK, "bold", an="lm")
    c.text(13, 66, "第二，请回收空罐。", 13.5, INK, "bold", an="lm")
    c.el(134, 89, 12, None, None, ol="#E0463E", w=2)
    c.text(134, 89, "学", 12, "#E0463E", "kaim")


PAGE = "#FFFBEF"


def ruled(c):
    c.rect(0, 0, c.w, c.h, PAGE)
    c.wash(0.03, 4)
    for y in range(34, c.h - 8, 21):
        c.line([(8, y), (c.w - 8, y)], "#BFD3EA", 1, 0.8, False)


@reg("gh_note_l", 160, 212, edge="paper")
def _(c):  # 左页：数瓶盖，问过的人
    ruled(c)
    c.text(80, 20, "案件 1", 22, "#2A3A78", "kaim")
    for i, s in enumerate(("再来一瓶　37 个", "老板：没这个牌子", "厂家：没这台机器", "它说：欢迎回来", "它说：明天见")):
        c.text(12, 48 + i * 21, s, 16, "#2A3A78" if i < 4 else "#C23A34", "kaim", an="lm", rot=(-1, 1, 0, 1, -1)[i])
    x = 14
    for i in range(8):  # 正字
        n, y = 5 if i < 7 else 2, 176
        for k, p in enumerate((((0, 0), (14, 0)), ((7, 0), (7, 16)), ((7, 8), (13, 8)), ((2, 7), (2, 16)), ((-1, 16), (15, 16)))[:n]):
            c.line([(x + a, y + b) for a, b in p], "#2A3A78", 1.8)
        x += 18
    c.wline([(74, 154), (116, 152)], "#C23A34", 2.4, 1.2)


@reg("gh_note_r", 160, 212, edge="paper")
def _(c):  # 右页：彩笔画的那台机器
    c.rect(0, 0, 160, 212, PAGE)
    c.wash(0.03, 4)
    for i in range(26):  # 涂色，一道一道
        y = 30 + i * 6
        c.wline([(40, y + c.rng.uniform(-2, 2)), (126, y + c.rng.uniform(-3, 3))], "#6FA8E8", 5, 1.5, 0.55)
    c.rr(48, 56, 118, 112, 3, "#FFFFFF")
    c.rr(48, 34, 118, 50, 3, "#EAF3FF")
    for r in range(3):
        for i in range(6):
            c.rr(53 + i * 11, 60 + r * 17, 60 + i * 11, 71 + r * 17, 2, c.rng.choice(("#E0463E", "#3FBF7F", "#F6B23C", "#62ACE2", "#E988AC", "#83573D")))
            c.el(56.5 + i * 11, 74 + r * 17, 1.7, c="#2B58A2")
    c.rr(56, 146, 110, 168, 3, "#3C4663")
    for b in ((40, 28, 126, 184), (48, 56, 118, 112), (48, 34, 118, 50), (56, 146, 110, 168)):
        c.wrect(*b, "#2B58A2", 2.4, 1.4)
    for x in (48, 118):
        c.wrect(x - 5, 184, x + 5, 192, "#2B58A2", 2.2, 1)
    c.text(83, 129, "买它！", 15, "#D0342C", "kaim")
    c.text(80, 203, "欢迎回来！", 17, "#D0342C", "kaim")
    c.sakura(20, 24, 9)


@reg("gh_cap_out", 72, 72, edge="blue")
def _(c):
    c.rect(0, 0, 72, 72, "#3E7ED2")
    c.el(36, 36, 27, c="#FFFFFF")
    c.el(36, 36, 24, c="#3E7ED2")
    c.star(36, 36, 17, "#FFFFFF", 5, 0.5)


def inside(a, b, col):
    def fn(c):
        c.rect(0, 0, 72, 72, "#F7F4EE")
        c.el(36, 36, 33, c="#FFFFFF", ol="#D2D9E3", w=2)
        c.text(36, 25, a, 21, col, "black")
        c.text(36, 47, b, 21, col, "black")

    return fn


reg("gh_cap_again", 72, 72, edge="offwhite")(inside("再来", "一瓶", "#D0342C"))
reg("gh_cap_thanks", 72, 72, edge="offwhite")(inside("谢谢", "惠顾", "#2B58A2"))


@reg("gh_dent", 64, 64, edge="kraft")
def _(c):  # 沙地上压出来的方印：中间低，靠太阳的两边有影子，另外两边翻起亮沿
    c.rect(0, 0, 64, 64, "#DEC79C")
    for q, a in ((3, 0.25), (6, 0.35), (9, 0.5)):
        c.rr(q, q, 64 - q, 64 - q, 9 - q // 2, "#EBD8B2", a)
    c.rr(11, 11, 53, 53, 5, "#B99F78")
    c.rr(15, 15, 53, 53, 4, "#CBB289")
    c.rr(19, 19, 52, 52, 4, "#D3BB91")
    c.line([(13, 53), (53, 53), (53, 13)], "#F3E4C2", 2.4)
    for _ in range(26):
        c.el(c.rng.uniform(4, 60), c.rng.uniform(4, 60), c.rng.uniform(0.6, 1.5), c=c.rng.choice(("#C4AA80", "#EFDDB8")), a=0.7)


@reg("gh_soda", 208, 72, edge="blue")
def _(c):
    c.grad(0, 0, 208, 72, "#4A8BE0", "#2B58A2")
    c.rect(0, 0, 208, 5, "#FFFFFF")
    c.rect(0, 67, 208, 72, "#FFFFFF")
    for x in (52, 156):
        c.text(x, 30, "汽水", 27, "#FFFFFF", "black", st=2, sc="#1E3F7C")
        c.text(x, 53, "明天也好喝", 11.5, "#EAF3FF", "bold")
