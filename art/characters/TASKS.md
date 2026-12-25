# 任务单

每个会话只读自己那一节（`sed -n '/^## 你的key$/,/^## /p' art/characters/TASKS.md`），先读过 `GUIDE.md`。

主要角色的参考图：`assets/characters/turnarounds/<角色>/1-uniform/{front,left,back,right}.jpg`，整张是同名 `.jpg`；穿搭总图 `assets/characters/<角色>-outfits.jpg`。配角的三视图：`assets/characters/cast/<id>.jpg`，文字设计在 `CAST.md`，身材在 `kit/cast.py`：`stage.show(..., shape=cast.SHAPE["guard"], who="player_male", ref=False)` 就是穿在本人身上的样子，胖的、老人、小孩一定要这样看过。

给配角做零件的模块，都在末尾放一张表 `WEAR = {人物 id: Style(...)}`，组装时按 id 取。先把一两个基础款做扎实，其余靠 `Style` 参数变出来；款式之间剪影要看得出不同。任务里列了十来个人的，别平均用力：有名字、常说话的人优先。

# 主要角色

## boy_head
男主角的头：发型、脸、脖子、手。`who="player_male"`。
- `kit/cut_boy.py`：`boy(sh)` 和 `STYLE = hair.Style(cut=boy, has_clip=False, ...)`。黑色凌乱短发，和女主角同一套黑（她是同一个主角的另一个性别）。刘海长到眼皮，中间交叉；侧面耳朵露出下半只；后脑勺一层压一层往外翘，发尾刚到衬衫领子；头顶一根弯弯的呆毛，位置形状照图。`hairline`、`length`、`chains` 要跟着短发改，飘动链不超过 6 条。
- `kit/who_player_male.py`：`FACE = face.Style(...)`、`TONE = hands.Tone(...)`、`HAND`、`NECK`。眼睛比女主角窄、矮，上眼睑平，灰色虹膜；眉毛更粗更直、离眼睛更近；没有上挑的眼尾；下颌略宽，下巴不那么尖，脸略长；颈子更粗（`shape.py` 已经放大，别重复）。表情要逐个看一遍（`stage.face_parts(FACE, "Smile")` 等），不能破。
- 自查：正、侧、3/4、背的头部特写和设定图并排；穿上现有的 `shirt`（`with_bow=False`）和 `cardigan` 看领口和头发的关系。

## trousers
长裤、皮带、领带。`who="player_male"`。男主角、所有男学生、大部分男性配角都用它，是全套里用得最多的一件。
- `kit/trousers.py`：`Style` 至少能变出：校服西裤（藏青，和 `skirt.Style` 的 `main` 同色，中缝线、侧袋、裤襻，配黑棕皮带和金属扣）、普通西裤、牛仔裤（缝线、铆钉、磨白）、工装裤（侧袋）、宽松棉麻裤、运动裤（侧条纹、束脚）、卷边裤、及膝短裤（短裤要把露出来的小腿一起做，或说明怎么配 `legs`）。腰头在 1.02–1.054 米，和裙子同高，衬衫塞在里面；裤脚盖住鞋口，有一两道堆褶；膝盖后面、胯前有褶。权重参考 `legs.leg_weights`、`hip_weights`：跑、坐时膝盖和胯不能塌、不能裂。
- `kit/tie.py`：领带。打结在领口下面（照图略微松开），贴着胸口垂到皮带上沿，`springs` 三节；`Style` 能换颜色、松紧、歪斜、长短、加领带夹。衬衫没有领结用 `shirt.Style(with_bow=False)`。
- `WEAR` 给到：player_male、teacher_homeroom、librarian、band_bass、band_guitar、club_ai_head、gardener、clerk_day、clerk_night、book_owner、phone_master、homeware_boss、boutique_staff、record_owner、cafe_owner、photographer、ramen_uncle、clocksmith、scrap_seller、courier、river_grandpa、station_staff、guard、landlord、cap_kid、canteen_aunt，以及路人里穿裤子的。

