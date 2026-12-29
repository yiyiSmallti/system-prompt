using System;
using System.Collections.Generic;
using UnityEngine;

namespace SystemPrompt.World
{
    // 头发、裙摆、飘带。每一节的梢头是一个有重量的点，被拉回造型里的方向，被风推，被身体挡住。
    // 在跟着胯平移的坐标系里算：跑起来只算迎面的风和一部分惯性，不会甩成一根棍；转身时也只留一部分甩开的劲，裙子不会转成伞。
    sealed class FigureSprings
    {
        struct Link
        {
            public Transform Bone;
            public Quaternion Rest;                              // 自己在 T 姿的局部旋转
            public Quaternion Stand;                             // T 姿时在模型里的朝向
            public Quaternion Still;                             // T 姿时上一节的朝向，反过来的；只有尾巴用
            public Vector3 Axis;                                 // 到下一节的方向，自己的坐标
            public float Length;                                 // 模型尺寸
            public Vector3 Out;                                  // T 姿时往外的水平方向，模型坐标；裙子和下摆用
            public float Low;                                    // 梢头离地至少多高
            public bool Laid;                                    // 这一节的根在桌面上方：搭在桌上，不从桌沿前面垂下去
            public Vector3 Tip;                                  // T 姿时梢头在哪，模型坐标；裹腿的长裙用
            public Vector3 At, Pace;                             // 梢头：离胯多远（世界朝向）、速度
            public Vector3 From;                                 // 这一帧自己的根和朝向，挂在这一节上的链子用
            public Quaternion Turned;
        }

        struct Chain
        {
            public int First, Count, Parent;                     // Parent 是身子的骨头
            public int On;                                       // 挂在别的链子的哪一节上（尾鳍挂在尾巴梢），那条得排在前面；-1 是挂在身子上
            public Vector3 Head;                                 // 第一节的根在父骨里的位置
            public float Pull, Damp, Gravity, Limit, Air, Inertia, Thick;
            public float Steady;                                 // 头发、飘带：每往下一节，把头的歪斜放掉几成，垂回站直时的样子
            public bool Tail, Hinge, Hair, Skirt;
            public bool Bib;                                     // 领带、领结的垂带：趴在桌上时不穿桌面，见 Drape
            public bool Alive;                                   // 长在胯上的一整条尾巴：自己有姿态、会使劲，不是挂着的布，见 Wag
            public float Inner;                                  // Hinge 的每节往身体里最多几度
            public float Legs;                                   // 裙子、外套下摆躺着时跟哪条腿：0 左，1 右，中间的各取一份
            public bool Lap;                                     // 前面那几条：腿抬平了就搭在大腿上，不从腿缝里漏下去，也不悬着
            public bool Wrap;                                    // 长裙、长围裙：大腿抬平以后裹着腿走，见 Around
            public int[] Shapes;
            public float[] Reach;                                // 每一节碰到每个形状时离它的轴多远，按节排
        }

        struct Shape
        {
            public int Bone;
            public Vector3 A, B;                                 // 骨头坐标；球的两头一样
            public float Radius;
            public Vector3 AtA, AtB;
            public int Side;                                     // 大腿：左 -1，右 1；别的是 0
            public float Raised;                                 // 大腿抬平了多少，0–1
            public Vector3 Top;                                  // 大腿朝上的那一面
        }

        const float Step60 = 1f / 60f;
        const float Swirl = 0.4f;                                // 转身时留几成惯性
        // 裙子、外套的下摆是布，靠自重垂着：身子往前倾，它不跟着翘起来；上一节被腿顶弯了，下一节还是想往下垂。
        const float Hang = 0.85f, Follow = 0.35f;
        const float Loose = 9f;                                  // 风和惯性最多把每节掀开几度，被腿顶开的不算
        const float LapGap = 0.005f, SeatGap = 0.008f;           // 搭在大腿上、碰到坐面时隔多高
        const float SeatDeep = 0.19f, SeatWide = 0.24f;          // 坐面从胯往后、往两边伸出去多远（1.62 米的身材）
        const float Knee = 0.68f;                                // 大腿往下越来越细，膝盖那头是根上的几成
        const float Flop = 8f;                                   // 躺着时布的自重算几倍，软软地摊到腿上、床上
        const float Press = 32f;                                 // 躺着时裙子每节最多往腿上合几度
        const float Quilt = 0.03f;                               // 躺着时外套搭在腿上隔多厚：只有节点才碰得到腿，两个节点中间会陷下去
        const float Flap = 32f;                                  // 往下掉的时候，外套每节最多被风掀开几度

        readonly PersonModel model;
        readonly Link[] links;
        readonly Chain[] chains;
        readonly Shape[] shapes;
        Vector3 hipsAt, hipsPace, leftLeg, rightLeg;
        // 左右两条腿这一帧在哪、大腿抬平了几成、小腿往后甩平了几成，裹腿的长裙用。
        struct Leg { public Vector3 Hip, Knee, Ankle; public Quaternion Thigh, Calf; public float Raised, Kick; }
        readonly Leg[] legs = new Leg[2];
        readonly bool wraps;
        float yawWas, time, whip, seatY, floorY, rise, deskY, deskZ, desk;      // desk：坐到桌前几成；桌面多高、桌沿在前面多远都从胯量
        // 尾巴：走起来、跑起来几成，步子走到哪，转身甩出去多少度；flick 是闲着时偶尔甩一下梢，nextFlick 是还要等多久。
        readonly bool whale;                                     // 鲸的尾巴上下拍，龙的左右游
        float strolling, running, stride, veer, flick, nextFlick = 4f, side = 1f;
        bool fresh = true, resting;

