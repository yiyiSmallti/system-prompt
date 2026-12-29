using System;
using System.Collections.Generic;
using UnityEngine;

namespace SystemPrompt.World
{
    // 有名字的人（Content.Npcs）：照作息在该在的地方站着、坐着、干活。换时段时能走过去就走过去，走不过去的（柜台里面）等玩家
    // 看别处再换。玩家走近会抬头看，再站一会儿整个人转过来；头顶出名牌，走到跟前能搭话。
    sealed class Npcs : IDisposable
    {
        const string StoolId = "stool_small";          // 要坐又没有座位时垫在下面的小板凳
        const float Load = 58f, Drop = 80f;            // 这么近才摆出整个人，再远收掉
        const float Notice = 4.8f, Turns = 3.2f;       // 多近抬头、多近转身
        const float Plate = 6.5f;                      // 多近出名牌

        // 站着、坐着的一处地方。
        sealed class Perch
        {
            public Vector3 At, Front;                  // 坐着时 At 是坐面，Front 是坐下之前站的地方
            public Vector3? Across;                    // 站在柜台、摊子里面时，对面客人站的那一点
            public float Yaw;
            public string Spot;                        // 哪个地点（「区:名字」）；那儿有人、被挤到旁边的是 null
            public Crowd.Post Post;                    // 柜台、摊子里面占着的那个店员站位
            public string Pose, Way;                   // 哪一类（stand sit lean work use…，怎么找地方、说话时转不转身看它），具体摆哪一种
            public string[] Habits = Array.Empty<string>();   // 待久了换着做的（NpcPlan.Habit）
            public bool Stool;
        }

        // 一个有名字的人在这个场所里的那一份。
        sealed class Local : Walker
        {
            public readonly NpcDef Def;
            public readonly Overhead Over;
            public readonly NpcTalk Talk;
            public NpcPlan Plan;                       // 这个时段的安排，没有是 null
            public Perch Goal, On;                     // 该在哪、正在哪；都没有就是不在这里
            public bool Here, Moving;                  // 人在这个场所里；正走着
            public bool Called;                        // 剧情刚叫来（或者叫走）的：这场戏演完以前不按作息动
            public bool Stray;                         // 戏演完了还留在那里的：玩家走开以后才回去过平时的日子
            public string Word, Mood;                  // 这时候再搭话说的那一句和表情（<<linger>>），没写就不搭话
            public string Way;                         // 这会儿摆的哪一种：位子上写的，或者换着做的里头那几样
            public string Told;                        // 剧情让他摆的样子（<<pose>>），说完话作废
            public bool Heed;                          // 正和玩家面对面说着：和自己搭话时一样转过来
            public float Pastime;                      // 多久以后换一样做做
            public bool Loading;
            public string Worn;                        // 读好了的那一身模型
            public float Sat = 1f;                     // 从 Front 坐到 At 走了几成；0 是还在跟前转身
            public float Rising;                       // 正从椅子上起来，还要多久
            public Vector3? Line;                      // 剧情让他自己走过去的那一点（<<walk>>）：直着走，不走路网
            public Vector3 Left;                       // 那把椅子离现在的 At 多远
            public float Near, Stare;                  // 玩家在跟前站了多久；眼睛还盯着多久（负的是看别处）
            public bool Clear, Resting;                // 名牌没有被墙挡着；说话时放下了手里的活
            public CapsuleCollider Body;
            public PropObject Stool;

            public Local(CityLife owner, NpcDef def)
            {
                Def = def;
                Who = "";
                Look = def.Look;
                Pace = def.Height < 1.4f ? 1.25f : Mathf.Lerp(1.1f, 1.35f, Town.Fixed(def.Id.Length, def.Id[0], def.Id[def.Id.Length - 1]));
                Side = 0.6f;
                GazeNext = float.MaxValue;             // 看不看玩家由这里管，不跟路人一样随便瞥
                Over = new Overhead { Name = def.Name, Title = def.Title };
                Talk = new NpcTalk(owner, this, def);
            }
        }

        readonly CityLife owner;
        readonly Life life;
        readonly Town town;
        readonly List<Local> all = new List<Local>();
        readonly Dictionary<string, Perch> perches = new Dictionary<string, Perch>();
        string slot, beside;
        int day = -1, turn, changes;
        float tend;
        bool gone;

        public Npcs(CityLife owner, Life life)
        {
            this.owner = owner;
            this.life = life;
            town = life.Town;
            foreach (var def in Content.Npcs) all.Add(new Local(owner, def));
        }

        // ---------------------------------------------------------------- 找人

        public Person Find(string who)
        {
            var p = Named(who);
            return p != null && p.Here ? p : null;
        }

        // 去哪找这个人：站在柜台里面的是柜台前面那一点，在别的场所时是通往那里的门，这个时段哪也不在是 null。
        public Vector3? Where(string npc)
        {
            var p = Named(npc);
            if (p == null) return null;
            if (p.Here && !p.Stray) return p.On?.Across ?? p.At;
            var plan = p.Stray ? Usual(p) : p.Plan;
            if (plan == null) return null;
            if (plan.Place != life.Place.Id) return DoorTo(plan, owner.World.Player.Position)?.Pos;
            return p.Stray && Resolve(p, plan) is Perch home ? home.Across ?? home.At : (Vector3?)null;
        }

        // 这个人站在柜台、摊子里面时，说话的人该站的地方。
        public Vector3? Across(string who) => Named(who)?.On?.Across;

        // 正在哪个地点站着、坐着；走在路上的、被挤到旁边的是 null。
        public string Haunt(IFigure who)
        {
            foreach (var p in all) if (p.Figure != null && p.Figure == who) return p.Moving || p.Sat < 1f ? null : p.On?.Spot;
            return null;
        }

