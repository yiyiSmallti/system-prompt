using System;
using System.Collections.Generic;
using SystemPrompt.Battle;
using SystemPrompt.Dungeon;
using SystemPrompt.UI;
using UnityEngine;

namespace SystemPrompt.World
{
    // 噪声体平时在做什么。Patrol 沿路线巡逻；Nap 打盹，看得近、听得见；Disguise 装成没人要的礼物盒，走近了才张嘴；
    // Boss 守在原地，不巡逻也不追，按了才打。
    public enum EnemyHabit { Patrol, Nap, Disguise, Boss }

    // 放一群噪声体要知道的事。大世界里看得见的是领头的一只，真打起来是哪几只由 Def 说。
    public sealed class EnemyPlan
    {
        public string Id;                  // 这一群的 id，打赢时报 Happen.Beat 用它；打倒的种类由 Encounters 报，所以别拿种类 id 当它
        public string Kind;                // 看得见的那只是哪一种（NoiseBodies 里的，或者旧的 clickbait、repost、coldfact）
        public Func<BattleDef> Def;        // 要打了才叫
        public Vector3[] Route;            // 巡逻的点，场所坐标；只有一个就守在那
        public bool Loop;                  // 首尾相接绕着圈走；不然走到头再走回来
        public float Yaw;                  // 守着的时候朝哪
        public EnemyHabit Habit;
        public float ChaseSpeed = 4.3f;    // 玩家跑 4.6，冲刺 6.6
        public float Sight = 10f;
        public float Leash = 45f;          // 追出去这么远就回头
        public int Level;                  // 提示上写的等级，0 不写
        public string Title;               // 提示上的名字，空着用图鉴里的
        public string Ask;                 // 不空：动手前先问（头目），这是答应的那个选项
        public string Tell;                // 问之前的一句旁白
    }

    // 一只在外面游荡的噪声体。想什么、往哪走在这里；一起打、画面和声音在 MazeEnemies。它自己就是一个互动：够得着时按键先动手。
    public sealed class MazeEnemy : Interactable
    {
        enum State { Rest, Look, Chase, Return, Gone }

        const float HalfAngle = 55f, NapHalfAngle = 35f, NapSight = 0.5f;
        const float Nudge = 1.8f;                            // 贴到这么近，背对着也察觉得到
        const float PatrolSpeed = 1.15f, ReturnSpeed = 2.4f;     // 比慢走（1.6）慢：悄悄跟得上，才绕得到背后
        const float GiveUp = 3f;                             // 看不见这么久就不追了
        const float Startle = 0.38f;                         // 认出来以后愣一下才追
        const float RunHeard = 5.5f, SprintHeard = 8f;       // 跑、冲刺的脚步声传多远，隔着墙减半；慢慢走没有声音
        const float TouchDistance = 1.3f, SpringDistance = 1.55f;
        const float Far = 46f, Middling = 22f, FanFar = 17f;
        const float Size = 0.28f, Knee = 0.85f, MostClimb = 0.55f;   // 探路用的球：半径、离地多高；一步最多上下多少
        const int Solid = 1 << OpenWorld.WorldLayer;
        const int Clever = 3;                                // 细心到这个数，礼物盒一眼就识破

        public readonly EnemyPlan Plan;

        readonly MazeEnemies owner;
        readonly OpenWorld world;
        readonly int number;
        readonly float seed;
        readonly Vector3[] route;
        readonly string tag;
        readonly List<Transform> signs = new List<Transform>();  // 旧种类身上那些总朝着镜头的牌子

        State state = State.Rest;
        Vector3 at, lastSeen;
        float yaw, floor, suspicion, lost, startle, wait, heard, moved, stuck, unstick;
        int leg, legStep = 1;
        List<Vector3> way;
        int step;
        float wayAge, sinceDrawn, dodge;
        bool straightBlocked;
        bool guise, sprung;                                  // 还装着；露馅了

        Transform root, blob;
        NoiseLook look;
        Fan fan;
        EnemyMark mark;

        // 动手的那一下（MazeEnemies.Strike）
        float struck = -1f, lunge;
        bool shot, caught;
        Vector3 toHero;

        internal MazeEnemy(MazeEnemies owner, OpenWorld world, EnemyPlan plan, int number)
        {
            Plan = plan;
            this.owner = owner;
            this.world = world;
            this.number = number;
            seed = 0.37f + number * 1.618f % 7f;
            route = plan.Route;
            tag = plan.Level > 0 ? $"{Name} Lv.{plan.Level}" : Name;
            Priority = 3;
            Home();
        }

        public Vector3 Position => at;
        public float Yaw => yaw;
        public bool Alive => state != State.Gone;
        public bool Alerted => state == State.Chase;
        public float Suspicion => suspicion;
        public bool Disguised => guise;
        public string Name => !string.IsNullOrEmpty(Plan.Title) ? Plan.Title : NoiseBodies.Of(Plan.Kind)?.Name ?? OldName(Plan.Kind);
        internal NoiseLook Look => look;
        internal Transform Root => root;
        Vector3 Forward => Quaternion.Euler(0f, yaw, 0f) * Vector3.forward;
        bool Boss => Plan.Habit == EnemyHabit.Boss;
        bool Napping => Plan.Habit == EnemyHabit.Nap && state == State.Rest;

        static string OldName(string kind) => kind switch { "clickbait" => "标题党型", "repost" => "转发型", "coldfact" => "冷知识型", _ => "噪声体" };

        // 看得出那个礼物盒不对劲。
        bool SeenThrough => world.Game.State.Stat("perception") >= Clever;

        // ---------------------------------------------------------------- 互动

        public override bool Available => Alive && struck < 0f && !owner.Fighting && Mathf.Abs(floor - world.Hero.Position.y) < 1.6f;

        public override Vector3 Prompt => new Vector3(at.x, floor + (look != null ? Mathf.Clamp(look.Middle * 1.1f, 0.9f, 1.7f) : 1.2f), at.z);

        public override async Awaitable Use(IWorld to)
        {
            if (!string.IsNullOrEmpty(Plan.Ask))
            {
                if (!string.IsNullOrEmpty(Plan.Tell)) await world.Look(Prompt, Plan.Tell);
                if (world.Gone || !Alive) return;
                var pick = await world.Ask(Prompt, Plan.Ask, "再准备一下");
                if (world.Gone || pick != 0 || !Alive) return;
            }
            await owner.Engage(this, true);
        }

        void Word()
        {
            At = new Vector3(at.x, floor, at.z);
            Radius = Boss && look != null ? look.Reach + 2.6f : guise ? 2.9f : 2.6f;
            if (guise)
            {
                Verb = SeenThrough ? "识破" : "打开";
                Label = SeenThrough ? "礼物盒？" : "礼物盒";
                return;
            }
            Verb = Boss ? "挑战" : Alerted ? "迎击" : "先制攻击";
            Label = tag;
        }

        // 按了键或者撞上，是谁先动手。
        internal BattleOpening OpeningFor(bool byPress)
        {
            if (Boss) return BattleOpening.Normal;
            if (guise) return byPress && SeenThrough ? BattleOpening.Preemptive : BattleOpening.Ambush;
            if (byPress) return Alerted ? BattleOpening.Normal : BattleOpening.Preemptive;
            return Alerted ? BattleOpening.Ambush : BattleOpening.Normal;
        }

        // ---------------------------------------------------------------- 从哪开始

        void Home()
        {
            at = route[0];
            floor = at.y;
            leg = 0;
            legStep = 1;
            way = null;
            suspicion = lost = wait = heard = stuck = 0f;
            sprung = false;
            guise = Plan.Habit == EnemyHabit.Disguise;
            var ahead = route.Length > 1 ? route[1] - route[0] : Quaternion.Euler(0f, Plan.Yaw, 0f) * Vector3.forward;
            yaw = Mathf.Atan2(ahead.x, ahead.z) * Mathf.Rad2Deg;
            state = State.Rest;
            Word();
        }

        // 维护进度满了：打倒的重新出现，活着的回到路线开头。
        internal void Revive()
        {
            Shed();
            struck = -1f;
            Home();
        }

        // 放弃找人，慢慢走回去。
        internal void Calm()
        {
            if (state == State.Gone || state == State.Rest) return;
            suspicion = 0f;
            BackToRoute();
        }

        // 被同伴叫来：直接追。
        internal void Alert(Vector3 hero)
        {
            if (!Alive || Alerted || Boss || guise) return;
            lastSeen = hero;
            suspicion = 1f;
            lost = 0f;
            startle = Startle + 0.25f;
            state = State.Chase;
            way = null;
        }

        internal void Remove()
        {
            state = State.Gone;
            Shed();
        }

        void Shed()
        {
            if (root == null) return;
            Parts.Free(root.gameObject);
            UnityEngine.Object.Destroy(root.gameObject);
            fan?.Dispose();
            root = blob = null;
            look = null;
            fan = null;
            mark = null;
            signs.Clear();
        }

