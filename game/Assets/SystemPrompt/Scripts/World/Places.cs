using System;
using System.Collections.Generic;
using UnityEngine;

namespace SystemPrompt.World
{
    // 能去的全部地方。资产目录名就是云端交付的 key（Resources/World/<key>/）：几间室内共用一个目录和一份 materials.json。
    public static class Places
    {
        public const string City = "city";

        // 城里除了九个街区还有这两件：路网带布局（车道、斑马线、人行道路网），城外远景只有模型和一圈边墙。
        public const string Roads = "roads", CityEdge = "city_edge";

        // 每块 160 米见方，街区之间那半条路算进各自的范围，走在路上也说得出在哪一带；教学区东西各宽出 7 米，和两侧直接相接；
        // 河堤东边、车站南边越过了格子。
        public static readonly DistrictDef[] Districts =
        {
            District("sakura", "樱花道", "park", 0, 0, -80, 80, -80, 80),
            District("campus_main", "潜川学园", "school", 0, 160, -87, 87, 80, 240),
            District("campus_sports", "学园运动区", "school", 160, 160, 87, 240, 80, 240),
            District("shopping", "站前商店街", "street", 0, -160, -80, 80, -240, -80),
            District("station", "镜原站", "station", 160, -160, 80, 240, -250, -80),
            District("oldtown", "老街夜市", "street", -160, -160, -240, -80, -240, -80),
            District("residential", "汐见住宅区", "street", -160, 0, -240, -80, -80, 80),
            District("riverside", "潜川河堤公园", "river", 160, 0, 80, 260, -80, 80),
            District("shrine", "镜原神社", "shrine", -160, 160, -240, -87, 80, 240),
        };

        public static readonly PlaceDef[] All =
        {
            new PlaceDef { Id = City, Name = "镜原市", Kind = PlaceKind.City, Folder = "", File = "", Music = "story", Sound = "street", Out = "" },

            Room("campus_rooms", "corridor_2f", "教学楼 二楼走廊", "school"),
            Room("campus_rooms", "classroom_2c", "2 年 C 班", "school", "corridor_2f"),
            Room("campus_rooms", "council", "学生会室", "indoor", "corridor_2f"),
            Room("campus_rooms", "library", "图书馆", "indoor"),
            Room("campus_rooms", "infirmary", "保健室", "indoor"),
            Room("campus_halls", "canteen", "食堂", "school"),
            Room("campus_halls", "gym", "体育馆", "school"),
            Room("campus_halls", "club_music", "轻音部", "indoor"),
            Room("campus_halls", "club_ai", "电脑部", "indoor"),
            Room("shop_rooms_a", "conbini", "缓存便利店", "indoor"),
            Room("shop_rooms_a", "bookshop", "断章书店", "indoor"),
            Room("shop_rooms_a", "phone_shop", "满格通讯", "indoor"),
            Room("shop_rooms_a", "homeware", "锅碗瓢盆生活馆", "indoor"),
            Room("shop_rooms_a", "accessory", "星屑饰品", "indoor"),
            Room("shop_rooms_b", "boutique", "换季 WARDROBE", "indoor"),
            Room("shop_rooms_b", "cafe", "三点咖啡", "indoor"),
            Room("shop_rooms_b", "arcade", "像素乐园", "indoor"),
            Room("shop_rooms_b", "ramen", "深夜拉面 鲸", "indoor"),
            Room("shop_rooms_b", "bakery", "麦田面包房", "indoor"),
            Room("home_rooms", "player_home", "汐见公寓 我的家", "indoor"),
            Room("home_rooms", "train_inside", "镜原环线 车厢", "station"),

            Maze("maze_cloud", "云端回廊", "sea"),
            Maze("maze_library", "静默书库", "deep"),
            Maze("maze_recycle", "回收站", "deep"),
        };

        // 旧的缓存海，两层。主线在里面演，城里去不了，所以不在 All 里；场景是迷宫那一片（DungeonWorld），这边只有剧情的站位和机位。
        static readonly PlaceDef[] seas = { Sea("cache_sea_shallows", "缓存海 · 浅层"), Sea("cache_sea_deep", "缓存海 · 深层") };

        static readonly Dictionary<string, PlaceDef> byId = new Dictionary<string, PlaceDef>();
        static readonly Dictionary<string, DistrictDef> byKey = new Dictionary<string, DistrictDef>();

        static Places()
        {
            foreach (var p in All) byId.Add(p.Id, p);
            foreach (var p in seas) byId.Add(p.Id, p);
            foreach (var d in Districts) byKey.Add(d.Key, d);
        }