        Local Named(string who)
        {
            if (string.IsNullOrEmpty(who)) return null;
            foreach (var p in all)
                if (string.Equals(p.Def.Id, who, StringComparison.OrdinalIgnoreCase) || p.Def.Name == who) return p;
            return null;
        }

        // 站在 from 的人去他这时段该在的地方，眼前该走哪道门。
        Door DoorTo(NpcPlan plan, Vector3 from) => Places.DoorTo(life.Place.Id, town.City && Places.OnRoof(from), town.Layouts, plan.Place, owner.World.OnRoof(plan.Spot));

        // ---------------------------------------------------------------- 作息

        // 时段、日子、跟着玩家走的人有没有变；变了就重新看每个人该在哪。委托接下、推进、做完了，等话说完再看，只动安排跟着变了的人。
        public void Turn()
        {
            var with = (owner.World as OpenWorld)?.Companion?.Id ?? "";
            if (slot == town.Slot && day == town.Day && beside == with)
            {
                if (owner.Quests == null || changes == owner.Quests.Changes || owner.World is OpenWorld w && w.Talking) return;
                changes = owner.Quests.Changes;
                foreach (var p in all) if (!p.Called && !p.Stray && Usual(p) != p.Plan) Resume(p);
                return;
            }
            changes = owner.Quests?.Changes ?? 0;
            slot = town.Slot;
            day = town.Day;
            beside = with;
            foreach (var p in all) if (!p.Called) p.Goal = null;  // 先全清掉：还没轮到的人上个时段站的地方不算占着
            foreach (var p in all)
            {
                p.Talk.Said = false;
                if (!p.Called) Resume(p);
            }
        }

        // 照作息：这会儿该在哪。
        void Resume(Local p)
        {
            p.Stray = false;
            p.Word = p.Mood = null;
            p.Plan = Usual(p);
            p.Goal = null;
            if (p.Plan != null && p.Plan.Place == life.Place.Id) p.Goal = Resolve(p, p.Plan);
        }

        // 跟着玩家走的人没有自己的安排。
        NpcPlan Usual(Local p) => string.Equals(p.Def.Id, beside, StringComparison.OrdinalIgnoreCase) ? null : Content.PlanOf(p.Def, town.Slot, town.Weekend, owner.Quests);

        // 布局里的点换成人站的地方。点的朝向是玩家站在那里看东西的朝向，人要站到旁边去，不把东西挡住。
        Perch Resolve(Local who, NpcPlan plan)
        {
            var key = $"{plan.Spot}/{plan.Pose}/{plan.Habit}";
            if (!perches.TryGetValue(key, out var perch))
            {
                var (pose, way) = Split(plan.Pose);
                perch = perches[key] = Settle(who.Def, plan, pose);
                if (perch != null)
                {
                    perch.Spot = plan.Spot;
                    perch.Way = perch.Pose == pose ? way : perch.Pose;      // 没有墙可靠、没有凳子可坐的，换了一类就摆那一类平常的样子
                    // 手在台面上干活的，站到离台面一小臂远。
                    if (perch.Pose == pose) perch.Habits = plan.Habit.Split(new[] { ' ' }, StringSplitOptions.RemoveEmptyEntries);
                    if ((Motions.Counter(perch.Way) || Array.Exists(perch.Habits, Motions.Counter)) && Crowd.Counter(town.Ground, perch.At, perch.Yaw, out var by)) perch.At = perch.Front = perch.At + by;
                }
                // 路人的位子叠在上面就不再放人。
                if (perch != null) while (life.Crowd.Claim(perch.At, 0.8f, null) != null) { }
            }
            if (perch == null) return null;
            foreach (var p in all)
                if (p != who && p.Goal == perch)
                {
                    Debug.LogError($"{p.Def.Name}和{who.Def.Name}这个时段站在同一个地方（{plan.Spot}）：后一个往旁边挪开");
                    var beside = Aside(perch.At, perch.Yaw, perch.Yaw, perch.Pose, 1.2f);
                    beside.Way = perch.Way;
                    beside.Habits = perch.Habits;
                    return beside;
                }
            return perch;
        }

        // 作息里的姿势写「哪一类/哪一种」（work/sweep、sit/sit_knit），只写一个的两样都是它；坐着的不用写前半截。
        static (string Pose, string Way) Split(string pose)
        {
            var cut = pose.IndexOf('/');
            return cut >= 0 ? (pose.Substring(0, cut), pose.Substring(cut + 1)) : (Motions.Seated(pose) ? "sit" : pose, pose);
        }

