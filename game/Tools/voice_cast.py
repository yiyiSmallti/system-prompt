"""大世界配角的声音：每人 (性别, 音色设计描述, 说话方式, Chirp 3 HD 备用音色)。

设计描述交给 Gemini 的声音设计（voice_lines.py --design），做出来的编号存在 voice/voices.json；描述里写进去的节奏会成为音色的一部分。
没有设计描述的（None）直接用备用音色那个名字的预置音色：学生和小孩（声音设计不接受未成年人的声音，不要换说法去试），和只说几句的路人。说话方式用英文写，每句都带着；表情另加。
"""

CAST = {
    # 校园
    "秦老师": ("m", "A steady, slightly stern male voice in his early forties, clear and precise like a math teacher, dry but not unkind.", "a homeroom math teacher, steady, precise, dry humour, slightly stern", "Charon"),
    "魏叔": ("m", "A warm, gruff, slightly hoarse male voice near sixty, an old school gate guard, unhurried and good-humoured.", "an old school guard chatting at the gate, gruff, kind and unhurried", "Algenib"),
    "桂姨": ("f", "A bright, loud, hearty middle-aged female voice around fifty, a bustling canteen lady, warm and quick.", "a bustling canteen lady, hearty, bossy and caring, quick", "Pulcherrima"),
    "柏老师": ("m", "A very soft, quiet, gentle male voice in his late twenties, almost hushed, like a librarian.", "a librarian who speaks softly, gentle and shy, but every syllable clearly pronounced", "Enceladus"),
    "陆老师": ("f", "A cool, crisp, composed female voice in her late thirties, efficient school doctor, low and a little detached.", "a brisk school nurse, cool and deadpan, no wasted words", "Kore"),
    "田野": ("m", None, "an easy-going boy who loves plants, slow, sincere and gentle", "Achird"),
    "夏鸣": ("f", None, "a high-spirited band vocalist, bright, loud and impulsive", "Laomedeia"),
    "江渡": ("m", None, "a taciturn bassist, low and quiet, minimal emotion, but every syllable clearly pronounced", "Schedar"),
    "罗叙": ("m", None, "a good-natured guitarist, relaxed, smoothing things over", "Umbriel"),
    "程一行": ("m", None, "a theory-obsessed AI club president, fast, earnest, over-explaining", "Iapetus"),
    "殷半夏": ("f", None, "an occult club president, hushed, mysterious, secretly thrilled", "Despina"),
    "沈望舒": ("f", None, "a perpetually sleepy astronomy girl, soft, slow and dreamy", "Achernar"),
    "闻风": ("f", None, "a student reporter, quick, sharp and nosy", "Autonoe"),
    # 城里
    "朝仓": ("f", "A cheerful, bright young female voice in her early twenties, a chatty convenience store clerk, slightly scatterbrained.", "a chatty, cheerful day-shift clerk, a little scatterbrained", "Zephyr"),
    "末次": ("m", "A languid, bookish male voice in his mid thirties, low, slightly husky and lazy.", "a lazy second-hand bookshop owner, languid, wry and bookish", "Algieba"),
    "波多野": ("m", "A blunt, practical male voice in his early thirties, a repairman, short and dry.", "a phone repairman, blunt, dry and practical", "Orus"),
    "锅岛": ("f", "A loud, lively female voice in her late fifties, a housewares shop owner, husky and full of energy.", "a boisterous housewares shop owner, loud, proud and persuasive", "Gacrux"),
    "星川": ("f", "A quiet, refined female voice in her late twenties, silky and slow, slightly dreamy.", "a quiet accessory shop owner, delicate, slow and a little superstitious", "Sulafat"),
    "四月一日": ("m", "A smooth, fashionable male voice in his mid twenties, light and a little theatrical.", "a stylish boutique clerk, smooth, teasing, slightly theatrical", "Zubenelgenubi"),
    "八木": ("f", "A cheeky young female voice around twenty, boyish, punchy and bright.", "an arcade clerk, punchy, cheeky and competitive", "Erinome"),
    "音无": ("m", "A deep, mellow male voice around fifty, a little hard of hearing, slow and smoky like an old jazz host.", "a record shop owner, mellow, slow, slightly hard of hearing", "Sadaltager"),
    "三枝": ("f", "A calm, low female voice in her early thirties, laid-back and dry, like a late-night cafe owner.", "a cafe owner, laconic, calm and dry, faintly amused", "Vindemiatrix"),
    "麦田": ("f", "A sweet, sunny young female voice in her early twenties, a baker, warm and lively.", "an earnest young baker, warm, bubbly and flustered easily", "Leda"),
    "影山": ("m", "A warm, unhurried male voice in his mid forties, a photographer, soft-spoken with a smile.", "a gentle photographer, unhurried, observant and kindly teasing", "Rasalgethi"),
    "鲸井": ("m", "A big, deep, rough male voice around fifty, a ramen cook, few words, sincere.", "a burly ramen cook, deep, gruff and sincere, few words", "Alnilam"),
    "时任": ("m", "A thin, dry elderly male voice around seventy, precise and terse like a watchmaker.", "an old watchmaker, terse and exact, each short sentence deliberate, every syllable clearly pronounced", "Schedar"),
    "古谷": ("m", "A scruffy, tired but witty male voice in his late twenties, slightly hoarse.", "a junk electronics dealer, tired, sardonic, soft-hearted underneath", "Zubenelgenubi"),
    "葛叶": ("f", "A teasing, husky female voice in her mid thirties, playful and foxlike.", "a mask seller, teasing, playful, half-hidden meaning", "Callirrhoe"),
    "小满": ("f", None, "a serious seven-year-old girl trying to sound grown-up", "Leda"),
    "飞田": ("m", "A hurried, breathless young male voice in his mid twenties, energetic delivery rider.", "a delivery rider always in a hurry, brisk and energetic, every syllable clearly pronounced", "Puck"),
    "渡边": ("m", "A weathered, slow elderly male voice near eighty, a river boatman, raspy and gentle.", "an old river boatman, slow, raspy, plain and wise", "Rasalgethi"),
    "猫奶奶": ("f", "A tender, slightly trembling elderly female voice around eighty, slow and kind.", "a kind old lady who feeds cats, slow, tender, slightly trembling", "Gacrux"),
    "豆花摊主": ("f", "A cheerful elderly female street vendor's voice in her sixties, folksy and warm.", "an old tofu pudding vendor, folksy and warm", "Gacrux"),
    # 夜里
    "深町": ("f", "A flat, low-energy young female voice in her mid twenties, deadpan night-shift clerk, slightly husky.", "a deadpan night-shift clerk, flat, tired, unexpectedly kind", "Aoede"),
    "千早": ("f", "A clear, neat young female voice around nineteen, a shrine maiden, polite with a playful practical streak.", "a shrine maiden, polite and clear, practical, slips into casual frankness", "Kore"),
    "千早的爷爷": ("m", "A hearty elderly male voice in his seventies, a retired engineer, proud and talkative.", "a hearty retired engineer grandpa, proud and talkative", "Algieba"),
    "千早的奶奶": ("f", "A soft, smiling elderly female voice in her seventies, gentle and homely.", "a gentle homely grandma, always smiling", "Vindemiatrix"),
    "真昼": ("f", "A rich, sultry female voice in her late twenties, a fortune teller, theatrical, sometimes dropping into a plain tone.", "a fortune teller, theatrical and mysterious, then suddenly matter-of-fact", "Pulcherrima"),
    "远野": ("m", "A dignified, crisp male voice around sixty, a veteran station attendant, formal and warm.", "a veteran station attendant, formal, crisp, quietly warm", "Sadaltager"),
    "汐见阿姨": ("f", "A gossipy, brisk female voice in her mid fifties, a landlady, nosy but kind.", "a nosy landlady, brisk, scolding but caring", "Vindemiatrix"),
    "瓶盖": ("m", None, "a ten-year-old boy detective, bold, bossy, full of pretend authority", "Zephyr"),
    # 小委托里只说几句的
    "小朋友": ("m", None, "a little boy holding back tears", "Autonoe"),
    "等打针的女孩": ("f", None, "a little girl putting on a brave face", "Erinome"),
    "学骑车的女孩": ("f", None, "a little girl excited about riding a bike", "Sulafat"),
    "老先生": ("m", "A slow, mild elderly male voice in his late seventies, slightly hoarse.", "a mild old gentleman, teasing his wife", "Charon"),
    "老太太": ("f", "A dry, spirited elderly female voice in her seventies, short and firm.", "a spirited old lady, short and firm, secretly fond", "Despina"),
    "等烘干机的人": ("m", None, "a tired office worker at midnight, flat and patient", "Orus"),
    "高个子的女生": ("f", None, "a shy high-school girl saying goodbye, awkward and soft", "Callirrhoe"),
    "扎辫子的女生": ("f", None, "a quiet high-school girl, reluctant to part", "Autonoe"),
    "打球的学生": ("m", None, "a thirsty high-school boy after basketball, casual and loud", "Fenrir"),
    "放风筝的大叔": ("m", None, "a cheerful middle-aged man absorbed in flying a kite", "Alnilam"),
    "修车的大叔": ("m", None, "a practical middle-aged bicycle repairman, a little flustered", "Algenib"),
    "出租车司机": ("m", None, "a relaxed taxi driver on a break", "Sadachbia"),
    "骑车的父亲": ("m", None, "an out-of-breath encouraging father", "Achird"),
    "扫花瓣的人": ("m", None, "a placid elderly street sweeper, slow", "Umbriel"),
    "穿西装的人": ("m", None, "an office worker excited about an old badminton match", "Iapetus"),
    "他的对手": ("m", None, "a rival office worker, stubborn and nostalgic", "Orus"),
    "排队的人": ("m", None, "a bored man in a queue, resigned and friendly", "Sadachbia"),
    "躺着的人": ("m", None, "a lazy man lying on a picnic sheet, half asleep", "Zubenelgenubi"),
    "游客甲": ("f", None, "an excited tourist taking photos", "Laomedeia"),
    "游客乙": ("f", None, "a relaxed tourist teasing a friend", "Zephyr"),
    "遛狗的阿姨": ("f", None, "a chatty middle-aged woman walking a dog", "Gacrux"),
    "203 住户": ("f", None, "a neighbour talking through the door, a bit sleepy", "Aoede"),
}

# 大世界剧本里的表情（序章的在 voice_lines.py 的 FACES，两边分开：改这里不会让序章重做）
MOODS = {
    "smile": "smiling warmly", "grin": "grinning", "laugh": "laughing", "gentle": "tender", "smug": "smug and pleased",
    "concerned": "worried, voice softened", "think": "thinking aloud, a little slower", "down": "downcast, quieter",
    "hurt": "hurt, holding it back", "pout": "sulky, mildly annoyed", "angry": "angry", "surprised": "surprised",
    "scared": "frightened, voice tight", "shy": "embarrassed, voice small", "sleepy": "drowsy", "stiff": "stiff and awkward",
    "distant": "distant and quiet",
}
