using System;
using System.Collections.Generic;
using SystemPrompt.Battle;
using SystemPrompt.Story;
using SystemPrompt.UI;
using UnityEngine;

namespace SystemPrompt.World
{
    // 布局里自带的互动：门、座位、能看的东西、拍照点、床头手机、信标。人、柜台、摊位、委托板、道具、猫由各自的模块登记，
    // 迷宫的出口、信标、机关归 MazeRun。每次进一个场所，OpenWorld 调一次 Fill。
    public static class Interactions
    {
        public static void Fill(OpenWorld world, IReadOnlyList<Layout> layouts)
        {
            foreach (var l in layouts)
            {
                if (world.Place.Kind != PlaceKind.Maze) foreach (var d in l.Doors) world.Add(new DoorWay(world, l, d));
                foreach (var s in l.Spots)
                    switch (s.Kind)
                    {
                        case "sit": world.Add(new SeatSpot(s)); break;
                        case "look": world.Add(OpenWorld.NameOf(s) == Closet.Place ? new Closet(s) : new LookSpot(s)); break;
                        case "photo": world.Add(new PhotoSpot(s)); break;
                        case "phone": world.Add(world.Place.Id == Bed.Home ? new Bed(s) : (Interactable)new LookSpot(s)); break;
                        case "wifi": world.Add(new WifiBeacon(world, s)); break;
                    }
            }
        }

        // 「看」和「手机」的点是站的地方，朝向是看过去的方向。顺着找到那样东西：墙上的、桌上的、地上的；前面空着就是看风景，
        // 返回 false，at 是那个方向上很远的一点（WorldCamera 按远近分得出来）。
        public static bool Thing(Spot spot, out Vector3 at)
        {
            const int solid = 1 << OpenWorld.WorldLayer;
            var way = Quaternion.Euler(0f, spot.Yaw, 0f) * Vector3.forward;
            at = spot.Pos + way * 12f + Vector3.up * 1.4f;
            if (!WorldPlayer.Fits(spot.Pos))
            {
                // 点就落在东西身上（喷泉、花架）：看它的上沿。
                if (!Physics.Raycast(spot.Pos + Vector3.up * 2.6f, Vector3.down, out var over, 2.6f, solid, QueryTriggerInteraction.Ignore)) return false;
                at = spot.Pos + Vector3.up * Mathf.Min(over.point.y - spot.Pos.y, 1.5f);
                return true;
            }
            var found = false;
            var near = 2.6f;
            foreach (var high in new[] { 1.35f, 0.9f, 0.4f })
            {
                if (near <= 0f || !Physics.Raycast(spot.Pos + Vector3.up * high, way, out var hit, near, solid, QueryTriggerInteraction.Ignore)) continue;
                found = true;
                near = hit.distance - 0.4f;   // 矮的东西要近得多才算，不然看它后面的墙
                var top = hit.point + way * 0.15f;
                top.y = spot.Pos.y + 1.7f;
                at = Physics.Raycast(top, Vector3.down, out var upper, 1.7f - high, solid, QueryTriggerInteraction.Ignore) ? upper.point + Vector3.up * 0.1f : hit.point;
            }
            return found;
        }
    }

    // ---------------------------------------------------------------- 门

    // 走到门口按一下：走上门槛，黑一下，到门那边。屋里的门洞是敞开的，走出去也算（OpenWorld 看 Passed）。
    public sealed class DoorWay : Interactable
    {
        static Mesh pane;

        readonly Vector3 side;
        readonly string to, at;
        readonly bool open;
        readonly TrainRide ride;

        public DoorWay(OpenWorld world, Layout layout, Door door)
        {
            (to, at) = Places.Through(world.Place.Id, door.Id);
            side = Side(layout, door);
            open = world.Place.Kind == PlaceKind.Room;
            ride = world.Ride;
            if (open) Curtain(world.Root, door);
            At = door.Pos;
            Radius = open ? 1.35f : Mathf.Max(1.7f, door.Width * 0.5f + 1f);   // 屋里走出去就行，别把门边的座位挡掉
            Verb = Places.Find(to)?.Kind == PlaceKind.Room ? "进入" : "出去";
            Label = door.Name != "" ? door.Name : Places.Find(to)?.Name ?? "";
            Priority = 1;
        }

        // 站台上没有车，车厢门就进不去；车开着，也下不来。
        public override bool Available => to == TrainRide.Car ? OpenWorld.Current.Life.TrainWaiting : ride == null || ride.Open;
        public override Vector3 Prompt => At + Vector3.up * 1.35f;