        Perch Settle(NpcDef def, NpcPlan plan, string pose)
        {
            var spot = owner.World.FindSpot(plan.Spot);
            if (spot == null)
            {
                Debug.LogError($"{def.Name}（{def.Id}）：{life.Place.Name}里没有「{plan.Spot}」这个地点，这个时段见不到人");
                return null;
            }
            // 蹲着的是在外头挑东西的客人，自己开店的人去别人摊上也一样。
            if ((spot.Kind == "shop" || spot.Kind == "stall") && pose != "crouch" && (pose == "work" || pose == "sit" || !string.IsNullOrEmpty(def.Shop)))
            {
                // 看店的站到柜台里面给店员留的站位上。
                var post = Kept(plan.Spot, def) ?? life.Crowd.Claim(spot.Pos, 4.5f, "staff");
                if (post == null) Debug.LogError($"{life.Place.Name}的「{spot.Name}」（{plan.Spot}）后面没有店员的站位（stands 里 who 是 staff 的）：{def.Name}只好站在柜台外面");
                else
                {
                    var behind = pose == "sit" ? Seat(def, post.At, post.Yaw) : new Perch { At = post.At, Front = post.At, Yaw = post.Yaw, Pose = pose };
                    behind.Across = spot.Pos;
                    behind.Post = post;
                    return behind;
                }
            }
            if (pose == "sit")
            {
                // 点就在坐面上：桥栏杆、倒扣的船底、场景里自带的小凳子。剧情里的站位写在坐面上的，说的就是这一个座位，不另找旁边的。
                var front = Rise(spot.Pos, spot.Yaw);
                var raised = spot.Pos.y - front.y > 0.2f && spot.Pos.y - front.y < 1f;
                if (raised && spot.Kind == "mark") return Sit(spot.Pos, spot.Yaw);
                if (Bench(spot, def, plan.Spot) is Perch bench) return bench;
                if (raised) return Sit(spot.Pos, spot.Yaw);
                if (spot.Kind == "talk") return Seat(def, spot.Pos, spot.Yaw);
                var beside = Aside(spot.Pos, spot.Yaw, spot.Yaw + 180f, "stand", 1.3f);
                return Seat(def, beside.At, beside.Yaw);
            }
            if (pose == "lean") return Against(spot.Pos, spot.Yaw) ?? Aside(spot.Pos, spot.Yaw, spot.Yaw + 180f, "stand", 1f);
            // use 是正在用它的（打着街机），站在跟前，不让开；说话的点、剧情里的站位本来就是给人站的。
            if (spot.Kind == "talk" || spot.Kind == "spawn" || spot.Kind == "mark" || pose == "use") return new Perch { At = spot.Pos, Front = spot.Pos, Yaw = spot.Yaw, Pose = pose };
            // 干活的朝着那样东西，站着的背对它；都站到旁边去，不挡着玩家看。
            return Aside(spot.Pos, spot.Yaw, pose == "work" || pose == "crouch" ? spot.Yaw : spot.Yaw + 180f, pose, pose == "work" ? 0.7f : 1.15f);
        }

        // 同一个柜台里换个姿势、换样活干，还站原来那一处，不另占一个店员的站位；别人正站着的不算。
        Crowd.Post Kept(string spot, NpcDef who)
        {
            foreach (var e in perches)
                if (e.Value?.Post != null && e.Key.StartsWith(spot + "/", StringComparison.Ordinal) && !all.Exists(p => p.Def != who && p.Goal?.Post == e.Value.Post)) return e.Value.Post;
            return null;
        }

        // 旁边最近的空座位。
        Perch Bench(Spot by, NpcDef who, string id)
        {
            Spot best = null;
            var least = 2.4f * 2.4f;
            foreach (var l in town.Layouts)
                foreach (var s in l.Spots)
                {
                    if (s.Kind != "sit" || Mathf.Abs(s.Pos.y - by.Pos.y) > 1.2f) continue;
                    var d = Track.Flat(s.Pos - by.Pos).sqrMagnitude;
                    if (d >= least || Taken(s.Pos, who, id)) continue;
                    least = d;
                    best = s;
                }
            return best != null ? Sit(best.Pos, best.Yaw) : null;
        }

        // 别的点挑走了的座位。同一个点上回挑的就是它：换个姿势不换座位，除非别人正坐着。
        bool Taken(Vector3 seat, NpcDef who, string id)
        {
            foreach (var e in perches)
            {
                if (e.Value == null || (e.Value.At - seat).sqrMagnitude >= 0.1f) continue;
                if (!e.Key.StartsWith(id + "/", StringComparison.Ordinal) || all.Exists(p => p.Def != who && p.Goal == e.Value)) return true;
            }
            return false;
        }

        Perch Sit(Vector3 seat, float yaw)
        {
            var front = Rise(seat, yaw);
            if (seat.y - front.y < 0.2f) front.y = seat.y - 0.45f;
            return new Perch { At = seat, Front = front, Yaw = yaw, Pose = "sit" };
        }

        // 从这张座位起来站到哪：前面，前面是桌子就两边、后面；一处比坐面低的都没有，就是前面那一点。
        Vector3 Rise(Vector3 seat, float yaw)
        {
            var turn = Quaternion.Euler(0f, yaw, 0f);
            var first = seat + turn * Vector3.forward * 0.5f;
            foreach (var way in new[] { Vector3.forward * 0.5f, new Vector3(0.6f, 0f, 0f), new Vector3(-0.6f, 0f, 0f), Vector3.back * 0.6f })
            {
                var at = seat + turn * way;
                if (!town.Ground.Floor(at, out at.y)) continue;
                if (way.z == 0.5f) first = at;
                if (at.y < seat.y - 0.2f) return at;
                if (way.z == 0.5f && at.y < seat.y + 0.1f) return at;      // 前面是平的，不是桌子：点本来就在地上
            }
            return first;
        }

        // 没有座位：自己带小板凳。
        Perch Seat(NpcDef def, Vector3 at, float yaw)
        {
            var stool = Catalog.Find(StoolId);
            if (stool == null)
            {
                Debug.LogError($"{def.Name}（{def.Id}）要坐着，可这里没有座位，道具里也没有 {StoolId}（小板凳）：先蹲着");
                return new Perch { At = at, Front = at, Yaw = yaw, Pose = "crouch" };
            }
            var perch = Sit(at + Vector3.up * (stool.Sits.Length > 0 ? stool.Sits[0].Pos.y : stool.Size.y), yaw);
            perch.Stool = true;
            return perch;
        }