        // 走近了才造身体，一进迷宫不用等二十只一起造完。
        void Embody()
        {
            root = Parts.Node("Noise " + Plan.Id, owner.transform);
            look = new NoiseLook(Plan.Kind, root, seed);
            foreach (var b in root.GetComponentsInChildren<Billboard>(true))
            {
                signs.Add(b.transform);
                UnityEngine.Object.Destroy(b);
            }
            if (look.Own != null) look.Own.Guise = guise;
            blob = SeaArt.Shadow(root, look.Shade).transform;
            mark = new EnemyMark(root);
            if (!Boss && Plan.Habit != EnemyHabit.Disguise) fan = new Fan(owner.transform, Plan.Habit == EnemyHabit.Nap ? NapHalfAngle : HalfAngle);
            if (Boss)
            {
                // 头目个头大，不能从身子里穿过去。
                var solid = root.gameObject.AddComponent<CapsuleCollider>();
                root.gameObject.layer = OpenWorld.PersonLayer;
                solid.radius = Mathf.Max(0.6f, look.Reach * 0.62f);
                solid.height = look.Middle + look.Peak;
                solid.center = new Vector3(0f, solid.height * 0.5f, 0f);
            }
            Place();
        }

        const float Hush = 9f;
        float shown = 1f;

        void Place()
        {
            root.SetPositionAndRotation(new Vector3(at.x, floor, at.z), Quaternion.Euler(0f, yaw, 0f));
            root.localScale = Vector3.one * Mathf.Max(0.01f, shown);
            look.Ground = floor;
        }

        // ---------------------------------------------------------------- 感觉

        float Sight => Plan.Sight * owner.Sharpness * (Napping ? NapSight : 1f);

        bool Sees(Vector3 hero, out float far)
        {
            var to = hero - at;
            var high = to.y;
            to.y = 0f;
            far = to.magnitude;
            if (far > Sight || Mathf.Abs(high) > 2.6f) return false;
            if (far > Nudge && Vector3.Angle(Forward, to) > (Napping ? NapHalfAngle : HalfAngle)) return false;
            var eye = new Vector3(at.x, floor + 1.2f, at.z);
            return !Blocked(eye, hero + Vector3.up) || !Blocked(eye, hero + Vector3.up * 1.45f);
        }

        static bool Blocked(Vector3 a, Vector3 b) => Physics.Linecast(a, b, Solid, QueryTriggerInteraction.Ignore);

        // 听见跑动：只会让它转头去看，不会凭声音就追上来。
        bool Hears(WorldPlayer hero, float far)
        {
            if (!hero.Grounded || owner.Sharpness < 0.5f) return false;
            var loud = hero.Sprinting ? SprintHeard : hero.Speed > 3f ? RunHeard : 0f;
            if (loud == 0f || far > loud || Mathf.Abs(hero.Position.y - floor) > 3f) return false;
            return far < loud * 0.5f || !Blocked(new Vector3(at.x, floor + 1.2f, at.z), hero.Position + Vector3.up);
        }

        // 多快认出来：视野边上一秒左右，凑到跟前几乎立刻。
        float Rate(float far) => far < 2.6f ? 10f : 1.05f + 3.2f * Mathf.Clamp01(1f - far / Plan.Sight);

        // ---------------------------------------------------------------- 每帧

        // live：玩家在自由走动。别的时候（对话、开门）它们停在原地，只有身子还动。
        // 放着剧本的时候，跟前的先缩起来，不飘到镜头和说话的人中间；说完再出来。头目个头大，本来就是来找它的，不躲。
        internal void Step(float dt, bool live)
        {
            if (state == State.Gone) return;
            var hero = world.Hero;
            var gap = hero.Position - at;
            gap.y *= 2f;
            var away = gap.magnitude;
            if (away > Far)
            {
                if (root != null && root.gameObject.activeSelf) Show(false);
                if (state == State.Look || state == State.Chase) Calm();
                Word();
                return;
            }
            if (root == null)
            {
                if (!owner.Ready(Plan.Kind)) return;
                Embody();
            }
            shown = Mathf.MoveTowards(shown, world.Telling && !owner.Fighting && !Boss && away < Hush ? 0f : 1f, dt * 4f);
            if (root.gameObject.activeSelf != shown > 0f) Show(shown > 0f);
            if (shown <= 0f) return;

            moved = 0f;
            if (struck >= 0f) StrikeFrame(dt);
            else if (live) Think(dt, hero);
            Place();
            Word();

            sinceDrawn += dt;
            if (away > Middling && Time.frameCount % 2 != number % 2) return;
            Animate(sinceDrawn, away);
            sinceDrawn = 0f;
        }

        void Show(bool on)
        {
            root.gameObject.SetActive(on);
            fan?.Show(on);
        }

        void Think(float dt, WorldPlayer hero)
        {
            var me = hero.Position;
            var safe = owner.Safe;
            if (guise)
            {
                Lure(dt, me, safe);
                return;
            }
            if (Boss)
            {
                Watch(dt, me);
                return;
            }
            var sees = Sees(me, out var far) && !safe;
            if (sees) lastSeen = me;
            var hears = !safe && !sees && Hears(hero, far);

            switch (state)
            {
                case State.Rest:
                    if (sees)
                    {
                        suspicion += dt * Rate(far);
                        state = State.Look;
                    }
                    else if (hears) Listen(dt, me);
                    else
                    {
                        heard = Mathf.MoveTowards(heard, 0f, dt * 0.5f);
                        if (Plan.Habit != EnemyHabit.Nap) Patrol(dt);
                    }
                    break;
                case State.Look:
                    if (hears) lastSeen = me;
                    TurnTo(lastSeen - at, 300f, dt);
                    suspicion += sees ? dt * Rate(far) : hears ? 0f : -dt * 0.45f;
                    if (suspicion >= 1f) Spot();
                    else if (suspicion <= 0f)
                    {
                        suspicion = 0f;
                        BackToRoute();
                    }
                    break;
                case State.Chase:
                    if (startle > 0f)
                    {
                        startle -= dt;
                        TurnTo(me - at, 720f, dt);
                        break;
                    }
                    lost = sees ? 0f : lost + dt;
                    if (lost > GiveUp || (at - route[0]).sqrMagnitude > Plan.Leash * Plan.Leash)
                    {
                        suspicion = 0.6f;
                        state = State.Look;
                        way = null;
                        break;
                    }
                    Hunt(dt, sees ? me : lastSeen);
                    break;
                case State.Return:
                    if (sees)
                    {
                        suspicion += dt * Rate(far);
                        state = State.Look;
                        way = null;
                    }
                    else if (hears) Listen(dt, me);
                    else if (Follow(ReturnSpeed, dt)) Settle();
                    else if (stuck > 2.5f && (at - me).sqrMagnitude > 200f) Warp();
                    break;
            }
        }

        void Listen(float dt, Vector3 me)
        {
            heard += dt * (Napping ? 1.2f : 3f);
            if (heard < 0.6f) return;
            heard = 0f;
            owner.Heard(me);
            lastSeen = me;
            suspicion = Mathf.Max(suspicion, 0.32f);
            state = State.Look;
            way = null;
        }

        void Spot()
        {
            suspicion = 1f;
            lost = 0f;
            startle = Startle;
            state = State.Chase;
            way = null;
            mark?.Cry();
            look?.SetMood(NoiseMood.Angry, 0.6f);
            look?.Rig.Kick(Vector3.up, 0.28f, 0f, -0.22f);
            owner.OnSpotted(this);
        }

        // 礼物盒：等人走到跟前。看穿了的人能多靠近一点，但也别踩上去。
        void Lure(float dt, Vector3 me, bool safe)
        {
            var to = me - at;
            var level = Mathf.Abs(to.y) < 1.2f;
            to.y = 0f;
            if (safe || !level || to.magnitude > (SeenThrough ? 1f : SpringDistance)) return;
            owner.Engage(this, false).Forget();
        }

        // 露馅了：盒盖弹开。
        internal void Spring()
        {
            if (!guise) return;
            guise = false;
            sprung = true;
            if (look?.Own != null) look.Own.Guise = false;
            mark?.Cry();
        }

        // 头目：人进了大厅就转过来看着。
        void Watch(float dt, Vector3 me)
        {
            var to = me - at;
            to.y = 0f;
            var near = to.magnitude < 17f;
            suspicion = Mathf.MoveTowards(suspicion, near ? 1f : 0f, dt * 0.8f);
            if (near) TurnTo(to, 46f, dt);
            else yaw = Mathf.MoveTowardsAngle(yaw, Plan.Yaw, 30f * dt);
        }

        // ---------------------------------------------------------------- 走路

        void Patrol(float dt)
        {
            if (route.Length < 2) return;
            if (wait > 0f)
            {
                // 到了一处，左右看看。
                wait -= dt;
                yaw += Mathf.Sin((wait + seed) * 2.4f) * 70f * dt;
                return;
            }
            if (way == null) Leg();
            if (!Follow(PatrolSpeed, dt))
            {
                // 路被什么挡死了（关着的闸门）：掉头走别的一段。
                if (stuck < 2f) return;
                legStep = -legStep;
                stuck = 0f;
            }
            else wait = 1.1f;
            Next();
        }