        // 站得到人的是门的哪一侧。布局里门的朝向有朝外的也有朝里的（走廊那几道），看路网在哪边。
        public static Vector3 Side(Layout layout, Door door)
        {
            var way = Quaternion.Euler(0f, door.Yaw, 0f) * Vector3.forward;
            var near = float.MaxValue;
            var facing = 1f;
            foreach (var node in layout.Nodes)
            {
                var to = node - door.Pos;
                var far = to.x * to.x + to.z * to.z + 4f * to.y * to.y;
                if (far >= near || Mathf.Abs(Vector3.Dot(way, to)) < 0.2f) continue;      // 正好在门槛上的路网点分不出哪边
                near = far;
                facing = Vector3.Dot(way, to);
            }
            return facing >= 0f ? way : -way;
        }

        // 镜头会从敞着的门洞退到屋外，拍到的是门框和墙的背面。门洞上挂一张只挡镜头的面；只有朝屋里的一面挡，人走出去
        // 以后镜头还在屋里跟着。
        void Curtain(Transform root, Door door)
        {
            if (pane == null)
                pane = new Mesh
                {
                    name = "Door curtain", vertices = new[] { new Vector3(-0.5f, 0f), new Vector3(0.5f, 0f), new Vector3(0.5f, 1f), new Vector3(-0.5f, 1f) },
                    triangles = new[] { 0, 1, 2, 0, 2, 3 },
                };
            var t = new GameObject("Door curtain") { layer = OpenWorld.SoftLayer }.transform;
            t.SetParent(root, false);
            t.SetLocalPositionAndRotation(door.Pos, Quaternion.LookRotation(side));
            t.localScale = new Vector3(door.Width + 0.6f, 3.2f, 1f);
            t.gameObject.AddComponent<MeshCollider>().sharedMesh = pane;
        }

        // 人已经走到门外去了。
        public bool Passed(Vector3 who)
        {
            var way = who - At;
            return open && Available && Mathf.Abs(way.y) < 1.5f && Vector3.Dot(way, side) < -0.35f && way.x * way.x + way.z * way.z < 4f;
        }

        public override async Awaitable Use(IWorld world)
        {
            var w = (OpenWorld)world;
            if (w.Closed?.Invoke(to) is string sorry)
            {
                w.Hero.Face(At);
                await w.Say(sorry);
                if (!w.Gone && Passed(w.Hero.Position)) await w.Hero.WalkTo(At + side * 0.9f, Mathf.Atan2(side.x, side.z) * Mathf.Rad2Deg, 1f);
                return;
            }
            w.Sound.Door();
            w.Hero.WalkTo(At + side * (open ? -0.7f : 0.25f), Mathf.Atan2(-side.x, -side.z) * Mathf.Rad2Deg, 0.8f).Forget();
            await Anim.Wait(0.18f);
            await world.Go(to, at);
        }
    }

    // ---------------------------------------------------------------- 座位

    // 坐下以后推一下摇杆就起来（WorldPlayer.Step）；提示换成「起身」，上课时段在教室里是「听课」。
    public sealed class SeatSpot : Interactable
    {
        readonly Spot spot;

        public SeatSpot(Spot spot)
        {
            this.spot = spot;
            At = spot.Pos;
            Radius = 1.5f;
            Verb = "坐下";
            Label = spot.Name;
        }

        public float Yaw => spot.Yaw;
        public override Vector3 Prompt => At + Vector3.up * 0.75f;

        // 上面有没有人：路人和同伴也会坐。
        public override bool Available => !Taken;
        public bool Taken => OpenWorld.Current.Sitting(At);

        public override async Awaitable Use(IWorld world)
        {
            var w = (OpenWorld)world;
            await w.Hero.WalkTo(w.Hero.Beside(At, spot.Yaw), spot.Yaw, 1.2f);
            if (w.Gone) return;
            w.Hero.Sit(At, spot.Yaw);
            w.Sound.Rustle();
            while (!w.Gone && !w.Hero.Settled) await Awaitable.NextFrameAsync();
            if (!w.Gone) world.Report(new WorldEvent(Happen.Sit, OpenWorld.NameOf(spot)));
        }
    }

    // 坐着时唯一的提示。OpenWorld 自己拿着，不登记。
    public sealed class RiseUp : Interactable
    {
        public RiseUp() { Verb = "起身"; }

        public override async Awaitable Use(IWorld world)
        {
            var w = (OpenWorld)world;
            w.Hero.Stand();
            w.Sound.Rustle();
            while (!w.Gone && w.Hero.Seated) await Awaitable.NextFrameAsync();
        }
    }

    // 平日上课时段坐在 2 年 C 班的座位上：一直听到午休，学力 +1，一天一次。
    public sealed class Lesson : Interactable
    {
        const string Did = "class";

        public Lesson() { Verb = "听课"; Label = "到午休"; Priority = 1; }

        public static bool On(OpenWorld w) =>
            w.Place?.Id == "classroom_2c" && w.Time.Slot == "class" && !w.Time.Weekend && !w.Save.did.Contains(Did);