## claude_hair
`kit/cut_claude.py`。`who="claude"`。橙红色长卷发，垂到大腿，发尾一个个大圈卷；从两侧太阳穴各编一条麻花辫绕到后脑勺合成一圈；刘海从头顶分开、八字形；脸两侧各一缕长发垂在胸前到腰；头顶一根弯成圈的细呆毛；两侧有飞散的细丝。正面看头发在身体两侧铺成 A 字形，约 75 厘米宽；背面中间分开，能看见背心。橙色亮部偏金、暗部偏砖红。飘动链 12–14 条。静止时离背、裙子、垂着的手臂至少 1.5 厘米。花和丝带由别的会话做，左耳上方给它留出位置。

## claude_charms
Claude 的脸和饰品。`who="claude"`。
- `kit/who_claude.py`：`FACE`、`TONE`。文静，眼睛比女主角略窄，橙琥珀色虹膜，睫毛浓一些，橙棕色眉毛，嘴角平。
- `kit/charms_claude.py`：细圆框眼镜（铜色细框，镜片透明带一道淡反光，架在鼻梁和耳朵上，要兼顾笑、眨眼时不碰睫毛）；左耳上方一朵橙色重瓣雏菊，珍珠花心；花下垂两条橙丝带、一条黑、一条白，到肩膀；两只耳朵各一枚金珠流苏耳环；左手腕一串橙色珠子手链带小金坠。丝带、流苏带飘动链。
- 顺便给出 `glasses(Style)`：同一套代码换成方框、粗框、半框、茶色镜片、推在头顶，配角要用。`WEAR`：claude、teacher_homeroom、club_ai_head、record_owner、landlord。

## knit
针织衫：Claude 的麻花针织背心，以及配角的毛衣。`who="claude"`。
- `kit/knit.py`：`Style` 选背心、长袖套头衫、高领；V 领、圆领；麻花、平针、罗纹、菱形格；合身、宽松；颜色。Claude 那件：奶油色 V 领麻花背心，领口、袖窿、下摆有罗纹边，下摆盖住裙腰，里面是 `shirt`（露领子、领结和整条袖子）。
- 同时把里面那件衬衫的参数试好：`shirt.Style(shoulder=1.2, ease=..., with_pocket=False, with_badge=False)`，袖子要像设定图那样松，收进宽袖口。写进说明，包括 `tuck=(("shirt","knit_vest"),)` 之类。
- `WEAR`：claude、club_ai_head（灰背心）、book_owner（墨绿背心）、landlord（米色背心，敞开）、nurse（浅灰高领）、clerk_night（黑高领）、record_owner（黑高领）、homeware_boss（酒红套头）、crowd_girl_b（藏青背心）、crowd_casual_f（圆领套头）、clocksmith（深灰马甲，布的，能做就做）。

## chatgpt_hair
`kit/cut_chatgpt.py`。`who="chatgpt"`。白里透淡紫的超长大波浪，垂到小腿；背面中间一大片到臀部，两侧更长更蓬；碎刘海盖到眉毛，两侧有垂到胸口的细长鬓发；左右各有一小股从太阳穴往后编进去；头顶一根弯呆毛。龙角从头顶两侧长出来（根部约在 x±7、耳朵上方，照图），尖耳朵从头发里横着伸出来，左耳上方有一朵发饰，这几处头发要让开。飘动链 12–14 条。白发的影子用淡紫，不要灰。

## chatgpt_dragon
ChatGPT 的脸和龙的部分。`who="chatgpt"`。
- `kit/who_chatgpt.py`：`FACE`（蓝紫色虹膜，睫毛偏白紫，眼神平静，端正）、`TONE`（比女主角更白一点）。
- `kit/dragon.py`：龙角（淡紫白，一圈圈的棱，往外往上再往回弯）；尖耳朵（替掉 `ear` 的两只，接脸的皮肤色和材质，`ear.build` 的接口照用）；背上一对小蝠翼（骨架加翼膜，两面都看得见，平时半收，从肩胛长出来，链子要硬）；粗长的尾巴（根部在裙子里、尾椎处，从裙摆后面垂下来，到地面往后翘起，鳞片菱格画在贴图里，背脊一排往后倒的尖刺是实体，尖端是箭头形），飘动链 8–9 节。尾巴把裙子后摆顶出去多少，写明 `skirt.Style` 该配的 `hem_y`、`hem_r`。
- `kit/charms_chatgpt.py`：左耳上方一朵银白色绳结玫瑰，两只耳坠（银链、淡紫水滴），左手腕银链挂一颗淡紫坠子。