        void Next()
        {
            if (Plan.Loop) leg = (leg + route.Length + legStep) % route.Length;
            else
            {
                if (leg + legStep < 0 || leg + legStep >= route.Length) legStep = -legStep;
                leg += legStep;
            }
            way = null;
        }

        void Leg()
        {
            if ((at - route[leg]).sqrMagnitude < 1f) Next();
            Plot(route[leg]);
        }

        void Plot(Vector3 to)
        {
            way = world.Walk.Path(at, to);
            step = 0;
            wayAge = 0f;
            // 最近的节点常常在身后，直接走得到下一个就不用先退回去。
            while (step < way.Count - 1 && Open(way[step + 1])) step++;
        }

        void BackToRoute()
        {
            state = State.Return;
            stuck = 0f;
            var near = float.MaxValue;
            for (var i = 0; i < route.Length; i++)
            {
                var d = (route[i] - at).sqrMagnitude;
                if (d >= near) continue;
                near = d;
                leg = i;
            }
            Plot(route[leg]);
        }

        void Settle()
        {
            state = State.Rest;
            suspicion = 0f;
            way = null;
            if (route.Length == 1) yaw = Plan.Yaw;
        }

        // 回不去（桥收走了、门关上了）又没人看着：直接回原处。
        void Warp()
        {
            at = route[leg];
            floor = at.y;
            Settle();
        }

        // 踩着算好的路走，走完返回 true。
        bool Follow(float speed, float dt)
        {
            if (way == null || step >= way.Count) return true;
            wayAge += dt;
            if (!Go(way[step], speed, dt)) return false;
            step++;
            return step >= way.Count;
        }

        void Hunt(float dt, Vector3 to)
        {
            wayAge += dt;
            unstick -= dt;
            if (unstick <= 0f && !straightBlocked && Open(to))
            {
                way = null;
                if (Go(to, Plan.ChaseSpeed, dt, 0.7f)) TurnTo(Quaternion.Euler(0f, Mathf.Sin(lost * 3f) * 80f, 0f) * Forward, 220f, dt);
                if (stuck > 0.35f)
                {
                    // 直着去的那条线中间断了：接下来一阵子走路网。
                    unstick = 1.6f;
                    stuck = 0f;
                }
                return;
            }
            if (way == null || wayAge > 0.7f) Plot(to);
            if (Follow(Plan.ChaseSpeed, dt)) way = null;
            if (stuck > 1.2f)
            {
                lost += 1f;
                stuck = 0f;
                way = null;
            }
        }

        // 从这里直着过去没有墙，也不隔着层。
        bool Open(Vector3 to)
        {
            var from = new Vector3(at.x, floor + Knee, at.z);
            var line = to + Vector3.up * Knee - from;
            if (Mathf.Abs(line.y) > 0.9f) return false;
            var length = line.magnitude;
            return length < 0.1f || !Physics.SphereCast(from, Size, line / length, out _, length, Solid, QueryTriggerInteraction.Ignore);
        }

        bool Go(Vector3 to, float speed, float dt, float near = 0.45f)
        {
            var line = new Vector3(to.x - at.x, 0f, to.z - at.z);
            var left = line.magnitude;
            if (left < near) return true;
            var dir = Dodge(line / left, Mathf.Min(left, 1.5f));
            TurnTo(dir, state == State.Chase ? 540f : 360f, dt);
            // 身子还没转过去时先收着步子。
            var pace = speed * Mathf.Lerp(0.25f, 1f, Mathf.InverseLerp(-0.2f, 0.75f, Vector3.Dot(Forward, dir)));
            var before = at;
            Slide(dir * Mathf.Min(pace * dt, left));
            before.y = at.y;
            moved = Vector3.Distance(before, at) / Mathf.Max(dt, 0.001f);
            stuck = moved < speed * 0.2f ? stuck + dt : 0f;
            return false;
        }

        // 前面有柱子、箱子：往旁边偏一点走，先试刚才偏过的那一侧。
        Vector3 Dodge(Vector3 dir, float ahead)
        {
            var from = new Vector3(at.x, floor + Knee, at.z);
            if (Clear(dir))
            {
                dodge = Mathf.MoveTowards(dodge, 0f, 0.02f);
                return dir;
            }
            var side = dodge >= 0f ? 1f : -1f;
            for (var a = 26f; a < 100f; a += 24f)
                for (var i = 0; i < 2; i++)
                {
                    var turn = i == 0 ? side : -side;
                    var way = Quaternion.Euler(0f, a * turn, 0f) * dir;
                    if (!Clear(way)) continue;
                    dodge = turn;
                    return way;
                }
            return dir;

            bool Clear(Vector3 d) => !Physics.SphereCast(from, Size, d, out var hit, ahead, Solid, QueryTriggerInteraction.Ignore) || hit.normal.y > 0.6f;
        }

        // 挪一步：碰墙就贴着滑，脚下没地或者落差太大就不走。
        void Slide(Vector3 by)
        {
            var from = new Vector3(at.x, floor + Knee, at.z);
            for (var i = 0; i < 2; i++)
            {
                var length = by.magnitude;
                if (length < 1e-5f) return;
                if (!Physics.SphereCast(from, Size, by / length, out var hit, length + 0.08f, Solid, QueryTriggerInteraction.Ignore) || hit.normal.y > 0.6f) break;
                var wall = new Vector3(hit.normal.x, 0f, hit.normal.z).normalized;
                by -= wall * Mathf.Min(0f, Vector3.Dot(by, wall));
            }
            var to = at + by;
            if (!Floor(to, floor, out var y)) return;
            at = new Vector3(to.x, y, to.z);
            floor = Mathf.Lerp(floor, y, 0.35f);
            if (Mathf.Abs(floor - y) > MostClimb) floor = y;
        }

        static bool Floor(Vector3 p, float from, out float y)
        {
            y = from;
            if (!Physics.Raycast(new Vector3(p.x, from + 1f, p.z), Vector3.down, out var hit, 1f + MostClimb, Solid, QueryTriggerInteraction.Ignore) || hit.normal.y < 0.55f) return false;
            y = hit.point.y;
            return y - from < MostClimb;
        }

        void TurnTo(Vector3 dir, float speed, float dt)
        {
            if (dir.x * dir.x + dir.z * dir.z < 1e-4f) return;
            yaw = Mathf.MoveTowardsAngle(yaw, Mathf.Atan2(dir.x, dir.z) * Mathf.Rad2Deg, speed * dt);
        }

        // 追着的挤在一起时互相让开一点。
        internal void Shove(Vector3 by)
        {
            if (struck < 0f && root != null) Slide(by);
        }

        // 撞上了没有。
        internal bool Touches(Vector3 hero)
        {
            if (!Alive || Boss || guise || struck >= 0f) return false;
            var to = hero - at;
            if (Mathf.Abs(to.y) > 1.2f) return false;
            to.y = 0f;
            return to.sqrMagnitude < TouchDistance * TouchDistance;
        }

        // ---------------------------------------------------------------- 样子

        void Animate(float dt, float away)
        {
            look.BaseMood = Boss ? (suspicion > 0.4f ? NoiseMood.Wary : NoiseMood.Calm)
                : state switch { State.Chase => NoiseMood.Angry, State.Look => NoiseMood.Wary, _ => sprung ? NoiseMood.Angry : Napping ? NoiseMood.Asleep : NoiseMood.Calm };
            if (look.Own != null) look.Own.Walk = Mathf.MoveTowards(look.Own.Walk, Mathf.Clamp01(moved / 4f), dt * 5f);
            look.Animate(dt, Alerted || sprung || struck >= 0f ? 1f : state == State.Look ? 0.4f : 0f);
            var lens = world.Camera.transform;
            foreach (var s in signs) if (s != null) s.rotation = Quaternion.LookRotation(s.position - lens.position);

            var want = struck >= 0f || Boss ? 0 : Alerted || sprung ? 2 : state == State.Look ? 1 : 0;
            mark.Step(dt, want, suspicion, new Vector3(at.x, floor + look.Middle + look.Peak + 0.3f, at.z), lens);
            fan?.Step(dt, owner.ShowSight && struck < 0f && away < FanFar && state != State.Gone, new Vector3(at.x, floor, at.z), yaw,
                Sight, suspicion, Napping ? 3 : Alerted ? 2 : state == State.Look ? 1 : 0);
        }

        // ---------------------------------------------------------------- 动手

        // 从亮出那几个大字到转场盖住。shot：玩家先按的快门；unaware：它还没发现。撞上来的、跟过来的往前扑一下。
        internal void Struck(bool shot, bool unaware, Vector3 hero)
        {
            if (root == null) Embody();
            if (guise && look.Own != null) look.Own.Guise = false;
            guise = false;
            struck = 0f;
            this.shot = shot;
            caught = shot && unaware;
            toHero = new Vector3(hero.x - at.x, 0f, hero.z - at.z);
            lunge = Mathf.Clamp(toHero.magnitude - (look.Reach * 1.3f + 0.3f), 0f, 0.6f);
            toHero = toHero.sqrMagnitude > 1e-4f ? toHero.normalized : Forward;
            if (!shot) look.Rig.Hold(0f, 10f, 0.3f);
        }

