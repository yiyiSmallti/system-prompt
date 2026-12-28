using System;
using System.Collections.Generic;
using UnityEngine;

namespace SystemPrompt.World
{
    // 手里拿的、身上挂的、摆在面前桌上的东西。At、Turn 是在挂点（FigureHands.Hook）下面的位置和转动。
    sealed class HandProp
    {
        public const int Left = 0, Right = 1, Chest = 2, Hips = 3, Table = 4, Face = 5;
        public static readonly HandProp[] None = Array.Empty<HandProp>();
        public const string Own = "phone";                // 各人自己的手机，是哪一台看 Motions.PhoneOf
        public string Id;                // 道具目录里的，或者 Own
        public int Side;                 // 左手、右手、胸前背后、腰上、桌上
        public bool Worn => Side == Chest || Side == Hips;       // 挂在身上的，手忙别的去了也还在
        public bool Laid => Side == Table;               // 摆在桌上、台面上的
        public bool Phone => Id.StartsWith("phone", StringComparison.Ordinal);
        public Vector3 At, Boy;          // 米；Boy 是男生的，手大，同一件东西拿的地方不一样
        public Quaternion Turn;
        public float Scale;
        public float Since, Until = float.MaxValue;      // 从第几秒拿出来，到第几秒收起来；循环的姿势里是每一圈的第几秒
        public bool Always => Since <= 0f && Until == float.MaxValue;
    }

    // 一种能一直待着的姿势。
    sealed class PoseDef
    {
        public string Clip;
        public string Rest;              // 有的话，和 Clip 轮着来（聊天：说一会儿，听一会儿）
        public string Say;               // 念着台词时换成这段，手跟着比划；空的只动脑袋
        public string Talk;              // 居民和主角说话时换成哪个姿势：扫着地的扶着扫帚，捧着灯的接着捧（写自己）；空的放下东西站着
        public bool Seat;                // 坐着：胯放到坐面上
        public bool Ground;              // 坐在地上：Root 脚下那块地就是坐面，不找椅子
        public bool Lie;                 // 躺着：Root 在床面上，动作里的高低都对着它，脚不找地
        public bool Astride;             // 骑在车上：面前是车把，不找桌子
        public bool Free;                // 蹲着、跳舞：脚跟着动作走，不锁在原地
        public bool Beat;                // 踩着拍子的（跳舞、乐队）：大家照同一只钟走，几个人在一个点上
        public bool Walks;               // 走起来以后上半身还保持（看手机、打电话、抱东西）
        public int Arm = -1;             // 走起来只保持这一条胳膊（提着袋子、端着杯子）：0 左 1 右，-1 整个上半身
        public float Drop;               // 脚在坐面下面多深（米），0 自己量地：车里的人踩着车底板，量到的却是路面
        public float Wall;               // 背靠墙：墙在身后多远（米），0 不靠
        public bool Counter;             // 手在台面上干活：动作按九十厘米高、沿在身前三十厘米摆的，手照真的台面挪
        public HandProp[] Held = HandProp.None;
    }

    // 一次性动作。
    sealed class ActDef
    {
        public string Clip;
        public bool Upper = true;        // 只动上半身，走着坐着都能放
        public bool Seat, Lie;           // 整个身子都动的，是坐着、躺着 K 的
        public bool Counter;             // 手在台面上，同 PoseDef.Counter
        public bool Head;                // 点头摇头：加在正摆着的姿势上，手该干嘛还干嘛
        public bool Both;                // 两只手缺一不可（鼓掌、合掌）：手里本来拿着的也得先放下
        public float In = 0.18f, Out = 0.3f;
        public float Rate = 1f;
        public float[] Hits = Array.Empty<float>();      // 碰到东西的那几下：按到底、抓住、快门响，第几秒
        public Vector2 Lent = new Vector2(0f, float.MaxValue);      // 递出去、拿起来的那件东西（IFigure.Play 给的）从第几秒到第几秒在手里
        public HandProp[] Held = HandProp.None;
    }

    // motions.json：K 好的动作的登记表，由 art/motions 那边写出，字段的意思同 PoseDef、ActDef。
    [Serializable]
    sealed class MotionList
    {
        public Style[] styles = Array.Empty<Style>();
        public Item[] items = Array.Empty<Item>();
        public Hold[] holds = Array.Empty<Hold>();               // 各人自己那一套里手上一直拿着东西的动作
        public Mood[] moods = Array.Empty<Mood>();               // 带着表情的动作

        [Serializable] public sealed class Style { public string look, style; public bool stiff; }      // stiff：引擎不替他加晃动、倾身、转头，一举一动全照动作