## blouse
ChatGPT 的上衣，以及夏装短袖。`who="chatgpt"`。
- `kit/blouse.py`：无袖白衬衫（翻领、前襟扣子、塞进裙腰，袖窿收边）配一对分开的长袖（从上臂中段到手腕，上口一圈黑边，下面蓬松、收进宽袖口）；左上臂一条黑色袖章，上下细蓝白边，中间一个白色小月牙图案；水蓝领结用 `shirt.py` 的 `Bow`。身体和母版一样平。
- 同一个模块出短袖：学生夏装短袖衬衫（男女通用，带领结或领带的领口）、泡泡袖上衣（baker）、系带领衬衫（accessory_owner）。
- `WEAR`：chatgpt、crowd_girl_c、baker、accessory_owner，以及 `student_summer_f`、`student_summer_m`。

## deepseek_head
DeepSeek 的头发、脸、鳍耳。`who="deepseek"`。
- `kit/cut_deepseek.py`：蓝色长卷发，发根深靛蓝、发尾亮青蓝，渐变沿长度走；垂到大腿；齐眉的厚刘海、圆润的两鬓。两个版本：`hooded`（头顶和后脑勺贴着头，藏得进连帽衫的帽子，长发从帽子下沿出来）和 `loose`（不戴帽子）。头顶一根很大的弯呆毛，单独成一个部件：戴帽子时它从帽顶穿出来，把根的位置写成参数。
- `kit/who_deepseek.py`：`FACE`（圆、大、亮的蓝眼睛，眼睛比母版大一圈，脸短一点圆一点，有点呆）、`TONE`。
- `kit/charms_deepseek.py`：两只鳍耳（上面深靛蓝、下面白色波浪边，从耳朵位置往两边斜着伸出去），根部各系一只亮蓝蝴蝶结，垂一条白丝带；耳朵、丝带带飘动链。鳍耳替代人耳，不要再露人耳朵。

## deepseek_whale
`kit/whale.py`：鲸鱼连帽衫和鲸尾。`who="deepseek"`。
- 连帽衫：天蓝色厚卫衣布，敞着，白色拉链；帽子戴在头上，是鲸鱼的头：帽檐一圈深色里子和白边，前额两侧两只黑圆眼睛，两侧各一片深蓝的鳍，后脑勺一片竖着的背鳍；锁骨前堆一圈帽领，两条白抽绳，末端是小骨头；两只大臂外侧各一片深蓝鳍；下摆和袖口罗纹，下摆两侧各垂出一片深蓝尾鳍和一条白带扣；袖子宽松、堆在手腕。可以参考 `cardigan.py` 的做法（`Fold`、`Cloth`、`press`、`design`），下摆 `ride` 裙子。帽子跟头走，帽领跟胸口走，中间要能转头。帽子里要装得下头发，按厚 2.5–3 厘米的发量留空间。
- 尾巴：藏青色，从裙子后面垂下来到小腿再往后弯，末端一对横着的尾叶；表面光滑，做一点柔光；飘动链 8 节左右，尾叶左右各一节。给一个参数换成战斗服的样子：半透明感的深蓝到亮蓝渐变，里面有星点。
- 参数关掉鲸鱼的部分（鳍、眼睛）、换色、帽子放下，就是普通连帽衫；能做到就给出 `Style`，做不到写进说明。

## battle_deepseek
`kit/battle_deepseek.py`：DeepSeek 的战斗服。`who="deepseek_battle"`，图在 `assets/characters/turnarounds/deepseek/4-battle*`。做身上穿的全部：白色荷叶边头箍、领口蝴蝶结和蓝宝石胸针、藏青短斗篷（金色花纹镶边、亮蓝里子）、泡泡袖白上衣、金扣束腰、白围裙（荷叶边、小鲸鱼图案、背后大蝴蝶结）、藏青外裙加蓝格内裙加白色荷叶裙边、白手套和袖口荷叶边、白色过膝袜、腿环、藏青及膝皮靴（扣带、金饰、方跟、鞋底亮蓝边）。头发、鳍耳、尾巴由别的会话做，给它们留位置。裙子参照 `skirt.py` 的飘动链；里面有安全裤。可以拆成几个文件，都以 `battle_deepseek` 开头。