        void StrikeFrame(float dt)
        {
            var was = struck;
            struck += dt;
            if (!shot)
            {
                TurnTo(toHero, 900f, dt);
                look.Shift = Quaternion.Inverse(Quaternion.Euler(0f, yaw, 0f)) * toHero * (lunge * Ease.OutCubic(Mathf.Clamp01(struck / 0.18f)));
                return;
            }
            // 没防备的被快门定在半空。
            if (caught) look.Shift = Vector3.up * (0.55f * Ease.OutCubic(Mathf.Clamp01(struck / 0.3f)));
            if (was < MazeEnemies.ShutterAt && struck >= MazeEnemies.ShutterAt)
            {
                look.SetMood(NoiseMood.Hurt, 2f);
                look.Flash(0.6f);
                look.Loosen(1f, 0.3f);
                look.Rig.Kick(Quaternion.Inverse(Quaternion.Euler(0f, yaw, 0f)) * -toHero, 0.3f, 22f, 0.25f);
            }
            if (caught && was < 0.36f && struck >= 0.36f) look.Rig.Freeze = 2f;
        }

        // 动手之前的样子：没打成，或者从战斗里跑掉了。
        internal void Unstrike()
        {
            if (struck < 0f) return;
            struck = -1f;
            sprung = false;
            if (look == null) return;
            look.Shift = Vector3.zero;
            look.Rig.Freeze = 0f;
            look.Rig.Hold(0f);
        }

        // 打赢回来：在原地碎掉。
        internal async Awaitable Fall(Vector3 from)
        {
            state = State.Gone;
            mark?.Hide();
            fan?.Show(false);
            if (root == null) return;
            var body = look;
            var node = root;
            body.Shift = Vector3.zero;
            body.Rig.Freeze = 0f;
            body.Restore();
            body.SetMood(NoiseMood.Dying, 0f);
            body.Flash(1f);
            var dir = new Vector3(at.x - from.x, 0f, at.z - from.z).normalized;
            var broken = false;
            await Anim.Tween(0.8f, t =>
            {
                if (node == null) return;
                body.Animate(Mathf.Min(Time.unscaledDeltaTime, 0.05f), 1f);
                if (t < 0.18f) return;
                if (!broken)
                {
                    broken = true;
                    body.BurstFrom(dir, 1f);
                    body.Debris(owner.transform, dir);
                    if (blob != null) blob.gameObject.SetActive(false);
                }
                var u = (t - 0.18f) / 0.82f;
                body.Burst = 1f - (1f - u) * (1f - u);
            }, Ease.Linear, () => node == null);
            if (node != null && node == root) Shed();
        }

        internal void Dispose() => Shed();
    }

    // ---------------------------------------------------------------- 一群

    // 当前场所里游荡的全部噪声体：迷宫和城市共用。挂在 world.Root 下，场所藏起来（进室内、战斗）它就停，场所清掉它也没了。
    //   var noise = MazeEnemies.On(world);      这个场所的那一份，没有就造
    //   noise.Add(plan);                        放一只（EnemyPlan）；Remove、Clear 拿走
    //   noise.Beaten += (领头的, 全部, 开局) =>   打赢以后，画面已经回来了
    //   noise.Quiet = 30f;                      静音模式：这么多秒里不容易被发现
    [DefaultExecutionOrder(60)]
    public sealed class MazeEnemies : MonoBehaviour
    {
        internal static float ShutterAt => Motions.Hit("battle_shot");      // 先动手时，按下快门在第几秒
        const float CallRange = 18f, JoinRange = 20f;       // 喊得到多远的同伴；多近的已经追上来的会一起打
        const float StrikeSeconds = 0.75f, SafeAfter = 3f, Crowding = 1.25f;

        OpenWorld world;
        readonly List<MazeEnemy> all = new List<MazeEnemy>();
        readonly List<MazeEnemy> joined = new List<MazeEnemy>();
        int made;
        float safe, quiet;
        bool told;

        public static MazeEnemies On(OpenWorld world)
        {
            var node = world.Root.Find("Noise");
            if (node != null && node.TryGetComponent<MazeEnemies>(out var there)) return there;
            var noise = Parts.Node("Noise", world.Root).gameObject.AddComponent<MazeEnemies>();
            noise.world = world;
            return noise;
        }

        public IReadOnlyList<MazeEnemy> All => all;
        public bool Fighting { get; private set; }          // 正在动手或在打
        public bool ShowSight { get; set; } = true;         // 地上画不画视野
        public bool Safe => safe > 0f;
        public float Quiet { get => quiet; set => quiet = Mathf.Max(0f, value); }
        // 打赢了：碰上的那只、一起打掉的全部（含它）、怎么开的局。
        public event Action<MazeEnemy, IReadOnlyList<MazeEnemy>, BattleOpening> Beaten;
        // 没打赢：输了是 true，断开连接跑掉是 false。
        public event Action<MazeEnemy, bool> Failed;
        public event Action<MazeEnemy> Spotted;

        // 看得有多远，1 是平常。「深海潜行」和静音模式都让它变短。
        internal float Sharpness { get; private set; } = 1f;

        public MazeEnemy Add(EnemyPlan plan)
        {
            if (plan.Route == null || plan.Route.Length == 0)
            {
                Debug.LogError($"噪声体 {plan.Id} 没有路线，放不了");
                return null;
            }
            var e = new MazeEnemy(this, world, plan, made++);
            all.Add(e);
            world.Add(e);
            return e;
        }

        public void Remove(MazeEnemy e)
        {
            if (e == null || !all.Remove(e)) return;
            e.Remove();
            world.Remove(e);
        }

        public void Clear()
        {
            foreach (var e in all)
            {
                e.Remove();
                world.Remove(e);
            }
            all.Clear();
        }

        // 打倒的全部重新出现，活着的回到路线开头。
        public void ReviveAll()
        {
            foreach (var e in all)
            {
                e.Revive();
                world.Add(e);        // 打倒时从互动里拿掉了
            }
        }

        // 靠路边站的地方：不堵在路中间。along 是路的方向。
        internal static Vector3 Aside(Vector3 at, Vector3 along)
        {
            along.y = 0f;
            var side = Vector3.Cross(Vector3.up, along.sqrMagnitude > 0.01f ? along.normalized : Vector3.forward);
            foreach (var by in new[] { 1.7f, -1.7f, 1.1f, -1.1f })
                if (Physics.Raycast(at + side * by + Vector3.up, Vector3.down, out var floor, 2f, 1 << OpenWorld.WorldLayer, QueryTriggerInteraction.Ignore)
                    && Mathf.Abs(floor.point.y - at.y) < 0.4f && WorldPlayer.Fits(floor.point)) return floor.point;
            return at;
        }

        // 模型读好了没有；没读过的这就去读，读好了身体才出来，不在半路上卡一下。
        readonly HashSet<string> loaded = new HashSet<string>(), loading = new HashSet<string>();

        internal bool Ready(string kind)
        {
            if (!NoiseBodies.Has(kind) || loaded.Contains(kind)) return true;
            if (loading.Add(kind)) Fetch(kind).Forget();
            return false;
        }

        async Awaitable Fetch(string kind)
        {
            await NoiseBodies.Preload(new[] { kind });
            loaded.Add(kind);
        }

        // 都别追了，这几秒里也不会发现人。
        public void Calm(float seconds = SafeAfter)
        {
            foreach (var e in all) e.Calm();
            safe = Mathf.Max(safe, seconds);
        }

        void Update()
        {
            if (world == null || world.Gone || world.Game.ModalOpen && !world.Lens.Held) return;
            var dt = Mathf.Min(Time.unscaledDeltaTime, 0.05f);
            var live = world.Exploring && !Fighting;
            if (told && !world.Telling) Calm();                  // 刚说完话，跟前那几只缓一缓再说
            told = world.Telling;
            if (live)
            {
                safe -= dt;
                quiet = Mathf.Max(0f, quiet - dt);
            }
            Sharpness = (quiet > 0f ? 0.35f : 1f) * (world.Game.State.abilities.Contains("deep_dive") ? 0.6f : 1f);
            MazeShapes.Expose(world);
            for (var i = 0; i < all.Count; i++) all[i].Step(dt, live);
            foreach (var r in ripples) r.Step(dt);
            if (staged) Film(dt);
            if (!live) return;
            Part(dt);
            var me = world.Hero.Position;
            for (var i = 0; i < all.Count; i++)
            {
                if (safe > 0f || !all[i].Touches(me)) continue;
                Engage(all[i], false).Forget();
                return;
            }
        }

        // 追着的挤成一团时互相让开。
        void Part(float dt)
        {
            for (var i = 0; i < all.Count; i++)
            {
                if (!all[i].Alerted) continue;
                for (var j = 0; j < all.Count; j++)
                {
                    if (i == j || !all[j].Alive) continue;
                    var apart = all[i].Position - all[j].Position;
                    apart.y = 0f;
                    var far = apart.magnitude;
                    if (far > Crowding || far < 0.01f) continue;
                    all[i].Shove(apart / far * ((Crowding - far) * 4f * dt));
                }
            }
        }