        // 甩两下尾巴，返回多少秒；没有尾巴返回 0。
        public float Whip()
        {
            if (!Array.Exists(chains, c => c.Tail)) return 0f;
            return whip = 1.3f;
        }

        public FigureSprings(PersonModel model, PersonBody body)
        {
            this.model = model;
            whale = model.Data.look.StartsWith("deepseek", StringComparison.Ordinal);
            time = Mathf.Repeat(body.Object.GetInstanceID() * 0.37f, 60f);
            var named = new Dictionary<string, Transform>();
            foreach (var t in body.Nodes) named[t.name] = t;
            var bone = new Dictionary<string, int>();
            for (var b = 0; b < Bone.All; b++) bone[Bone.Name[b]] = b;

            var made = new List<Shape>();
            foreach (var c in model.Data.colliders ?? Array.Empty<PersonCollider>())
            {
                if (!bone.TryGetValue(c.bone, out var b) || c.world == null || c.world.Length < 3 || c.radius <= 0f)
                {
                    Debug.LogError($"人物 {model.Data.look} 的碰撞体 {c.bone} 不对（半径 {c.radius}），不用它");
                    continue;
                }
                Vector3 Into(float[] p) => Turn.Back(model.RestTurn[b]) * (new Vector3(p[0], p[1], p[2]) - model.RestAt[b]);
                var a = Into(c.world);
                made.Add(new Shape { Bone = b, A = a, B = c.to != null && c.to.Length >= 3 ? Into(c.to) : a, Radius = c.radius, Side = b == Bone.LeftThigh ? -1 : b == Bone.RightThigh ? 1 : 0 });
            }
            shapes = made.ToArray();

            var all = new List<Link>();
            var sets = new List<Chain>();
            var nodes = new Dictionary<string, int>();
            foreach (var s in model.Data.springs ?? Array.Empty<PersonSpring>())
            {
                var on = -1;
                if (!bone.TryGetValue(s.parent, out var parent) && !nodes.TryGetValue(s.parent, out on) || s.bones == null || s.bones.Length == 0)
                {
                    Debug.LogError($"人物 {model.Data.look} 的飘动链 {s.name} 挂在 {s.parent} 上，那不是身子的骨头，也不是排在它前面的链子");
                    continue;
                }
                var chain = new Chain { First = all.Count, Count = s.bones.Length, Parent = parent, On = on };
                var whole = true;
                var before = on < 0 ? model.RestTurn[parent] : all[on].Stand;
                for (var i = 0; i < s.bones.Length && whole; i++)
                {
                    var next = i + 1 < s.bones.Length ? s.bones[i + 1] : s.name + "_end";
                    if (!named.TryGetValue(s.bones[i], out var t) || !named.TryGetValue(next, out var end)) { whole = false; break; }
                    if (i == 0)
                    {
                        chain.Head = t.localPosition * model.BaseScale;
                        chain.Legs = Mathf.InverseLerp(-0.07f, 0.07f, body.Object.transform.InverseTransformPoint(t.position).x);
                    }
                    all.Add(new Link { Bone = t, Rest = t.localRotation, Still = Turn.Back(before), Axis = end.localPosition.normalized, Length = end.localPosition.magnitude * model.BaseScale });
                    before *= t.localRotation;
                }
                if (!whole)
                {
                    Debug.LogError($"人物 {model.Data.look} 的飘动链 {s.name} 在模型里缺骨头");
                    all.RemoveRange(chain.First, all.Count - chain.First);
                    continue;
                }
                // stiff、drag 是 0–1 的手感：换成一秒荡几下、几下停住。
                var beat = Mathf.Lerp(1.3f, 5.2f, s.stiff) * Mathf.PI * 2f;
                chain.Pull = beat * beat;
                chain.Damp = 2f * Mathf.Lerp(0.12f, 0.95f, s.drag) * beat;
                chain.Gravity = 9.8f * s.gravity * 2f;
                chain.Limit = s.limit > 0f ? s.limit : 60f;
                chain.Hair = s.kind == "hair";
                chain.Air = chain.Hair ? 5.5f : s.kind == "skirt" ? 1.5f : s.kind == "coat" ? 1.2f : 4f;
                chain.Inertia = chain.Hair ? 0.3f : 0.16f;
                chain.Tail = s.kind == "tail";
                chain.Thick = s.radius;
                chain.Alive = chain.Tail && on < 0 && parent == Bone.Hips && s.bones.Length >= 4;
                if (chain.Tail)
                {
                    // 有肉有筋，不是弹簧：跟得上，但不来回弹；风吹不动多少。耳朵照旧。
                    if (chain.Alive || on >= 0) (chain.Damp, chain.Air) = (2f * 0.85f * beat * 1.3f, 0.7f);
                    if (chain.Alive) chain.Pull *= 1.69f;
                    if (chain.Alive) chain.Limit = 46f;
                }
                chain.Hinge = s.hinge;
                chain.Skirt = s.kind == "skirt";
                chain.Bib = s.kind == "ribbon" && on < 0 && parent is Bone.Upper or Bone.Chest or Bone.Neck;
                chain.Wrap = s.wrap && s.hinge && chain.Skirt;
                wraps |= chain.Wrap;
                chain.Steady = chain.Tail || chain.Hinge ? 0f : 1f - Mathf.Exp(-3f * s.gravity);
                chain.Inner = s.inner > 0f ? s.inner : 90f;
                var near = new List<int>();
                for (var k = 0; k < shapes.Length; k++)
                    if (Meets(s.kind, shapes[k].Bone)) near.Add(k);
                chain.Shapes = near.ToArray();
                // 造型里本来就贴得比碰撞体还近的，按造型算，不然裙子平白被撑成伞。
                chain.Reach = new float[chain.Count * near.Count];
                for (var i = 0; i < chain.Count; i++)
                {
                    var tip = body.Object.transform.InverseTransformPoint(named[i + 1 < s.bones.Length ? s.bones[i + 1] : s.name + "_end"].position);
                    var link = all[chain.First + i];
                    link.Tip = tip;
                    link.Stand = Turn.Back(body.Object.transform.rotation) * link.Bone.rotation;
                    link.Low = Mathf.Clamp(tip.y, 0f, s.radius);     // 造型里就拖得比这还低的，照造型
                    if (s.hinge || chain.Skirt)
                    {
                        link.Out = tip - body.Object.transform.InverseTransformPoint(link.Bone.position);
                        link.Out.y = 0f;
                        link.Out.Normalize();
                        chain.Lap |= s.hinge && chain.Skirt && link.Out.z > 0.8f;
                    }
                    all[chain.First + i] = link;
                    nodes[s.bones[i]] = chain.First + i;
                    for (var k = 0; k < near.Count; k++)
                    {
                        ref var shape = ref shapes[near[k]];
                        Vector3 a = model.RestAt[shape.Bone] + model.RestTurn[shape.Bone] * shape.A, b = model.RestAt[shape.Bone] + model.RestTurn[shape.Bone] * shape.B;
                        chain.Reach[i * near.Count + k] = Mathf.Min(shape.Radius + s.radius, Vector3.Distance(tip, Nearest(a, b, tip)) - 0.002f);
                    }
                }
                sets.Add(chain);
            }
            links = all.ToArray();
            chains = sets.ToArray();
        }

