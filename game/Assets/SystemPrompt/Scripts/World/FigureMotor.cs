using System;
using UnityEngine;

namespace SystemPrompt.World
{
    // 让一副骨头动起来：站、坐、靠、走、跑、跳，一次性动作叠在上面，脚踩在地上不滑，头转过去看人。
    // 每帧：查表得出姿势 -> 换姿势时把差额慢慢抹掉 -> 身子前倾侧倾、转头 -> 落脚（量地面、锁住踩实的脚、解腿）-> 写回骨头。
    // 主角和路人共用；路人离得远时 level 大，省掉后面几步。
    sealed class FigureMotor
    {
        public const int Solid = 1 << 8;                         // 世界的静态碰撞（OpenWorld.WorldLayer）
        const float Idle = 0.1f;                                 // 米/秒，慢过这个算站着
        const float SeatGap = 0.098f;                            // 坐着时胯的关节离坐面多高（1.62 米的身材）
        const float SeatHigh = 0.43f;                            // 量不到坐面时当它这么高
        const float CalfBack = 0.225f;                           // 坐着时小腿肚在坐面中心前面多远，坐面再往前就碰上了
        const float DeskRise = 0.28f, DeskNear = 0.25f;          // 桌前那几段动作里桌面比坐面高多少、桌沿在身前多远
        const float LieEase = 0.45f;                             // 躺下、起来混多久，秒
        const float FeetHome = 0.7f;                             // 坐下以后多久里两脚一步一步挪到坐着该在的地方，秒
        const float Reach = 0.9985f;                             // 腿最多伸到多直

        // 踩着、抬着、原地挪步的一只脚。位置说的是脚印：脚放平时前脚掌那个关节在哪，世界坐标。
        struct Foot
        {
            public bool Down;
            public Vector3 At;                                   // 踩在哪
            public float Yaw;
            public Vector3 Loose;                                // 离动作里该在的位置还差多少
            public float LooseYaw;
            public float Fall;                                   // 落地那一刻还差多高，马上放下去
            public float Step, StepTime;                         // 原地挪一步：0–1，-1 没在挪
            public Vector3 From;
            public float FromYaw;
            public float Ground, Found;                          // 脚下的地有多高；上回量到的是多高，抬着的脚慢慢放到那里
            public float Level;                                  // 量的时候身子站在多高
            public Vector3 Normal;
            public Vector3 Probed;                               // 上回量地面是在哪
            public float Since;
            public bool Known;
            public Transform Under;                              // 踩在什么上面，它动了脚就跟着动
            public Vector3 Spot, Was;                            // 踩的那一点：在它身上哪、上回在世界里哪
        }

        public readonly PersonModel Model;
        public readonly Transform Root;
        public float Scale = 1f;

        // 这一帧的结果，Root 的坐标，米。
        public readonly Quaternion[] Turns = new Quaternion[Bone.All];
        public readonly Vector3[] At = new Vector3[Bone.All];

        public PoseDef Pose { get; private set; } = Motions.Standing;
        public ActDef Acting { get; private set; }
        public float ActWeight { get; private set; }
        public bool Moving { get; private set; }
        public bool Airborne { get; private set; }
        public bool Fresh => fresh;                              // 刚放到那里，还没动过
        public Vector3 Velocity { get; private set; }            // Root 实际怎么动，世界坐标
        public bool Seated => Pose.Seat || Pose.Lie;             // 坐着或者躺着，身子有东西托着
        public float SeatTop => Pose.Lie ? rootAt.y : seatAt;    // 坐面、床面在世界里多高，坐着躺着时才有
        public float OnDesk => onDesk;                           // 坐到桌前几成，0–1；领带照它搭上桌面
        public Vector3 DeskAt => deskAt;                         // 桌沿正中在世界里哪
        public float Floor => Pose.Lie ? rootAt.y : rootAt.y + floor;      // 脚下的地、躺着的床面在世界里多高
        public float Cycle => phase;                             // 一圈两步走到哪了，0–1；尾巴跟着它摆
        public float Pace => shown;                              // 走多快，米/秒
        public float Draped => draped;                           // 布照躺着的样子垂几成
        // 这件东西现在该不该露出来：先看占着这只手的动作，再看姿势；走开、正在坐下的时候收着。挂在身上的不碍着手，姿势、动作里有就露着。
        public bool Shows(HandProp prop)
        {
            if (prop.Laid)
            {
                if (!Tabled) return false;
                // 动作自己也带着桌上的东西：这一会儿桌上有什么归它说。
                if (ActWeight > 0.35f && Array.Exists(Doing, onTable)) return Array.IndexOf(Doing, prop) >= 0 && actTime >= prop.Since && actTime < prop.Until;
                return Array.IndexOf(laid, prop) >= 0 && (prop.Always || (laid == Pose.Held || laid == Carried) && Due(prop)) && !Taken(prop.Id);
            }
            if (ActWeight > 0.35f && (prop.Worn ? Acting != null : Busy(prop.Side)))
            {
                if (Array.IndexOf(Doing, prop) >= 0) return actTime >= prop.Since && actTime < prop.Until;
                if (!prop.Worn) return false;
            }
            return settle == null && (!Moving || Pose.Walks) && Array.IndexOf(Pose.Held, prop) >= 0 && Due(prop) || Array.IndexOf(Carried, prop) >= 0 && Due(prop);
        }

        // 这一件正拿在手里：桌上那份就是它，不能还在。
        bool Taken(string id)
        {
            bool In(HandProp[] held)
            {
                foreach (var h in held) if (!h.Laid && h.Id == id && Shows(h)) return true;
                return false;
            }
            return In(Pose.Held) || In(Carried) || In(Doing);
        }

        // 一圈里只露一阵的（夹起来的那口饭）：时间说的是姿势自己那段，歇着、说着话的时候没有。
        bool Due(HandProp prop) => prop.Always || !resting && !saying && clipTime >= prop.Since && clipTime < prop.Until;

        // 面前的桌面、台面，世界里：位置是动作里两脚中间那一点，高低是桌面的。摆上去就不动了，人转身、换姿势都不跟着，走开才没有。
        public bool Tabled { get; private set; }
        public Vector3 TableAt { get; private set; }
        public Quaternion TableTurn { get; private set; }
        Vector3 tableBy;                                         // 摆的时候人在哪
        HandProp[] laid = HandProp.None;                         // 桌上那几件是哪个姿势带来的
        static readonly Predicate<HandProp> onTable = h => h.Laid;

        // 正在放的动作放到第几秒，照它自己的快慢算。
        public float ActTime => Acting == null ? 0f : actTime;

        // 正在做的动作手里拿着的。
        public HandProp[] Doing => Motions.HeldIn(Acting, act?.Name);

        // 自己那一套站姿、走姿里一直拿着的（抱着书走路的人）。端着姿势走的（握着武器跑）拿姿势那一段的；手有别的姿势用着、在半空里就不拿。
        public HandProp[] Carried
        {
            get
            {
                if (settle != null || air) return HandProp.None;
                if (!Moving) return Motions.HeldIn(clip?.Name);
                var own = Pose.Walks ? Motions.HeldIn(clip?.Name) : HandProp.None;
                return own.Length > 0 || Pose.Walks && Pose.Arm < 0 ? own : Motions.HeldIn(Pacing?.Clip.Name);
            }
        }

        // 动作吩咐过几次（换姿势、放动作），脸靠它分先后。
        public int Asked { get; private set; }
        int posed, played;                                       // 现在的姿势、动作是第几次吩咐

        // 现在这段动作脸上带着什么表情、是第几次吩咐的，没有是 null。
        public (string Name, int Since) Mood
        {
            get
            {
                if (Acting != null && !actCut && (Motions.FaceIn(act.Name, actTime) ?? Motions.FaceIn(Acting.Clip, actTime)) is string face) return (face, played);
                if (settle != null || clip == null) return (null, posed);
                if (!Moving || Pose.Walks) return (Motions.FaceIn(clip.Name, clipTime), posed);
                return (Pacing is { } gait ? Motions.FaceIn(gait.Clip.Name, Mathf.Repeat(phase + gait.Mid, 1f) * gait.Clip.Length) : null, posed);
            }
        }

        // 现在主要走的是哪种步子。
        Gait Pacing => Model.Clips.Walk(runs < 0.5f ? Motions.Walk : sprints < 0.5f ? Motions.Run : Motions.Sprint);
        public Vector3? Look;
        public float Nods;                                       // 说话时脑袋跟着点，0–1
        public float SeatHeight;                                 // 坐面离 Root 多高；0 自己量
        public Action<Vector3, float> Footfall;
        public Vector2 EyeTurn { get; private set; }             // 眼珠再转多少度（右、上），脸那边用

        readonly Transform[] bones;
        readonly FigureArmpits armpits;
        readonly Quaternion[] pose = new Quaternion[Bone.All], last = new Quaternion[Bone.All], offset = new Quaternion[Bone.All], written = new Quaternion[Bone.All];
        static readonly Quaternion[] other = new Quaternion[Bone.All];
        readonly Foot[] feet = new Foot[2];
        readonly System.Random random;

        // 过渡
        Vector3 hips, lastHips, offsetHips;                      // last：上一帧的世界位置
        Quaternion lastTurn;
        float easeTime, easeLength;
        bool switched, fresh = true;