        internal void OnSpotted(MazeEnemy e)
        {
            world.Game.Audio.Sfx("heartbeat", 0.8f);
            // 它喊最近的一只过来；两只都追上了就一起打。
            MazeEnemy ally = null;
            var near = CallRange;
            foreach (var o in all)
            {
                if (o == e || !o.Alive || o.Alerted || o.Disguised || o.Plan.Habit == EnemyHabit.Boss) continue;
                var d = Vector3.Distance(o.Position, e.Position);
                if (d >= near) continue;
                near = d;
                ally = o;
            }
            if (ally != null)
            {
                ally.Alert(world.Hero.Position);
                Ripple.Take(ripples, transform).Start(e.Position, 7f, 0.7f, new Color(1f, 0.3f, 0.26f, 0.9f));
                world.Game.Notice("它叫来了同伴！");
            }
            Spotted?.Invoke(e);
        }

        // 有谁听见了：脚下荡开一圈，知道是自己跑出了声。
        internal void Heard(Vector3 at) => Ripple.Take(ripples, transform).Start(at, 5.5f, 0.55f, new Color(1f, 0.82f, 0.36f, 0.7f));

        // ---------------------------------------------------------------- 打

        // 和 enemy 动手。byPress：玩家按的键；不然是它撞上来的。附近已经追上来的一起打，场上最多四只。
        public async Awaitable Engage(MazeEnemy enemy, bool byPress)
        {
            if (Fighting || !enemy.Alive || world.Gone) return;
            Fighting = true;
            var hero = world.Hero;
            hero.Free = false;
            try { await Battle(enemy, byPress); }
            finally
            {
                Fighting = false;
                if (!world.Gone)
                {
                    LetGo();
                    hero.Free = true;
                }
            }
        }

        async Awaitable Battle(MazeEnemy enemy, bool byPress)
        {
            var opening = enemy.OpeningFor(byPress);
            var trick = enemy.Disguised;
            var def = enemy.Plan.Def?.Invoke();
            if (def == null || def.Enemies == null || def.Enemies.Length == 0)
            {
                Debug.LogError($"噪声体 {enemy.Plan.Id} 没有对应的战斗");
                Calm();
                return;
            }
            if (trick)
            {
                // 盒盖弹开，舌头伸出来，愣这么一下。
                enemy.Spring();
                world.Game.Audio.Sfx("glitch", 0.7f);
                await Anim.Wait(0.32f);
                if (world.Gone) return;
            }

            joined.Clear();
            joined.Add(enemy);
            while (enemy.Plan.Habit != EnemyHabit.Boss && def.Enemies.Length < Battles.MaxFoes)
            {
                MazeEnemy near = null;
                var best = JoinRange;
                foreach (var o in all)
                {
                    if (!o.Alive || !o.Alerted || joined.Contains(o)) continue;
                    var d = Vector3.Distance(o.Position, enemy.Position);
                    if (d >= best) continue;
                    best = d;
                    near = o;
                }
                var more = near?.Plan.Def?.Invoke();
                if (more == null || def.Enemies.Length + more.Enemies.Length > Battles.MaxFoes) break;
                def = BattleDef.Merge(def, more);
                joined.Add(near);
            }
            var fought = joined.ToArray();

            var first = byPress && opening != BattleOpening.Ambush;
            var boss = enemy.Plan.Habit == EnemyHabit.Boss;
            var text = boss ? enemy.Name : opening == BattleOpening.Ambush ? "被偷袭！" : opening == BattleOpening.Preemptive ? (trick ? "识破！" : "先制攻击！") : byPress ? "迎击！" : "遭遇！";
            var color = opening == BattleOpening.Ambush ? Palette.Red : opening == BattleOpening.Preemptive ? Palette.Green : Palette.Paper;
            await Strike(enemy, fought, first, opening, text, color);
            if (world.Gone) return;

            var won = await world.Fight(def, opening);
            if (world.Gone) return;
            LetGo();
            if (!won)
            {
                foreach (var e in fought) e.Unstrike();
                Calm(5f);
                var records = world.Game.Battle.Records;
                Failed?.Invoke(enemy, records.Count > 0 && records[records.Count - 1].Outcome == "落败");
                return;
            }
            safe = SafeAfter;
            var here = world.Hero.Position;
            foreach (var e in fought)
            {
                world.Remove(e);
                e.Fall(here).Forget();
            }
            world.Game.Audio.Sfx("crack", 0.6f);
            foreach (var e in all) e.Calm();
            Encounters.Tell(world);          // 先让任务知道倒了哪几种，头目收尾时才不会当它还要打
            foreach (var e in fought)
                if (!Encounters.IsKind(e.Plan.Id)) world.Report(new WorldEvent(Happen.Beat, e.Plan.Id));
            Beaten?.Invoke(enemy, fought, opening);
        }

        // 大字砸下来的那四分之三秒：先动手的举起手机按下快门，被撞上的挨一下；镜头往两个人中间推。
        async Awaitable Strike(MazeEnemy enemy, MazeEnemy[] fought, bool first, BattleOpening opening, string text, Color color)
        {
            var hero = world.Hero;
            var ambushed = opening == BattleOpening.Ambush;
            var caught = opening == BattleOpening.Preemptive;
            hero.Face(enemy.Position);
            hero.Figure.Play(first ? "battle_shot" : "surprise");
            foreach (var e in fought) e.Struck(first && e == enemy, caught && e == enemy, hero.Position);
            world.Game.Audio.Sfx(ambushed ? "glitch" : "slam");
            Roll(enemy, first, ambushed);

            // 大字在它头顶上面，放不下就让到一边。
            var stamp = Fx.Stamp(world.Game.Frame, text, color, 130f, -5f, StampAt(enemy, text));
            if (ambushed) MazeJolt.Shake(world, 10f, 0.22f);
            for (var t = 0f; t < StrikeSeconds && !world.Gone; t += Mathf.Min(Time.unscaledDeltaTime, 0.05f)) await Awaitable.NextFrameAsync();
            Fx.Dismiss(stamp).Forget();
        }

        Vector2 StampAt(MazeEnemy enemy, string text)
        {
            const float size = 130f;
            const float high = 0.67f * size + 80f;
            var wide = 0.5f * text.Length * size + 120f;
            var at = new Vector2(960f, 300f);
            var look = enemy.Look;
            var top = enemy.Position + Vector3.up * (look.Middle + look.Peak + 0.3f);
            if (!WorldUi.Project(world.Game.Frame, world.Camera, top, out var over)) return at;
            at.y = Mathf.Clamp(over.y - high - 12f, high + 12f, 430f);
            at.x = Mathf.Clamp(over.y - high - 12f < at.y - 1f ? over.x + (over.x < 960f ? 1f : -1f) * (wide + 120f) : over.x, wide + 12f, 1908f - wide);
            return at;
        }

        // ---------------------------------------------------------------- 那一下的镜头

        bool staged;
        float filmed;
        Vector3 fromAt, toAt;
        Quaternion fromTurn, toTurn;
        float fromFov, toFov, roll;
        bool shutter, shaking;
        MeshRenderer flare;

        void Roll(MazeEnemy enemy, bool first, bool ambushed)
        {
            var lens = world.Camera.transform;
            var hero = world.Hero.Position;
            var steady = !world.Game.Settings.screenShake;
            var focus = (hero + enemy.Position) * 0.5f + Vector3.up * Mathf.Max(1.15f, enemy.Look.Middle * 0.8f);
            fromAt = lens.position;
            fromTurn = lens.rotation;
            fromFov = world.Camera.fieldOfView;
            var seen = world.Camera.WorldToViewportPoint(enemy.Position + Vector3.up);
            if (seen.z < 0.6f || seen.x < 0.06f || seen.x > 0.94f)
            {
                // 它在画面外（多半是从背后撞上来的）：镜头直接换到玩家这边，越过肩膀看它。
                var way = enemy.Position - hero;
                way.y = 0f;
                way = way.sqrMagnitude > 0.01f ? way.normalized : lens.forward;
                var best = -1f;
                foreach (var side in new[] { 28f, -28f, 60f, -60f, 100f, -100f })
                {
                    var back = Quaternion.Euler(0f, side, 0f) * -way * 3.9f + Vector3.up * 0.75f;
                    var free = Physics.SphereCast(focus, 0.18f, back.normalized, out var wall, back.magnitude, 1 << OpenWorld.WorldLayer, QueryTriggerInteraction.Ignore) ? wall.distance : back.magnitude;
                    if (free <= best + 0.4f) continue;
                    best = free;
                    fromAt = focus + back.normalized * free;
                }
                fromTurn = Quaternion.LookRotation(focus - fromAt);
            }
            var toward = focus - fromAt;
            var punch = (first ? 0.75f : 0.4f) * (steady ? 0.4f : 1f);
            toAt = fromAt + toward.normalized * (punch * Mathf.Clamp01((toward.magnitude - 1.6f) / 2.4f));
            roll = steady ? 0f : -3f * Mathf.Sign(Vector3.Dot(lens.right, enemy.Position - hero));
            toTurn = Quaternion.Slerp(fromTurn, Quaternion.LookRotation(focus - toAt), 0.35f) * Quaternion.Euler(0f, 0f, roll);
            toFov = fromFov - (first ? 7f : 4f) * (steady ? 0.4f : 1f);
            shutter = first;
            shaking = ambushed && !steady && !world.Game.Settings.reduceFlash;
            filmed = 0f;
            staged = true;
            world.Lens.Held = true;
            Film(0f);
        }

