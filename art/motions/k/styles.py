"""谁用哪一套自己的站姿、走路、说话（<动作>_<style>），没写的用大家共用的；拿现成的动作另配的用法；两只手都得空出来的动作。"""
from .clip import Held
_who = {
    "chatgpt": "chatgpt", "claude": "claude", "deepseek": "deepseek deepseek_battle", "hero": "player_female player_female_battle player_male player_male_battle",
    "office": "crowd_office_f crowd_office_m", "staff": "clerk_day baker crowd_staff_f crowd_staff_m", "formal": "teacher_homeroom guard librarian miko station_staff",
    "gentle": "nurse cafe_owner accessory_owner crowd_mother crowd_casual_f", "lively": "reporter band_vocal courier photographer arcade_staff crowd_girl_a",
    "big": "gardener ramen_uncle", "cool": "band_bass book_owner boutique_staff record_owner scrap_seller crowd_boy_b crowd_casual_m",
    "child": "lost_child cap_kid crowd_kid_f crowd_kid_m", "elder": "river_grandpa cat_granny crowd_granny crowd_grandpa", "shy": "crowd_girl_c",
    "shadow": "deepseek_shadow",
}
STYLES = {look: style for style, looks in _who.items() for look in looks.split()}
STIFF = {"shadow"}                                                              # 引擎不替他加晃动、倾身、转头，一举一动全照动作
# 听人说话时各有各的站法，轮到自己开口都比划起来。
MIXES = [dict(names=[name], clip="Talk", rest=rest, say="Talk") for name, rest in (("chat_fold", "Fold"), ("chat_elbow", "HoldElbow"), ("chat_pockets", "Pockets"), ("chat_back", "HandsBack"))]
MIXES += [dict(names=["chat_bag"], clip="HugBag")]                              # 提着书包说话：书包不能跟着手甩，只动嘴
# 战斗站姿没有大家共用的：主角一套，DeepSeek 一套，手里的家伙写在各自那段上；跑起来右手还握着。
MIXES += [dict(names=["stance"], clip="Stance", walks=True, arm="R")]
# 学生会窗前，翻到下一页以后：腕上投着的换成转学档案。
MIXES += [dict(names=["window_record"], clip="Window", held=[Held("holo_record", "L", (.201, -.022, .103), (24, -30, -90))])]
# 做的时候两只手都得空出来，手里原来拿着的先收起来。
BOTH = {"Clap", "Photo", "Stretch", "Shove", "Plead", "Laugh", "Cry", "Angry", "Pout", "Pray", "DrawLot", "RingBell", "FloatLantern", "TieShoe"}