        // 靠着最近的一面墙，先找点朝着的那边；正对着门、窗台有东西就顺着墙往旁边挪。
        Perch Against(Vector3 at, float yaw)
        {
            foreach (var turn in new[] { 0f, 180f, 90f, -90f, 45f, -45f, 135f, -135f })
                foreach (var along in new[] { 0f, 1.4f, -1.4f, 2.6f, -2.6f })
                {
                    var way = Quaternion.Euler(0f, yaw + turn, 0f) * Vector3.forward;
                    var side = WalkMap.Right(way);
                    var up = Vector3.up * 1.1f;
                    var from = at + side * along + up;
                    if (along != 0f && !town.Ground.Clear(at + up, from)) continue;
                    float left = town.Ground.Wall(from - side * 0.2f, way, 3.4f), right = town.Ground.Wall(from + side * 0.2f, way, 3.4f);
                    if (left < 0f || right < 0f || Mathf.Abs(left - right) > 0.35f) continue;
                    // 两条射线差多少，墙就斜多少。
                    var face = yaw + turn + 180f + Mathf.Atan2(left - right, 0.4f) * Mathf.Rad2Deg;
                    var ahead = Quaternion.Euler(0f, face, 0f) * Vector3.forward;
                    var stand = at + side * along + way * ((left + right) * 0.5f) + ahead * 0.28f;
                    if (!town.Ground.Floor(stand, out var y) || Mathf.Abs(y - at.y) > 0.4f) continue;
                    stand.y = y;
                    if (Doorway(stand) || !WorldPlayer.Fits(stand + ahead * 0.3f)) continue;
                    return new Perch { At = stand, Front = stand, Yaw = face, Pose = "lean" };
                }
            return null;
        }

        // 往右（不行就往左，再不行远一点）让开 by 米。
        Perch Aside(Vector3 at, float yaw, float face, string pose, float by)
        {
            var right = Quaternion.Euler(0f, yaw, 0f) * Vector3.right;
            var up = Vector3.up * 0.9f;
            foreach (var side in new[] { by, -by, by + 0.8f, -by - 0.8f, by + 1.6f, -by - 1.6f })
            {
                var stand = at + right * side;
                if (!town.Ground.Clear(at + up, stand + up + right * (0.3f * Mathf.Sign(side))) || !town.Ground.Floor(stand, out var y) || Mathf.Abs(y - at.y) > 0.4f) continue;
                stand.y = y;
                if (Doorway(stand) || !WorldPlayer.Fits(stand)) continue;
                return new Perch { At = stand, Front = stand, Yaw = face, Pose = pose };
            }
            return new Perch { At = at, Front = at, Yaw = face, Pose = pose };
        }

        // 站在这里会不会堵着门。
        bool Doorway(Vector3 at)
        {
            foreach (var l in town.Layouts)
                foreach (var d in l.Doors)
                    if (Mathf.Abs(d.Pos.y - at.y) < 1.5f && Track.Flat(d.Pos - at).magnitude < Mathf.Max(d.Width, 1f) * 0.5f + 0.5f) return true;
            return false;
        }

        // ---------------------------------------------------------------- 进出

        // 眼前要出现的人先把模型读好。
        public async Awaitable Ready()
        {
            Turn();
            foreach (var p in all)
            {
                if (gone || p.Goal == null || Fetched(p) || Away(p.Goal.At) > Load) continue;
                if (p.Loading) { while (p.Loading) await Awaitable.NextFrameAsync(); continue; }
                await Fetch(p);
            }
        }

        // 今天该穿的那一身读好了没有。
        bool Fetched(Local p) => p.Worn == Outfits.Out(p.Def, owner.World) && Figure.Ready(p.Worn);

        async Awaitable Fetch(Local p)
        {
            p.Loading = true;
            var look = Outfits.Out(p.Def, owner.World);
            try { await Figure.Preload(look); }
            catch (Exception e) { Debug.LogException(e); }
            p.Loading = false;
            p.Worn = look;
        }

        // 剧情里说来了的人不等作息，这就到那里去；到下个时段、第二天，或者玩家换了场所，又照作息来。
        public async Awaitable Bring(string who, string spot, string pose)
        {
            var p = Named(who);
            if (p == null)
            {
                Debug.LogError($"没有「{who}」这个人，剧情里来不了");
                return;
            }
            p.Called = true;
            p.Stray = p.Heed = false;
            p.Word = p.Mood = null;
            p.Plan = new NpcPlan { Place = life.Place.Id, Spot = spot, Pose = pose };
            p.Goal = null;                                         // 原来站的地方先让出来：可能只是换个姿势
            p.Goal = Resolve(p, p.Plan);
            if (p.Goal != null) life.Crowd.Clear(p.Goal.At);
            while (p.Loading) await Awaitable.NextFrameAsync();
            if (!gone && !Fetched(p)) await Fetch(p);
            if (gone) return;
            Land(p);
            if (p.Here && p.Figure == null) Dress(p);
        }

        // 跟在玩家身边的人被剧情叫到别处去：站哪、坐哪，和照作息的人一样挑。没有那个地点是 null，已经报过。
        public (Vector3 At, float Yaw, bool Sit, string Way)? Post(string who, string spot, string pose)
        {
            var p = Named(who);
            if (p == null || !(Resolve(p, new NpcPlan { Place = life.Place.Id, Spot = spot, Pose = pose }) is Perch perch)) return null;
            life.Crowd.Clear(perch.At);
            var sit = perch.Pose == "sit" && !perch.Stool;
            return (sit ? perch.At : perch.Front, perch.Yaw, sit, perch.Stool ? "stand" : perch.Way);
        }

        // 剧情让他原地换个样子，说完话接着做自己的事。
        public void Hold(string who, string pose)
        {
            var p = Named(who);
            var perch = p?.On ?? p?.Goal;
            if (p?.Figure == null || perch == null) throw new ArgumentException($"{who} 不在这里");
            var to = Motions.Pose(pose);
            if (p.On == null && !to.Lie && to.Seat == (perch.Pose == "sit"))
            {
                perch.Way = pose;              // 剧情让他走过来，还没走到（电脑慢的时候会赶上）：到了再摆
                return;
            }
            if (p.On == null || to.Lie || to.Seat != (p.On.Pose == "sit")) throw new ArgumentException($"{who} 现在「{p.Posing}」，不能原地换成「{pose}」");
            p.Figure.Pose(p.Told = p.Posing = pose);
        }