        // 没有这个 id 是 null。
        public static PlaceDef Find(string id) => id != null && byId.TryGetValue(id, out var p) ? p : null;
        public static DistrictDef District(string key) => key != null && byKey.TryGetValue(key, out var d) ? d : null;

        // 布局文件名：街区和迷宫的叫 layout.json，室内的跟房间同名。
        public static string LayoutFile(this PlaceDef place) => place.Kind == PlaceKind.Room ? place.File : "layout";

        // 这一点在哪个街区；城外的算最近的一个。
        public static DistrictDef DistrictAt(Vector3 at)
        {
            DistrictDef best = null;
            var near = float.MaxValue;
            foreach (var d in Districts)
            {
                var away = Away(d, at);
                if (away >= near) continue;
                near = away;
                best = d;
            }
            return best;
        }

        // 离街区边上多远（平面距离），在里面是 0。
        public static float Away(DistrictDef d, Vector3 at)
        {
            var x = Mathf.Max(d.Area.xMin - at.x, at.x - d.Area.xMax, 0f);
            var z = Mathf.Max(d.Area.yMin - at.z, at.z - d.Area.yMax, 0f);
            return Mathf.Sqrt(x * x + z * z);
        }

        // 除 near 外按离 near 的远近排，后台装街区用这个顺序。
        public static List<DistrictDef> ByDistance(Vector3 near)
        {
            var list = new List<DistrictDef>(Districts);
            list.Sort((a, b) => Away(a, near).CompareTo(Away(b, near)));
            return list;
        }

        // 从 place 的 door 这道门出去，到哪个场所、站在那边哪道门（或 spawn）口。街区里通往室内的门 id 就是房间 id，
        // 房间里的门 id 是那边的场所；教学楼走廊的两头例外：往下是校园里的 corridor_2f 门，往上是天台。
        public static (string Place, string At) Through(string place, string door)
        {
            if (place == "corridor_2f" && door == "campus_main") return (City, "corridor_2f");
            if (place == "corridor_2f" && door == "rooftop") return (City, "rooftop");
            if (place == City && door == "corridor_2f") return ("corridor_2f", "campus_main");
            if (place == City && door == "rooftop") return ("corridor_2f", "rooftop");
            var to = Find(door);
            if (to != null && to.Id != place) return (to.Id, place);
            return (Find(place)?.Out ?? City, place);
        }

        // 天台和地面都算在城里，上下却只有教学楼里那道楼梯。at 是城里的一点。
        public static bool OnRoof(Vector3 at) => at.y > 10f && District("campus_main").Area.Contains(new Vector2(at.x, at.z));

        // 从 here 去 to，眼前该走哪道门；已经在一处、或者不走门的（迷宫从手机和基站进）是 null。
        // high：人在天台上；up：要去的那一点在天台上。
        public static Door DoorTo(string here, bool high, IReadOnlyList<Layout> layouts, string to, bool up)
        {
            if (here == to && high == up) return null;
            var hop = here == to || high ? "corridor_2f" : Find(here)?.Out;
            if (here != to && !high)
                for (var p = Find(to); p != null && !string.IsNullOrEmpty(p.Out); p = Find(p.Out))
                    if (p.Out == here) hop = p.Id;
            if (string.IsNullOrEmpty(hop)) return null;
            var roof = here == City ? high : up && hop == City && here == "corridor_2f";      // 上天台的门只有走廊里有，别的屋子先出到街上
            foreach (var l in layouts)
                foreach (var d in l.Doors)
                    if ((d.Id == "rooftop") == roof && Through(here, d.Id).Place == hop) return d;
            return null;
        }

        static DistrictDef District(string key, string name, string sound, float x, float z, float west, float east, float south, float north) =>
            new DistrictDef { Key = key, Name = name, Sound = sound, Centre = new Vector3(x, 0f, z), Area = Rect.MinMaxRect(west, south, east, north) };

        static PlaceDef Room(string folder, string id, string name, string sound, string from = City) =>
            new PlaceDef { Id = id, Name = name, Kind = PlaceKind.Room, Folder = folder, File = id, Music = "story", Sound = sound, Out = from };

        static PlaceDef Sea(string id, string name) =>
            new PlaceDef { Id = id, Name = name, Kind = PlaceKind.Sea, Folder = "", File = "", Music = "sea", Sound = "", Out = "" };

        static PlaceDef Maze(string id, string name, string music) =>
            new PlaceDef { Id = id, Name = name, Kind = PlaceKind.Maze, Folder = id, File = id, Music = music, Sound = "indoor" };
    }
}