        void Film(float dt)
        {
            var was = filmed;
            filmed += dt;
            var k = Ease.OutCubic(Mathf.Clamp01(filmed / 0.32f));
            var lens = world.Camera.transform;
            var at = Vector3.Lerp(fromAt, toAt, k);
            var turn = Quaternion.Slerp(fromTurn, toTurn, k);
            if (shaking)
            {
                var s = 0.06f * Mathf.Exp(-12f * filmed) * Mathf.Sin(70f * filmed);
                at += turn * new Vector3(s, 0.7f * s, 0f);
            }
            lens.SetPositionAndRotation(at, turn);
            world.Camera.fieldOfView = Mathf.Lerp(fromFov, toFov, k);
            if (!shutter) return;
            if (was < ShutterAt && filmed >= ShutterAt) world.Game.Audio.Sfx("shutter", 0.8f);
            Flash((filmed - ShutterAt) / 0.14f);
        }

        // 手机的闪光：快门响的那一下从胸前亮开。
        void Flash(float u)
        {
            var on = u >= 0f && u < 1f;
            if (flare == null)
            {
                if (!on) return;
                flare = Parts.Shape("Flash", transform, SeaArt.Quad(), SeaArt.Glow(SeaArt.Flare, Color.white));
            }
            flare.enabled = on;
            if (!on) return;
            var hero = world.Hero;
            var lens = world.Camera.transform;
            var ahead = Quaternion.Euler(0f, hero.Yaw, 0f) * Vector3.forward;
            var at = hero.Position + Vector3.up * 1.32f + ahead * 0.55f;
            var calm = world.Game.Settings.reduceFlash ? 0.35f : 1f;
            flare.transform.SetPositionAndRotation(at, Quaternion.LookRotation(at - lens.position));
            flare.transform.localScale = Vector3.one * Mathf.Lerp(2.4f, 4.6f, u);
            flare.sharedMaterial.SetColor("_Color", new Color(1.6f, 1.95f, 2.1f, (1f - u) * calm));
        }

        // 镜头还给玩家。
        void LetGo()
        {
            if (!staged) return;
            staged = shutter = false;
            if (flare != null) flare.enabled = false;
            if (world.Gone) return;
            world.Lens.Held = false;
            world.Lens.Snap(world.Hero, world.Hero.Yaw);
        }

        // 战斗的画面盖上来时场所整个关掉：趁黑把镜头摆回去，回来不会看见它从动手那一下滑回来。
        void OnDisable() => LetGo();

        void OnDestroy()
        {
            foreach (var e in all) e.Dispose();
            foreach (var r in ripples) r.Dispose();
            if (flare != null) Destroy(flare.sharedMaterial);
        }

        // ---------------------------------------------------------------- 荡开的圈

        readonly List<Ripple> ripples = new List<Ripple>();

        sealed class Ripple
        {
            readonly MeshRenderer draw;
            readonly Material look;
            float age, seconds = 1f;
            Color color;

            Ripple(Transform parent)
            {
                look = MazeShapes.Light(1f, Color.white);
                draw = Parts.Shape("Ripple", parent, MazeShapes.Disc, look);
                draw.enabled = false;
            }

            public static Ripple Take(List<Ripple> pool, Transform parent)
            {
                foreach (var r in pool) if (!r.draw.enabled) return r;
                var made = new Ripple(parent);
                pool.Add(made);
                return made;
            }

            public void Start(Vector3 at, float radius, float seconds, Color color)
            {
                age = 0f;
                this.seconds = seconds;
                this.color = color;
                draw.transform.position = at + Vector3.up * 0.09f;
                draw.transform.localScale = new Vector3(radius * 2f, 1f, radius * 2f);
                look.SetFloat("_Glow", MazeShapes.Glow);
                draw.enabled = true;
                Step(0f);
            }

            public void Step(float dt)
            {
                if (!draw.enabled) return;
                age += dt;
                var t = age / seconds;
                draw.enabled = t < 1f;
                look.SetFloat("_Level", Ease.OutCubic(Mathf.Clamp01(t)));
                look.SetColor("_Color", new Color(color.r, color.g, color.b, color.a * (1f - t)));
            }

            public void Dispose() => Destroy(look);
        }
    }

    // ---------------------------------------------------------------- 街上

    // 街上零星的几只：天黑以后，每个街区背静的窄路上有一群在转；整座城里还有一两只装成没人要的礼物盒，白天也在；
    // 偶尔有一条稀有的「死循环」。摆哪、摆什么按日期算好，同一天里走开再回来还是那几处；打掉的当天不再来。
    // 离玩家近的时候不放也不收，不会凭空冒出来。MazeRun.Watch 把它挂在城市的根下。
    [DefaultExecutionOrder(61)]
    sealed class StreetNoise : MonoBehaviour
    {
        const float Every = 2f, Unseen = 42f;               // 多久看一次；离玩家这么远才放、才收
        const float Dark = 0.55f;                           // IClock.Night 到这么多算天黑
        const float Narrow = 3.6f;                          // 只走不比这宽的路：大路上人多车多
        const float OffSpots = 8f, OffStands = 4f, OffBeacons = 16f;   // 离能互动的点、站着人的地方、信标多远
        const float Stretch = 26f;                          // 一趟巡逻走多长
        const int Boxes = 2;
        const float NightShare = 0.8f, EliteShare = 0.14f;
        const int EliteAfter = 2;                           // 睡过几觉以后才有「死循环」
        const string Did = "noise:";

        static readonly string[] foes = { "popup", "clickbait", "coldfact", "spam_ghost+spam_ghost", "repost", "captcha", "buffer" };

        sealed class Post
        {
            public string Key, Foe;
            public Vector3[] Route;
            public EnemyHabit Habit = EnemyHabit.Patrol;
            public MazeEnemy On;
        }

        OpenWorld world;
        MazeEnemies noise;
        readonly List<Post> posts = new List<Post>(), leaving = new List<Post>();
        readonly List<(Layout Layout, List<int> Nodes)> quiet = new List<(Layout, List<int>)>();
        int drawn = -1;
        float next = Every;

        public static void Watch(OpenWorld world)
        {
            if (world.Root.Find("StreetNoise") != null) return;
            var s = Parts.Node("StreetNoise", world.Root).gameObject.AddComponent<StreetNoise>();
            s.world = world;
            s.noise = MazeEnemies.On(world);
            s.noise.Beaten += s.OnBeaten;
            foreach (var l in world.Layouts)
                if (Places.District(l.Key) != null) s.quiet.Add((l, s.Quiet(l)));
        }

        void OnDestroy()
        {
            if (noise != null) noise.Beaten -= OnBeaten;
        }

        void OnBeaten(MazeEnemy enemy, IReadOnlyList<MazeEnemy> all, BattleOpening opening)
        {
            foreach (var e in all)
                if (posts.Find(p => p.On == e) is Post post) WorldSave.Mark(world.Save.did, Did + post.Key);
        }

        void Update()
        {
            if (world == null || world.Gone || !world.Exploring || (next -= Time.unscaledDeltaTime) > 0f) return;
            next = Every;
            var state = world.Game.State;
            var dark = world.Clock.Night > Dark;
            var now = ((world.Save.days * 13 + state.month) * 32 + state.day) * 2 + (dark ? 1 : 0);
            if (now != drawn) Draw(now, dark);

            var me = world.Hero.Position;
            bool Far(Vector3 at) => (at - me).sqrMagnitude > Unseen * Unseen;
            for (var i = leaving.Count - 1; i >= 0; i--)
            {
                var it = leaving[i].On;
                if (it.Alive && (it.Alerted || !Far(it.Position))) continue;
                noise.Remove(it);
                leaving.RemoveAt(i);
            }
            foreach (var p in posts)
            {
                if (p.On != null || !Far(p.Route[0]) || world.Save.did.Contains(Did + p.Key)) continue;
                var who = Encounters.Find(p.Foe);
                if (who == null) continue;
                var elite = who.Boss;
                p.On = noise.Add(new EnemyPlan
                {
                    Id = "street/" + p.Key, Kind = who.Lead, Level = who.Level, Def = who.Def, Habit = p.Habit, Route = p.Route,
                    Yaw = p.Route.Length > 1 ? 0f : Mathf.Repeat(p.Route[0].x * 37f + p.Route[0].z * 53f, 360f),
                    ChaseSpeed = elite ? 4.8f : 4.3f, Sight = elite ? 12f : 10f, Leash = elite ? 60f : 40f,
                });
            }
        }