## battle_player
`kit/battle_player.py`：男女主角的战斗服。`who="player_female_battle"` 和 `"player_male_battle"`。图在 `assets/characters/turnarounds/protagonist-{female,male}/5-battle*`。黑色长风衣（高立领、宽翻领、荧光绿滚边和墨绿里子、肩章、臂带和扣、腰带、后开衩，衣摆到小腿，敞着）、灰黑双排扣马甲、白衬衫黑领带、绿色徽章、半指手套；女款黑百褶裙（用 `skirt.Style` 换色）、大腿环、过膝袜、系带长靴；男款黑色束脚长裤、大腿包、系带短靴。风衣一套纸样，男女只差长短和收腰；衣摆分片，飘动链 8–10 条，跑起来要能扬起来又不穿腿。荧光绿的材质 `kind="flat"`，让它在暗处也亮。可以拆成几个文件，都以 `battle_player` 开头。

# 主要角色的其他形象

这几份要等上面的零件都做好再开：头发、脸、角耳尾、连帽衫直接拿来用，只做身上换掉的部分，最后写好 `looks/<look>.py` 拼成整个人交付。参考图在 `assets/characters/turnarounds/<角色>/3-casual`、`4-lounge`，和校服那张的取景比例不同，在自己的脚本里用 `stage.Who(...)` 量好下巴、鞋底和侧面中轴再做叠影。

## casual_player
`kit/casual_player.py`；`looks/player_female_casual.py`、`looks/player_male_casual.py`。周末的便服，男女同款。卡其色工装夹克：宽松落肩、翻领、两个大胸袋、袖口和下摆有扣带，两侧各垂一条织带，敞着穿，袖子在手腕堆两三道；白色长款 T 恤，下摆比夹克长一截；白色头戴耳机挂在脖子上，一根线垂到腰。女款下面是黑色工装短裤（两侧大口袋、垂带）配黑色连裤袜；男款是黑色长裤，裤脚堆在鞋面上。两人都是白色厚底运动鞋。

## lounge_player
`kit/lounge_player.py`；`looks/player_female_lounge.py`、`looks/player_male_lounge.py`。在家穿的：深灰色长袖棉 T，落肩、圆领、袖口收口，下摆松松垮垮。女款衣摆盖到大腿根，露出一截黑色运动短裤（白滚边、白抽绳），头发在左侧低低扎一小束垂到锁骨，露一点后颈（在自己的文件里用 `hair.Style(cut=...)` 从 `wolf_bob` 变出来）；男款是黑色宽松束脚家居裤，抽绳。两人都光脚：做一双干净的脚，五个脚趾分得开、有脚踝和跟腱的起伏，和 `legs` 的皮肤接得上，脚趾根能弯。

## casual_claude
`kit/casual_claude.py`；`looks/claude_casual.py`。奶白色衬衫：荷叶边立领、胸前荷叶边、灯笼袖收在手肘下面、袖口荷叶边；焦橙色背带长裙：宽肩带、胸前双排扣、黑皮带金扣，裙摆三层接片、每层一圈细荷叶边，到小腿；奶白色系带中跟短靴；左肩挎一个米白帆布包，画着橙色小花（不写字）。头上的发饰换成一朵大的橙色重瓣菊花加橙丝带。裙子的飘动链参照 `skirts.py` 或 `skirt.py`。

## casual_chatgpt
`kit/casual_chatgpt.py`；`looks/chatgpt_casual.py`。白色无袖连衣裙：小立领、前襟一排扣、领口和前襟细荷叶边，腰上一条珠链垂着淡紫流苏，裙摆到膝盖，前短后长；淡紫色薄开衫披在两条手臂上（肩膀和上臂露在外面，衣身垂在背后和两侧，下摆开衩、角上缀流苏）；白色尖头绑带低跟鞋，脚踝交叉绑带。角上和耳边的银色花饰照图。小翼、长尾、尖耳朵照用 `dragon.py`。

## casual_deepseek
`kit/casual_deepseek.py`；`looks/deepseek_casual.py`。藏青色超大连帽衫当裙子穿：胸前到肚子一大片白色鲸鱼肚皮（竖条纹），帽子放在背后、帽边有小鳍，白抽绳，下摆两侧各垂一片小尾鳍，袖子长到手背；斜挎一个圆滚滚的小鲸鱼包（链子加皮带）；里面有安全裤；白色过膝袜，藏青色厚底高帮鞋（白鞋带、白色波浪边鞋底）。头发用 `cut_deepseek` 不戴帽子的版本，后脑勺一只白色长丝带蝴蝶结。尾巴照用 `whale.py`。