        [Serializable]
        public sealed class Item
        {
            public string clip, kind, rest, say, talk, arm;
            public string[] names = Array.Empty<string>();
            public bool seat, ground, lie, astride, free, beat, walks, desk, counter, head, both, upper = true;
            public float wall, drop, @in = 0.18f, @out = 0.3f, rate = 1f;
            public float[] hit = Array.Empty<float>(), lent = Array.Empty<float>();
            public Held[] held = Array.Empty<Held>();
        }

        [Serializable] public sealed class Hold { public string clip; public Held[] held = Array.Empty<Held>(); }

        [Serializable] public sealed class Mood { public string clip; public Face[] faces = Array.Empty<Face>(); }

        [Serializable] public sealed class Face { public float at; public string name; }     // 从第几秒起是什么表情

        [Serializable] public sealed class Held { public string id, hand; public float[] at, turn, boy; public float scale = 1f, since, until = float.MaxValue; }
    }

    // 名字 -> 动作。名字不分大小写；一个动作可以有几个叫法。
    static class Motions
    {
        public const string Stand = "Stand", Walk = "Walk", Run = "Run", Sprint = "Sprint", SitDown = "SitDown", StandUp = "StandUp", Jump = "Jump";

        public static readonly PoseDef Standing = new PoseDef { Clip = Stand, Say = "Talk" };

        // 撑着伞的样子。别的姿势要撑伞时，举伞的那条胳膊也照它摆（FigureMotor.Umbrella）。
        public static PoseDef Umbrella => umbrella ??= Pose("umbrella");
        static PoseDef umbrella;

        // 摆着这个姿势腾不腾得出一只手来撑伞：抱着推着东西、手搁在台面上、躺着、骑着车、踩着拍子的都不行。
        public static bool Handy(PoseDef d) => !d.Lie && !d.Astride && !d.Beat && !d.Counter && !(d.Walks && d.Arm < 0 && d.Held.Length == 0) && !Array.Exists(d.Held, h => h.Worn);

        // 说话那几段里两手都收着的时刻（占全长多少），从这里开口。
        public static readonly float[] Cues = { 0f, 0.27f, 0.64f };

        // 坐着面前有桌子：小臂搭到桌上去的那份。
        public static string AtDesk(string clip) => Of(clip).Plain switch { "Sit" => "SitTable", "SitTalk" => "SitTableTalk", _ => clip };
        public static bool OnDesk(string clip) => Of(clip).Desk;

        // 坐着、躺着的姿势和动作用的：身子有坐面、床面托着。
        public static bool Propped(string clip) => propped.Contains(clip);

        // 自己那一套里的这段动作手上一直拿着什么；男女两份拿法不一样的也各写在各自那段上。
        public static HandProp[] HeldIn(string clip) => Of(inHand, clip) ?? HandProp.None;

        // 一次性动作放 clip 这一段时手里拿着什么。
        public static HandProp[] HeldIn(ActDef act, string clip) => act == null ? HandProp.None : HeldIn(clip) is { Length: > 0 } own ? own : act.Held;

        // 这段动作第 time 秒脸上带着什么表情，没有是 null。
        public static string FaceIn(string clip, float time)
        {
            var faces = Of(moods, clip);
            if (faces == null) return null;
            var at = faces.Length - 1;
            while (at > 0 && faces[at].at > time) at--;
            return faces[at].name;
        }

        // 按动作的文件名查，男生那份没有单独写就用一样的。
        static T Of<T>(Dictionary<string, T> table, string clip) where T : class
        {
            if (clip == null || table.Count == 0) return null;
            if (table.TryGetValue(clip, out var found)) return found;
            return clip.EndsWith("M", StringComparison.Ordinal) && table.TryGetValue(clip.Substring(0, clip.Length - 1), out found) ? found : null;
        }

        // 这个外观自己那一套动作叫什么（文件名里 _ 后面的），没有是 null。换了身衣服还是那个人：没有单独登记的用他平时那套。
        public static string Style(string look) => styles.TryGetValue(look, out var style) || styles.TryGetValue(Outfits.Who(look), out style) ? style : null;

        // 影子那样不像活人的：不会自己换重心、倾身、扭头看人。
        public static bool Stiff(string look) => stiff.Contains(look) || stiff.Contains(Outfits.Who(look));

        // 主角用自己那台，别人从几款里照名字挑，每次都是同一款。
        static readonly string[] phones = { "phone_case_a", "phone_case_b", "phone_case_c" };
        public static string PhoneOf(string look)
        {
            if (look.StartsWith("player_", StringComparison.Ordinal)) return "phone_player";
            var sum = 0;
            foreach (var c in look) sum += c;
            return phones[sum % phones.Length];
        }