        // 今天（今晚）摆哪几处。礼物盒一整天都在原地，天黑天亮只换别的。
        void Draw(int now, bool dark)
        {
            drawn = now;
            var had = new List<Post>(posts);
            posts.Clear();
            var dice = new System.Random(now / 2 * 7919 + 17);
            var open = quiet.FindAll(q => q.Nodes.Count > 0);
            for (var i = 0; i < Boxes && open.Count > 0; i++)
            {
                var pick = dice.Next(open.Count);
                var (l, nodes) = open[pick];
                open.RemoveAt(pick);
                var n = nodes[dice.Next(nodes.Count)];
                posts.Add(new Post { Key = $"{l.Key}/box", Foe = "phish_lure", Habit = EnemyHabit.Disguise, Route = new[] { MazeEnemies.Aside(l.Nodes[n], Along(l, n)) } });
            }
            if (dark)
            {
                dice = new System.Random(now * 7919 + 17);
                foreach (var (l, nodes) in quiet)
                {
                    // 骰子每个街区都掷一样多次：有一处没地方放，别处不会跟着变。
                    var (come, foe, from) = (dice.NextDouble() < NightShare, foes[dice.Next(foes.Length)], dice.Next(1 << 20));
                    if (!come || nodes.Count == 0) continue;
                    var n = nodes[from % nodes.Count];
                    if (posts.Exists(p => (p.Route[0] - l.Nodes[n]).sqrMagnitude < 15f * 15f)) continue;
                    posts.Add(new Post { Key = l.Key + "/night", Foe = foe, Route = Beat(l, nodes, n) });
                }
                if (world.Save.days >= EliteAfter && dice.NextDouble() < EliteShare && posts.FindLast(p => p.Habit == EnemyHabit.Patrol) is Post lone)
                    (lone.Key, lone.Foe) = (lone.Key + "/elite", "elite_loop");
            }
            foreach (var p in had)
            {
                if (p.On == null) continue;
                var same = p.On.Alive ? posts.Find(q => q.Key == p.Key && q.Route[0] == p.Route[0] && q.Foe == p.Foe) : null;
                if (same != null) same.On = p.On;
                else leaving.Add(p);
            }
        }

        // 一份布局里背静的路口：连着的全是窄路，离铺子、门、站着的人、信标都远。
        List<int> Quiet(Layout l)
        {
            var widest = new float[l.Nodes.Count];
            foreach (var (a, b, width) in l.Edges)
            {
                widest[a] = Mathf.Max(widest[a], width);
                widest[b] = Mathf.Max(widest[b], width);
            }
            var list = new List<int>();
            for (var i = 0; i < l.Nodes.Count; i++)
            {
                var at = l.Nodes[i];
                bool Near(Vector3 what, float by) => (what - at).sqrMagnitude < by * by;
                if (widest[i] <= 0f || widest[i] > Narrow || l.Spots.Exists(s => Near(s.Pos, s.Kind == "wifi" ? OffBeacons : OffSpots)) || l.Doors.Exists(d => Near(d.Pos, OffSpots))
                    || l.Spawns.Exists(s => Near(s.Pos, OffSpots)) || l.Stands.Exists(s => Near(s.Pos, OffStands)) || !WorldPlayer.Fits(at)) continue;
                list.Add(i);
            }
            return list;
        }

        static Vector3 Along(Layout l, int n)
        {
            foreach (var (a, b, _) in l.Edges) if (a == n || b == n) return l.Nodes[b] - l.Nodes[a];
            return Vector3.forward;
        }

        // 从 n 起沿着背静的路走一段，来回巡逻。
        static Vector3[] Beat(Layout l, List<int> nodes, int n)
        {
            var way = new List<int> { n };
            var length = 0f;
            while (length < Stretch)
            {
                var next = -1;
                var far = 0f;
                foreach (var (a, b, _) in l.Edges)
                {
                    var to = a == n ? b : b == n ? a : -1;
                    if (to < 0 || way.Contains(to) || !nodes.Contains(to)) continue;
                    var away = (l.Nodes[to] - l.Nodes[way[0]]).sqrMagnitude;
                    if (away <= far) continue;
                    (far, next) = (away, to);
                }
                if (next < 0) break;
                length += Vector3.Distance(l.Nodes[n], l.Nodes[next]);
                way.Add(n = next);
            }
            return way.ConvertAll(i => l.Nodes[i]).ToArray();
        }
    }

    // ---------------------------------------------------------------- 画在地上和头顶的

    // 视野：一把贴着地面的扇子，被墙挡住的地方收短，脚下断开的地方不画。形状十分之一秒算一次，中间跟着身子转。
    sealed class Fan : IDisposable
    {
        const int Spokes = 15;
        const float Every = 0.1f, Lift = 0.06f;
        static readonly float[] rings = { 0.07f, 0.28f, 0.52f, 0.76f, 1f };
        static readonly Color[] moods = { new Color(1f, 0.8f, 0.26f, 0.8f), new Color(1f, 0.52f, 0.12f, 0.95f), new Color(1f, 0.2f, 0.24f, 0.8f), new Color(0.56f, 0.72f, 1f, 0.7f) };
        const int Solid = 1 << OpenWorld.WorldLayer;

        static readonly int ColorId = Shader.PropertyToID("_Color"), LevelId = Shader.PropertyToID("_Level"), ClockId = Shader.PropertyToID("_Clock"), GlowId = Shader.PropertyToID("_Glow");
        static int[] triangles;

        readonly float half;
        readonly GameObject node;
        readonly MeshRenderer draw;
        readonly Mesh mesh;
        readonly Material look;
        readonly Vector3[] points = new Vector3[Spokes * rings.Length];
        readonly Vector2[] uvs = new Vector2[Spokes * rings.Length];
        readonly Color[] ends = new Color[Spokes * rings.Length];
        float bakedYaw, since = 9f, shown;
        Color colour = moods[0];

        public Fan(Transform parent, float half)
        {
            this.half = half;
            look = SeaArt.Plain("MazeLight");
            look.SetFloat("_Style", 0f);
            mesh = new Mesh { name = "Sight" };
            mesh.MarkDynamic();
            draw = Parts.Shape("Sight", parent, mesh, look);
            node = draw.gameObject;
            draw.enabled = false;
        }

        public void Show(bool on) { if (node != null) node.SetActive(on); }

        public void Step(float dt, bool on, Vector3 at, float yaw, float range, float suspicion, int mood)
        {
            shown = Mathf.MoveTowards(shown, on ? 1f : 0f, dt / 0.25f);
            if (draw.enabled != shown > 0f) draw.enabled = shown > 0f;
            if (shown <= 0f) return;
            if ((since += dt) >= Every) Bake(at, yaw, range);
            node.transform.SetPositionAndRotation(at, Quaternion.Euler(0f, yaw - bakedYaw, 0f));
            colour = Color.Lerp(colour, moods[mood], 1f - Mathf.Exp(-10f * dt));
            look.SetColor(ColorId, new Color(colour.r, colour.g, colour.b, colour.a * shown));
            look.SetFloat(LevelId, mood == 2 ? 0f : suspicion);
            look.SetFloat(ClockId, Mathf.Repeat(Time.unscaledTime, 1000f));
            look.SetFloat(GlowId, MazeShapes.Glow);
        }

        void Bake(Vector3 at, float yaw, float range)
        {
            since = 0f;
            bakedYaw = yaw;
            for (var s = 0; s < Spokes; s++)
            {
                var across = s * 2f / (Spokes - 1) - 1f;
                var dir = Quaternion.Euler(0f, yaw + half * across, 0f) * Vector3.forward;
                var end = Physics.Raycast(at + Vector3.up * 0.75f, dir, out var wall, range, Solid, QueryTriggerInteraction.Ignore) ? wall.distance / range : 1f;
                var y = at.y;
                for (var r = 0; r < rings.Length; r++)
                {
                    var i = s * rings.Length + r;
                    var out_ = Mathf.Min(rings[r], end);
                    var p = at + dir * (out_ * range);
                    if (Physics.Raycast(new Vector3(p.x, y + 0.75f, p.z), Vector3.down, out var ground, 1.7f, Solid, QueryTriggerInteraction.Ignore)) y = ground.point.y;
                    else if (r > 0) end = out_ = uvs[i - 1].y;
                    points[i] = dir * (out_ * range) + Vector3.up * (y - at.y + Lift);
                    uvs[i] = new Vector2(across, out_);
                }
                for (var r = 0; r < rings.Length; r++) ends[s * rings.Length + r] = new Color(end, 1f, 1f, 1f);
            }
            mesh.SetVertices(points);
            mesh.SetUVs(0, uvs);
            mesh.SetColors(ends);
            if (mesh.GetIndexCount(0) > 0) return;
            mesh.SetTriangles(triangles ??= Weave(), 0);
            mesh.bounds = new Bounds(Vector3.zero, new Vector3(range * 2.2f, 8f, range * 2.2f));
        }

        static int[] Weave()
        {
            var t = new List<int>();
            for (var s = 0; s < Spokes - 1; s++)
                for (var r = 0; r < rings.Length - 1; r++)
                {
                    int a = s * rings.Length + r, b = a + rings.Length;
                    t.AddRange(new[] { a, a + 1, b + 1, a, b + 1, b });
                }
            return t.ToArray();
        }

        public void Dispose()
        {
            if (node != null) UnityEngine.Object.Destroy(node);
            UnityEngine.Object.Destroy(mesh);
            UnityEngine.Object.Destroy(look);
        }
    }