        // 正和玩家面对面说话的是他：转过来，和玩家自己过去搭话时一样。
        public void Heed(IFigure who)
        {
            foreach (var p in all) if (p.Figure != null && p.Figure == who) p.Heed = true;
        }

        // 剧情让他自己走过去（<<walk>>）：从站着、坐着的地方直着走到 spot，摆成 pose。pose 是 gone 的走到那里人就没了；carry 是路上端着、捧着东西的姿势。
        public void Walk(string who, string spot, string pose, string carry)
        {
            var p = Named(who);
            if (p?.Figure == null || !p.Here) throw new ArgumentException($"{who} 不在这里");
            var plan = new NpcPlan { Place = life.Place.Id, Spot = spot, Pose = pose == "gone" ? "stand" : pose };
            var to = Resolve(p, plan);
            if (to == null) return;                                // 没有这个地点，那边报过了
            p.Called = true;
            p.Stray = p.Heed = false;
            p.Word = p.Mood = null;
            p.Plan = pose == "gone" ? null : plan;
            p.Goal = pose == "gone" ? null : to;
            if (p.Goal != null) life.Crowd.Clear(to.At);
            if (p.Moving) Stop(p);
            Set(p, p.On != null ? p.On.Front : p.At);
            p.Line = to.Front;
            if (carry != "") p.Figure.Pose(p.Posing = carry);
        }

        // 剧情里走掉的人：这个时段不再出来。
        public void SendAway(string who)
        {
            var p = Named(who);
            if (p == null)
            {
                Debug.LogError($"没有「{who}」这个人，剧情里走不了");
                return;
            }
            p.Called = true;
            p.Plan = null;
            p.Goal = null;
            Land(p);
        }

        // 戏演完以后人还留着，这时候再搭话说的那一句。照作息本来就在这里的也一样留住：委托一做完，安排跟着没了的人不会扭头就走。
        public void Linger(string who, string word, string mood)
        {
            var p = Named(who);
            if (p == null || !p.Here || p.Goal == null)
            {
                Debug.LogError($"「{who}」不在这里，<<linger>> 没有用");
                return;
            }
            p.Called = true;
            (p.Word, p.Mood) = (word, mood);
        }

        // 戏演完了：叫来的人还留在原地，等玩家走开，或者到了下一个时段，再照作息走。
        public void Release()
        {
            foreach (var p in all)
            {
                if (p.Called) p.Stray = p.Goal != null;
                p.Called = p.Heed = false;
            }
        }

        public void Come() { }
        public void Leave() { }

        // 一次摆好，不管镜头看不看得见。
        public void Settle()
        {
            Turn();
            foreach (var p in all)
            {
                Land(p);
                if (p.Here && p.Figure == null && Away(p.At) < Load && Fetched(p)) Dress(p);
            }
        }

        public void Dispose()
        {
            gone = true;
            foreach (var p in all) Undress(p);
            all.Clear();
        }

        float Away(Vector3 at) => Track.Flat(at - town.Hero.At).magnitude;

        // 直接到位：该在哪就在哪，不该在就没有。
        void Land(Local p)
        {
            if (p.Moving) Stop(p);
            if (p.On != p.Goal)
            {
                p.Stool?.Dispose();
                p.Stool = null;
            }
            p.On = p.Goal;
            p.Here = p.Goal != null;
            if (!p.Here) { Undress(p); return; }
            p.At = p.Goal.At;
            p.Yaw = p.Goal.Yaw;
            p.Sat = 1f;
            p.Speed = 0f;
            p.Lift = p.LiftTo = p.LiftNext = 0f;
            Down(p);
            if (p.Figure == null) return;
            p.Figure.Root.SetPositionAndRotation(p.At, Quaternion.Euler(0f, p.Yaw, 0f));
            if (p.Figure is Figure full) full.Placed();
        }

        // 坐下、站好、开始干活。
        void Down(Local p)
        {
            p.Still = true;
            p.Resting = false;
            p.Told = null;
            p.Doing = p.On.Pose;
            p.Posing = p.Way = p.On.Way;
            p.Pastime = town.Roll(8f, 24f);
            p.Velocity = Vector3.zero;
            p.Radius = p.On.Pose == "sit" ? 0.35f : 0.28f;
            if (p.Figure == null) return;
            p.Figure.Pose(p.On.Way);
            Shape(p);
            if (!p.On.Stool || p.Stool != null) return;
            var foot = p.On.At;
            foot.y = p.On.Front.y;
            p.Stool = PropObject.Make(StoolId, life.Root, life.Root.InverseTransformPoint(foot), p.On.Yaw);
        }

        void Up(Local p)
        {
            p.Still = false;
            p.Doing = "walk";
            p.Posing = null;
            p.Radius = 0.26f;
            if (p.On != null) p.At = p.On.Front;
            p.On = null;
            if (p.Figure == null) return;
            p.Figure.Pose(null);
            Shape(p);
        }

        void Dress(Local p)
        {
            p.Figure = owner.Someone(p.Worn, p.Def.Height);
            if (p.Figure == null) return;
            if (p.Figure.Root.parent != life.Root) p.Figure.Root.SetParent(life.Root, false);
            p.Figure.Shown = true;
            p.Hid = false;
            // 玩家不能从人身上穿过去；座位上有没有人也看它。走着的时候关掉，和路人一样互相让。
            var body = new GameObject("Body") { layer = OpenWorld.PersonLayer };
            body.transform.SetParent(p.Figure.Root, false);
            p.Body = body.AddComponent<CapsuleCollider>();
            p.Body.radius = 0.24f;
            town.People.Add(p);
            p.Talk.Look();
            owner.World.Add(p.Talk);
            p.Figure.Root.SetPositionAndRotation(p.At, Quaternion.Euler(0f, p.Yaw, 0f));
            if (p.On != null) Down(p);
            else Shape(p);
            if (p.Figure is Figure full) full.Placed();
        }