# 配角和路人

## faces
`kit/faces.py`：`FACES = {人物 id: face.Style}`，`CAST.md` 里全部配角和路人都要有；`TONES` 同样按 id 给手和脖子的肤色；`marks(id) -> [Part]` 是贴在脸上的皱纹、痣、雀斑、黑眼圈、面粉、胡茬（贴着脸皮的薄片，`kind="flat"`，跟表情的位移走，或者说明走不了哪些表情）。先做出十来个底子：少女三种、少年三种、成年女两种、成年男三种、老人男女各一、小孩男女各一；眼睛形状、大小、间距、眉毛、脸型、鼻子要真有区别，别只换颜色；眼睛不能都那么大，成年人和老人更小更窄。用 `stage.show(..., head=True, style=..., who=...)` 拼成一张总表来看，每个底子看 neutral、Smile、Blink、A 四个表情，不能破。主角四人和三位同伴的脸别的会话在做，这里不用管。

## hair_girls
`kit/cuts_girl.py`：女学生的发型。`WEAR`：band_vocal、occult_head、astro、reporter、crowd_girl_a、crowd_girl_b、crowd_girl_c。发卡、符纸由 headwear 做，这里只留位置。crowd_girl_* 各给三种发色（写成 `COLORS = {id: [Style, ...]}`），用自然的黑、深棕、栗、亚麻。

## hair_women
`kit/cuts_woman.py`：成年女性的发型一。`WEAR`：nurse、clerk_day、clerk_night、cafe_owner、miko、accessory_owner、fortune（头上披着披巾，露出刘海和两侧大波浪）、crowd_office_f、crowd_casual_f、crowd_mother。后三个可以是前面的变体，但剪影要不同。

## hair_elders
`kit/cuts_elder.py`：成年女性的发型二，加老人和小孩。`WEAR`：baker（两条短麻花辫，头顶盖着头巾）、arcade_staff（一边长一边短，反戴棒球帽）、mask_seller（用毛笔挽起来的发髻，毛笔也在这里做）、homeware_boss（红棕短烫）、landlord（黑色短烫）、cat_granny（灰白小髻加木簪）、canteen_aunt（帽子外只露两缕）、lost_child（两个丸子头）、crowd_granny（灰白短烫）、crowd_kid_f（短发齐刘海，戴帽子）。短烫要做成一卷一卷有体积的，不要一团球。

## hair_boys
`kit/cuts_boys.py`：男学生和年轻男性的发型。`WEAR`：band_bass（长刘海遮眼）、band_guitar（蓬松、后面一个小揪）、club_ai_head（乱卷发）、gardener（短寸）、librarian（盖住左耳、露右耳）、teacher_homeroom（侧分）、boutique_staff（中分）、crowd_boy_a（清爽短发）、crowd_boy_b（中分）、crowd_office_m、crowd_casual_m、crowd_staff_m。路人各给三种发色 `COLORS`。

## hair_men
`kit/cuts_man.py`：中年、老年男性的发型和胡子。`WEAR`：guard（花白短发，戴大檐帽）、book_owner（长发随便一束）、phone_master（漂浅短刺头，发根黑）、record_owner（长发往后梳）、photographer（短黑发）、clocksmith（白发往后梳）、scrap_seller（乱发扎在脑后）、courier（头盔下露出一点）、river_grandpa（白短发）、station_staff（灰白短发，戴大檐帽）、ramen_uncle（头巾下露出一点）、cap_kid（棒球帽下的短发）、crowd_grandpa、crowd_kid_m。`kit/beard.py`：八字胡（guard）、山羊胡（record_owner）、短络腮胡（photographer）、白短胡（river_grandpa），要跟着嘴形和下巴动：给出每个表情的位移，或者只长在不动的地方。

## tailored
`kit/tailored.py`：西装、制服外套、长外套。`WEAR`：crowd_office_f（收腰西装）、crowd_office_m（西装）、record_owner（棕色灯芯绒西装）、station_staff（藏青双排扣制服、金扣、领章）、guard（灰蓝短夹克、肩章、胸袋）、nurse（敞开的白大褂，到膝盖）、crowd_mother（风衣）。翻驳领要有厚度和翻折；长外套下摆带飘动链；里面套衬衫或高领，写明 `tuck`。

