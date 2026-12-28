"""秦老师，班主任：深棕侧分、两鬓几丝灰，细黑框方眼镜；浅蓝衬衫袖子卷到小臂，深灰领带夹银夹，炭灰西裤，左腕钢表。"""
import dress


def make():
    return dress.person("teacher_homeroom", "cuts_boys hands tops tie charms_claude jewels trousers footwear", drop=("tie_loop",), keep={"tops": 1}, tags=("staff",))