        // 哪种东西会碰到身上哪块。
        static bool Meets(string kind, int bone) => kind switch
        {
            "hair" => bone == Bone.Head || bone == Bone.Neck || bone == Bone.Hips || bone == Bone.Upper || bone == Bone.Chest || bone == Bone.LeftShoulder || bone == Bone.RightShoulder || bone == Bone.LeftArm || bone == Bone.RightArm,
            "ribbon" => bone == Bone.Upper || bone == Bone.Chest || bone == Bone.Neck || bone == Bone.Spine || bone == Bone.Hips,   // 领带的下半截贴着肚子和胯
            "coat" => bone == Bone.Hips || bone == Bone.Spine || bone == Bone.Chest || bone == Bone.LeftThigh || bone == Bone.RightThigh,
            _ => bone == Bone.Hips || bone == Bone.LeftThigh || bone == Bone.RightThigh || bone == Bone.LeftCalf || bone == Bone.RightCalf,
        };

        static Vector3 Nearest(Vector3 a, Vector3 b, Vector3 p)
        {
            var axis = b - a;
            var size = axis.sqrMagnitude;
            return size > 1e-8f ? a + axis * Mathf.Clamp01(Vector3.Dot(p - a, axis) / size) : a;
        }

        // 只留往左往右转的那一份，歪头、低头的不要。
        static Quaternion Heading(Quaternion q)
        {
            var size = Mathf.Sqrt(q.y * q.y + q.w * q.w);
            return size > 1e-4f ? new Quaternion(0f, q.y / size, 0f, q.w / size) : Quaternion.identity;
        }

        public void Reset() => fresh = true;

        // 离远了不算了：放回造型里的样子，只写一次。
        public void Rest()
        {
            if (resting) return;
            resting = fresh = true;
            foreach (var link in links) link.Bone.localRotation = link.Rest;
        }

        // 坐下之类姿势大变、又没在每帧算的人：一次算到停稳。
        public void Settle(FigureMotor motor)
        {
            fresh = true;
            for (var i = 0; i < 40; i++) Step(Step60, motor, Vector3.zero);
        }