        // 站着的
        Clip clip;
        float clipTime, clipRate = 1f, swap;
        bool resting;
        // 坐下、起身
        Clip settle;
        float settleTime, settleFrom;                            // settleFrom：开始时胯在多高
        float seatAt, floorAt;                                   // 坐面、脚下的地，世界里多高
        float seat, floor;                                       // 离 Root 多高；floor 站着时是 0
        bool hanging;                                            // 坐得高，脚够不着地
        bool arrived;                                            // 到了座位上，四周量过了
        float seated;                                            // 坐下多久了
        float rested = FeetHome;                                 // 坐稳多久了
        float perch, perchTo;                                    // 坐面太深，人往前坐多少
        // 面前的桌子：桌沿正中在世界里哪，换成 Root 坐标的高低和远近；onDesk 是手搭上去几成
        bool desk;
        Vector3 deskAt;
        float deskTop, deskEdge, onDesk, bow;                    // bow：桌子远，身子再往前压多少度
        Clip deskClip;
        float deskTime;
        readonly Vector3[] palms = new Vector3[2];               // 坐着、在台面上干活时手腕搁在哪，转头和别的动作不带着它走
        readonly Vector3[] cling = new Vector3[2];               // 贴着脸的手跟着头多转的那份挪了多少
        readonly Vector3[] under = new Vector3[2], slack = new Vector3[2];   // 底下那段姿势里手腕在哪；换了段姿势还没追上的那点
        readonly float[] raised = { 1f, 1f };                    // 动作要用的手离开台面几成
        bool marked, loose;
        bool saying;
        float quiet;
        readonly bool stiff;                                     // 晃动、倾身、转头都不加
        float draped;                                            // 布看的是胯歪了多少，不等人躺稳
        float lying;                                             // 躺下去几成；躺着脚不找地，起来时慢慢交还给落脚那一套
        float wall;                                              // 靠墙时往后挪多少
        // 站着干活的台面：世界里多高、沿在身前多远；onBar 是手挪过去几成
        bool bar;
        float barTop, barEdge, onBar;
        // 走着的
        float phase, runs, sprints, shown;
        // 动作
        Clip act;
        float actTime;
        bool actCut, lent;                                       // lent：右手里拿着要递出去的、刚捡起来的
        bool again;                                              // 接着上一个动作放的：差额已经在 Smooth 里过渡，再淡入一遍，同一段姿势就叠了两回
        readonly bool[] keeps = new bool[2];                     // 这只手里的东西不放下，这段动作不归它做
        // 身子
        Vector3 rootAt, drift;
        bool shifted;                                            // 这一帧 Root 挪过地方
        Quaternion rootTurn;
        float yawWas, spin;
        float pitch, roll, pitchPace, rollPace;
        float dip, dipPace, sink, strain;
        float stood;                                             // 上一帧身子站在多高
        float sway, swayTo, swayIn;
        float lookYaw, lookPitch, lookHold, aheadYaw, aheadPitch, nodTime;
        // 腾空
        bool air, told, wasTold;
        float rise, airTime, leap;                               // leap：跑着跳起来时两腿停在一圈里的哪一刻

        public FigureMotor(PersonModel model, Transform root, Transform[] bones, int seed)
        {
            Model = model;
            stiff = Motions.Stiff(model.Data.look);
            Root = root;
            this.bones = bones;
            armpits = new FigureArmpits(model, root, bones);
            random = new System.Random(seed);
            late = Chance() * 8f;
            feet[0].Step = feet[1].Step = -1f;
            for (var b = 0; b < Bone.All; b++) written[b] = new Quaternion(2f, 0f, 0f, 0f);
            Start(Motions.Standing);
        }

        float Chance() => (float)random.NextDouble();
        float Tall => Scale * Model.Size;                        // 比 1.62 米的身材高多少倍

        // ---------------------------------------------------------------- 吩咐

        public void SetPose(PoseDef def)
        {
            if (def == Pose) return;
            var was = Pose;
            Pose = def;
            posed = ++Asked;
            if (def.Lie || was.Lie)
            {
                // 坐下起身那两段是在椅子跟前演的，上下床、床上坐起来都直接混过去。
                settle = null;
                desk = arrived = false;
                perchTo = seated = 0f;
                Ease(LieEase);
            }
            else if (def.Seat != was.Seat)
            {
                // 刚瞬移过来的不演坐下的过程，直接摆好（Track 里）。
                settle = fresh ? null : Model.Clips.Get(def.Seat ? Motions.SitDown : Motions.StandUp);
                settleTime = 0f;
                settleFrom = lastHips.y;
                if (desk) (deskClip, deskTime) = (clip, clipTime);
                if (was.Seat && arrived) (seatAt, floorAt) = (Root.position.y + seat, Root.position.y + floor);
                desk = arrived = false;
                perchTo = seated = 0f;
                if (def.Seat) FindSeat(0f);
            }
            else if (!Moving)
            {
                Ease(def.Free || was.Free ? 0.45f : 0.35f);
                rested = 0f;                                     // 坐着换个坐法，脚也是抬起来挪
            }
            wall = def.Wall > 0f ? FindWall(def.Wall) : 0f;
            FindBar();
            Start(def);
            if (settle != null) Ease(0.25f);
        }

        void Start(PoseDef def)
        {
            resting = false;
            saying &= def.Say != null;
            clip = Pick();
            // 当着人的面换的从头放，头上那一刻就是这个姿势的样子；快慢差一点，站成一排的不会同起同落。
            clipTime = 0f;
            clipRate = stiff ? 1f : 0.92f + Chance() * 0.16f;
            swap = 2.5f + Chance() * 4f;
        }

        Clip Pick()
        {
            var name = saying ? Pose.Say : resting ? Pose.Rest : Pose.Clip;
            return Model.Clips.Get(desk ? Motions.AtDesk(name) : name);
        }

        // 念着台词就比划起来，停了半秒才放下，句子和句子之间不来回换。
        void Speak(float dt)
        {
            quiet = Nods > 0.5f ? 0f : quiet + dt;
            var say = Pose.Say != null && !Moving && settle == null && (saying ? quiet < 0.5f : Nods > 0.5f);
            if (say == saying) return;
            saying = say;
            resting = !say && Pose.Rest != null;
            clip = Pick();
            if (clip == null) return;
            clipTime = say ? Cue() : 0f;
            if (!Moving) Ease(say ? 0.35f : 0.5f);
        }

        // 说话那几段从哪开口：两手都收着的时刻挑一个。
        float Cue() => clip == null ? 0f : clip.Length * Motions.Cues[random.Next(Motions.Cues.Length)];

        // 返回放多久，秒；没有返回 0。holding：右手里拿着一件要递出去、刚捡起来的东西（FigureHands.Lend）。
        public float Play(ActDef def, bool holding = false)
        {
            if (def == null) return 0f;
            var next = Model.Clips.Get(def.Clip);
            if (next == null) return 0f;
            again = Acting != null && ActWeight > 0.2f;
            if (again) Ease(0.2f);
            Acting = def;
            act = next;
            actTime = 0f;
            played = ++Asked;
            actCut = false;
            stayAt = float.MaxValue;
            lent = holding;
            if (def.Counter && !bar) FindBar();
            if (!again) raised[0] = raised[1] = Over ? 0f : 1f;
            return next.Length / def.Rate;
        }

        public void Cut() => actCut = true;

        float stayAt = float.MaxValue;                           // 动作放到第几秒停住等着，MaxValue 是不停

        // 正在做的动作放到第 at 秒就停住（不给是停在最后一帧），到下一个动作、Cut 或 Resume 为止。
        public void Stay(float at) { if (Acting != null) stayAt = Mathf.Min(at, act.Length - 0.001f); }

        // 接着放；还没放到 from 秒的直接跳过去（快门比动作早到）。
        public void Resume(float from)
        {
            stayAt = float.MaxValue;
            if (Acting == null || actTime >= from) return;
            Ease(0.1f);
            actTime = from;
        }

        // 换了个人来用这副身子：上一个人没做完的动作不接着做。
        public void Clear()
        {
            Acting = null;
            act = null;
            ActWeight = 0f;
            Umbrella = false;
            aloft[0] = aloft[1] = 0f;
            shading = 1;
        }

        public void Rise(float speed)
        {
            told = true;
            rise = speed;
        }

        // 跳起：rise 没人报时照 Root 的实际速度。
        public float Leap()
        {
            rise = 5f;
            Launch(0.1f);
            return Model.Clips.Get(Motions.Jump)?.Length ?? 0f;
        }

        // 落地那一下：膝盖吃住力，身子往下一沉。speed 是往下掉的速度。
        public float Thud(float speed)
        {
            speed = Mathf.Clamp(speed, 0f, 9f);
            dipPace -= speed * 0.48f;
            pitchPace += speed * 13f;
            return 0.4f;
        }

        // 瞬移过来：不过渡，脚直接摆在脚下。
        public void Snap()
        {
            fresh = true;
            settle = null;
        }

        void Ease(float seconds)
        {
            easeLength = switched ? Mathf.Max(easeLength, seconds) : seconds;
            switched = true;
        }

        // ---------------------------------------------------------------- 每帧

        // bonesWanted：22 只算身子，52 连手指。feetToo：落脚、转头、倾身这些近看才有的。
        public void Step(float dt, float speed, int bonesWanted, bool near)
        {
            var at = Root.position;
            var turn = Root.rotation;
            Track(dt, at, turn, speed);
            Walk(dt, speed);
            Speak(dt);
            Compose(dt, bonesWanted);
            SetTable();
            Smooth(dt, bonesWanted);
            if (near)
            {
                if (!stiff) Balance(dt);
                Place(Bone.Hips, Bone.Head);
                var rests = Pose.Seat || onDesk > 0f;
                if (rests || onBar > 0f) Mark();
                else marked = false;
                if (onDesk > 0f) Slump();
                if (!stiff) Gaze(dt);
                Place(Bone.LeftShoulder, Bone.RightHand);
                if (Aloft > 0f) Upright();
                if (rests) Lay();
                else if (onBar > 0f) Serve();
                Place(Bone.LeftThigh, Bone.RightToes);
                Ground(dt);
            }
            else if (Aloft > 0f)
            {
                Place(Bone.Hips, Bone.RightHand);
                Upright();
            }
            Write(bonesWanted);
            fresh = false;
        }

        void Track(float dt, Vector3 at, Quaternion turn, float speed)
        {
            var yaw = Yaw(turn);
            shifted = !fresh && (at - rootAt).sqrMagnitude > 1e-8f;
            if (!fresh && dt > 0f)
            {
                var way = at - rootAt;
                // 一帧挪出这么远不是走过来的，也不是掉下来的。
                if (way.sqrMagnitude > 4f && way.magnitude > speed * dt * 4f + 1f || Mathf.Abs(way.y) > 0.8f + 12f * dt) fresh = true;
                else
                {
                    Velocity = way / dt;
                    var k = 1f - Mathf.Exp(-dt / 0.06f);
                    spin = Mathf.Lerp(spin, Mathf.DeltaAngle(yawWas, yaw) / dt, k);
                }
            }
            if (fresh)
            {
                Velocity = drift = Vector3.zero;
                spin = pitch = roll = pitchPace = rollPace = dip = dipPace = sink = strain = 0f;
                easeLength = easeTime = 0f;
                switched = false;
                settle = null;
                shown = speed;
                air = false;
                lookHold = 0f;
                desk = arrived = marked = false;
                perchTo = seated = 0f;
                wall = Pose.Wall > 0f ? FindWall(Pose.Wall) : 0f;        // 摆姿势时人可能还没挪到位，瞬移完在这里重新量背后的墙、面前的台面
                FindBar();
                for (var f = 0; f < 2; f++) { feet[f] = default; feet[f].Step = -1f; }
            }
            rootAt = at;
            rootTurn = turn;
            yawWas = yaw;
            rested = fresh ? FeetHome : settle != null ? 0f : rested + dt;
            // 坐稳以后按离 Root 多高记着：骑在车上的，车上下坡时跟着走。
            if (Pose.Seat && (fresh || settle != null || !arrived)) FindSeat(dt);
            else if (!Pose.Seat) (seat, floor, hanging) = (seatAt - at.y, settle != null ? Mathf.Min(0f, floorAt - at.y) : 0f, false);
            perch = fresh ? perchTo : Mathf.MoveTowards(perch, perchTo, dt * (settle != null ? 1.6f : 0.6f));
            // 被打倒、摔下去的动作里胯已经横过来了，也算躺着：裙子、头发照躺着的样子垂，脚就在动作里的地方。
            var flat = Pose.Lie || !fresh && Acting != null && Whole && (Facing(Bone.Hips) * Vector3.up).y < 0.35f;
            lying = fresh ? flat ? 1f : 0f : Mathf.MoveTowards(lying, flat ? 1f : 0f, dt / LieEase);
            draped = fresh || Acting == null || !Whole ? lying : Mathf.Max(lying, ActWeight * Mathf.InverseLerp(0.85f, 0.5f, (Facing(Bone.Hips) * Vector3.up).y));
            onDesk = fresh ? desk ? 1f : 0f : Moving ? 0f : Mathf.MoveTowards(onDesk, desk ? 1f : 0f, dt / (desk ? 0.35f : 0.5f));
            onBar = fresh ? bar ? 1f : 0f : Mathf.MoveTowards(onBar, bar && !Moving ? 1f : 0f, dt / 0.35f);
            if (onDesk > 0f)
            {
                var edge = Turn.Back(turn) * (deskAt - at);
                (deskTop, deskEdge) = (edge.y, edge.z);
            }
            // 一开场就摆着的一排人不同起同落。
            if (fresh && clip != null) clipTime = Chance() * clip.Length;
        }