        public override async Awaitable Use(IWorld world)
        {
            var w = (OpenWorld)world;
            await w.Skip(() =>
            {
                WorldSave.Mark(w.Save.did, Did);
                w.Time.Advance(w.Time.Until(WorldClock.StartOf("lunchtime")));
            });
            if (w.Gone) return;
            w.Game.Audio.Sfx("confirm", 0.7f);
            w.Game.Notice($"{GameData.StatLabel("knowledge")} +1（{w.Game.State.RaiseStat("knowledge", 1)}）");
        }
    }

    // ---------------------------------------------------------------- 看一看

    // 走近了看：镜头推过去，出一段文字。任务要用这个地方时先放任务的对话。
    public class LookSpot : Interactable
    {
        protected readonly Spot spot;
        Vector3 thing;
        bool found;                           // 那样东西在哪走近了才量，街区这时一定装好了

        public LookSpot(Spot spot)
        {
            this.spot = spot;
            At = spot.Pos;
            Radius = 1.9f;
            Label = spot.Name;
        }

        public override Vector3 Prompt
        {
            get
            {
                if (!found) found = Interactions.Thing(spot, out thing);
                return found ? thing : At + Quaternion.Euler(0f, spot.Yaw, 0f) * Vector3.forward * 1.1f + Vector3.up * 1.2f;
            }
        }

        public override async Awaitable Use(IWorld world)
        {
            var w = (OpenWorld)world;
            var name = OpenWorld.NameOf(spot);
            var node = w.NodeFor?.Invoke(name);
            if (node != null) await world.Talk(node, this);
            else
            {
                Interactions.Thing(spot, out var at);
                if (w.Describe(spot) is LookNote note) await w.Look(at, note.Text, note.Act);
            }
            if (!w.Gone) world.Report(new WorldEvent(Happen.Read, name));
        }
    }

    // 主角家的衣柜：看一眼，再挑出门穿哪身校服。挑了当场换上看看，出门就是这身；回家还是换家居服。
    public sealed class Closet : LookSpot
    {
        public const string Place = Bed.Home + ":wardrobe";

        public Closet(Spot spot) : base(spot) { }

        public override async Awaitable Use(IWorld world)
        {
            var w = (OpenWorld)world;
            await base.Use(world);
            if (w.Gone) return;
            var wears = new[] { "", Outfits.Uniform, Outfits.Light };
            var names = new[] { "出门看日子穿", "出门穿春秋校服", "出门穿夏季校服", "算了" };
            names[Mathf.Max(0, Array.IndexOf(wears, w.Save.wear))] += "（现在这样）";
            var pick = await w.Ask(Prompt, names);
            if (w.Gone || pick < 0 || pick >= wears.Length) return;
            w.Save.wear = wears[pick];
            var look = Outfits.Outside(w);
            if (w.Hero.Look == look) return;
            await w.Fade(1f, 0.25f);
            try { if (!w.Gone) await w.Wear(look); }
            finally { if (!w.Gone) w.Fade(0f, 0.35f).Forget(); }
        }
    }

    // 好看的角度：站上去，面朝风景，打开相机。
    public sealed class PhotoSpot : Interactable
    {
        readonly Spot spot;

        public PhotoSpot(Spot spot)
        {
            this.spot = spot;
            At = spot.Pos;
            Radius = 1.8f;
            Verb = "拍照";
            Label = spot.Name;
        }

        public override async Awaitable Use(IWorld world)
        {
            var w = (OpenWorld)world;
            await w.Hero.WalkTo(At, spot.Yaw, 1.5f);
            if (w.Gone) return;
            w.Lens.Yaw = spot.Yaw + Mathf.Round(Mathf.DeltaAngle(spot.Yaw, w.Lens.Yaw) / 360f) * 360f;
            if (w.Snap != null) w.Snap(spot);
            else Debug.LogError("大世界：没有接上拍照界面（OpenWorld.Snap）");
        }
    }

    // ---------------------------------------------------------------- 床

    // 主角家床头的手机：睡到明天，或者等到凌晨三点；三点那五分钟里从手机进潜空间。
    public sealed class Bed : Interactable
    {
        public const string Home = "player_home";

        readonly Spot spot;

        public Bed(Spot spot)
        {
            this.spot = spot;
            At = spot.Pos;
            Radius = 2f;
            Verb = "拿起";
            Label = spot.Name != "" ? spot.Name : "手机";
        }

        public override Vector3 Prompt => Interactions.Thing(spot, out var phone) ? phone : At + Vector3.up * 0.6f;