        void Shape(Local p)
        {
            var low = p.Doing == "sit" || p.Doing == "crouch";
            p.Body.enabled = p.Still;
            p.Body.height = low ? 0.9f : p.Def.Height * 0.92f;
            p.Body.center = Vector3.up * (p.Body.height * 0.5f - (p.Doing == "sit" ? 0.05f : 0f));
        }

        void Undress(Local p)
        {
            if (p.Moving) Stop(p);
            p.Stool?.Dispose();
            p.Stool = null;
            p.Over.NameAlpha = 0f;
            if (p.Figure == null) return;
            town.People.Remove(p);
            owner.World.Remove(p.Talk);
            p.Figure.Dispose();
            p.Figure = null;
            p.Body = null;
            p.Gaze = null;
        }

        void Stop(Local p)
        {
            life.Crowd.Recall(p);
            p.Moving = false;
            p.Line = null;
            Risen(p);
        }

        // 站起来了：身子和路对上，自己带的板凳收走。
        void Risen(Local p)
        {
            p.Rising = 0f;
            p.Off = Vector3.zero;
            if (p.On != null) return;
            p.Stool?.Dispose();
            p.Stool = null;
        }

        // 起身：路从椅子跟前算起，身子还在椅子上，最后半秒才离开，和动作里收脚的快慢一致；站直以前不迈步。
        void Rise(Local p, float dt)
        {
            p.Rising -= dt;
            if (p.Rising <= 0f) { Risen(p); return; }
            p.Off = p.Left * Mathf.SmoothStep(0f, 1f, p.Rising / WorldPlayer.StandSeconds);
            p.Rest = Mathf.Max(p.Rest, p.Rising);
        }

        // ---------------------------------------------------------------- 换地方

        bool Seen(Vector3 at) => Away(at) < 45f && !town.Eye.Hidden(at, town.Ground);

        void Shift(Local p)
        {
            if (p.Moving)
            {
                // 走出了画面、也不在附近了，后面的路就不用真的走。
                if (p.Figure == null || p.Unseen > 2f && Away(p.At) > 24f) Land(p);
                return;
            }
            var watched = p.Figure != null && Seen(p.At);
            if (p.Talk.Busy || p.Goal != null && life.Crowd.Busy(p.Goal.At)) return;
            if (!watched && (p.Goal == null || !Seen(p.Goal.At) && Away(p.Goal.At) > 1f)) { Land(p); return; }
            if (watched) Go(p, p.On != null ? p.On.Front : p.At, p.Goal != null ? p.Goal.Front : Exit(p));
            else if (p.Goal != null && Fetched(p) && Open(p.Goal.Front) && From(p.Goal.Front) is Vector3 from)
            {
                // 从看不见的地方走过来；走不进去的等玩家看别处。
                p.Here = true;
                p.At = from;
                p.Lift = p.LiftTo = p.LiftNext = 0f;
                if (p.Figure == null) Dress(p);
                if (Go(p, from, p.Goal.Front)) return;
                p.Here = false;
                Undress(p);
            }
        }

        // 走过去。柜台里面、墙后面走不出来的不走，等玩家看别处的时候再换。
        bool Go(Local p, Vector3 from, Vector3? to)
        {
            if (p.Figure == null || to == null || !Open(from) || !Open(to.Value)) return false;
            var was = p.At;
            p.At = from;
            if (!life.Crowd.Send(p, to.Value)) { p.At = was; return false; }
            Set(p, from);
            return true;
        }

        // 从 from 出发，坐着的先站起来。
        void Set(Local p, Vector3 from)
        {
            var chair = p.On;
            var sat = p.Sat >= 1f && chair != null && chair.Pose == "sit";
            Up(p);
            p.At = from;
            p.Moving = true;
            p.Rising = sat ? p.Figure.Play("standup") : 0f;
            if (p.Rising <= 0f) Risen(p);
            else
            {
                p.Left = p.Off = chair.At - from;
                p.Rest = p.Rising;
                p.RestYaw = p.Yaw;
            }
        }

        // 照剧情说的直着走：先转过去再迈步，快到了收住。
        void March(Local p, Vector3 to, float dt)
        {
            var way = Track.Flat(to - p.At);
            var left = way.magnitude;
            if (left < 0.03f) { Arrive(p); return; }
            var yaw = Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg;
            p.Yaw = Crowd.Turn(p.Yaw, yaw, 300f * dt);
            var top = Mathf.Abs(Mathf.DeltaAngle(p.Yaw, yaw)) < 40f ? Mathf.Min(p.Pace, 0.25f + left * 2.4f) : 0f;
            p.Speed = Mathf.MoveTowards(p.Speed, top, 2.6f * dt);
            p.Velocity = way / left * p.Speed;
            p.At = Vector3.MoveTowards(p.At, to, p.Speed * dt);
            life.Crowd.Body(p, dt, p.Speed, true);
        }

        // 从这里到最近的路上，膝盖高没有东西拦着。
        bool Open(Vector3 at)
        {
            var node = town.Map.Net.Near(at, 8f);
            return node >= 0 && town.Ground.Clear(at + Vector3.up * 0.5f, town.Map.Net.Nodes[node] + Vector3.up * 0.5f);
        }

        // 往哪走掉：有下一处就去那边的门，不然走到看不见的地方。
        Vector3? Exit(Local p)
        {
            var door = p.Plan != null ? DoorTo(p.Plan, p.At) : town.City ? null : Places.DoorTo(life.Place.Id, false, town.Layouts, life.Place.Out, false);
            if (door != null && (!town.City || Track.Flat(door.Pos - p.At).sqrMagnitude < 14400f)) return door.Pos;
            return From(p.At);
        }