        // 该走还是该站，走到哪一步了。
        void Walk(float dt, float speed)
        {
            var v = speed / Scale;
            var was = Moving;
            Moving = !Seated && settle == null && (was ? v > Idle * 0.6f : v > Idle);
            shown = fresh ? v : Mathf.Lerp(shown, v, 1f - Mathf.Exp(-dt / 0.05f));
            Fly(dt);
            if (Moving && !was)
            {
                // 从站着迈步：落后的那只脚先走，另一只这时正踩在身子底下。
                var lead = feet[0].Down && feet[1].Down && Vector3.Dot(feet[0].At - feet[1].At, rootTurn * Vector3.forward) < 0f ? 1 : 0;
                phase = lead == 0 ? 0f : 0.5f;
                runs = v > 2.4f ? 1f : 0f;
                Ease(0.2f);
            }
            else if (!Moving && was) Ease(0.3f);
            if (!Moving) return;
            var step = 7f * dt;
            runs = Mathf.MoveTowards(runs, Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(2.0f, 2.9f, shown)), step);
            sprints = Mathf.MoveTowards(sprints, Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(4.9f, 6.3f, shown)), step);
            var clips = Model.Clips;
            float stride = 0f, sum = 0f;
            void Count(string name, float weight, float least)
            {
                if (weight <= 0.001f) return;
                var gait = clips.Walk(name);
                if (gait == null) return;
                stride += gait.Stride(Amount(gait, least)) * weight;
                sum += weight;
            }
            Count(Motions.Walk, 1f - runs, 0.5f);
            Count(Motions.Run, runs * (1f - sprints), 0.62f);
            Count(Motions.Sprint, runs * sprints, 0.7f);
            if (sum <= 0f) return;
            // 走多远迈多少：以 Root 实际挪的为准，和报的速度差太多（撞墙、被平台带着）时听报的。
            var way = Velocity;
            way.y = 0f;
            var real = way.magnitude / Scale;
            var gone = Mathf.Abs(real - v) < Mathf.Max(0.35f, v * 0.4f) ? real : v;
            phase = Mathf.Repeat(phase + gone * dt * sum / stride, 1f);
        }

        // 慢了步子收小、步频也慢，两头各担一半。
        float Amount(Gait gait, float least) => Mathf.Clamp(Mathf.Sqrt(shown / gait.Pace), least, 1.1f);

        // ---------------------------------------------------------------- 姿势

        void Compose(float dt, int n)
        {
            if (air) Hover(n);
            else if (Moving) Stride(dt, n);
            else Rest(dt, n);
            // 撑伞的姿势里伞换到了左手：右手照左手原来的样子放。
            if (Pose == Motions.Umbrella && !Moving && aloft[0] > 0f)
                for (var b = Bone.RightShoulder; b < n; b++)
                    if (Side(b) == 1) pose[b] = Turn.Mix(pose[b], Across(pose, b), Mathf.SmoothStep(0f, 1f, aloft[0]));
            Act(dt, n);
            Shade(dt, n);
        }

        void Rest(float dt, int n)
        {
            if (settle != null)
            {
                settleTime += dt / settle.Length;
                if (!Pose.Seat && settleTime > 0.55f && shown > Idle) settleTime = 1f;     // 没站直就要走了
                settle.Read(settleTime, pose, out hips, n);
                // 胯照动作里的快慢升降，两头换成真的高度；前后由拿着它的人挪 Root。
                float from = settle.First.y, to = settle.Last.y;
                var t = (hips.y - from) / (to - from);
                hips *= Scale;
                hips.y = Mathf.LerpUnclamped(settleFrom, Pose.Seat ? seatAt + SeatGap * Tall : rootAt.y + floor + to * Scale, t) - rootAt.y;
                hips.z += perch;
                // 坐下时手直接落到桌上，起身时撑着桌子起来。
                if (desk) (deskClip, deskTime) = (clip, clipTime);
                if (onDesk > 0f && deskClip != null)
                {
                    deskClip.Read(deskTime / deskClip.Length, other, out _, n);
                    var on = Mathf.SmoothStep(0f, 1f, onDesk);
                    for (var b = Bone.Spine; b < n; b++)
                    {
                        var w = Upper(b) * on;
                        if (w > 0f) pose[b] = Turn.Mix(pose[b], other[b], w);
                    }
                }
                if (settleTime < 1f) return;
                settle = null;
                Ease(0.25f);
            }
            Advance(dt);
            if (clip == null) { Array.Copy(Model.Rest, pose, n); hips = Model.RestAt[0] * Scale; return; }
            clip.Read(clipTime / clip.Length, pose, out hips, n);
            hips *= Scale;
            if (Pose.Seat) hips = OnSeat(clip, hips);
            else hips.z += perch - wall;
        }

        // 坐着的动作里胯在哪，搬到真的坐面上：头一帧是坐稳的样子。
        Vector3 OnSeat(Clip from, Vector3 at) => new Vector3(at.x, at.y + seat + SeatGap * Tall - from.First.y * Scale, at.z + perch);

        void Advance(float dt)
        {
            if (clip == null) return;
            if (Pose.Beat && !resting && !saying)
            {
                clipTime = Mathf.Repeat(Time.time, clip.Length);
                return;
            }
            var was = clipTime;
            clipTime += dt * clipRate;
            var end = clipTime >= clip.Length;
            if (end) clipTime = Mathf.Repeat(clipTime, clip.Length);
            if (Pose.Rest == null || saying) return;
            swap -= dt;
            if (swap > 0f) return;
            // 歇着随时能动手；手上正做着的做完这一圈再歇，说着话的等到两手收回来。
            var talks = Pose.Clip == Pose.Say;
            if (!resting && !end && !(talks && Array.Exists(Motions.Cues, c => c > 0f && was < c * clip.Length && clipTime >= c * clip.Length))) return;
            resting = !resting;
            swap = (resting ? 2f : 2.5f) + Chance() * 4f;
            clip = Pick();
            clipTime = !resting && talks ? Cue() : 0f;
            Ease(0.4f);
        }

        void Stride(float dt, int n)
        {
            var clips = Model.Clips;
            var got = 0f;
            void Take(string name, float weight, float least)
            {
                if (weight <= 0.001f) return;
                var gait = clips.Walk(name);
                if (gait == null) return;
                if (got <= 0f)
                {
                    gait.Read(phase, Amount(gait, least), pose, out hips, n);
                    got = weight;
                    return;
                }
                gait.Read(phase, Amount(gait, least), other, out var at, n);
                got += weight;
                var t = weight / got;
                hips = Vector3.LerpUnclamped(hips, at, t);
                for (var b = 0; b < n; b++) pose[b] = Turn.Mix(pose[b], other[b], t);
            }
            Take(Motions.Walk, 1f - runs, 0.5f);
            Take(Motions.Run, runs * (1f - sprints), 0.62f);
            Take(Motions.Sprint, runs * sprints, 0.7f);
            if (got <= 0f) { Rest(dt, n); return; }
            hips *= Scale;
            if (!Pose.Walks || clip == null || Pose == Motions.Umbrella) return;      // 举伞的胳膊归 Shade
            Advance(dt);
            clip.Read(clipTime / clip.Length, other, out _, n);
            for (var b = Bone.Spine; b < n; b++)
            {
                var w = Pose.Arm < 0 ? Upper(b) : Side(b) == Pose.Arm ? 1f : 0f;
                if (w > 0f) pose[b] = Turn.Mix(pose[b], other[b], w);
            }
        }

        // 只动上半身的动作在每根骨头上占多少。
        static float Upper(int b) => b >= Bone.LeftFingers || b >= Bone.LeftShoulder && b <= Bone.RightHand ? 1f
            : b == Bone.Spine ? 0.4f : b == Bone.Chest ? 0.7f : b >= Bone.Upper && b <= Bone.Head ? 1f : 0f;

        void Act(float dt, int n)
        {
            if (Acting == null) { ActWeight = 0f; loose = false; return; }
            actTime += dt * Acting.Rate;
            var stays = stayAt < float.MaxValue && !actCut;
            if (stays) actTime = Mathf.Min(actTime, stayAt);
            var left = act.Length - actTime;
            // 全身的动作碰上要走了就收掉。
            if (!Acting.Upper && (Moving || air) && actTime > 0.1f) actCut = true;
            var want = Mathf.Min(again ? 1f : Mathf.Clamp01(actTime / Mathf.Max(0.02f, Acting.In)), stays ? 1f : Mathf.Clamp01(left / Mathf.Max(0.02f, Acting.Out)));
            ActWeight = actCut ? Mathf.MoveTowards(ActWeight, 0f, dt / 0.18f) : Mathf.SmoothStep(0f, 1f, want);
            if (left <= 0f && !stays || actCut && ActWeight <= 0f)
            {
                Acting = null;
                act = null;
                ActWeight = 0f;
                bar &= Pose.Counter;
                return;
            }
            act.Read(actTime / act.Length, other, out var at, n);
            for (var s = 0; s < 2; s++) keeps[s] = Full(s) && !Acting.Both && !Grips(s) && (!act.Uses(s) || act.Uses(1 - s) && !Full(1 - s) && !Phoning(s));
            if (Acting.Head)
            {
                act.Ensure(0);
                for (var b = Bone.Spine; b <= Bone.Head; b++)
                    if (Upper(b) > 0f) pose[b] = Turn.Mix(pose[b], pose[b] * Turn.Back(act.Turns[b]) * other[b], ActWeight);
                return;
            }
            Loosen(dt);
            var whole = Whole;
            if (whole)
            {
                pose[0] = Turn.Mix(pose[0], other[0], ActWeight);
                hips = Vector3.Lerp(hips, Pose.Seat ? OnSeat(act, at * Scale) : at * Scale, ActWeight);
            }
            for (var b = 1; b < n; b++)
            {
                var w = (whole ? 1f : Upper(b)) * ActWeight * (Side(b) < 0 ? 1f : raised[Side(b)] * (Acting.Both ? 1f - Aloft : 1f));      // 撑着伞的不拍手，也不拿一只手比划
                if (w > 0f && (Side(b) < 0 || (whole ? !keeps[Side(b)] : Takes(Side(b))))) pose[b] = Turn.Mix(pose[b], other[b], w);
            }
        }

        // 手底下有台面，动作却不是照台面 K 的：垂着手起手、收手，直接照放会从桌面穿过去。
        bool Over => (onDesk > 0f || onBar > 0f) && !(onDesk > 0f ? Motions.OnDesk(act.Name) : Acting.Counter);

        // 手搁着的时候做动作。没用上的手跟着底下那段姿势走；用上的，动作里抬到台面跟前才离开，落下去之前就搁回来。
        void Loosen(float dt)
        {
            if (!Pose.Seat && onDesk <= 0f && onBar <= 0f)
            {
                loose = false;
                for (var side = 0; side < 2; side++) raised[side] = Mathf.MoveTowards(raised[side], 1f, dt / 0.22f);
                return;
            }
            Place(Bone.Hips, Bone.RightHand);
            Span<float> high = stackalloc float[2];
            for (var side = 0; side < 2; side++)
            {
                int arm = side == 0 ? Bone.LeftArm : Bone.RightArm, hand = arm + 2;
                if (loose && marked)
                {
                    palms[side] += At[hand] - under[side];
                    if (switched) slack[side] -= At[hand] - under[side];
                }
                // 记下的是举着伞的手：伞递到另一只手里以后，它得回原来搁着的地方。
                else if (aloft[side] > 0f) (palms[side], slack[side]) = (At[hand], Vector3.zero);
                under[side] = At[hand];
                high[side] = At[arm].y;
            }
            loose = true;
            var over = Over;
            if (over) Place(Bone.Hips, Bone.RightHand, other);
            var top = onDesk > 0f ? deskTop : barTop - rootAt.y;
            for (var side = 0; side < 2; side++)
            {
                int arm = side == 0 ? Bone.LeftArm : Bone.RightArm, hand = arm + 2;
                var to = over ? Mathf.InverseLerp(top - 0.22f * Tall, top - 0.06f * Tall, high[side] + At[hand].y - At[arm].y) : 1f;
                raised[side] = Mathf.MoveTowards(raised[side], to, dt / 0.22f);
                slack[side] *= Mathf.Exp(-dt / 0.12f);
            }
        }

        // 这只手归动作管几成，剩下的留在原来搁着的地方。
        float Gone(int side) => Mathf.Max(aloft[side], Busy(side) ? ActWeight * raised[side] : 0f);

        // 整个身子都归它：站着、坐着、躺着，动作是照哪样 K 的就哪样放；对不上的只放上半身。
        bool Whole => !Acting.Upper && settle == null && Acting.Seat == Pose.Seat && Acting.Lie == Pose.Lie;

        // 哪边胳膊上的骨头：0 左 1 右 -1 都不是。
        static int Side(int b) => b >= Bone.RightFingers ? 1 : b >= Bone.LeftFingers ? 0 : b >= Bone.LeftThigh || b < Bone.LeftShoulder ? -1 : b < Bone.RightShoulder ? 0 : 1;

        // 端着东西的手就算没怎么动，也归这个动作。两只手都动的动作碰上一只手里拿着东西（怀里的书、端着的杯子）：那只不放下，另一只照做；
        // 手机先揣起来，没有举着手机鞠躬的。
        bool Takes(int side) => !keeps[side] && (act.Uses(side) || Grips(side));

        // 这个动作自己要用这只手拿东西。
        bool Grips(int side)
        {
            foreach (var h in Doing) if (h.Side == side) return true;
            return side == 1 && lent;
        }

        // 摆着的姿势里，这只手拿的是手机。
        bool Phoning(int side)
        {
            foreach (var h in Pose.Held) if (h.Side == side && h.Phone) return true;
            return false;
        }

        // 这只手正被动作占着。
        bool Busy(int side) => Acting != null && !Acting.Head && (Whole ? !keeps[side] : Takes(side));

        // 摆着的姿势、自己那一套站姿走姿里，这只手上拿着东西。
        bool Full(int side)
        {
            if ((!Moving || Pose.Walks) && Pose != Motions.Umbrella)
                foreach (var h in Pose.Held) if (h.Side == side) return true;
            foreach (var h in Carried) if (h.Side == side) return true;
            return false;
        }

        // ---------------------------------------------------------------- 撑伞

        // 举伞的胳膊盖在所有姿势、动作上面，身子和另一只手照旧。右手有事就换到左手，换过去先这么拿着；两只手都腾不出来的收起来。
        public bool Umbrella;                                    // 胳膊该举着：要撑伞，或者伞还没收拢（FigureHands 说的）
        public bool Spare => Hand() >= 0;                        // 腾得出手
        public float Aloft => Mathf.Max(aloft[0], aloft[1]);     // 举起来几成
        public float Passed => Mathf.SmoothStep(0f, 1f, aloft[0] / Mathf.Max(0.001f, aloft[0] + aloft[1]));      // 从右手换到左手几成
        readonly float[] aloft = new float[2];
        int shading = 1;                                         // 这会儿在哪只手
        readonly Quaternion[] fist = new Quaternion[2];          // 举稳了的样子：手在 Root 坐标里朝哪，左手的对折过来
        Vector3 crown = Vector3.up;                              // 那时候上身往哪边直着，右手举的

        // 举稳了的时候这只手在世界里朝哪。
        public Quaternion Fist(int side) => rootTurn * fist[side];
        readonly float late;                                     // 举着的手微微地动，各人错开多少秒

        int Hand()
        {
            if (desk || onDesk > 0f || !Motions.Handy(Pose)) return -1;
            int now = shading, then = 1 - now;
            if (Grips(now) || Full(now)) return Grips(then) || Full(then) ? -1 : then;
            return Acting != null && !Acting.Head && act.Uses(now) && !act.Uses(then) && !Full(then) ? then : now;
        }

        void Shade(float dt, int n)
        {
            var side = Umbrella ? Hand() : -1;
            if (side >= 0) shading = side;
            else if (Umbrella) side = shading;                   // 两只手都有事了：先举着，等伞收拢
            for (var s = 0; s < 2; s++) aloft[s] = fresh ? s == side ? 1f : 0f : Mathf.MoveTowards(aloft[s], s == side ? 1f : 0f, dt / 0.32f);
            if (Aloft <= 0f || Model.Clips.Get(Motions.Umbrella.Clip) is not Clip arm) return;
            // 摆的就是撑伞的姿势时两只手是一起 K 的，跟着它的时间走。
            var time = Pose == Motions.Umbrella && clip == arm && !Moving ? clipTime : Mathf.Repeat(Time.time + late, arm.Length);
            arm.Read(time / arm.Length, other, out _, n);
            var to = Model.BaseTurn * other[Bone.Hips] * other[Bone.Spine] * other[Bone.Chest] * other[Bone.Upper];
            crown = to * Turn.Back(Model.RestTurn[Bone.Upper]) * Vector3.up;
            fist[1] = to * other[Bone.RightShoulder] * other[Bone.RightArm] * other[Bone.RightFore] * other[Bone.RightHand];
            var by = fist[1] * Turn.Back(Model.RestTurn[Bone.RightHand]);
            fist[0] = new Quaternion(by.x, -by.y, -by.z, by.w) * Model.RestTurn[Bone.LeftHand];
            for (var b = Bone.LeftShoulder; b < n; b++)
                if (Side(b) is var s and >= 0 && aloft[s] > 0f) pose[b] = Turn.Mix(pose[b], s == 1 ? other[b] : Across(other, b), Mathf.SmoothStep(0f, 1f, aloft[s]));
        }

        // 上身往前趴、往旁边歪（蹲着、跑着、笑弯了腰），伞还是朝上：胳膊从肩膀往回转同样多。
        void Upright()
        {
            var up = Facing(Bone.Upper) * Vector3.up;
            for (var side = 0; side < 2; side++)
            {
                if (aloft[side] <= 0f) continue;
                var arm = side == 0 ? Bone.LeftArm : Bone.RightArm;
                var by = Quaternion.FromToRotation(up, side == 1 ? crown : new Vector3(-crown.x, crown.y, crown.z));
                Turns[arm] = Turn.Mix(Quaternion.identity, by, Mathf.SmoothStep(0f, 1f, aloft[side])) * Turns[arm];
                pose[arm] = Turn.Back(Turns[Bone.Parent[arm]]) * Turns[arm];
                Place(arm + 1, arm + 2);
            }
        }

        // 另一边那根骨头左右对折过来，这边的该怎么转。在 T 姿的坐标里折。
        Quaternion Across(Quaternion[] from, int b)
        {
            var m = Bone.Mirror(b);
            var by = Model.RestTurn[Bone.Parent[m]] * from[m] * Turn.Back(Model.RestTurn[m]);
            return Turn.Back(Model.RestTurn[Bone.Parent[b]]) * new Quaternion(by.x, -by.y, -by.z, by.w) * Model.RestTurn[b];
        }

        // ---------------------------------------------------------------- 腾空

        void Fly(float dt)
        {
            var reported = told;
            told = false;
            if (Seated || fresh) air = false;
            else if (reported)
            {
                if (!air) Launch(0.12f);
            }
            else if (air && wasTold) Touch();                    // 报的人不报了：落地
            else if (air)
            {
                // 没人报时自己看：在往下落、脚下就是地，或者停住了，就算到了。
                rise = Velocity.y;
                if (airTime > 0.12f && rise <= 0.3f && (Under(rootAt, 0.1f + Mathf.Max(0f, -rise) * dt) || Mathf.Abs(rise) < 0.02f) || airTime > 6f) Touch();
            }
            else if (Velocity.y < -2.5f && !Under(rootAt, 0.45f))
            {
                rise = Velocity.y;                               // 走空了
                Launch(0.2f);
            }
            wasTold = reported;
            if (air) airTime += dt;
            Airborne = air;
        }

        void Launch(float ease)
        {
            air = true;
            airTime = 0f;
            // 跑着跳：哪条腿正往前迈就让它在前面。
            leap = Mathf.Repeat(phase, 1f) < 0.5f ? 0.27f : 0.77f;
            Ease(ease);
        }

        static bool Under(Vector3 at, float reach) => Physics.Raycast(at + Vector3.up * 0.4f, Vector3.down, 0.4f + reach, Solid, QueryTriggerInteraction.Ignore);

        void Touch()
        {
            if (!air) return;
            air = Airborne = false;
            Thud(-rise);
            phase = leap + 0.12f;                                // 前面那只脚先着地，接着跑
            Ease(0.16f);
            for (var f = 0; f < 2; f++) feet[f].Down = feet[f].Known = false;
        }

        // 跳起那段动作按上升下落的快慢放：0 蹬地，一半是最高点，1 伸腿找地面。
        void Hover(int n)
        {
            var jump = Model.Clips.Get(Motions.Jump);
            if (jump == null) return;
            jump.Read(Mathf.Clamp01(0.5f - rise / 12.5f), pose, out hips, n);
            var run = shown > 1.6f ? Model.Clips.Walk(Motions.Run) : null;
            if (run != null)
            {
                var w = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(1.6f, 3.4f, shown));
                run.Read(leap, 1f, other, out var at, n);
                hips = Vector3.Lerp(hips, at, w);
                for (var b = 0; b < n; b++) pose[b] = Turn.Mix(pose[b], other[b], w * (b >= Bone.LeftThigh && b < Bone.Body ? 0.9f : b == 0 ? 1f : 0.6f));
            }
            hips *= Scale;
        }

        // ---------------------------------------------------------------- 过渡

        // 换了姿势：把和上一帧的差记下来，在新姿势上慢慢减到零。胯按世界坐标算，Root 这时被搬到椅子上也接得住。
        void Smooth(float dt, int n)
        {
            if (switched && !fresh)
            {
                switched = false;
                easeTime = 0f;
                for (var b = 1; b < Bone.All; b++) offset[b] = b < n ? last[b] * Turn.Back(pose[b]) : Quaternion.identity;
                offset[0] = Turn.Back(rootTurn) * lastTurn * Turn.Back(pose[0]);
                offsetHips = Turn.Back(rootTurn) * (lastHips - rootAt) - hips;
                if (offsetHips.sqrMagnitude > 4f) offsetHips = Vector3.zero;
            }
            switched = false;
            if (easeTime < easeLength)
            {
                easeTime += dt;
                var t = Mathf.Clamp01(easeTime / easeLength);
                var k = 1f - t * t * t * (t * (t * 6f - 15f) + 10f);
                if (k > 0.0005f)
                {
                    var none = Quaternion.identity;
                    for (var b = 0; b < n; b++) pose[b] = Turn.Mix(none, offset[b], k) * pose[b];
                    hips += offsetHips * k;
                }
            }
            Array.Copy(pose, last, n);
            lastTurn = rootTurn * pose[0];
            lastHips = rootAt + rootTurn * hips;
        }

        // ---------------------------------------------------------------- 身子

        // 起步前倾、收步后仰、转弯侧身；落地往下一沉；站久了换换重心。拿着它的人自己把 Root 倾了就不再加。
        void Balance(float dt)
        {
            var step = Mathf.Min(dt, 0.05f);
            var flat = Velocity;
            flat.y = 0f;
            var was = drift;
            drift = Vector3.Lerp(drift, flat, 1f - Mathf.Exp(-step / 0.05f));
            var tilted = (rootTurn * Vector3.up).y < 0.99995f;
            var speed = drift.magnitude;
            float ahead = 0f, side = 0f;
            if (!tilted && step > 0f && !air && !Seated && settle == null)
            {
                var push = Turn.Back(rootTurn) * ((drift - was) / step);
                ahead = Mathf.Clamp(push.z * 0.35f, -7f, 8f);
                side = Mathf.Clamp(-speed * spin * Mathf.Deg2Rad * 0.55f, -9f, 9f);
            }
            for (var left = step; left > 0f; left -= 1f / 60f)
            {
                var h = Mathf.Min(left, 1f / 60f);
                pitchPace += ((ahead - pitch) * 120f - pitchPace * 13f) * h;
                rollPace += ((side - roll) * 120f - rollPace * 15f) * h;
                pitch += pitchPace * h;
                roll += rollPace * h;
                dipPace += (-dip * 210f - dipPace * 19f) * h;
                dip += dipPace * h;
            }
            // 整套的动作自己管腰，照桌子 K 的除外。
            var over = pitch + (onDesk > 0f ? bow * onDesk * (Acting != null && Whole && !Motions.OnDesk(act.Name) ? 1f - ActWeight : 1f) : 0f);
            if (Mathf.Abs(over) + Mathf.Abs(roll) > 0.05f)
            {
                // 一半在腰一半在胸，头自己找平。
                var lean = Quaternion.Euler(over * 0.5f, 0f, roll * 0.5f);
                Swing(Bone.Spine, lean);
                Swing(Bone.Chest, lean);
                Swing(Bone.Head, Quaternion.Euler(-over * 0.6f, 0f, -roll * 0.6f));
            }
            swayIn -= step;
            if (swayIn < 0f)
            {
                swayIn = 5f + Chance() * 8f;
                swayTo = Moving || Seated || Pose.Free || air ? 0f : (Chance() * 2f - 1f) * 0.028f;
            }
            if (Moving || Seated) swayTo = 0f;
            sway = Mathf.Lerp(sway, swayTo, 1f - Mathf.Exp(-step / 0.55f));
            hips.x += sway * Scale;
            if (Mathf.Abs(sway) > 0.001f) pose[0] = Turn.Back(Model.BaseTurn) * Quaternion.AngleAxis(-sway * 90f, Vector3.forward) * Model.BaseTurn * pose[0];
            hips.y += Mathf.Clamp(dip, -0.3f, 0.08f) * Scale;
        }

        // 给一根骨头加一个 Root 坐标里的转动。前面的骨头这时还没算，所以记在局部旋转上。
        void Swing(int bone, Quaternion by)
        {
            // 骨头在 T 姿的朝向近似它父骨现在的朝向，几度的倾斜看不出差别。
            var parent = Model.RestTurn[Bone.Parent[bone]];
            pose[bone] = Turn.Back(parent) * by * parent * pose[bone];
        }

        void Place(int from, int to) => Place(from, to, pose);

        void Place(int from, int to, Quaternion[] by)
        {
            for (var b = from; b <= to; b++)
            {
                if (b == 0)
                {
                    Turns[0] = Model.BaseTurn * by[0];
                    At[0] = hips;
                    continue;
                }
                var p = Bone.Parent[b];
                Turns[b] = Turns[p] * by[b];
                At[b] = At[p] + Turns[p] * (Model.Offset[b] * (Model.BaseScale * Scale));
            }
        }

        // 头朝哪：T 姿朝 +z。
        Quaternion Facing(int bone) => Turns[bone] * Turn.Back(Model.RestTurn[bone]);

        public Vector3 Eyes => Root.position + Root.rotation * (At[Bone.Head] + Facing(Bone.Head) * (Model.HeadToEyes * Scale));
        public Vector3 HeadAt => Root.position + Root.rotation * At[Bone.Head];
        public Quaternion HeadTurn => Root.rotation * Facing(Bone.Head);

        // ---------------------------------------------------------------- 看

        // 趴在桌上的：桌子比动作里的高一点低一点，腰跟着少弯多弯，脸还枕在胳膊上。坐直了的不管。
        void Slump()
        {
            var laid = settle != null ? deskClip : clip;
            if (laid == null || !Motions.OnDesk(laid.Name)) return;
            var usual = seat + DeskRise * Tall;
            var w = Mathf.InverseLerp(0.32f, 0.25f, (At[Bone.Head].y - usual) / Tall) * Mathf.SmoothStep(0f, 1f, onDesk);
            var arm = At[Bone.Head].z - At[Bone.Spine].z;
            if (w <= 0f || arm < 0.1f * Tall) return;
            Bend(Bone.Spine, Quaternion.Euler(Mathf.Clamp(-Mathf.Atan2(deskTop - usual, arm) * Mathf.Rad2Deg, -16f, 16f) * w, 0f, 0f));
        }

        // 手里正看着的东西：手机、书、刚接过来的，在脸前面四十来度以内才算，垂着的、扛着的不看。没有是 null。
        Vector2? Reading()
        {
            Vector2? found = null;
            var nearest = 42f;
            var head = Turn.Back(Facing(Bone.Head));
            var eye = At[Bone.Head] + Facing(Bone.Head) * (Model.HeadToEyes * Scale);
            for (var side = 0; side < 2; side++)
            {
                if (!(Acting != null && ActWeight > 0.35f && Busy(side) ? Grips(side) : Full(side))) continue;
                var hand = side == 0 ? Bone.LeftHand : Bone.RightHand;
                var way = head * (At[hand] + Facing(hand) * ((side == 0 ? Vector3.left : Vector3.right) * (0.1f * Scale)) - eye);
                var turn = new Vector2(Mathf.Atan2(way.x, way.z), Mathf.Atan2(way.y, new Vector2(way.x, way.z).magnitude)) * Mathf.Rad2Deg;
                if (way.sqrMagnitude < 0.01f || turn.magnitude > nearest) continue;
                (found, nearest) = (turn, turn.magnitude);
            }
            return found;
        }

        void Gaze(float dt)
        {
            cling[0] = cling[1] = Vector3.zero;
            var face = Facing(Bone.Head) * Vector3.forward;
            var yaw = Mathf.Atan2(face.x, face.z) * Mathf.Rad2Deg;
            var tilt = Mathf.Asin(Mathf.Clamp(face.y, -1f, 1f)) * Mathf.Rad2Deg;
            // 动作里头朝的大方向慢慢跟；点头这类快的留着。
            var k = fresh ? 1f : 1f - Mathf.Exp(-dt / 0.35f);
            aheadYaw = Mathf.LerpAngle(aheadYaw, yaw, k);
            aheadPitch = Mathf.Lerp(aheadPitch, tilt, k);
            float toYaw = aheadYaw, toPitch = aheadPitch, hold = 0f;
            // 动作自己要看向别处的那几秒（看表、指着远处、抬头想事情、说着说着瞥一眼），先放开对方，眼睛往那边再带一点。
            var aside = Pose.Lie ? Vector2.zero : Acting == null ? saying ? clip.Aside(clipTime) : Vector2.zero : Acting.Head || Whole ? Vector2.zero : act.Aside(actTime) * ActWeight;
            var stray = Mathf.InverseLerp(7f, 13f, aside.magnitude);
            var eyes = new Vector2(Mathf.Clamp(aside.x * 0.6f, -16f, 16f), Mathf.Clamp(aside.y * 0.6f, -10f, 10f)) * stray;
            if (!Pose.Lie && Look is Vector3 point)              // 躺着时头枕着，仰角量出来是冲天的，硬转过去脖子会折
            {
                var from = At[Bone.Head] + Vector3.up * (0.06f * Scale);
                var way = Turn.Back(rootTurn) * (point - rootAt) - from;
                if (way.sqrMagnitude > 0.01f)
                {
                    var askYaw = Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg;
                    var askPitch = Mathf.Atan2(way.y, new Vector2(way.x, way.z).magnitude) * Mathf.Rad2Deg;
                    // 整套的动作自己管头：转着圈、弯着腰还盯着一处，脖子就拧过去了。只动上半身的（挥手、点头）照看不误。
                    hold = Mathf.InverseLerp(125f, 100f, Mathf.Abs(askYaw)) * (Acting != null && Whole ? 1f - ActWeight : 1f - stray);
                    toYaw = Mathf.Clamp(askYaw * 0.88f, -68f, 68f);
                    toPitch = Mathf.Clamp(askPitch * 0.85f, -32f, 24f);
                    eyes += new Vector2(Mathf.Clamp(askYaw - lookYaw, -16f, 16f), Mathf.Clamp(askPitch - lookPitch, -10f, 10f)) * hold;
                }
            }
            else if (Look == null && Reading() is Vector2 at) eyes = new Vector2(Mathf.Clamp(at.x, -16f, 16f), Mathf.Clamp(at.y, -10f, 10f));
            lookHold = Mathf.MoveTowards(lookHold, hold, dt / 0.35f);
            var turnK = 1f - Mathf.Exp(-dt / 0.13f);
            lookYaw = Mathf.Lerp(lookYaw, hold > 0f ? toYaw : aheadYaw, turnK);
            lookPitch = Mathf.Lerp(lookPitch, hold > 0f ? toPitch : aheadPitch, turnK);
            EyeTurn = Vector2.Lerp(EyeTurn, eyes, 1f - Mathf.Exp(-dt / 0.04f));
            var w = Mathf.SmoothStep(0f, 1f, lookHold);
            var nod = Vector3.zero;
            if (Nods > 0.01f)
            {
                nodTime += dt;
                nod = new Vector3(Mathf.Sin(nodTime * 5.1f) * 1.5f + Mathf.Sin(nodTime * 2.3f) * 1.6f, Mathf.Sin(nodTime * 1.3f) * 2.4f, Mathf.Sin(nodTime * 1.7f + 1f) * 1.8f) * Nods;
            }
            if (w < 0.002f && nod == Vector3.zero) return;
            var want = Quaternion.Euler(-lookPitch, lookYaw, 0f) * Turn.Back(Quaternion.Euler(-aheadPitch, aheadYaw, 0f));
            want = Turn.Mix(Quaternion.identity, want, w) * Quaternion.Euler(nod);
            Place(Bone.LeftShoulder, Bone.RightHand);
            var skull = At[Bone.Head];
            var middle = skull + Facing(Bone.Head) * (new Vector3(0f, 0.05f, 0.03f) * Tall);
            Vector3 left = At[Bone.LeftHand], right = At[Bone.RightHand];
            float onLeft = Touching(0, middle), onRight = Touching(1, middle);
            // 转得多时胸口也跟着过去一点，剩下的脖子担四成、头六成。
            var lead = Turn.Mix(Quaternion.identity, want, 0.18f);
            Bend(Bone.Upper, lead);
            var rest = want * Turn.Back(lead);
            var neck = Turn.Mix(Quaternion.identity, rest, 0.4f);
            Bend(Bone.Neck, neck);
            Bend(Bone.Head, rest * Turn.Back(neck));
            if (onLeft <= 0f && onRight <= 0f) return;
            Place(Bone.LeftShoulder, Bone.RightHand);
            Follow(0, left, skull, want, rest, onLeft);
            Follow(1, right, skull, want, rest, onRight);
        }

        // 手贴着头有几成：推眼镜、掩着嘴、托腮、接电话、挠头是一，搁在胸口、肩上是零。量掌心到头正中。
        float Touching(int side, Vector3 middle)
        {
            var hand = side == 0 ? Bone.LeftHand : Bone.RightHand;
            var palm = At[hand] + Facing(hand) * ((side == 0 ? Vector3.left : Vector3.right) * (0.085f * Tall));
            return Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.23f, 0.17f, (palm - middle).magnitude / Tall));
        }

        // 头多转了 want，贴着它的手绕着头一起过去，不然脸转开了，手还停在原来的地方。身子已经带着手转过一点，剩下的是 rest。
        void Follow(int side, Vector3 was, Vector3 skull, Quaternion want, Quaternion rest, float part)
        {
            if (part <= 0f) return;
            int arm = side == 0 ? Bone.LeftArm : Bone.RightArm, hand = arm + 2;
            var to = At[Bone.Head] + want * (was - skull);
            cling[side] = (to - was) * part;
            Turns[hand] = Turn.Mix(Quaternion.identity, rest, part) * Turns[hand];
            Limb.Bend(Model, pose, Turns, At, arm, Vector3.Lerp(At[hand], to, part));
        }

        // 已经算好位置的骨头再转一下，连带脊柱上后面的骨头。
        void Bend(int bone, Quaternion by)
        {
            Turns[bone] = by * Turns[bone];
            pose[bone] = Turn.Back(Turns[Bone.Parent[bone]]) * Turns[bone];
            if (bone < Bone.Head) Place(bone + 1, Bone.Head);
        }

        // ---------------------------------------------------------------- 手搁着

        void Mark()
        {
            Place(Bone.LeftShoulder, Bone.RightHand);
            if (!marked || Acting == null || Acting.Head)
                for (var side = 0; side < 2; side++) (palms[side], slack[side]) = (At[side == 0 ? Bone.LeftHand : Bone.RightHand], Vector3.zero);
            marked = true;
        }

        // 搁在腿上、桌上的手不跟着肩膀滑；桌前的按真的桌面高低远近挪；什么动作、换姿势的半道上都不往桌面下穿。
        void Lay()
        {
            var on = Mathf.SmoothStep(0f, 1f, onDesk);
            var rests = settle != null ? deskClip : clip;
            var usual = seat + DeskRise * Tall;                  // 动作里的桌面
            var by = new Vector3(0f, deskTop - usual, Mathf.Clamp(deskEdge - perch - DeskNear * Tall, -0.08f, 0.14f)) * on;
            float still = rests != null && Motions.OnDesk(rests.Name) ? 1f : 0f, busy = act != null && Motions.OnDesk(act.Name) ? 1f : 0f;
            for (var side = 0; side < 2; side++)
            {
                int arm = side == 0 ? Bone.LeftArm : Bone.RightArm, hand = arm + 2;
                var gone = Gone(side);
                var to = Vector3.Lerp(palms[side] + slack[side] + cling[side], At[hand], gone);
                to += by * (Mathf.Lerp(still, busy, gone) * Mathf.InverseLerp(0.36f, 0.16f, (to.y - usual) / Tall));      // 抬到脸跟前的跟着脸，不跟着桌子
                var least = deskTop + 0.03f * Tall;
                if (on > 0f && to.y < least) to.y = Mathf.Lerp(to.y, least, on * Mathf.InverseLerp(deskEdge - 0.13f, deskEdge - 0.03f, to.z));
                if (on > 0f) to += on * Clear(side, to, deskTop, deskEdge);
                if ((to - At[hand]).sqrMagnitude > 1e-6f) Limb.Bend(Model, pose, Turns, At, arm, to);
            }
        }

        // 手腕放在 to 的话，指节扎进台面了往哪边让：靠里的往上抬，扎在边角上的斜着往外、往上绕出来。
        Vector3 Clear(int side, Vector3 to, float top, float edge)
        {
            int first = side == 0 ? Bone.LeftFingers : Bone.RightFingers, last = first + 14;
            Place(first, last);
            to -= At[side == 0 ? Bone.LeftHand : Bone.RightHand];
            float up = 0f, back = 0f;
            for (var b = first; b <= last; b++)
            {
                float down = top + 0.004f * Tall - At[b].y - to.y, into = At[b].z + to.z - edge, least = Mathf.Min(down, into);
                if (least <= 0f) continue;
                var core = Mathf.Max(0.12f, least + 0.02f);      // 从台面里头这么深的一点往外推，绕过边角时不会跳
                up = Mathf.Max(up, least * Mathf.Max(core - down, 0f) / (core - least));
                back = Mathf.Max(back, least * Mathf.Max(core - into, 0f) / (core - least));
            }
            return new Vector3(0f, up, -back);
        }

        // 站着干活：手在台面上方的，照真的台面高低远近挪，别的（垂着的、抬到脸前的）不动。
        void Serve()
        {
            var by = new Vector3(0f, Mathf.Clamp(barTop - rootAt.y - 0.9f * Tall, -0.28f, 0.28f), Mathf.Clamp(barEdge - 0.3f * Tall, -0.1f, 0.2f));
            for (var side = 0; side < 2; side++)
            {
                int arm = side == 0 ? Bone.LeftArm : Bone.RightArm, hand = arm + 2;
                var gone = Gone(side);
                var to = Vector3.Lerp(palms[side] + slack[side] + cling[side], At[hand], gone);
                var over = Mathf.InverseLerp(0.12f, 0.24f, to.z / Tall) * Mathf.InverseLerp(1.3f, 1.12f, to.y / Tall);
                var on = Mathf.SmoothStep(0f, 1f, onBar);
                to += by * (on * over * (Acting == null || Acting.Counter ? 1f : 1f - gone));
                to += on * Clear(side, to, barTop - rootAt.y, barEdge);
                if ((to - At[hand]).sqrMagnitude > 1e-6f) Limb.Bend(Model, pose, Turns, At, arm, to);
            }
        }

        // 桌上的东西照动作里的位置摆，跟手挪的是同一份。后面的姿势没带桌上的东西，前面的就还在桌上。
        void SetTable()
        {
            if (settle == null && !Moving && !air && (desk || bar))
            {
                var ahead = desk ? perchTo + Mathf.Clamp((Turn.Back(rootTurn) * (deskAt - rootAt)).z - perchTo - DeskNear * Tall, -0.08f, 0.14f) : Mathf.Clamp(barEdge - 0.3f * Tall, -0.1f, 0.2f);
                Tabled = true;
                TableTurn = Quaternion.Euler(0f, yawWas, 0f);
                TableAt = new Vector3(rootAt.x, desk ? deskAt.y : barTop, rootAt.z) + TableTurn * Vector3.forward * ahead;
                tableBy = rootAt;
            }
            else if (Tabled && (fresh || Flat(rootAt - tableBy).sqrMagnitude > 0.2f)) Tabled = false;
            if (!Tabled) laid = HandProp.None;
            else if (Array.Exists(Pose.Held, onTable)) laid = Pose.Held;
            else if (Carried is var own && Array.Exists(own, onTable)) laid = own;
        }

        // ---------------------------------------------------------------- 脚

        static float Yaw(Quaternion q)
        {
            var f = q * Vector3.forward;
            return Mathf.Atan2(f.x, f.z) * Mathf.Rad2Deg;
        }

        bool Planted => lying <= 0f && !Moving && !air && !Pose.Free && (Acting == null || !Whole || ActWeight < 0.05f);

        void Ground(float dt)
        {
            if (lying >= 1f)
            {
                // 脚就在动作里的地方。踩过的脚印都忘掉，起来时从那会儿的脚重新落。
                sink = strain = 0f;
                for (var f = 0; f < 2; f++) { feet[f] = default; feet[f].Step = -1f; }
                return;
            }
            var plane = rootAt.y + floor;                        // 动作里的地面在世界里多高
            var rose = plane - stood;
            stood = plane;
            var up = Vector3.up;
            // 拿着它的人把 Root 倾了（跑着压弯）的话，身子跟着倾，脚还是平的。
            var level = (rootTurn * up).y < 0.99995f ? Quaternion.Euler(0f, Yaw(rootTurn), 0f) : rootTurn;
            Span<Vector3> goal = stackalloc Vector3[2];
            Span<Quaternion> sole = stackalloc Quaternion[2];
            Span<float> need = stackalloc float[2], low = stackalloc float[2];
            for (var f = 0; f < 2; f++)
            {
                var foot = f == 0 ? Bone.LeftFoot : Bone.RightFoot;
                sole[f] = Turns[foot] * Turn.Back(Model.RestTurn[foot]);
                low[f] = At[foot + 1].y - Model.Pivot(f, sole[f]).y * Scale;
            }
            var planted = Planted;
            // 站着坐着时低的那只脚就是踩着地的，另一只抬多高照动作（靠墙蹬着的脚）。
            var rest = planted ? Mathf.Min(low[0], low[1]) : floor;
            var gait = Moving && !air ? Pacing : null;
            for (var f = 0; f < 2; f++)
            {
                ref var foot = ref feet[f];
                if (shifted && foot.Known) Ride(ref foot);
                int ankleBone = f == 0 ? Bone.LeftFoot : Bone.RightFoot;
                var turn = level * sole[f];                      // 离 T 姿转了多少
                var yaw = Yaw(turn);
                var pivot = Model.Pivot(f, turn) * Scale;
                var print = Flat(rootAt + level * At[ankleBone + 1] - pivot);
                float raw = low[f] - rest, height = Mathf.Max(0f, raw);
                if (planted && height < 0.012f) height = 0f;
                var lift = 0f;
                Vector3 to;
                float toYaw;
                if (Pose.Seat && settle == null && (rested >= FeetHome || !planted))
                {
                    // 坐稳了：脚跟着座位，不锁在地上（座位可能在车上）。刚坐下的那一会儿还照站着的走（下面），脚抬起来挪，不蹭着地滑；最后差的那点慢慢收回来。
                    if (foot.Step >= 0f) { foot.Loose = Vector3.Lerp(foot.From, print, foot.Step) - print; foot.LooseYaw = 0f; foot.Step = -1f; }
                    var fade = fresh ? 0f : Mathf.Exp(-dt / 0.12f);
                    foot.Down = true;
                    foot.At = to = print + Flat(foot.Loose) * fade;
                    foot.Yaw = toYaw = yaw + foot.LooseYaw * fade;
                }
                else if (planted)
                {
                    if (!foot.Down && foot.Step < 0f)
                    {
                        // 刚停下（或刚放好）：脚在哪就从哪收回来。
                        var from = print + Flat(foot.Loose);
                        if (fresh || (from - print).sqrMagnitude < 0.0009f && height < 0.02f) { foot.Down = true; foot.At = print; foot.Yaw = yaw; foot.Fall = 0f; }
                        else Begin(ref foot, from, yaw + foot.LooseYaw, 0.24f);
                    }
                    if (foot.Step < 0f) Shuffle(ref foot, feet[1 - f], print, yaw, dt);
                    if (foot.Step >= 0f)
                    {
                        foot.Step = Mathf.Min(1f, foot.Step + dt / foot.StepTime);
                        var t = Mathf.SmoothStep(0f, 1f, foot.Step);
                        to = Vector3.Lerp(foot.From, print, t);
                        toYaw = Mathf.LerpAngle(foot.FromYaw, yaw, t);
                        lift = Mathf.Sin(foot.Step * Mathf.PI) * (0.03f + 0.10f * (print - foot.From).magnitude) * Scale;
                        foot.Down = false;
                        if (foot.Step >= 1f)
                        {
                            foot.Step = -1f;
                            foot.Down = true;
                            foot.At = print;
                            foot.Yaw = yaw;
                        }
                    }
                    else
                    {
                        to = foot.At;
                        toYaw = foot.Yaw;
                    }
                }
                else if (gait != null && gait.Down(f, phase) && foot.Step < 0f)
                {
                    if (!foot.Down)
                    {
                        foot.Down = true;
                        foot.At = print + Flat(foot.Loose);
                        foot.Yaw = yaw + foot.LooseYaw;
                        foot.Fall = fresh ? 0f : Mathf.Max(0f, height + foot.Loose.y);
                        foot.Known = false;
                        if (!fresh) Footfall?.Invoke(new Vector3(foot.At.x, plane, foot.At.z), shown * Scale);
                    }
                    // 锁住不动；真的差多了（急转、起停）才拖一点。
                    var most = Mathf.Lerp(0.15f, 0.07f, runs) * Scale;
                    var off = print - foot.At;
                    var d = off.magnitude;
                    if (d > most) foot.At += off * (1f - most / d);
                    var turned = Mathf.DeltaAngle(foot.Yaw, yaw);
                    if (Mathf.Abs(turned) > 32f) foot.Yaw += turned - Mathf.Sign(turned) * 32f;
                    foot.Fall *= Mathf.Exp(-dt / 0.025f);
                    height = foot.Fall;
                    to = foot.At;
                    toYaw = foot.Yaw;
                }
                else
                {
                    if (foot.Step >= 0f) { foot.Loose = Vector3.Lerp(foot.From, print, foot.Step) - print; foot.LooseYaw = 0f; foot.Step = -1f; }
                    foot.Down = false;
                    var fade = Mathf.Exp(-dt / 0.055f);
                    foot.Loose *= fade;
                    foot.LooseYaw *= fade;
                    to = print + Flat(foot.Loose);
                    toYaw = yaw + foot.LooseYaw;
                    height = Mathf.Max(0f, height + foot.Loose.y);
                }
                if (foot.Down)
                {
                    foot.Loose = foot.At - print;
                    foot.Loose.y = height - raw;
                    foot.LooseYaw = Mathf.DeltaAngle(yaw, foot.Yaw);
                }

                // 脚下的地。踩着不动的脚不用每帧量。
                var had = foot.Known;
                if (had && foot.Under == null) { foot.Found += rose; foot.Ground += rose; foot.Level = plane; }     // 脚下是空的（跳着、浮着）：脚跟着身子上下
                foot.Since += dt;
                if (!had || foot.Since > 0.6f || Flat(to - foot.Probed).sqrMagnitude > 0.0004f || Mathf.Abs(plane - foot.Level) > 0.02f)
                {
                    foot.Since = 0f;
                    foot.Probed = to;
                    foot.Level = plane;
                    foot.Known = true;
                    foot.Under = null;
                    // 浮着的姿势脚本来就离地，不去够底下的地面。
                    if (!air && !hanging && !(Pose.Free && height > 0.1f) && Physics.Raycast(new Vector3(to.x, plane + 0.45f, to.z), Vector3.down, out var hit, 0.95f, Solid, QueryTriggerInteraction.Ignore) && hit.normal.y > 0.6f && !(settle != null && hit.point.y > plane + 0.15f))
                    {
                        foot.Found = hit.point.y;
                        foot.Normal = hit.normal;
                        foot.Under = hit.collider.transform;
                        foot.Was = hit.point;
                        foot.Spot = foot.Under.InverseTransformPoint(hit.point);
                    }
                    else
                    {
                        foot.Found = plane;
                        foot.Normal = up;
                    }
                }
                // 抬着的脚从台阶上方过去：地面突然高了就赶紧抬，低了慢慢放。
                foot.Ground = !had || foot.Down || fresh || air ? foot.Found : Mathf.Max(foot.Found, Mathf.MoveTowards(foot.Ground, foot.Found, (1.8f + shown * 1.2f) * dt));
                var flatness = 1f - Mathf.Clamp01((height + lift) / 0.1f);
                var bend = foot.Normal.y < 0.9999f ? Turn.Mix(Quaternion.identity, Quaternion.FromToRotation(up, foot.Normal), flatness) : Quaternion.identity;
                turn = Quaternion.AngleAxis(Mathf.DeltaAngle(yaw, toYaw), up) * turn;
                // 低的那头（脚跟或前脚掌）贴着地，脚踝跟着脚的角度走。
                goal[f] = new Vector3(to.x, foot.Ground + height + lift, to.z) + bend * ((Model.Pivot(f, turn) - turn * Model.Instep[f]) * Scale);
                sole[f] = bend * turn * Model.RestTurn[ankleBone];
                if (lying > 0f)
                {
                    var k = Mathf.SmoothStep(0f, 1f, lying);
                    goal[f] = Vector3.Lerp(goal[f], rootAt + rootTurn * At[ankleBone], k);
                    sole[f] = Turn.Mix(sole[f], rootTurn * Turns[ankleBone], k);
                }
                need[f] = foot.Down || planted ? foot.Ground - plane : float.MaxValue;
            }

            // 低的那只脚够得着：胯跟着沉下去。
            var least = Mathf.Min(need[0], need[1]);
            var drop = least < 0f && least > -1f && !Pose.Seat ? Mathf.Max(least, -0.36f) : 0f;
            sink = fresh ? drop : Mathf.Lerp(sink, drop, 1f - Mathf.Exp(-dt / Mathf.Lerp(0.075f, 0.18f, Moving ? runs : 0f)));
            var back = Turn.Back(rootTurn);
            var more = 0f;
            if (!Pose.Seat && !air)
                for (var f = 0; f < 2; f++)
                {
                    if (!feet[f].Down) continue;
                    var way = rootAt + rootTurn * At[f == 0 ? Bone.LeftThigh : Bone.RightThigh] + up * sink - goal[f];
                    var over = way.magnitude - Model.Leg * Scale * Reach;
                    if (over > 0f && way.y > 0.1f) more = Mathf.Max(more, over * way.magnitude / way.y);
                }
            more = Mathf.Min(more, 0.14f * Scale);
            strain = fresh ? more : more > strain ? Mathf.Lerp(strain, more, 1f - Mathf.Exp(-dt / 0.02f)) : Mathf.Lerp(strain, more, 1f - Mathf.Exp(-dt / 0.09f));
            var shift = back * new Vector3(0f, sink - strain, 0f);
            hips += shift;
            for (var b = 0; b < Bone.Body; b++) At[b] += shift;
            for (var f = 0; f < 2; f++) Limb.Leg(Model, Scale, pose, Turns, At, f == 0 ? Bone.LeftThigh : Bone.RightThigh, back * (goal[f] - rootAt), back * sole[f]);
        }

        static Vector3 Flat(Vector3 v) => new Vector3(v.x, 0f, v.z);

        // 脚下的东西挪了（移动的平台），脚印跟着挪。
        static void Ride(ref Foot foot)
        {
            if (foot.Under == null) return;
            var now = foot.Under.TransformPoint(foot.Spot);
            var way = now - foot.Was;
            foot.Was = now;
            if (way.sqrMagnitude < 1e-8f || way.sqrMagnitude > 1f) return;
            foot.At += Flat(way);
            foot.From += Flat(way);
            foot.Probed += Flat(way);
            foot.Ground += way.y;
            foot.Found += way.y;
            foot.Level += way.y;
        }

        static void Begin(ref Foot foot, Vector3 from, float yaw, float seconds)
        {
            foot.Step = 0f;
            foot.StepTime = seconds;
            foot.From = from;
            foot.FromYaw = yaw;
            foot.Down = false;
        }

        // 站着时身子转开、挪开了，脚一只一只跟上。
        void Shuffle(ref Foot foot, in Foot mate, Vector3 home, float yaw, float dt)
        {
            if (mate.Step >= 0f && mate.Step < 0.75f) return;
            var off = (home - foot.At).magnitude / Scale;
            var turned = Mathf.Abs(Mathf.DeltaAngle(foot.Yaw, yaw));
            var mateOff = mate.Step >= 0f ? 0f : Flat(mate.Loose).magnitude / Scale + Mathf.Abs(mate.LooseYaw) * 0.004f;
            var still = Mathf.Abs(spin) < 20f && Velocity.sqrMagnitude < 0.01f;
            var far = off > 0.1f || turned > 24f;
            // 人停稳以后，差得不多也收回来；坐下的摆得更准一点。
            if (!far && !(still && settle == null && (off > (Pose.Seat ? 0.02f : 0.045f) || turned > (Pose.Seat ? 6f : 11f)))) return;
            if (off + turned * 0.004f + 0.001f < mateOff) return;
            Begin(ref foot, foot.At, foot.Yaw, Mathf.Abs(spin) > 180f || off > 0.3f ? 0.17f : 0.25f);
        }

        // ---------------------------------------------------------------- 坐哪、靠哪

        // Root 可能放在坐面上（布局里的座位点），也可能放在座位底下的地上：和脚前面的地差多少分得出来。
        // 人还在往座位上挪的时候先估着，挪到了再对准。
        void FindSeat(float dt)
        {
            Vector3 at = Root.position, ahead = Root.rotation * Vector3.forward;
            var (top, ground) = Pose.Ground ? (at.y, at.y) : SeatUnder(at);
            var k = settle == null || settleTime <= 0f ? 1f : 1f - Mathf.Exp(-dt / 0.06f);
            seatAt = Mathf.Lerp(seatAt, top, k);
            floorAt = Mathf.Lerp(floorAt, ground, k);
            seat = seatAt - at.y;
            floor = floorAt - at.y;
            // 吧台凳、小摩托：脚搁在横档上、踏板上，不去够地。
            hanging = Pose.Drop > 0f || seat - floor > 0.56f * Tall;
            if (hanging) floor = seat - (Pose.Drop > 0f ? Pose.Drop : 0.47f) * Tall;
            // 坐面多深，往座位上挪的时候就得知道，不然先坐进去再往前蹭；桌子等人停下了才看。骑着车的一直在动，过一会儿也算坐定。
            if (arrived) return;
            seated += dt;
            if (!Pose.Ground) FindEdge(at, ahead);
            var still = (settle == null || settleTime > 0.3f) && Velocity.sqrMagnitude < 0.0025f || seated > 2.5f;
            if (!fresh && !still) return;
            arrived = !fresh;
            if (!Pose.Ground) FindDesk(at, ahead);
        }

        // 坐面多高、脚前面的地多高（世界里）。
        (float Top, float Ground) SeatUnder(Vector3 at)
        {
            Vector3 ahead = Root.rotation * Vector3.forward * Scale, side = Root.rotation * Vector3.right * Scale;
            var ground = float.MaxValue;
            for (var i = 0; i < 3; i++)
            {
                var from = at + ahead * (i == 0 ? 0.42f : 0.3f) + side * ((i - 1) * 0.22f * (i == 0 ? 0f : 1f)) + Vector3.up * 0.1f;
                if (Physics.Raycast(from, Vector3.down, out var hit, 1.4f, Solid, QueryTriggerInteraction.Ignore)) ground = Mathf.Min(ground, hit.point.y);
            }
            if (ground == float.MaxValue) ground = settle != null ? floorAt : at.y;
            // 脚前面和 Root 一样高：不是 Root 在地上，就是沙发太深还没伸出坐面，再往前看看有没有落差。
            for (var z = 0.56f; z < 0.9f && Mathf.Abs(ground - at.y) < 0.1f; z += 0.14f)
                if (Physics.Raycast(at + ahead * z + Vector3.up * 0.1f, Vector3.down, out var hit, 1.1f, Solid, QueryTriggerInteraction.Ignore) && hit.point.y < at.y - 0.25f) ground = hit.point.y;
            var top = ground + SeatHigh;
            if (SeatHeight > 0f) top = at.y + SeatHeight;
            else if (settle != null && Velocity.sqrMagnitude > 0.0025f) top = Mathf.Max(top, at.y);
            else if (at.y - ground > 0.2f) top = at.y;
            // 椅子有碰撞体就坐在它上面；太高的是靠背、桌子，不算。
            else if (Physics.Raycast(at + Vector3.up * 0.75f, Vector3.down, out var hit, 0.6f, Solid, QueryTriggerInteraction.Ignore) && hit.normal.y > 0.7f && hit.point.y - at.y > 0.25f) top = hit.point.y;
            return (top, ground);
        }

        // 坐面往前伸到哪。沙发深，坐在正中小腿就插进去了，往前坐。碰撞体常常不算坐垫，比坐面低几厘米。
        void FindEdge(Vector3 at, Vector3 ahead)
        {
            bool On(float z) => Physics.Raycast(new Vector3(at.x + ahead.x * z, seatAt + 0.12f, at.z + ahead.z * z), Vector3.down, out var hit, 0.24f, Solid, QueryTriggerInteraction.Ignore) && Mathf.Abs(hit.point.y - seatAt) < 0.1f;
            const float Step = 0.08f;
            float calf = CalfBack * Tall, edge = calf;
            perchTo = 0f;
            if (!On(edge)) return;
            while (edge < 0.62f && On(edge + Step)) edge += Step;
            if (edge >= 0.62f) return;                           // 床：腿就搁在上面
            for (var half = Step * 0.5f; half > 0.008f; half *= 0.5f)
                if (On(edge + half)) edge += half;
            perchTo = Mathf.Min(edge + 0.01f - calf, 0.28f * Tall);
        }

        // 面前够得着的桌子、吧台。
        void FindDesk(Vector3 at, Vector3 ahead)
        {
            var had = desk;
            desk = false;
            for (var z = 0.46f; z > 0.3f && !desk && !Pose.Astride; z -= 0.08f)
            {
                if (!Physics.Raycast(new Vector3(at.x, seatAt + 0.6f * Tall, at.z) + ahead * z, Vector3.down, out var hit, 0.44f * Tall, Solid, QueryTriggerInteraction.Ignore) || hit.normal.y < 0.8f) continue;
                desk = true;
                var top = hit.point.y;
                float near = 0.05f, far = z;
                for (var i = 0; i < 6; i++)
                {
                    var mid = (near + far) * 0.5f;
                    if (Physics.Raycast(new Vector3(at.x, top + 0.04f, at.z) + ahead * mid, Vector3.down, 0.08f, Solid, QueryTriggerInteraction.Ignore)) far = mid;
                    else near = mid;
                }
                // 桌子远就往前坐一点，还不够再压身子。
                var gap = far - DeskNear * Tall;
                perchTo = Mathf.Max(perchTo, Mathf.Clamp(gap, 0f, 0.09f));
                deskAt = new Vector3(at.x, top, at.z) + ahead * far;
                bow = Mathf.Clamp((gap - perchTo) * 110f, 0f, 12f);
            }
            if (desk == had) return;
            clip = Pick();
            clipTime = 0f;
            if (settle == null) Ease(0.35f);
        }

        // 面前的台面：一臂之内、膝盖以上胸口以下。
        void FindBar()
        {
            bar = false;
            if (!Pose.Counter && !(Acting != null && Acting.Counter)) return;
            Vector3 at = Root.position + Vector3.up * (1.3f * Tall), ahead = Root.rotation * Vector3.forward;
            for (var z = 0.12f; z < 0.6f && !bar; z += 0.04f)
                if (Physics.Raycast(at + ahead * (z * Tall), Vector3.down, out var hit, 0.78f * Tall, Solid, QueryTriggerInteraction.Ignore) && hit.normal.y > 0.8f)
                    (bar, barTop, barEdge) = (true, hit.point.y, (z - 0.02f) * Tall);
        }

        // 背后的墙：量得到就贴上去，量不到按给的距离。返回胯要往后挪多少。
        float FindWall(float usual)
        {
            var back = Root.rotation * Vector3.back;
            var from = Root.position + Vector3.up * 1.1f * Scale;
            return Physics.Raycast(from, back, out var hit, 0.7f, Solid, QueryTriggerInteraction.Ignore) ? hit.distance - usual * Scale : 0f;
        }

        // ---------------------------------------------------------------- 写回

        void Write(int n)
        {
            for (var b = 0; b < n; b++)
            {
                var bone = bones[b];
                if (bone == null) continue;
                var q = pose[b];
                ref var w = ref written[b];
                if (q.x == w.x && q.y == w.y && q.z == w.z && q.w == w.w) continue;
                w = q;
                bone.localRotation = q;
            }
            bones[0].localPosition = Turn.Back(Model.BaseTurn) * (hips / Scale - Model.BaseAt) / Model.BaseScale;
            armpits.Step();
        }
    }
}