    // 头顶的问号和感叹号：起疑时问号从黄涨到橙，认出来那一下换成感叹号。
    sealed class EnemyMark
    {
        const float Tall = 0.62f;
        static readonly Color faint = new Color(1f, 0.86f, 0.32f), sure = new Color(1f, 0.5f, 0.14f), alarm = new Color(1f, 0.24f, 0.22f);

        readonly Transform node, ask, cry;
        readonly Material look;
        int kind;
        float age = 9f, size;

        public EnemyMark(Transform parent)
        {
            look = SeaArt.Toon(faint, faint * 0.8f, new Color(1f, 1f, 1f, 0.35f), faint * 0.35f, 0.035f);
            node = Parts.Node("Mark", parent);
            ask = Parts.Shape("Ask", node, MazeShapes.Ask, look).transform;
            cry = Parts.Shape("Cry", node, MazeShapes.Cry, look).transform;
            node.gameObject.SetActive(false);
        }

        // 立刻跳出感叹号。
        public void Cry() { kind = 2; age = 0f; }

        public void Hide() { if (node != null) node.gameObject.SetActive(false); }

        // want：0 没有 1 问号 2 感叹号。
        public void Step(float dt, int want, float suspicion, Vector3 at, Transform lens)
        {
            age += dt;
            if (want != kind && (want != 0 || age > 0.5f))
            {
                if (want != 0) age = 0f;
                kind = want;
            }
            size = Mathf.MoveTowards(size, kind == 0 ? 0f : 1f, dt / (kind == 0 ? 0.14f : 0.1f));
            var on = size > 0f;
            if (node.gameObject.activeSelf != on) node.gameObject.SetActive(on);
            if (!on) return;
            if (kind != 0)
            {
                ask.gameObject.SetActive(kind == 1);
                cry.gameObject.SetActive(kind == 2);
            }
            var c = kind == 2 ? alarm : Color.Lerp(faint, sure, suspicion);
            look.SetColor("_Color", c);
            look.SetColor("_ShadeColor", Color.Lerp(c, new Color(0.35f, 0.1f, 0.3f), 0.3f));
            look.SetColor("_Emission", c * 0.4f);
            var pop = kind == 2 ? 1f + 0.75f * Mathf.Exp(-9f * age) * Mathf.Cos(age * 26f) : 0.78f + 0.34f * suspicion;
            var far = Vector3.Distance(at, lens.position);
            var tall = Tall * size * pop * Mathf.Clamp(far / 9f, 1f, 2.1f);
            node.position = at + Vector3.up * (kind == 2 ? 0.12f * Mathf.Exp(-6f * age) : 0.03f * Mathf.Sin(age * 5f));
            var way = at - lens.position;
            way.y *= 0.4f;
            node.rotation = Quaternion.LookRotation(way) * Quaternion.Euler(0f, 0f, kind == 1 ? 9f * Mathf.Sin(age * 4.2f) : 0f);
            node.localScale = Vector3.one * tall;
        }
    }

    // 迷宫里用代码造的几样形状，整局共用。
    static class MazeShapes
    {
        static Mesh ask, cry, disc, beam;

        // 高都是 1 左右，底在原点，正面朝 -z（对着镜头）。
        public static Mesh Ask => ask != null ? ask : ask = Glyph("Ask", 0.075f, 0.07f, Hook());
        public static Mesh Cry => cry != null ? cry : cry = Glyph("Cry", 0.055f, 0.115f, new[] { new Vector2(0f, 0.34f), new Vector2(0f, 0.62f), new Vector2(0f, 0.9f) });

        // 躺在地上的一米见方，圈和光斑用。
        public static Mesh Disc => disc != null ? disc : disc = Keep(SeaArt.Plane(1f));

        // 立着的光柱：半径 1、高 1，没有盖。uv.x 绕一圈，uv.y 从底到顶。
        public static Mesh Beam
        {
            get
            {
                if (beam != null) return beam;
                const int Sides = 28;
                var v = new List<Vector3>();
                var n = new List<Vector3>();
                var uv = new List<Vector2>();
                var c = new List<Color>();
                var t = new List<int>();
                for (var i = 0; i <= Sides; i++)
                {
                    var a = i * 2f * Mathf.PI / Sides;
                    var d = new Vector3(Mathf.Cos(a), 0f, Mathf.Sin(a));
                    for (var j = 0; j < 2; j++)
                    {
                        v.Add(d * (j == 0 ? 1f : 0.82f) + Vector3.up * j);
                        n.Add(d);
                        uv.Add(new Vector2(i / (float)Sides, j));
                        c.Add(Color.white);
                    }
                    if (i < Sides) t.AddRange(new[] { i * 2, i * 2 + 1, i * 2 + 3, i * 2, i * 2 + 3, i * 2 + 2 });
                }
                return beam = Keep(Make("Beam", v, n, uv, c, t));
            }
        }

        // 盖一层颜色还是往上加亮：白天和云上的白地要盖，夜里的潜空间加亮才像光。
        public static float Glow { get; private set; } = 0.5f;

        public static void Expose(OpenWorld world) =>
            Glow = world.Place.Kind == PlaceKind.Maze ? (world.Place.Id == "maze_cloud" ? 0.1f : 0.55f) : Mathf.Lerp(0.12f, 0.5f, world.Clock.Night);

        public static Material Light(float style, Color color)
        {
            var m = SeaArt.Plain("MazeLight");
            m.SetFloat("_Style", style);
            m.SetFloat("_Glow", Glow);
            m.SetColor("_Color", color);
            return m;
        }

        static Vector2[] Hook()
        {
            var path = new List<Vector2> { new Vector2(0f, 0.34f), new Vector2(0f, 0.43f), new Vector2(0.05f, 0.5f) };
            for (var a = -48f; a <= 172f; a += 20f) path.Add(new Vector2(0f, 0.7f) + 0.2f * new Vector2(Mathf.Cos(a * Mathf.Deg2Rad), Mathf.Sin(a * Mathf.Deg2Rad)));
            return path.ToArray();
        }

        // 一笔粗线加底下的一个圆点。粗细从 foot 到 head。
        static Mesh Glyph(string name, float foot, float head, Vector2[] path)
        {
            const int Around = 12, Cap = 3;
            var v = new List<Vector3>();
            var n = new List<Vector3>();
            var uv = new List<Vector2>();
            var c = new List<Color>();
            var t = new List<int>();
            var linked = false;
            void Ring(Vector2 at, Vector2 along, float radius, float tip)
            {
                var side = new Vector3(-along.y, along.x, 0f);
                for (var j = 0; j < Around; j++)
                {
                    var a = j * 2f * Mathf.PI / Around;
                    var d = side * Mathf.Cos(a) + Vector3.forward * Mathf.Sin(a);
                    v.Add((Vector3)at + d * radius);
                    n.Add((d * Mathf.Cos(tip) + (Vector3)along * Mathf.Sin(tip)).normalized);
                    uv.Add(Vector2.zero);
                    c.Add(Color.white);
                }
                var here = v.Count - Around;
                if (!linked)
                {
                    linked = true;
                    return;
                }
                for (var j = 0; j < Around; j++)
                {
                    int k = here + j, l = here + (j + 1) % Around;
                    t.AddRange(new[] { k - Around, l, k, k - Around, l - Around, l });
                }
            }
            for (var i = 0; i < path.Length; i++)
            {
                var along = (path[Mathf.Min(i + 1, path.Length - 1)] - path[Mathf.Max(i - 1, 0)]).normalized;
                var radius = Mathf.Lerp(foot, head, i / (path.Length - 1f));
                if (i == 0) for (var k = Cap; k > 0; k--) Ring(path[i] - along * (radius * Mathf.Sin(k * Mathf.PI / 2f / Cap)), along, radius * Mathf.Cos(k * Mathf.PI / 2f / Cap), -k * Mathf.PI / 2f / Cap);
                Ring(path[i], along, radius, 0f);
                if (i == path.Length - 1) for (var k = 1; k <= Cap; k++) Ring(path[i] + along * (radius * Mathf.Sin(k * Mathf.PI / 2f / Cap)), along, radius * Mathf.Cos(k * Mathf.PI / 2f / Cap), k * Mathf.PI / 2f / Cap);
            }
            linked = false;
            for (var k = 0; k <= 8; k++)
            {
                var a = (k / 8f - 0.5f) * Mathf.PI;
                Ring(new Vector2(0f, 0.105f + 0.095f * Mathf.Sin(a)), Vector2.up, 0.095f * Mathf.Cos(a), a);
            }
            return Keep(Make(name, v, n, uv, c, t));
        }

        static Mesh Make(string name, List<Vector3> v, List<Vector3> n, List<Vector2> uv, List<Color> c, List<int> t)
        {
            var m = new Mesh { name = name };
            m.SetVertices(v);
            m.SetNormals(n);
            m.SetUVs(0, uv);
            m.SetColors(c);
            m.SetTriangles(t, 0);
            m.RecalculateBounds();
            return m;
        }

        static Mesh Keep(Mesh m)
        {
            m.hideFlags = HideFlags.DontUnloadUnusedAsset;
            return m;
        }
    }
}