## jackets
`kit/jackets.py`：连帽衫、夹克。`WEAR`：band_vocal（芥末黄拉链连帽衫，敞着，袖子推到肘）、band_bass（宽大黑色套头连帽衫，帽子放背后）、clerk_day（便利店制服短外套，青绿底白竖条，拉到胸口，名牌）、clerk_night（同款敞着）、phone_master（藏青工装夹克，卷袖）、arcade_staff（黑色飞行员短夹克，洋红袖子，背后像素爱心）、courier（柠檬黄配黑防风夹克，反光条，立领）、scrap_seller（橄榄绿军装外套，肘部补丁）、crowd_casual_m（灰色拉链连帽衫）、crowd_grandpa（米色夹克）。可以参考 `cardigan.py`。

## tops
`kit/tops.py`：衬衫的变体、T 恤、POLO 衫。优先改参数复用 `shirt.py`。`WEAR`：teacher_homeroom（浅蓝衬衫，袖子整齐卷到小臂）、librarian（立领白衬衫）、band_guitar（校服衬衫敞领口、卷袖）、club_ai_head（校服衬衫下摆出来半截）、gardener（卷到上臂）、cafe_owner（白衬衫卷袖）、photographer（灰蓝衬衫，外面卡其多口袋背心，背心也在这里做）、reporter（卡其多口袋背心，套在校服衬衫外）、boutique_staff（白 T 恤外敞着薄荷绿短袖衬衫）、clocksmith（白衬衫加袖箍）、scrap_seller（灰 T 恤）、cap_kid（蓝白插肩长袖）、crowd_casual_m（T 恤）、crowd_staff_f（POLO）、crowd_staff_m（衬衫卷袖）、crowd_kid_m（T 恤）、book_owner（亚麻白衬衫）、cat_granny（米色小圆领长袖衬衫，外面灰紫褐色开扣针织背心，背心也在这里做）、crowd_granny（浅色衬衫）、crowd_grandpa（POLO）；穿在外套或背带裙里面的薄 T 恤：phone_master 黑、arcade_staff 黑、crowd_mother 白、lost_child 白色圆领。卷起来的袖子露出小臂，`hands` 只做到手腕，露出来的手臂也由你做（`arms`，肤色作参数），别的会话会来用。

## aprons
`kit/aprons.py`：围裙和厨工服。`WEAR`：canteen_aunt（白色厨工短外套、白套袖、浅绿挂脖围裙）、homeware_boss（藏青白点大围裙，背后交叉）、cafe_owner（深咖长围裙到小腿）、baker（浅驼色挂脖围裙）、mask_seller（米白，沾颜料）、gardener（深绿帆布工作围裙，兜里插手套和小铲）、ramen_uncle（白色短围裙）、crowd_staff_f（短围裙）、crowd_staff_m（长围裙）。围裙套在衬衫、毛衣、作务衣、裙子、长裤外面，厚薄不同，给一个「离身体多远」的参数；下摆带飘动链，走路坐下要让开大腿；系带在背后打结。

## wafuku
`kit/wafuku.py`：和服类。`WEAR`：miko（白小袖、里面红襟、绯红袴，袴用飘动链）、ramen_uncle（藏蓝作务衣上衣，袖子卷到肘）、mask_seller（枣红作务衣上下装）、river_grandpa（藏青半缠棉袄敞着，白汗衫）。`kit/zori.py`：白足袋配红带草履（miko）、草履（mask_seller、river_grandpa）、木屐。袖子宽，手臂垂下和抬起都要看。

## skirts
`kit/skirts.py`：校服裙以外的裙子。`WEAR`：nurse（藏青及膝直筒裙）、crowd_office_f（及膝裙）、accessory_owner（深紫长裙到小腿）、baker（焦糖色长裙）、crowd_casual_f（碎花长裙）、cat_granny（灰绿长裙）、fortune（午夜蓝多层长裙，金边，连上身，袖子到手肘）、lost_child（鹅黄背带裙，连背带和前片；里面的白 T 恤由 tops 做）、crowd_kid_f（连衣裙，连上身）、landlord（珊瑚粉碎花长款罩衫，带袖子）。走、跑、坐下不穿腿：看 `skirt.py` 里 `feel`、`thigh`、`thigh_z`、`radius`、`inner` 的注释，那是反复试出来的。长裙坐下时前片搭在大腿和小腿上。