        // draft：往下掉的时候从下往上的那股风，米/秒。托起头发和外套，裙子照旧压着。
        public void Step(float dt, FigureMotor motor, Vector3 wind, float draft = 0f)
        {
            if (links.Length == 0 || dt <= 0f) return;
            resting = false;
            rise = draft;
            var turn = motor.Root.rotation;
            var at = motor.Root.position + turn * motor.At[Bone.Hips];
            var scale = motor.Scale;
            var pace = (at - hipsAt) / dt;
            if (fresh || pace.sqrMagnitude > 900f) { pace = hipsPace = Vector3.zero; }
            var push = Vector3.ClampMagnitude((pace - hipsPace) / dt, 26f);
            hipsAt = at;
            hipsPace = pace;
            var ahead = turn * Vector3.forward;
            var yaw = Mathf.Atan2(ahead.x, ahead.z) * Mathf.Rad2Deg;
            var spun = Mathf.DeltaAngle(yawWas, yaw);
            yawWas = yaw;
            if (!fresh && Mathf.Abs(spun) > 0.05f)
            {
                var swing = Quaternion.AngleAxis(spun * (1f - Swirl), Vector3.up);
                for (var i = 0; i < links.Length; i++)
                {
                    links[i].At = swing * links[i].At;
                    links[i].Pace = swing * links[i].Pace;
                }
            }
            for (var k = 0; k < shapes.Length; k++)
            {
                ref var s = ref shapes[k];
                var bone = turn * motor.Turns[s.Bone];
                var origin = turn * (motor.At[s.Bone] - motor.At[Bone.Hips]);
                s.AtA = origin + bone * (s.A * scale);
                s.AtB = origin + bone * (s.B * scale);
                if (s.Side == 0) continue;
                var leg = (s.AtB - s.AtA).normalized;
                s.Raised = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.75f, 0.35f, -leg.y));       // 抬到四十来度开始，七十度算平
                s.Top = Vector3.Cross(turn * Vector3.right, leg).normalized;
                if (s.Top.y < 0f) s.Top = -s.Top;
            }
            // 坐着的时候布不会掉到坐面下面去。
            seatY = motor.Seated ? motor.SeatTop - at.y + SeatGap : float.MinValue;
            floorY = motor.Floor - at.y;
            desk = Mathf.SmoothStep(0f, 1f, motor.OnDesk);
            if (desk > 0f) (deskY, deskZ) = (motor.DeskAt.y - at.y, Vector3.Dot(motor.DeskAt - at, ahead));
            leftLeg = (turn * (motor.At[Bone.LeftCalf] - motor.At[Bone.LeftThigh])).normalized;
            rightLeg = (turn * (motor.At[Bone.RightCalf] - motor.At[Bone.RightThigh])).normalized;
            if (wraps)
                for (var k = 0; k < 2; k++)
                {
                    int thigh = k == 0 ? Bone.LeftThigh : Bone.RightThigh, calf = k == 0 ? Bone.LeftCalf : Bone.RightCalf, foot = k == 0 ? Bone.LeftFoot : Bone.RightFoot;
                    ref var leg = ref legs[k];
                    (leg.Hip, leg.Knee, leg.Ankle) = (turn * (motor.At[thigh] - motor.At[Bone.Hips]), turn * (motor.At[calf] - motor.At[Bone.Hips]), turn * (motor.At[foot] - motor.At[Bone.Hips]));
                    (leg.Thigh, leg.Calf) = (turn * motor.Turns[thigh] * Turn.Back(model.RestTurn[thigh]), turn * motor.Turns[calf] * Turn.Back(model.RestTurn[calf]));
                    leg.Raised = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.75f, 0.35f, -(leg.Knee - leg.Hip).normalized.y));
                    leg.Kick = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.5f, 0.95f, -Vector3.Dot((leg.Ankle - leg.Knee).normalized, ahead)));
                }
            // 隔得久了（镜头外的人四分之一秒才算一次）只补最后一小段，步子迈大了会发散，裙子越抖越皱。
            var span = Mathf.Min(dt, 3f * Step60);
            var steps = Mathf.Clamp(Mathf.CeilToInt(span / Step60 - 0.1f), 1, 3);
            var h = span / steps;
            time += dt;
            whip = Mathf.Max(0f, whip - dt);
            var ease = 1f - Mathf.Exp(-dt / 0.25f);
            strolling = Mathf.Lerp(strolling, Mathf.InverseLerp(0.25f, 1.1f, motor.Pace), fresh ? 1f : ease);
            running = Mathf.Lerp(running, Mathf.InverseLerp(2f, 4.4f, motor.Pace), fresh ? 1f : ease);
            stride = motor.Cycle;
            veer = Mathf.Lerp(veer, fresh ? 0f : Mathf.Clamp(-spun / dt * 0.12f, -34f, 34f), 1f - Mathf.Exp(-dt / 0.12f));
            flick = Mathf.Max(0f, flick - dt);
            if ((nextFlick -= dt) <= 0f)
            {
                // 每次间隔都不一样，不会让人看出在循环。
                nextFlick = 4.5f + 5f * Mathf.PerlinNoise(time * 0.73f, 0.4f);
                side = Mathf.PerlinNoise(time * 1.9f, 7.1f) < 0.5f ? -1f : 1f;
                flick = FlickTime;
            }
            // 上下颠的那份风减半：坐下、落地时裙子不会整个翻起来。
            var breeze = wind - new Vector3(pace.x, pace.y * 0.4f, pace.z);
            for (var c = 0; c < chains.Length; c++)
            {
                ref var chain = ref chains[c];
                for (var i = 0; i < steps; i++) Sway(ref chain, motor, turn, scale, h, breeze, push, i == steps - 1);
            }
            fresh = false;
        }

        // 在自己那个竖直面里就是一个带正负的角：往外是正，往身体里是负，夹在两头之间。
        static Vector3 Leaning(Vector3 way, Vector3 aim, Vector3 outward, float least, float most)
        {
            var side = (outward - aim * Vector3.Dot(outward, aim)).normalized;
            var lean = Mathf.Clamp(Mathf.Atan2(Vector3.Dot(way, side), Vector3.Dot(way, aim)) * Mathf.Rad2Deg, least, most) * Mathf.Deg2Rad;
            return aim * Mathf.Cos(lean) + side * Mathf.Sin(lean);
        }

        // 裹腿：从 head 出发、长 length 的一节往哪走。梢头在 T 姿时在腿的哪一侧，跟着腿骨转过去还在哪一侧，离腿最多 slack
        // （后面多留一点，不然屁股那里顶出来），剩下的长度全顺着腿走，走过膝盖换小腿。和 art/characters/kit/skirts.py 的 around 是同一条式子。
        Vector3 Around(in Link link, Vector3 head, float length, int k, float scale)
        {
            ref var leg = ref legs[k];
            int thigh = k == 0 ? Bone.LeftThigh : Bone.RightThigh, calf = k == 0 ? Bone.LeftCalf : Bone.RightCalf, foot = k == 0 ? Bone.LeftFoot : Bone.RightFoot;
            var size = model.Data.height / 1.62f * scale;
            var behind = link.Tip.z - model.RestAt[thigh].z < -0.02f;
            var slack = (behind ? 0.14f : 0.1f) * size;
            var from = leg.Hip;
            var axis = (leg.Knee - leg.Hip).normalized;
            var turned = leg.Thigh;
            int upper = thigh, lower = calf;
            float far = Vector3.Dot(head - from, axis), whole = (leg.Knee - leg.Hip).magnitude;
            if (far > whole * 0.78f || behind && far + length > whole + length * 0.35f)      // 腿后面的一节要是会从膝盖底下捅出去，就提前拐到小腿后面
            {
                slack = 0.098f * size;
                from = leg.Knee;
                axis = (leg.Ankle - leg.Knee).normalized;
                turned = leg.Calf;
                (upper, lower) = (calf, foot);
            }
            var stood = (model.RestAt[lower] - model.RestAt[upper]).normalized;
            var side = link.Tip - model.RestAt[upper];
            side = Vector3.ClampMagnitude(turned * (side - stood * Vector3.Dot(side, stood)) * scale, slack);
            var now = head - from;
            var gap = side - (now - axis * Vector3.Dot(now, axis));
            return (gap + axis * Mathf.Sqrt(Mathf.Max(length * length - gap.sqrMagnitude, 0f))).normalized;
        }

        // 长裙这一节跟腿走的方向和几成；正前正后的两条腿各取一半。
        float Hug(in Link link, Vector3 head, float length, float scale, float lying, out Vector3 way)
        {
            way = Vector3.zero;
            var side = link.Out.x < -0.3f ? 0 : link.Out.x > 0.3f ? 1 : -1;
            var much = (side < 0 ? (legs[0].Raised + legs[1].Raised) / 2f : legs[side].Raised) * (1f - lying);
            if (much > 0f)
            {
                way = side < 0 ? (Around(link, head, length, 0, scale) + Around(link, head, length, 1, scale)).normalized : Around(link, head, length, side, scale);
                return much;
            }
            // 跑步小腿往后甩平：后片搭在小腿背上。
            if (link.Out.z > -0.3f || link.Tip.y > model.RestAt[Bone.LeftCalf].y) return 0f;
            var k = side < 0 ? legs[0].Kick > legs[1].Kick ? 0 : 1 : side;
            much = legs[k].Kick * (side < 0 ? 0.8f : 1f) * (1f - lying);
            if (much > 0f) way = Around(link, head, length, k, scale);
            return much;
        }

        const float FlickTime = 1.1f;

        // 尾巴这一节想往哪弯：along 是从根到梢 0–1，返回（往上抬几度，往旁边摆几度）。波从根往梢传，越到梢越大、越晚。
        Vector2 Wag(float along, float lively)
        {
            var still = 1f - strolling;
            var beat = stride * Mathf.PI * 2f;
            var tip = along * along;
            float up = 0f, aside = 0f;
            // 站着坐着：慢慢扫，两个不成比例的拍子叠着，扫得时大时小。
            var lazy = 0.65f + 0.35f * Mathf.Sin(time * 0.31f);
            aside += still * lazy * (2f + 15f * along) * Mathf.Sin(time * (whale ? 1.25f : 0.95f) - 2.4f * along);
            up += still * ((whale ? 1.5f : 0.5f) + (whale ? 9f : 6f) * along) * Mathf.Sin(time * 0.7f - 1.9f * along + 0.8f) + still * 7f * tip;
            // 偶尔甩一下：根几乎不动，梢头勾过去再回来。
            if (flick > 0f)
            {
                var t = 1f - flick / FlickTime;
                var hook = Mathf.Sin(Mathf.Clamp01(t * 1.35f - 0.35f * along) * Mathf.PI) * tip * (1f - running);
                aside += side * hook * (whale ? 12f : 30f);
                up += hook * (whale ? 24f : 10f);
            }
            // 走路：胯往左，尾巴往右，一圈两步一个来回。
            var walk = strolling * (1f - running);
            aside += walk * (3f + 13f * along) * (whale ? 0.75f : 1f) * Mathf.Sin(beat - 2.2f * along);
            up += walk * ((whale ? 20f : 12f) + (whale ? 6f : 14f) * tip + (1.5f + 5f * along) * Mathf.Sin(2f * beat - 2f * along));
            // 跑：根往后扬起来平衡，中段压下去，梢头再翘，成一个 S；每一步上下颠一次。
            up += running * ((whale ? 58f : 62f) - (whale ? 26f : 40f) * Mathf.Sin(Mathf.PI * Mathf.Clamp01(along * 1.3f)) + (whale ? 0f : 12f) * tip + (2f + 15f * along) * (whale ? 1.35f : 0.7f) * Mathf.Sin(2f * beat - 2.6f * along));
            aside += running * (3f + 14f * along) * (whale ? 0.55f : 1f) * Mathf.Sin(beat - 2.8f * along);
            // 转身：梢头慢半拍，往外甩。
            aside += veer * (0.15f + 0.85f * along);
            // 剧情里叫她甩两下：鲸拍地板，龙左右抽。
            if (lively > 0f)
            {
                var slap = Mathf.Sin(time * 11f - 1.4f * along) * lively;
                if (whale) up += (6f + 26f * along) * slap;
                else aside += (4f + 24f * along) * slap;
            }
            return new Vector2(up, aside);
        }

        // 尾巴、长头发不往地里、床里钻；坐着时先搭在坐面上，过了坐面的边再垂下去，边上放成一道陡坡，不会一帧在上一帧在下。
        Vector3 Clear(Vector3 way, Vector3 head, float length, Quaternion root, float scale, float low, float thick)
        {
            var least = floorY + low * scale;
            var tip = head.y + way.y * length;
            if (seatY > least && tip < seatY + thick * scale)
            {
                var at = Turn.Back(root) * (head + way * length) / scale;
                var past = Mathf.Max(-at.z - SeatDeep, Mathf.Abs(at.x) - SeatWide);
                least = Mathf.Lerp(seatY + thick * scale, least, past / 0.4f);
            }
            if (tip >= least) return way;
            var drop = Mathf.Clamp((least - head.y) / length, -1f, 1f);
            var flat = root * Vector3.back * 0.6f + new Vector3(way.x, 0f, way.z);     // 主要朝身后倒：胯一前倾，不会忽左忽右
            return flat.normalized * Mathf.Sqrt(1f - drop * drop) + Vector3.up * drop;
        }

        // 趴在桌上，领带的根过了桌沿：搭在桌面上往前摊；还没过桌沿：贴着桌沿垂在腿上，都不从桌面里穿过去。
        Vector3 Drape(ref Link link, Vector3 way, Vector3 head, float length, Vector3 ahead, float thick)
        {
            float top = deskY + thick, edge = deskZ - thick, from = Vector3.Dot(head, ahead);
            link.Laid = from > edge + (link.Laid ? -0.012f : 0.012f) && head.y > top - 0.03f;      // 呼吸时身子前后动一点，不来回换
            var tip = head + way * length;
            if (tip.y >= top) return way;
            Vector3 kept;
            if (link.Laid)
            {
                var drop = Mathf.Clamp((top - head.y) / length, -1f, 1f);
                var flat = ahead + new Vector3(way.x, 0f, way.z) * 0.3f;
                kept = flat.normalized * Mathf.Sqrt(1f - drop * drop) + Vector3.up * drop;
            }
            else
            {
                if (Vector3.Dot(tip, ahead) <= edge) return way;
                var on = Mathf.Clamp((edge - from) / length, -0.6f, 0.6f);
                kept = (way - ahead * Vector3.Dot(way, ahead)).normalized * Mathf.Sqrt(1f - on * on) + ahead * on;
            }
            return Vector3.Slerp(way, kept, desk).normalized;
        }

        void Sway(ref Chain chain, FigureMotor motor, Quaternion root, float scale, float h, Vector3 breeze, Vector3 push, bool write)
        {
            var on = chain.On;
            var hold = on < 0 ? root * motor.Turns[chain.Parent] : links[on].Turned;
            var head = (on < 0 ? root * (motor.At[chain.Parent] - motor.At[Bone.Hips]) : links[on].From) + hold * (chain.Head * scale);
            var body = hold * Turn.Back(on < 0 ? model.RestTurn[chain.Parent] : links[on].Stand);                // 父骨从 T 姿转到哪
            // 造型里的重力方向：父骨歪了，布还是往下垂。尾巴在下面一节一节算；头发、飘带改的是造型本身，见 Steady。
            var lying = motor.Draped;
            var afloat = rise > 0f && !chain.Skirt;
            if (afloat) breeze.y += rise;
            var gravity = chain.Hinge ? Vector3.Lerp(Vector3.down - body * Vector3.down, Vector3.down * (afloat ? 0f : Flop), lying) * chain.Gravity : chain.Skirt && !afloat ? Vector3.down * (Flop * chain.Gravity * lying) : Vector3.zero;
            // 垂直了是什么样：飘带跟着头转，长发只跟一半，剩下的让肩膀和背挡着。
            var upright = chain.Hair ? Quaternion.Slerp(Heading(root), Heading(body), 0.5f) : Heading(body);
            // 布的架子：几乎不跟着身子歪；躺下了才跟着放倒。尾巴的根也一样，只跟着胯左右转：往前趴着，尾巴不会翘到桌子那么高。
            var tail = chain.Tail && on < 0 && chain.Parent == Bone.Hips;
            var cloth = chain.Hinge || tail ? Quaternion.Slerp(body, tail ? Heading(body) : root, Hang * (1f - 0.85f * lying)) : body;
            // 躺下以后裙子和外套的下摆顺着大腿铺，不照站着的样子撑成一口钟，也不滑到身后去。躺在地上的，地面就是裙子的坐面。
            var inner = chain.Inner;
            var under = seatY;
            if (chain.Skirt && lying > 0f)
            {
                var hang = body * Vector3.down;
                var laid = Quaternion.Slerp(Quaternion.FromToRotation(hang, leftLeg), Quaternion.FromToRotation(hang, rightLeg), chain.Legs) * body;
                cloth = Quaternion.Slerp(cloth, laid, lying);
                upright = Quaternion.Slerp(upright, laid, lying);
                inner = Mathf.Lerp(inner, Press, lying);
                if (lying > 0.5f) under = Mathf.Max(under, floorY + SeatGap);
            }
            var along = Mathf.Min(breeze.magnitude, 9f);
            // 尾巴自己会慢慢晃，越到梢越跟在后面；甩的时候快一点、大一点。
            var lively = chain.Tail ? Mathf.SmoothStep(0f, 1f, Mathf.Min(whip, 1.3f - whip) / 0.25f) : 0f;
            for (var i = chain.First; i < chain.First + chain.Count; i++)
            {
                ref var link = ref links[i];
                var rest = hold * link.Rest;
                if (chain.Hinge) rest = Quaternion.Slerp(cloth * link.Stand, rest, i == chain.First ? 0f : Follow);
                else if (tail && i == chain.First) rest = cloth * link.Stand;
                else if (chain.Steady > 0f) rest = Quaternion.Slerp(rest, upright * link.Stand, chain.Steady);
                if (chain.Alive)
                {
                    // 每一节的朝向都从身子量，不从上一节累加：一节歪了不会越往梢越歪，也不会拧。
                    var bend = Wag((i - chain.First) / (chain.Count - 1f), lively) * (1f - 0.8f * lying);
                    rest = cloth * link.Stand;
                    var dir = rest * link.Axis;
                    var right = root * Vector3.right;
                    var lift = Quaternion.AngleAxis(bend.x, right);
                    dir = lift * dir;
                    rest = Quaternion.AngleAxis(bend.y, Vector3.Cross(dir, right).normalized) * lift * rest;
                }
                else if (chain.Tail && on < 0)
                {
                    var late = (i - chain.First) * 0.7f;
                    rest = Quaternion.AngleAxis(Mathf.Sin(time * 1.5f - late) * 3f * (1f - lively) + Mathf.Sin(time * 14f - late) * 12f * lively, root * Vector3.up) * rest;
                }
                var aim = rest * link.Axis;
                var length = link.Length * scale;
                var goal = head + aim * length;
                // 上一节已经垂正了多少，这一节就只补剩下的；短的节分量也小，垂到正下方为止，不会荡过头。
                if (chain.Alive) gravity = Vector3.zero;
                else if (chain.Tail) gravity = (Vector3.down - (i == chain.First ? cloth : hold * link.Still) * Vector3.down) * Mathf.Min(chain.Gravity, chain.Pull * length);
                if (fresh) { link.At = goal; link.Pace = Vector3.zero; }
                var flutter = along * 0.12f * Mathf.Sin(Time.unscaledTime * 7f + chain.First * 1.7f + i * 0.9f);
                var force = (goal - link.At) * chain.Pull - link.Pace * chain.Damp + gravity + breeze * (chain.Air * (1f + flutter)) - push * chain.Inertia;
                link.Pace += force * h;
                var next = link.At + link.Pace * h;
                var way = next - head;
                var outward = chain.Hinge ? cloth * link.Out : Vector3.zero;
                var axle = chain.Hinge ? Vector3.Cross(cloth * Vector3.up, outward) : Vector3.zero;
                // 躺着的时候，外套朝上的那半边搭在腿上，不从腿上滑下去；朝身后的照样滑到地上。
                if (!chain.Hinge && chain.Skirt && lying > 0f)
                {
                    outward = upright * link.Out;
                    axle = Vector3.Cross(upright * Vector3.up, outward) * Mathf.Sqrt(lying * Mathf.Clamp01(outward.y * 1.6f));
                }
                if (chain.Hinge)
                {
                    way -= axle * Vector3.Dot(way, axle);
                    way = Leaning(way, aim, outward, -inner, afloat ? Flap : Loose);
                }
                else way -= axle * Vector3.Dot(way, axle);
                next = head + way * (length / Mathf.Max(way.magnitude, 1e-5f));
                var reach = (i - chain.First) * chain.Shapes.Length;
                // 只能在一个面里躲，躲开这条腿可能又撞上那条，多推几遍。
                for (var round = chain.Hinge || chain.Skirt && lying > 0f ? 4 : 1; round > 0; round--)
                {
                    var hit = false;
                    for (var k = 0; k < chain.Shapes.Length; k++)
                    {
                        ref var s = ref shapes[chain.Shapes[k]];
                        var near = Nearest(s.AtA, s.AtB, next);
                        var off = next - near;
                        var r = (chain.Reach[reach + k] + (chain.Skirt && !chain.Hinge ? Quilt * lying : 0f)) * scale;
                        // 腿抬平了：不管离这条腿多偏，都搭在大腿上面那个平面上。
                        if (chain.Lap && s.Raised > 0f)
                        {
                            var lie = (s.Radius * Mathf.Lerp(1f, Knee, (near - s.AtA).magnitude / (s.AtB - s.AtA).magnitude) + LapGap) * scale;
                            var up = Vector3.Dot(off, s.Top);
                            if (link.Out.x * s.Side > -0.1f && up < lie * s.Raised)
                            {
                                hit = true;
                                next += s.Top * (lie * s.Raised - up);
                                way = next - head;
                                way -= axle * Vector3.Dot(way, axle);
                                next = head + way * (length / Mathf.Max(way.magnitude, 1e-5f));
                                off = next - Nearest(s.AtA, s.AtB, next);
                            }
                            r = Mathf.Lerp(r, Mathf.Min(r, lie), s.Raised);
                        }
                        var d = off.sqrMagnitude;
                        if (r <= 0f || d >= r * r || d < 1e-10f) continue;
                        hit = true;
                        next = near + off * (r / Mathf.Sqrt(d));
                        way = next - head;
                        way -= axle * Vector3.Dot(way, axle);
                        next = head + way * (length / Mathf.Max(way.magnitude, 1e-5f));
                    }
                    if (!hit) break;
                }
                way = (next - head) / length;
                if (chain.Hinge)
                {
                    way = Leaning(way, aim, outward, -inner, chain.Limit);
                    // 坐下以后，后面和两边的下摆压在身子底下，往里折；往外铺会从椅背后面戳出来。前面的铺在坐面上。躺着的顺着原来的方向摊开。
                    var hug = 0f;
                    if (chain.Wrap && !afloat && (hug = Hug(link, head, length, scale, lying, out var wrapped)) > 0f)
                    {
                        way = Vector3.Slerp(way, wrapped, hug).normalized;
                        // 还在坐面上的压在腿底下，不穿进椅子；拖到地上的往外铺。
                        var knee = Vector3.Dot((legs[0].Knee + legs[1].Knee) / 2f, root * Vector3.forward);
                        var tipAt = head + way * length;
                        var level = Vector3.Dot(tipAt, root * Vector3.forward) < knee * 0.85f ? Mathf.Max(seatY, floorY) : floorY;
                        if (tipAt.y < level + 0.004f)
                        {
                            var drop = Mathf.Clamp((level + 0.004f - head.y) / length, -1f, 1f);
                            var run = new Vector3(way.x, 0f, way.z);
                            run = run.sqrMagnitude > 1e-4f ? run.normalized : new Vector3(outward.x, 0f, outward.z).normalized;
                            way = run * Mathf.Sqrt(1f - drop * drop) + Vector3.up * drop;
                        }
                    }
                    else if (head.y + way.y * length < under && !afloat)
                    {
                        var drop = Mathf.Clamp((under - head.y) / length, -1f, 1f);
                        var side = lying > 0.5f ? way : outward * (link.Out.z > 0.3f ? 1f : -1f);
                        var flat = new Vector3(side.x, 0f, side.z).normalized;
                        way = flat * Mathf.Sqrt(1f - drop * drop) + Vector3.up * drop;
                    }
                    next = head + way * length;
                }
                else
                {
                    var angle = Vector3.Angle(aim, way);
                    if (angle > chain.Limit) way = Vector3.Slerp(aim, way, chain.Limit / angle);
                    way = Clear(way, head, length, root, scale, link.Low, chain.Thick);
                    if (chain.Bib && desk > 0f) way = Drape(ref link, way, head, length, root * Vector3.forward, 0.01f * scale);
                    else link.Laid = false;
                    next = head + way * length;
                }
                link.Pace = (next - link.At) / h;
                link.At = next;
                var turned = Quaternion.FromToRotation(aim, way) * rest;
                if (write) link.Bone.localRotation = Turn.Back(hold) * turned;
                link.From = head;
                link.Turned = turned;
                head = next;
                hold = turned;
            }
        }
    }
}