        const string List = "Models/Motions/People/motions";
        static readonly Dictionary<string, string> styles = new Dictionary<string, string>();
        static readonly HashSet<string> propped = new HashSet<string>(), desks = new HashSet<string>(), stiff = new HashSet<string>();
        static readonly Dictionary<string, HandProp[]> inHand = new Dictionary<string, HandProp[]>();
        static readonly Dictionary<string, MotionList.Face[]> moods = new Dictionary<string, MotionList.Face[]>();
        static readonly Dictionary<(string, int, Vector3, Vector3, Vector3, Vector3), HandProp> things = new Dictionary<(string, int, Vector3, Vector3, Vector3, Vector3), HandProp>();
        static readonly Dictionary<string, (string Plain, bool Desk)> traits = new Dictionary<string, (string, bool)>();

        // clip 是文件名，可能带着 _style 和男生的 M。每人每帧都来问，算过的记着。
        static (string Plain, bool Desk) Of(string clip)
        {
            if (traits.TryGetValue(clip, out var known)) return known;
            var plain = clip;
            foreach (var style in styles.Values)
            {
                var tail = "_" + style;
                if (clip.EndsWith(tail, StringComparison.Ordinal)) plain = clip.Substring(0, clip.Length - tail.Length);
                else if (clip.EndsWith(tail + "M", StringComparison.Ordinal)) plain = clip.Substring(0, clip.Length - tail.Length - 1) + "M";
                else continue;
                break;
            }
            return traits[clip] = (plain, desks.Contains(plain) || plain.EndsWith("M", StringComparison.Ordinal) && desks.Contains(plain.Substring(0, plain.Length - 1)));
        }

        static readonly Dictionary<string, PoseDef> poses = new Dictionary<string, PoseDef>(StringComparer.OrdinalIgnoreCase);
        static readonly Dictionary<string, ActDef> acts = new Dictionary<string, ActDef>(StringComparer.OrdinalIgnoreCase);
        static readonly HashSet<string> unknown = new HashSet<string>();

        static Motions()
        {
            Add(Standing, "stand", "idle");
            Read();
        }

        // 除了站着，姿势和动作全在 json 里。静态构造里抛出去，整个类就再也用不了，所以坏了的那一条报错、不登记。
        static void Read()
        {
            var file = Resources.Load<TextAsset>(List);
            if (file == null)
            {
                Debug.LogError($"找不到动作登记表 Resources/{List}.json");
                return;
            }
            MotionList list;
            try { list = JsonUtility.FromJson<MotionList>(file.text); }
            catch (ArgumentException e)
            {
                Debug.LogError($"动作登记表 Resources/{List}.json 读不懂：{e.Message}");
                return;
            }
            foreach (var s in list.styles)
            {
                styles[s.look] = s.style;
                if (s.stiff) stiff.Add(s.look);
            }
            foreach (var item in list.items)
                try { Add(item); }
                catch (FormatException e) { Debug.LogError($"动作登记表 Resources/{List}.json 里的 {item.clip}：{e.Message}"); }
            foreach (var hold in list.holds)
                try { inHand[hold.clip] = Array.ConvertAll(hold.held, Thing); }
                catch (FormatException e) { Debug.LogError($"动作登记表 Resources/{List}.json 里的 {hold.clip}：{e.Message}"); }
            foreach (var mood in list.moods)
                if (mood.faces.Length > 0) moods[mood.clip] = mood.faces;
        }

        static void Add(MotionList.Item item)
        {
            var held = Array.ConvertAll(item.held, Thing);
            switch (item.kind)
            {
                case "pose":
                    var pose = new PoseDef
                    {
                        Clip = item.clip, Rest = Text(item.rest), Say = Text(item.say), Talk = Text(item.talk), Seat = item.seat, Ground = item.ground, Lie = item.lie, Astride = item.astride, Free = item.free, Beat = item.beat, Walks = item.walks,
                        Drop = item.drop, Wall = item.wall, Counter = item.counter, Held = held,
                        Arm = Text(item.arm) switch { null => -1, "L" => 0, "R" => 1, var other => throw new FormatException($"arm 只能是 L、R，不是「{other}」") },
                    };
                    Add(pose, item.names);
                    break;
                case "act":
                    if (item.lent.Length != 0 && item.lent.Length != 2) throw new FormatException("lent 该是两个数：从第几秒到第几秒");
                    var act = new ActDef
                    {
                        Clip = item.clip, Upper = item.upper, Seat = item.seat, Lie = item.lie, Counter = item.counter, Head = item.head, Both = item.both, In = item.@in, Out = item.@out, Rate = item.rate, Hits = item.hit, Held = held,
                    };
                    if (item.lent.Length == 2) act.Lent = new Vector2(item.lent[0], item.lent[1]);
                    Add(act, item.names);
                    break;
                default: throw new FormatException($"kind 只能是 pose、act，不是「{item.kind}」");
            }
            if (item.desk) desks.Add(item.clip);
        }

