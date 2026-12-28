using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace SystemPrompt.World
{
    // layout.json / <房间>.json -> Layout。坐标加上原点，缺的字段留空表；写错的地方报错，带文件名和字段，那一项跳过，
    // 其余照常用。格式见 art/world/SPEC.md。
    // 任务、作息、小委托自己要用的不写进场景那份，另放在 World/spots/<街区 key 或场所 id>.json，读的时候并进来：
    // 场景重新导出时整个目录换掉，这些还在。格式：
    //   spots stands props lamps   同 layout.json，加进去；props 的一件写了 when 就跟着委托出现和收走（条件见 Quests.Holds）；
    //                              带 when 的一件还能写 way（几个点）、pace、once 顺着线漂（河灯），再写 trail 就是跑掉，一路留下那样东西；blink 一亮一灭；
    //                              stands 的一个也能写 when（那时候才有人站着），way 指定摆成哪一种（舞台底下挥荧光棒的）
    //   edits                      场景里现成的点改几样：[{"id", 要改的 kind、name、pos、yaw}]
    //   away                       场景里的摆设拿掉几件：[{"id","pos"}]，半米以内的那一件
    //   marks                      剧情里人站的地方：[{"id","pos","yaw"}]，不出互动，剧本里当地点写
    //   shots                      剧情点名的机位：[{"id","pos","look","fov"}]，要动的加 to（推到哪）、turn（转去看哪）、seconds
    //   train                      只有车站写：这个条件成立的时候，电车停在站里开着门不走
    public static class LayoutReader
    {
        public const string Root = "World/";      // Resources 下

        static readonly HashSet<string> SpotKinds = new HashSet<string> { "talk", "shop", "sit", "look", "item", "photo", "stall", "board", "cat", "wifi", "phone" };
        static readonly HashSet<string> Poses = new HashSet<string> { "stand", "sit", "lean", "phone", "queue", "work", "chat" };
        static readonly HashSet<string> Whos = new HashSet<string> { "student", "adult", "elder", "child", "staff", "any" };

        // World/<folder>/<file>.json，坐标加 origin；area 写进 Spot.Area、Stand.Area（街区 key 或场所 id）。
        // 没有这个文件、整份读不懂都报错并返回 null。
        public static Layout Read(string folder, string file, Vector3 origin, string area)
        {
            var text = Text(folder, file);
            return text == null ? null : Whole(text, Extra(area), Path(folder, file), origin, area);
        }

        // 同上，解析放在后台线程。
        public static async Awaitable<Layout> ReadAsync(string folder, string file, Vector3 origin, string area)
        {
            var text = Text(folder, file);
            if (text == null) return null;
            var extra = Extra(area);
            await Awaitable.BackgroundThreadAsync();
            Layout layout;
            try { layout = Whole(text, extra, Path(folder, file), origin, area); }
            finally { await Awaitable.MainThreadAsync(); }
            return layout;
        }

        // 场景不是这边装的（缓存海）：只有剧情自己的那一份。
        public static Layout Stage(string area)
        {
            var text = Text("spots", area);
            return text == null ? null : Parse(text, Path("spots", area), Vector3.zero, area);
        }

        static string Path(string folder, string file) => Root + folder + "/" + file;

        static string Text(string folder, string file)
        {
            var asset = Resources.Load<TextAsset>(Path(folder, file));
            if (asset == null) Debug.LogError($"找不到布局 Resources/{Path(folder, file)}.json");
            return asset == null ? null : asset.text;
        }

        // 没有另加的点是 null。
        static string Extra(string area)
        {
            var asset = Resources.Load<TextAsset>(Path("spots", area));
            return asset == null ? null : asset.text;
        }

        static Layout Whole(string text, string extra, string file, Vector3 origin, string area)
        {
            var l = Parse(text, file, origin, area);
            var more = l == null || extra == null ? null : Parse(extra, Path("spots", area), origin, area);
            if (more == null) return l;
            Amend(l, Json.Parse(extra, Path("spots", area) + ".json"), origin);
            foreach (var s in more.Spots)
                if (l.Spots.Exists(o => o.Id == s.Id)) Debug.LogError($"{Path("spots", area)}.json 的点「{s.Id}」和场景里的重了");
                else l.Spots.Add(s);
            l.Props.AddRange(more.Props);
            l.Staged.AddRange(more.Staged);
            l.Stands.AddRange(more.Stands);
            l.Lamps.AddRange(more.Lamps);
            l.Kindled.AddRange(more.Kindled);
            l.Marks.AddRange(more.Marks);
            l.Shots.AddRange(more.Shots);
            if (more.Train != "") l.Train = more.Train;
            return l;
        }

        static void Amend(Layout l, Json json, Vector3 origin)
        {
            foreach (var j in List(json["edits"]))
            {
                var id = Id(j);
                var s = l.Spots.Find(o => o.Id == id);
                if (s == null)
                {
                    Wrong(j, $"场景里没有「{id}」这个点");
                    continue;
                }
                if (j["kind"].Exists) s.Kind = Word(j["kind"], SpotKinds, s.Kind);
                if (j["name"].Exists) s.Name = j["name"].String();
                if (j["pos"].Exists) s.Pos = Vector(j["pos"]) + origin;
                if (j["yaw"].Exists) s.Yaw = j["yaw"].Float();
            }
            foreach (var j in List(json["away"]))
            {
                if (!Point(j)) continue;
                var (id, at) = (Id(j), Vector(j["pos"]) + origin);
                // id 写 stand 的是站在、坐在那里的路人。
                if (id == "stand")
                {
                    if (l.Stands.RemoveAll(s => (s.Pos - at).sqrMagnitude < 0.04f) == 0) Wrong(j, "这里没有路人");
                    continue;
                }
                var i = l.Props.FindIndex(p => p.Id == id && (p.Pos - at).sqrMagnitude < 0.25f);
                if (i < 0) Wrong(j, $"这里没有「{id}」这件摆设");
                else l.Props.RemoveAt(i);
            }
        }

        // text 是文件内容，file 只用来报错。
        public static Layout Parse(string text, string file, Vector3 origin, string area)
        {
            Json json;
            try { json = Json.Parse(text, file + ".json"); }
            catch (FormatException e)
            {
                Debug.LogError("布局读不懂：" + e.Message);
                return null;
            }
            if (json.Kind != JsonKind.Object)
            {
                Wrong(json, "整份该是一个对象");
                return null;
            }

            var l = new Layout { Key = area, Origin = origin, Train = json["train"].String() };       // 文件里的 key 是目录名，几间房共用一个
            Vector3 At(Json p) => Vector(p) + origin;

            foreach (var j in List(json["spawns"]))
                if (Point(j)) l.Spawns.Add(new SpawnPoint { Id = Id(j), Pos = At(j["pos"]), Yaw = j["yaw"].Float() });
            foreach (var j in List(json["doors"]))
                if (Point(j)) l.Doors.Add(new Door { Id = Id(j), Name = j["name"].String(), Pos = At(j["pos"]), Yaw = j["yaw"].Float(), Width = j["width"].Float(1.6f) });
            foreach (var j in List(json["spots"]))
                if (Point(j)) l.Spots.Add(new Spot { Id = Id(j), Kind = Word(j["kind"], SpotKinds, "look"), Name = j["name"].String(), Pos = At(j["pos"]), Yaw = j["yaw"].Float(), Area = area });
            foreach (var j in List(json["stands"]))
                if (Point(j)) l.Stands.Add(new Stand { Pos = At(j["pos"]), Yaw = j["yaw"].Float(), Pose = Word(j["pose"], Poses, "stand"), Who = Word(j["who"], Whos, "any"), Area = area, Way = j["way"].String(), When = j["when"].String() });
            foreach (var j in List(json["props"]))
                if (Point(j) && Id(j) != "")
                {
                    var p = new PropPlace { Id = j["id"].String(), When = j["when"].String(), Pos = At(j["pos"]), Yaw = j["yaw"].Float(), Scale = Positive(j["scale"], 1f), Dark = !j["lit"].Bool(true) };
                    if (j["way"].Exists)
                    {
                        var way = new List<Vector3>();
                        foreach (var at in List(j["way"])) way.Add(At(at));
                        if (way.Count < 2 || p.When == "") Wrong(j, "way 至少要两个点，而且只有带 when 的摆设能漂");
                        else (p.Way, p.Pace, p.Once, p.Trail) = (way.ToArray(), Positive(j["pace"], 0.3f), j["once"].Bool(), j["trail"].String());
                    }
                    if (j["blink"].Exists)
                    {
                        p.Blink = new Vector2(j["blink"][0].Float(), j["blink"][1].Float());
                        if (p.Blink.x <= 0f || p.Blink.y <= 0f || p.When == "") Wrong(j, "blink 写露几秒、藏几秒，两个都要大于 0，而且只有带 when 的摆设能闪");
                    }
                    (p.When == "" ? l.Props : l.Staged).Add(p);
                }
            foreach (var j in List(json["lamps"]))
                if (Point(j))
                {
                    var lamp = new Lamp { Pos = At(j["pos"]), Color = Colour(j["color"], new Color(1f, 0.85f, 0.63f)), Range = Positive(j["range"], 7f), Kind = j["kind"].String("street"), When = j["when"].String() };
                    (lamp.When == "" ? l.Lamps : l.Kindled).Add(lamp);
                }
            foreach (var j in List(json["marks"]))
                if (Point(j)) l.Marks.Add(new SpawnPoint { Id = Id(j), Pos = At(j["pos"]), Yaw = j["yaw"].Float(), Sit = j["sit"].Bool() });
            foreach (var j in List(json["shots"]))
                if (Point(j))
                    l.Shots.Add(new CameraShot
                    {
                        Id = Id(j), Pos = At(j["pos"]), Look = At(j["look"]), To = j["to"].Exists ? At(j["to"]) : (Vector3?)null, Turn = j["turn"].Exists ? At(j["turn"]) : (Vector3?)null,
                        Fov = Positive(j["fov"], 40f), Seconds = Positive(j["seconds"], 6f), Roll = j["roll"].Float(),
                    });
            foreach (var j in List(json["sounds"]))
                if (Point(j)) l.Sounds.Add(new SoundPoint { Kind = j["kind"].String("street"), Pos = At(j["pos"]), Radius = Positive(j["radius"], 25f) });
            foreach (var j in List(json["movers"]))
                if (Name(j["object"], out var name))
                    l.Movers.Add(new Mover
                    {
                        Object = name, Kind = j["kind"].String("slide"), On = j["on"].String("near"),
                        Axis = j["axis"].Exists ? Vector(j["axis"]) : Vector3.up, Amount = j["amount"].Float(), Seconds = Positive(j["seconds"], 1f),
                        Repeat = j["loop"].String() == "repeat" || j["repeat"].String() == "restart",
                    });
            foreach (var j in List(json["areas"]))
                if (Flat(j["center"], out var centre) && Flat(j["size"], out var size))
                    l.Zones.Add(new Zone { Name = j["name"].String(), Area = new Rect(centre.x + origin.x - size.x / 2f, centre.y + origin.z - size.y / 2f, size.x, size.y) });

            var walk = json["walk"];
            foreach (var j in List(walk["nodes"])) l.Nodes.Add(At(j));     // 写坏的也占一个号，后面的边才对得上
            foreach (var j in List(walk["edges"]))
            {
                int a = j[0].Int(-1), b = j[1].Int(-1);
                if (a < 0 || b < 0 || a >= l.Nodes.Count || b >= l.Nodes.Count) Wrong(j, $"该是 [节点号, 节点号, 宽度]，节点一共 {l.Nodes.Count} 个");
                else l.Edges.Add((a, b, Positive(j[2], 2f)));
            }

            // 道路和车站
            foreach (var j in List(json["lanes"]))
            {
                var points = new List<Vector3>();
                foreach (var p in List(j["points"]))
                    if (p.Count == 2) { if (Flat(p, out var v)) points.Add(new Vector3(v.x, 0f, v.y) + origin); }
                    else points.Add(At(p));
                if (points.Count < 2) Wrong(j, "车道至少要两个点");
                else l.Lanes.Add(new Lane { Id = Id(j), Points = points.ToArray(), Next = Strings(j["next"]) });
            }
            foreach (var j in List(json["crossings"]))
                if (Point(j)) l.Crossings.Add(new Crossing { Pos = At(j["pos"]), Yaw = j["yaw"].Float(), Width = Positive(j["width"], 4f), Light = j["light"].String() });
            foreach (var j in List(json["bus_bays"])) if (Point(j)) l.BusBays.Add((At(j["pos"]), j["yaw"].Float()));
            foreach (var j in List(json["taxi_bays"])) if (Point(j)) l.TaxiBays.Add((At(j["pos"]), j["yaw"].Float()));

            // 迷宫。宝箱、机关、字条、信标的 id 要存档，不能重
            var seen = new HashSet<string>();
            bool Own(Json j)
            {
                if (!Point(j) || Id(j) == "") return false;
                if (seen.Add(j["id"].String())) return true;
                Wrong(j["id"], $"「{j["id"].String()}」和别的重了");
                return false;
            }
            foreach (var j in List(json["beacons"])) if (Own(j)) l.Beacons.Add((j["id"].String(), At(j["pos"])));
            foreach (var j in List(json["chests"])) if (Own(j)) l.Chests.Add(new Chest { Id = j["id"].String(), Pos = At(j["pos"]), Yaw = j["yaw"].Float(), Tier = Mathf.Clamp(j["tier"].Int(1), 1, 3) });
            foreach (var j in List(json["notes"])) if (Own(j)) l.Notes.Add(new Note { Id = j["id"].String(), Pos = At(j["pos"]), Yaw = j["yaw"].Float(), Text = j["text"].String() });
            foreach (var j in List(json["switches"]))
                if (Own(j))
                    l.Switches.Add(new Switch
                    {
                        Id = j["id"].String(), Kind = j["kind"].String("lever"), Pos = At(j["pos"]), Model = j["model"].Exists ? At(j["model"]) : (Vector3?)null, Yaw = j["yaw"].Float(),
                        Opens = Strings(j["opens"]), Prompt = j["prompt"].String(), Answer = j["answer"].String(),
                        Options = Strings(j["options"]).OrderBy(o => o, StringComparer.Ordinal).ToArray(),      // 卡片在柜子里按号排，对的那张不会总在头一个
                        Clues = Strings(j["clues"]),
                    });
            foreach (var j in List(json["enemies"]))
            {
                var route = new List<int>();
                foreach (var n in List(j["route"]))
                    if (n.Kind == JsonKind.Number && n.Int() >= 0 && n.Int() < l.Nodes.Count) route.Add(n.Int());
                    else Wrong(n, $"没有这个路网节点，一共 {l.Nodes.Count} 个");
                if (route.Count == 0) Wrong(j, "巡逻路线是空的");
                else l.Enemies.Add(new EnemyRoute { Id = Id(j), Zone = j["zone"].Int(1), Route = route.ToArray() });
            }
            var boss = json["boss"];
            if (boss.Exists && Point(boss)) l.Boss = (At(boss["pos"]), boss["yaw"].Float(), Positive(boss["radius"], 13f));
            // 迷宫的信标写在 beacons 里，归 MazeRun；有的场景在 spots 里又写了一遍 wifi，那是街上的做法，留着就多出一座，地图上也多一个。
            if (l.Beacons.Count > 0) l.Spots.RemoveAll(s => s.Kind == "wifi");
            return l;
        }

        // ---------------------------------------------------------------- 取值，写错就报

        static void Wrong(Json j, string what) => Debug.LogError($"布局数据错误 {j.Where}：{what}");

        // 该是数组的字段；没写就是空的。
        static Json List(Json j)
        {
            if (!j.Exists || j.Kind == JsonKind.Array) return j;
            Wrong(j, "该是数组");
            return default;
        }

        // 每一项都要有 pos。
        static bool Point(Json j)
        {
            if (j.Kind != JsonKind.Object) { Wrong(j, "该是一个对象"); return false; }
            var pos = j["pos"];
            if (!pos.Exists) { Wrong(j, "缺 pos"); return false; }
            if (Numbers(pos, 3)) return true;
            Wrong(pos, "该是 [x, y, z] 三个数");
            return false;
        }

        static bool Numbers(Json j, int count)
        {
            if (j.Kind != JsonKind.Array || j.Count != count) return false;
            foreach (var n in j) if (n.Kind != JsonKind.Number) return false;
            return true;
        }

        static Vector3 Vector(Json j)
        {
            if (Numbers(j, 3)) return new Vector3(j[0].Float(), j[1].Float(), j[2].Float());
            Wrong(j, "该是 [x, y, z] 三个数");
            return Vector3.zero;
        }

        static bool Flat(Json j, out Vector2 v)
        {
            v = new Vector2(j[0].Float(), j[1].Float());
            if (Numbers(j, 2)) return true;
            Wrong(j, "该是两个数");
            return false;
        }

        static float Positive(Json j, float fallback)
        {
            if (!j.Exists) return fallback;
            if (j.Kind == JsonKind.Number && j.Float() > 0f) return j.Float();
            Wrong(j, "该是大于 0 的数");
            return fallback;
        }

        static string Id(Json j)
        {
            var id = j["id"];
            if (id.Kind == JsonKind.String) return id.String();
            if (id.Kind == JsonKind.Number) return id.Int().ToString();
            Wrong(j, "缺 id");
            return "";
        }

        static bool Name(Json j, out string name)
        {
            name = j.String();
            if (name != "") return true;
            Wrong(j, "缺物体名");
            return false;
        }

        static string Word(Json j, HashSet<string> known, string fallback)
        {
            if (!j.Exists) return fallback;
            var word = j.String();
            if (known.Contains(word)) return word;
            Wrong(j, $"没有「{word}」这一种，当成 {fallback}");
            return fallback;
        }

        static string[] Strings(Json j)
        {
            var list = List(j);
            if (list.Count == 0) return Array.Empty<string>();
            var all = new string[list.Count];
            var i = 0;
            foreach (var s in list) all[i++] = s.Kind == JsonKind.Number ? s.Int().ToString() : s.String();
            return all;
        }

        // "#RRGGBB" 或 "#RRGGBBAA"。自己解析：ColorUtility 只能在主线程用。
        public static Color Colour(Json j, Color fallback)
        {
            if (!j.Exists) return fallback;
            if (Hex(j.String(), out var c)) return c;
            Wrong(j, "该是 #RRGGBB 这样的颜色");
            return fallback;
        }

        public static bool Hex(string text, out Color color)
        {
            color = Color.white;
            if (text == null || text.Length != 7 && text.Length != 9 || text[0] != '#') return false;
            uint value = 0;
            for (var i = 1; i < text.Length; i++)
            {
                var c = text[i] | 0x20;
                var digit = c >= '0' && c <= '9' ? c - '0' : c >= 'a' && c <= 'f' ? c - 'a' + 10 : -1;
                if (digit < 0) return false;
                value = value << 4 | (uint)digit;
            }
            if (text.Length == 7) value = value << 8 | 0xFF;
            color = new Color((value >> 24 & 0xFF) / 255f, (value >> 16 & 0xFF) / 255f, (value >> 8 & 0xFF) / 255f, (value & 0xFF) / 255f);
            return true;
        }
    }
}