## capes
`kit/capes.py`：披在身上的东西和首饰。`WEAR`：occult_head（到手肘的黑色短斗篷，深紫里子，银月牙扣）、astro（星座图案的深蓝小毯子，披在肩上，两角垂在胸前）、cat_granny（桑葚紫毛线披肩，流苏边）、fortune（深紫金边的长披巾，从头上披到腰后）。`kit/jewels.py`：fortune 的大金圈耳环和两手腕的镯子、accessory_owner 不成对的耳环、mask_seller 的圆耳环、teacher_homeroom 的手表、band_guitar 的手绳和拨片项链、phone_master 的防静电手环、boutique_staff 的针插。

## footwear
`kit/footwear.py`：乐福鞋、运动鞋、室内鞋以外的鞋。先看 `shoes.py`：鞋楦、`Kind`、`pair`、`dye` 都能用。`WEAR`：黑皮鞋（teacher_homeroom、guard、station_staff、clocksmith、cafe_owner、crowd_office_m）、低跟鞋（nurse、crowd_office_f）、高帮帆布鞋（band_vocal 红、arcade_staff 洋红）、低帮帆布鞋（librarian、band_guitar、crowd_casual_f、crowd_mother）、跑鞋（reporter、courier 磨歪的跟、clerk_day、clerk_night、band_bass、crowd_casual_m、cap_kid、crowd_kid_*，`sneaker` 换色就行）、登山鞋和工作靴（phone_master、scrap_seller）、短靴（accessory_owner、record_owner、photographer）、雨靴（gardener、ramen_uncle）、拖鞋（club_ai_head 室内拖、landlord、book_owner）、便鞋（homeware_boss、baker、canteen_aunt）、包头凉鞋（boutique_staff、fortune，不露脚趾）、魔术贴童鞋（lost_child）、布鞋（cat_granny、crowd_granny、crowd_grandpa）。同一个文件给出袜子的参数表 `SOCKS = {id: legs.Style(...)}`：短袜、中筒、及膝、连裤袜、肤色丝袜。

## headwear
`kit/headwear.py`：头上戴的。`WEAR`：canteen_aunt（白厨工帽，把头发全包住）、guard（深蓝大檐帽）、station_staff（藏青大檐帽、红帽圈、金徽）、arcade_staff（反戴的黑棒球帽）、cap_kid（红棒球帽，三枚汽水瓶盖）、crowd_kid_m（黄鸭舌帽）、crowd_kid_f（黄色圆帽）、crowd_grandpa（鸭舌帽）、courier（头盔，带扣）、baker（米色头巾）、ramen_uncle（白头巾，后面打结）、gardener（草帽，挂在背后）、river_grandpa（竹斗笠，背在背后）、scrap_seller（头灯）、clocksmith（额头上的单眼放大镜）、mask_seller（斜戴在头侧的白狐狸面具）、lost_child（挂在背后、左耳缺角的狐狸面具）、band_vocal（黄星星发夹）、astro（月亮发卡）、cafe_owner（指着三点的小钟发夹）、occult_head（发间的小黄符）。帽子按 `hair.Shell` 外壳或头骨加发量来定大小，给一个「撑大多少」的参数。

## gear
`kit/gear.py`：身上带的小物。`WEAR`（一个人可以有好几件）：双肩书包（cap_kid 深蓝，crowd_boy_b，crowd_kid_* 小学生硬壳书包）、斜挎小包（lost_child 红）、托特包和布包（crowd_office_f、crowd_mother）、相机加背带（reporter 小相机、photographer 老胶片机）、大耳机挂脖子（band_bass）、工作牌（librarian）、U 盘挂绳（club_ai_head）、红袖标（reporter，只有白色笔尖图案）、手机臂带（courier）、工具腰包（phone_master）、钥匙串（guard 挂腰、landlord 挂手腕）、黄色软尺（boutique_staff）、毛巾搭肩（ramen_uncle）、白手套（station_staff）、半指手套（arcade_staff、courier、scrap_seller，贴着 `hands` 的网格做）、怀表链（clocksmith）、口哨链（station_staff）、胸前小册子和笔（cat_granny）、胸袋里的笔和本子（nurse、clerk_day）、右膝上的创可贴（cap_kid）、夹在耳朵上的笔（reporter、homeware_boss）。图案里不写字。