        // 附近看不见、又连得上路的一个地方。
        Vector3? From(Vector3 near)
        {
            var nodes = town.Map.Net.Nodes;
            for (var i = 0; i < 24; i++)
            {
                var n = nodes[town.Dice.Next(nodes.Count)];
                var d = Track.Flat(n - near).sqrMagnitude;
                if (d < (town.City ? 196f : 9f) || d > 6400f || town.Map.Net.Links[town.Map.Net.Near(n)].Count == 0 || !town.Eye.Hidden(n, town.Ground)) continue;
                return n;
            }
            return null;
        }

        // 走到了：坐的先转身再坐下，走掉的就没了。
        void Arrive(Local p)
        {
            Stop(p);
            if (p.Goal == null) { p.Here = false; Undress(p); return; }
            if (Track.Flat(p.Goal.Front - p.At).sqrMagnitude > 1f) return;     // 半路上换了安排：从这里接着走过去（Shift）
            p.On = p.Goal;
            p.At = p.Goal.Front;
            p.Sat = 0f;
        }

        // ---------------------------------------------------------------- 每帧

        public void Step(float dt, List<Overhead> overheads)
        {
            Turn();
            if ((tend -= dt) <= 0f)
            {
                tend = 0.35f;
                Tend();
            }
            var talking = owner.World is OpenWorld w && w.Talking;
            foreach (var p in all)
            {
                if (p.Figure == null) continue;
                if (p.Moving && p.Rising > 0f)
                {
                    Rise(p, dt);
                    if (p.Line != null) life.Crowd.Body(p, dt, 0f, true);     // 走路网的由那边画
                }
                else if (p.Line is Vector3 line) March(p, line, dt);
                else if (p.Moving)
                {
                    // 走着被叫住，停下来说。
                    if (talking && (p.Talk.Busy || Away(p.At) < 3f))
                    {
                        var way = Track.Flat(town.Hero.At - p.At);
                        p.Rest = 0.2f;
                        p.RestYaw = way.sqrMagnitude > 0.01f ? Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg : p.Yaw;     // 停下来朝着玩家，不写就转去朝正北
                    }
                    // 玩家坐在她的位子上、站在她要站的地方，或者同伴坐着那个位子：停在跟前看着，等人让开。硬往前挤永远到不了，会一直左右抽动。
                    if (p.Goal != null && !p.Arrived && Track.Flat(p.Goal.Front - p.At).sqrMagnitude < 2.2f
                        && (Away(p.Goal.Front) < 0.62f || (owner.World as OpenWorld)?.Companion is WorldFollower mate && mate.Seated && Track.Flat(mate.Position - p.Goal.At).sqrMagnitude < 0.16f))
                    {
                        var toward = Track.Flat(town.Hero.At - p.At);
                        p.Rest = 0.3f;
                        p.RestYaw = Mathf.Atan2(toward.x, toward.z) * Mathf.Rad2Deg;
                    }
                    else if (p.Arrived) Arrive(p);
                }
                else Stay(p, dt, talking);
                if (p.Figure == null) continue;
                Attend(p, dt, talking);
                Label(p, dt, talking);
                if (p.Over.NameAlpha > 0.01f) overheads.Add(p.Over);
            }
        }

        // 隔一会儿看一遍：谁该摆出来、收起来、换地方。一次只摆一个。
        void Tend()
        {
            var made = false;
            for (var i = 0; i < all.Count; i++)
            {
                var p = all[(i + turn) % all.Count];
                if (p.Stray && !p.Talk.Busy && Away(p.At) > 14f) Resume(p);
                if (p.On != p.Goal || p.Here != (p.Goal != null)) Shift(p);
                if (!p.Here && p.Goal == null) continue;
                var away = Away(p.Here ? p.At : p.Goal.At);
                if (p.Figure != null && away > Drop) Undress(p);
                else if (p.Figure == null && away < Load && !made)
                {
                    made = true;
                    if (!Fetched(p)) { if (!p.Loading) Read(p); }
                    else if (p.Here) Dress(p);
                }
                if (p.Figure == null || away > 9f) continue;
                p.Clear = town.Ground.Clear(town.Eye.At, p.Head);
                p.Talk.Look();
            }
            turn++;
        }

        async void Read(Local p) => await Fetch(p);

        // 在自己的位子上：没坐稳的坐下去，玩家在跟前就转过来。
        void Stay(Local p, float dt, bool talking)
        {
            var to = Track.Flat(town.Hero.At - p.At);
            var away = to.magnitude;
            var facing = Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg;
            var on = p.On;
            if (p.Sat < 1f)
            {
                // 先在跟前转过身，再坐下去；挪到座位上的快慢和坐下那段动作一致。
                if (p.Sat == 0f && Mathf.Abs(Mathf.DeltaAngle(p.Yaw, on.Yaw)) > 1f) p.Yaw = Crowd.Turn(p.Yaw, on.Yaw, 260f * dt);
                else
                {
                    if (p.Sat == 0f) Down(p);
                    p.Sat = Mathf.Min(1f, p.Sat + dt / WorldPlayer.SitSeconds);
                    p.Yaw = on.Yaw;
                    p.At = Vector3.Lerp(on.Front, on.At, Mathf.SmoothStep(0f, 1f, p.Sat));
                }
            }
            else if (on != null)
            {
                p.Near = away < Turns ? p.Near + dt : 0f;
                var busy = p.Talk.Busy || p.Heed;
                var goal = on.Yaw;
                // 站着没事的整个人转过来；背后是墙、面前是柜台的只转一点；坐着的只转头。
                var most = on.Pose == "sit" || on.Pose == "crouch" ? 0f : on.Pose == "stand" || on.Pose == "chat" || busy && on.Pose != "lean" ? 180f : 32f;
                if (busy || p.Near > 1.1f && !talking) goal += Mathf.Clamp(Mathf.DeltaAngle(on.Yaw, facing), -most, most);
                p.Yaw = Crowd.Turn(p.Yaw, goal, 230f * dt);
                // 说话时放下手里的活、收起手机和报纸，打着瞌睡的醒过来。坐着看书、织毛衣的拿着说，琴挂在身上的接着弹。
                // 露天扫着地、浇着花的，下雨了也先停下，撑着伞站着。
                var rest = (busy || on.Pose == "work" && p.Figure.Umbrella != null) && !Motions.Worn(p.Way) && (on.Pose == "work" || on.Pose == "use" || on.Pose != "sit" && Motions.Busy(p.Way) || Motions.Asleep(p.Way));
                if (p.Told != null ? !talking : rest != p.Resting)
                {
                    p.Told = null;
                    p.Resting = rest;
                    p.Posing = rest ? on.Pose == "sit" ? "sit" : Motions.WhileTalking(p.Way) : p.Way;
                    p.Figure.Pose(p.Posing);
                }
                if (!p.Resting && !busy && !talking) Pastime(p, dt);
            }
            life.Crowd.Body(p, dt, 0f, p.Called || p.Heed || p.Talk.Busy);
        }