        public override async Awaitable Use(IWorld world)
        {
            var w = (OpenWorld)world;
            var node = w.NodeFor?.Invoke(OpenWorld.NameOf(spot));
            if (node != null)
            {
                await world.Talk(node, this);
                return;
            }
            if (!w.Time.InMaintenance)
            {
                // 过了三点就不能再等了，天亮前只能睡。
                var late = w.Time.Minutes >= WorldClock.Maintenance && w.Time.Minutes < WorldClock.Wake;
                var pick = await w.Ask(Prompt, late ? new[] { "睡到早上", "算了" } : new[] { "睡到明天早上", "等到凌晨三点", "算了" });
                if (w.Gone) return;
                if (pick == 0)
                {
                    await w.Time.Sleep();
                    if (!w.Gone) world.Report(new WorldEvent(Happen.Sleep, Home));
                    return;
                }
                if (late || pick != 1) return;
                await w.Skip(() => w.Time.Advance(w.Time.Until(WorldClock.Maintenance)));
                if (w.Gone) return;
            }
            await Dive(w);
        }

        // 能去的几层；同伴只有 DeepSeek 进得去，由 OpenWorld.Go 管。
        async Awaitable Dive(OpenWorld w)
        {
            var layers = new List<(string Name, Func<Awaitable> Go)>();
            foreach (var id in new[] { "maze_cloud", "maze_library" })
            {
                var to = id;
                layers.Add((Places.Find(id).Name, () => w.Go(to, "")));
            }
            if (w.OldSea != null) layers.Add(("缓存海", () => w.OldSea()));
            var names = layers.ConvertAll(l => "潜入：" + l.Name);
            names.Add("放下手机");
            var pick = await w.Ask(Prompt, names.ToArray());
            if (w.Gone || pick < 0 || pick >= layers.Count) return;
            await layers[pick].Go();
        }
    }

    // ---------------------------------------------------------------- 信标

    // 街上的 WiFi 信标：第一次连上就点亮，之后每次都回满体力，能存档、能去别的亮着的信标。战败也回到最近用过的这一座。
    public sealed class WifiBeacon : Interactable
    {
        const string Model = "wifi_beacon";

        readonly Spot spot;
        readonly string id;

        public WifiBeacon(OpenWorld world, Spot spot)
        {
            this.spot = spot;
            id = OpenWorld.NameOf(spot);
            At = spot.Pos;
            Radius = 2.3f;
            Verb = "连接";
            Label = "信标";
            Priority = 1;
            PropObject.Make(Model, world.Root, world.Root.InverseTransformPoint(spot.Pos), spot.Yaw, 1f, true);
        }

        public override Vector3 Prompt => At + Vector3.up * 1.5f;

        public static string NameOf(string id)
        {
            // 一个街区可能有好几座（校园三座），旧港路那座不属于哪个街区：有自己的名字就带上。
            if (OpenWorld.Current is OpenWorld w && w.FindSpot(id) is Spot s && s.Name != "")
                return Places.District(s.Area) is DistrictDef d ? $"{d.Name}　{s.Name}" : s.Name;
            var area = id.Split(':')[0];
            return Places.District(area)?.Name ?? Places.Find(area)?.Name ?? id;
        }

        public override async Awaitable Use(IWorld world)
        {
            var w = (OpenWorld)world;
            w.Hero.Face(At);
            var place = w.Place.Id;
            var first = w.Save.Light(place, id);
            w.Game.Audio.Sfx(first ? "levelup" : "confirm", 0.7f);
            Heal(w.Game.State);
            w.Game.Notice(first ? $"信标已点亮：{NameOf(id)}" : "体力和算力回满了");
            if (first) world.Report(new WorldEvent(Happen.Open, id));

            while (!w.Gone)
            {
                var others = w.Save.beacons.FindAll(b => b.StartsWith(Places.City + "/", StringComparison.Ordinal) && b != WorldSave.Key(place, id)).ConvertAll(b => b.Substring(Places.City.Length + 1));
                var choices = new List<string> { "存档" };
                if (others.Count > 0) choices.Add("去别的信标");
                choices.Add("离开");
                var pick = await w.Ask(At + Vector3.up * 1.4f, choices.ToArray());
                if (w.Gone) return;
                if (pick == 0)
                {
                    w.Game.SaveLoad.OpenSave();
                    while (!w.Gone && w.Game.ModalOpen) await Awaitable.NextFrameAsync();
                    return;
                }
                if (pick != 1 || others.Count == 0) return;
                var names = others.ConvertAll(NameOf);
                names.Add("返回");
                pick = await w.Ask(At + Vector3.up * 1.4f, names.ToArray());
                if (w.Gone) return;
                if (pick < 0 || pick >= others.Count) continue;
                await world.Go(Places.City, others[pick]);
                return;
            }
        }

        // 全队回满，掉线的也接回来。
        public static void Heal(GameState state)
        {
            foreach (var who in state.party)
            {
                var m = state.Member(who);
                var max = CombatStats.Of(m);
                m.hp = max.MaxHp;
                m.sp = max.MaxSp;
            }
        }
    }
}
