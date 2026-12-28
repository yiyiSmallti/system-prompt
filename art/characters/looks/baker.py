"""面包店：两条短麻花辫，头巾，脸上沾着面粉。"""
import dress


def make():
    return dress.person("baker", "cuts_elder hands blouse skirts aprons footwear headwear",
                        tuck=(("blouse", "apron"),), ride=(("apron", "skirts", 1.06, 1.02), ("apron_in", "skirts", 1.04, 1.0)), tags=("staff",))