        // 同一件东西同一种拿法只算一件：站着抱书和走着抱书换来换去，手里的书不用换。
        static HandProp Thing(MotionList.Held h)
        {
            Vector3 at = Three(h.at, "at"), turn = Three(h.turn, "turn"), boy = h.boy == null || h.boy.Length == 0 ? at : Three(h.boy, "boy");
            var side = h.hand switch
            {
                "L" => HandProp.Left, "R" => HandProp.Right, "chest" => HandProp.Chest, "hips" => HandProp.Hips, "desk" => HandProp.Table,
                _ => throw new FormatException($"held 的 hand 只能是 L、R、chest、hips、desk，不是「{h.hand}」"),
            };
            var key = (h.id, side, at, boy, turn, new Vector3(h.scale, h.since, h.until));
            return things.TryGetValue(key, out var known) ? known : things[key] = new HandProp { Id = h.id, Side = side, At = at, Boy = boy, Turn = Quaternion.Euler(turn), Scale = h.scale, Since = h.since, Until = h.until };
        }

        // JsonUtility 把没写的字符串读成空串，这边是用 null 表示没有。
        static string Text(string s) => string.IsNullOrEmpty(s) ? null : s;

        static Vector3 Three(float[] v, string what) => v != null && v.Length == 3 ? new Vector3(v[0], v[1], v[2]) : throw new FormatException($"held 的 {what} 该是三个数");

        static void Add(PoseDef def, params string[] names)
        {
            foreach (var name in names) poses[name] = def;
            if (!def.Seat && !def.Lie) return;
            foreach (var clip in new[] { def.Clip, def.Rest, def.Say })
                if (clip != null) propped.Add(clip);
        }
        static void Add(ActDef def, params string[] names)
        {
            foreach (var name in names) acts[name] = def;
            if (def.Seat || def.Lie) propped.Add(def.Clip);
        }

        // 下面几个问的都是登记过的姿势，名字不认识就是「不是」。
        static bool Is(string name, Func<PoseDef, bool> what) => name != null && poses.TryGetValue(name, out var def) && what(def);
        public static bool IsPose(string name) => Is(name, _ => true);
        public static bool Seated(string name) => Is(name, d => d.Seat);
        // 手里、身上拿着手机、报纸、杯子、琴。只是面前桌上摆着东西的不算。
        public static bool Busy(string name) => Is(name, d => Array.Exists(d.Held, h => !h.Laid));
        // 站着、干着活的人和主角说话时摆什么姿势。
        public static string WhileTalking(string name) => poses.TryGetValue(name, out var d) && d.Talk != null ? d.Talk : "stand";
        // 琴这样挂在身上的。
        public static bool Worn(string name) => Is(name, d => Array.Exists(d.Held, h => h.Worn));
        // 手在台面上干活的。
        public static bool Counter(string name) => Is(name, d => d.Counter);
        // 闭着眼睡着。
        public static bool Asleep(string name) => Is(name, d => FaceIn(d.Clip, 0f) == "asleep");
        // 这种坐法配不配面前的桌子：趴在桌上写字的得有桌子，翘着腿、抱着书包的不能有。
        public static bool Suits(string name, bool table) => Is(name, d => table ? OnDesk(AtDesk(d.Clip)) : !OnDesk(d.Clip));

        // 这个动作开始以后多少秒碰到东西：按钮这时候亮，地上的东西这时候进手里。没标的是 0。
        public static float Hit(string name) => Act(name) is { Hits: { Length: > 0 } hits } act ? hits[0] / act.Rate : 0f;
        // 用指节敲东西的动作（Knock…），每落一下响一声：各在第几秒。别的动作是空的。
        public static float[] Raps(string name) => acts.TryGetValue(name, out var act) && act.Clip.StartsWith("Knock", StringComparison.Ordinal) ? Array.ConvertAll(act.Hits, h => h / act.Rate) : Array.Empty<float>();

        // 空是站着；不认识的报一次，也站着。
        public static PoseDef Pose(string name)
        {
            if (string.IsNullOrEmpty(name)) return Standing;
            if (poses.TryGetValue(name, out var def)) return def;
            if (unknown.Add(name)) Debug.LogError($"没有姿势 {name}（能用的：{string.Join(" ", poses.Keys)}）");
            return Standing;
        }

        public static ActDef Act(string name)
        {
            if (string.IsNullOrEmpty(name)) return null;
            if (acts.TryGetValue(name, out var def)) return def;
            if (unknown.Add(name)) Debug.LogError($"没有动作 {name}（能用的：{string.Join(" ", acts.Keys)}）");
            return null;
        }
    }
}