        // 待久了换一样做做：写的是姿势就换成那样站着、干着，下回再换回来；是小动作就做一下。
        void Pastime(Local p, float dt)
        {
            if (p.On.Habits.Length == 0 || (p.Pastime -= dt) > 0f) return;
            p.Pastime = town.Roll(14f, 36f);
            if (Away(p.At) > 30f) return;
            var next = p.On.Habits[town.Dice.Next(p.On.Habits.Length)];
            if (!Motions.IsPose(next)) p.Figure.Play(next);
            else p.Figure.Pose(p.Posing = p.Way = p.Way == next ? p.On.Way : next);
        }

        // 眼睛：玩家走近先看过来，站得远就看一会儿、忙一会儿自己的；说话时视线归对话管。
        void Attend(Local p, float dt, bool talking)
        {
            if (talking && (p.Talk.Busy || Away(p.At) < 8f) || Motions.Asleep(p.Posing)) { p.Gaze = null; return; }
            var away = (town.Hero.At - p.At).magnitude;
            if (away > Notice) { p.Stare = 0f; return; }
            if (p.Stare == 0f) p.Stare = town.Roll(2.5f, 4f);
            else if (p.Stare > 0f) { if ((p.Stare -= dt) <= 0f) p.Stare = -town.Roll(2f, 5f); }
            else if ((p.Stare += dt) >= 0f) p.Stare = town.Roll(1.5f, 3f);
            if (p.Stare <= 0f && away > 2.4f) return;
            p.Gaze = town.Hero;
            p.GazeTill = town.Now + 0.3f;
        }

        void Label(Local p, float dt, bool talking)
        {
            var on = !talking && !p.Hid && p.Clear && p.Unseen <= 0f && (town.Eye.At - p.At).sqrMagnitude < 400f && Away(p.At) < Plate;
            p.Over.NameAlpha = Mathf.MoveTowards(p.Over.NameAlpha, on ? 1f : 0f, dt * 5f);
            p.Over.At = p.Head + Vector3.up * 0.34f;
        }

        // ---------------------------------------------------------------- 搭话

        // 和有名字的人说话：任务正要找他就放任务的，不然放平时的。
        sealed class NpcTalk : Interactable
        {
            readonly CityLife owner;
            readonly NpcDef def;
            readonly Local who;
            public bool Busy, Said;                    // 正说着；这个时段说过话了
            Vector3? across;                           // 隔着柜台时玩家该站的那一点

            public NpcTalk(CityLife owner, Local who, NpcDef def)
            {
                this.owner = owner;
                this.who = who;
                this.def = def;
                Verb = "对话";
                Label = def.Name;
                Radius = 2.3f;
            }

            public override bool Available => who.Figure != null && !who.Hid && !def.Mute && (!who.Stray || who.Word != null);
            public override Vector3 Prompt => who.Head + Vector3.down * 0.25f;
            // 柜台上的饭桶、玻璃罩挡不住说话。
            public override Vector3 Touch => across is Vector3 front ? front + Vector3.up * 1.25f : Prompt;

            // 站在柜台里面的，走到客人站的地方就能说话。柜台上自己有「购买」：头一回先搭话（话里也能买东西），
            // 说过以后看玩家朝着哪个；任务找他时总是他优先。
            public void Look()
            {
                var wanted = owner.NodeFor?.Invoke(def.Id) != null;
                Priority = (!string.IsNullOrEmpty(def.Shop) && who.On != null ? 1 : 0) + (wanted ? 1 : 0);
                Radius = 2.3f;
                At = who.At;
                across = who.On?.Across;
                if (!(across is Vector3 front)) return;
                var hero = owner.World.Player.Position;
                if (Track.Flat(hero - At).sqrMagnitude < Track.Flat(hero - front).sqrMagnitude) across = null;   // 玩家自己绕到里面来了
                else if (Said && !wanted) Radius = Track.Flat(front - At).magnitude + 0.7f;
                else At = front;
            }

            public override async Awaitable Use(IWorld world)
            {
                if (who.Stray)
                {
                    Busy = true;
                    try { await ((OpenWorld)world).Say(this, who.Word, who.Mood); }
                    finally { Busy = false; }
                    return;
                }
                var node = owner.NodeFor?.Invoke(def.Id) ?? def.Node;
                if (string.IsNullOrEmpty(node))
                {
                    Debug.LogError($"{def.Name}（{def.Id}）没有对话节点（NpcDef.Node）");
                    return;
                }
                Busy = Said = true;
                try { await world.Talk(node, this); }
                finally { Busy = false; }
                if (world is OpenWorld w && w.Gone) return;
                world.Report(new WorldEvent(Happen.Talk, def.Id));
            }
        }
    }
}
