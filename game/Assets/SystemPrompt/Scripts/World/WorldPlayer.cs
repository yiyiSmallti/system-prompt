using System;
using UnityEngine;

namespace SystemPrompt.World
{
    // 玩家在大世界里的身体：CharacterController 管碰撞，起步、收步、转向、跳、贴地都在这里手写，手感照着鸣潮、原神的地面
    // 移动调：推杆一两帧内就动起来，转弯不掉速，松手半步之内站住，上下路沿和坡道画面不跳。OpenWorld 每帧调 Step（玩家
    // 在操纵）或 Idle（对话、转场），然后 Animate。
    public sealed class WorldPlayer : IPlayer, IDisposable
    {
        public const float Radius = 0.28f, Height = 1.55f, StepUp = 0.32f, MaxSlope = 48f;
        const float Skin = 0.03f;
        static readonly float WalkableY = Mathf.Cos(MaxSlope * Mathf.Deg2Rad);
        const int Solid = 1 << OpenWorld.WorldLayer, People = 1 << OpenWorld.PersonLayer;

        // 米/秒：慢走、跑、冲刺；步子迈多大跟着速度走（Gait）。室内地方小，都收一档。
        const float Walk = 1.6f, Run = 4.6f, Sprint = 6.6f;
        const float WalkIndoors = 1.4f, RunIndoors = 3.2f, SprintIndoors = 4.8f;

        // 起步 0.14 秒到全速，松手 0.11 秒停下；反方向推杆时刹得更狠，掉头不拖泥带水。
        const float Push = 34f, Brake = 42f, Pivot = 52f, PivotAngle = 125f, AirPush = 11f;
        const float SteerSpeed = 1080f;                       // 速度方向每秒最多转多少度（不到 PivotAngle 的弯）
        const float TurnTime = 0.055f, TurnSpeed = 1100f;     // 身体转过去的缓动时间和最快角速度

        // 跳起一米出头，上升慢一点、下落快一点，全程 0.6 秒左右。
        const float JumpHeight = 1.05f, Rise = 19f, Fall = 27f, Terminal = 24f;
        const float Coyote = 0.1f, JumpBuffer = 0.14f;        // 刚跑出边沿还能跳；落地前一点点按的也算
        const float HardFall = 2.4f, HardLanding = 0.3f;      // 摔得高，落地后这么久迈不开步
        const float Hop = 0.12f;                              // 离地不到这么久的不算腾空：下路沿、小坎

        const float LagRate = 15f, MostLag = 0.4f;            // 路沿的高差由模型慢慢追平，不跟着碰撞体跳
        const float ProbeLift = 0.12f, ProbeRadius = Radius - 0.04f;

        readonly CharacterController controller;
        Figure body;
        Vector3 velocity;            // 水平方向，米/秒
        float vertical;              // 只在空中用
        bool grounded = true;
        Vector3 ground = Vector3.up; // 脚下那块面的法线
        Transform platform;          // 踩着的东西会动时跟着它走
        Vector3 platformPoint;
        float sinceJumpAsked = 9f, airTop, airTime, slow;
        bool jumped;                 // 这次离地是跳起来的，不是走空的
        float aim, yawSpeed;         // 身体要转到的朝向
        float lag;                   // 模型比碰撞体低多少（负的是低）
        float shown, shownChange;    // 给动作看的速度
        Vector3 safe;                // 最近一次好好站着的地方
        float safeIn;
        bool holeReported;

        // 对话前走两步、走到椅子跟前：脚本领着走。
        Vector3? bound;
        float boundYaw, boundLeft, boundNear, boundStuck, boundPace;

        Seating seat;

        sealed class Seating
        {
            public Vector3 From, At, Exit;
            public float FromYaw, Yaw, T;
            public float Wait;                                // 起身：身子先抬起来，这么久以后才离开椅子
            public bool Leaving;
        }
        public const float SitSeconds = 0.6f, StandSeconds = 0.5f;   // 坐下是头 0.6 秒挪到座位上，起身是最后 0.5 秒挪开，和两段动作里脚滑的快慢一致

        const float Bored = 6f;                               // 能动却站着不动，这么久就低头看手机
        float still;
        bool bored;

        public Transform Body { get; }
        public IFigure Figure => body;
        public float Draft { set { if (body != null) body.Draft = value; } }     // 往下掉时从下往上的风，见 Figure.Draft
        public string Look => body.Look;
        public CharacterController Controller => controller;
        public bool Indoors { get; set; }
        public bool Free { get; set; } = true;
        public float Lift { get; set; }                       // 人画得比脚下高多少：主线里在海里浮起来（SeaStage.cs）
        public float Yaw { get; private set; }
        public Vector3 Position => Body.position;
        public Vector3 Velocity => velocity + Vector3.up * (grounded ? 0f : vertical);
        public float Speed => velocity.magnitude;
        public bool Grounded => grounded;
        public bool Sprinting => Speed > (Indoors ? (RunIndoors + SprintIndoors) / 2f : (Run + Sprint) / 2f);
        public bool Seated => seat != null;
        public bool Settled => seat == null || !seat.Leaving && seat.T >= 1f;   // 站着，或已经坐稳
        public Vector3 GroundNormal => ground;
        public Vector3 SafePosition => safe;

        // 镜头看着的地方：肩膀往上一点；坐下跟着低下来。脚下用画出来的位置，不用碰撞体的，路沿上才不颠。
        public Vector3 Focus
        {
            get
            {
                var tall = body != null ? body.Height * 0.82f : 1.34f;
                var down = seat == null ? 0f : Mathf.SmoothStep(0f, 1f, seat.Leaving ? 1f - seat.T : seat.T);
                return Body.position + Vector3.up * (lag + Mathf.Lerp(tall, tall - 0.55f, down));
            }
        }

        // 脚落地（位置，速度）；从多高落下来；跳起。
        public event Action<Vector3, float> Stepped;
        public event Action<float> Landed;
        public event Action Jumped;

        // 同伴也用这副身体（WorldFollower），换个名字和图层。
        public WorldPlayer(Transform parent, Figure figure, string name = "Player", int layer = OpenWorld.PersonLayer)
        {
            var go = new GameObject(name) { layer = layer };
            Body = go.transform;
            Body.SetParent(parent, false);
            controller = go.AddComponent<CharacterController>();
            controller.radius = Radius;
            controller.height = Height;
            controller.skinWidth = Skin;
            controller.center = new Vector3(0f, Height / 2f + Skin, 0f); // 控制器悬着一层皮，圆心抬高这么多脚才贴地
            controller.stepOffset = StepUp;
            controller.slopeLimit = MaxSlope;
            controller.minMoveDistance = 0f;
            Wear(figure);
        }

        // 换一身衣服就是换一个模型。
        public void Wear(Figure figure)
        {
            if (body != null)
            {
                body.Footfall -= OnFootfall;
                body.Dispose();
            }
            body = figure;
            bored = false;
            if (body == null) return;
            body.Root.SetParent(Body, false);
            body.Root.localPosition = Vector3.zero;
            body.Root.localRotation = Quaternion.identity;
            body.Footfall += OnFootfall;
            if (seat != null && !seat.Leaving) body.Pose("sit");
            body.Placed();
        }

        void OnFootfall(Vector3 at, float speed) => Stepped?.Invoke(at, speed);

        // ---------------------------------------------------------------- 放下

        public void Place(Vector3 pos, float yaw)
        {
            if (seat != null) body?.Pose(null);
            seat = null;
            bound = null;
            still = 0f;
            Doze(false);
            Teleport(Floor(pos));
            Yaw = aim = yaw;
            Body.rotation = Quaternion.Euler(0f, yaw, 0f);
            velocity = Vector3.zero;
            vertical = yawSpeed = lag = shown = shownChange = slow = airTime = 0f;
            sinceJumpAsked = 9f;
            grounded = true;
            ground = Vector3.up;
            platform = null;
            safe = Body.position;
            body?.Placed();
        }

        // 布局里的点说是贴着地面；差几厘米的在这里对上，下面没有地面就照原样放。
        static Vector3 Floor(Vector3 pos) =>
            Physics.Raycast(pos + Vector3.up * 0.7f, Vector3.down, out var hit, 2.5f, Solid, QueryTriggerInteraction.Ignore) ? hit.point : pos;

        // 控制器开着时改 transform 会被它自己记的位置盖回去。
        void Teleport(Vector3 pos)
        {
            controller.enabled = false;
            Body.position = pos;
            controller.enabled = seat == null;
        }

        // ---------------------------------------------------------------- 每帧

        // move：相机坐标，x 右 y 前，长度 0 到 1；yaw：相机的朝向。
        public void Step(float dt, Vector2 move, float yaw, bool sprint, bool walk, bool jump)
        {
            if (seat != null)
            {
                if (Settled && (move.sqrMagnitude > 0.16f || jump)) Stand();
                StepSeat(dt);
                return;
            }
            bound = null;
            still = move.sqrMagnitude > 0.0025f || jump || !grounded ? 0f : still + dt;
            Doze(still > Bored);
            var push = Mathf.Min(1f, move.magnitude);
            var dir = push > 0.05f ? Quaternion.Euler(0f, yaw, 0f) * new Vector3(move.x, 0f, move.y).normalized : Vector3.zero;
            sinceJumpAsked = jump ? 0f : sinceJumpAsked + dt;
            Drive(dt, dir * Pace(push, sprint, walk));
        }

        void Doze(bool on)
        {
            if (on == bored) return;
            bored = on;
            body?.Pose(on ? "phone_idle" : null);
        }

        // 玩家没在操纵的一帧：收住脚（在空中的照样落下来），或者跟着脚本走。
        public void Idle(float dt)
        {
            sinceJumpAsked = 9f;
            still = 0f;
            Doze(false);
            if (seat != null)
            {
                StepSeat(dt);
                return;
            }
            if (bound is Vector3 to)
            {
                var way = to - Position;
                way.y = 0f;
                var left = way.magnitude;
                boundLeft -= dt;
                boundStuck = left < boundNear - 0.02f ? 0f : boundStuck + dt;   // 隔着桌子走不过去：不在那儿干顶着
                boundNear = Mathf.Min(boundNear, left);
                if (left > 0.08f && boundLeft > 0f && boundStuck < 0.25f)
                {
                    // 最后半米慢下来，不冲过头。
                    var pace = Mathf.Min(boundPace > 0f ? boundPace : Indoors ? RunIndoors * 0.8f : Run * 0.7f, 0.8f + left * 3.2f, left / Mathf.Max(dt, 0.001f));
                    Drive(dt, way / left * pace);
                    return;
                }
                bound = null;
                aim = boundYaw;
            }
            Drive(dt, Vector3.zero);
        }

        // 下一次 Drive 时起跳（同伴跟着玩家跳过矮墙）。
        public void AskJump() => sinceJumpAsked = 0f;

        float Pace(float push, bool sprint, bool walk)
        {
            float slowest = Indoors ? WalkIndoors : Walk, run = Indoors ? RunIndoors : Run;
            if (push <= 0.05f) return 0f;
            if (walk) return slowest;
            if (sprint && push > 0.5f) return Indoors ? SprintIndoors : Sprint;
            // 摇杆推一半以内是走，再往外接到跑；键盘总是推到底。
            return push < 0.5f ? Mathf.Lerp(0.7f, slowest, push / 0.5f) : Mathf.Lerp(slowest, run, (push - 0.5f) / 0.35f);
        }

        // 朝 wish 走一帧：想要的水平速度，米/秒。
        public void Drive(float dt, Vector3 wish)
        {
            if (dt <= 0f) return;
            Carry();
            slow = Mathf.Max(0f, slow - dt);
            if (slow > 0f) wish *= 0.15f;

            var want = grounded ? Along(wish, dt) : wish;
            var speed = velocity.magnitude;
            var rate = AirPush;
            if (grounded)
            {
                var off = speed > 0.3f && want.sqrMagnitude > 0.04f ? Vector3.SignedAngle(velocity, want, Vector3.up) : 0f;
                if (Mathf.Abs(off) < PivotAngle)
                {
                    velocity = Quaternion.Euler(0f, Mathf.Clamp(off, -SteerSpeed * dt, SteerSpeed * dt), 0f) * velocity;
                    rate = want.sqrMagnitude >= velocity.sqrMagnitude ? Push : Brake;
                }
                else rate = Pivot;
            }
            velocity = Vector3.MoveTowards(velocity, want, rate * dt);

            if (wish.sqrMagnitude > 0.01f)
            {
                // 沿着墙蹭的时候朝着走的方向，顶着墙站住时朝着推的方向。
                var face = want.sqrMagnitude > 0.36f ? want : wish;
                aim = Mathf.Atan2(face.x, face.z) * Mathf.Rad2Deg;
            }
            Yaw = Mathf.SmoothDampAngle(Yaw, aim, ref yawSpeed, TurnTime, TurnSpeed, dt);

            if (grounded) Ground(dt, want);
            else Air(dt);

            lag *= Mathf.Exp(-LagRate * dt);
            Body.rotation = Quaternion.Euler(0f, Yaw, 0f);
        }

        // 朝墙里使的那份劲去掉，只留沿墙的；夹在两面墙中间就站住。直接交给控制器去撞的话，顶着墙时每帧都进退几毫米，
        // 速度忽有忽无，人就在原地抖。离地一级台阶以下的不算墙，由控制器迈上去。
        Vector3 Along(Vector3 want, float dt)
        {
            var asked = want.magnitude;
            if (asked < 0.05f) return Vector3.zero;
            var wish = want;
            var low = Position + Vector3.up * (StepUp + Radius);
            var high = Position + Vector3.up * (Height - Radius + Skin);
            var reach = Mathf.Max(asked * dt, 0.02f) + Skin + 0.04f;
            for (var i = 0; i < 3; i++)
            {
                var length = want.magnitude;
                if (length < asked * 0.12f || length < 0.1f) return Vector3.zero;
                if (!Physics.CapsuleCast(low, high, Radius - 0.02f, want / length, out var hit, reach, Solid | People, QueryTriggerInteraction.Ignore) || hit.normal.y > WalkableY || Stair(hit)) return want;
                var wall = new Vector3(hit.normal.x, 0f, hit.normal.z);
                if (wall.sqrMagnitude < 1e-4f) return want;
                wall.Normalize();
                var into = Vector3.Dot(want, wall);
                if (into >= 0f) return want;
                want -= wall * into;
                if (Vector3.Dot(want, wish) <= 0f) return Vector3.zero;   // 墙角里被两面墙推着往回走：站住，不来回弹
            }
            return Vector3.zero;
        }

        // 连着的台阶：再上面一级也会碰到身子，但它的顶面照这个坡度迈得上去，不算墙。
        bool Stair(RaycastHit hit)
        {
            const float above = StepUp * 2f + 0.1f;
            var over = hit.point - new Vector3(hit.normal.x, 0f, hit.normal.z).normalized * 0.04f;
            over.y = Position.y + above;
            if (!Physics.Raycast(over, Vector3.down, out var top, above, Solid, QueryTriggerInteraction.Ignore) || top.normal.y < WalkableY) return false;
            var up = top.point.y - Position.y;
            over -= Position;
            return top.point.y > hit.point.y - 0.05f && up < StepUp + new Vector2(over.x, over.z).magnitude * 0.8f;
        }

        void Ground(float dt, Vector3 want)
        {
            if (sinceJumpAsked < JumpBuffer && slow <= 0f)
            {
                Leap();
                Air(dt);
                return;
            }
            var before = Position;
            // 上下坡沿着坡面走同样快，水平方向自然慢一点。
            var along = velocity.sqrMagnitude > 1e-6f ? Vector3.ProjectOnPlane(velocity, ground).normalized * velocity.magnitude : Vector3.zero;
            controller.stepOffset = StepUp;
            controller.slopeLimit = MaxSlope;
            if (along != Vector3.zero)
            {
                controller.Move(along * dt);
                // 迈台阶时控制器偶尔只走到台阶跟前就停，剩下的再走一次才迈得上去；不然一段楼梯跑得一顿一顿。
                var rest = along * dt - (Position - before);
                rest.y = 0f;
                if (want != Vector3.zero && rest.magnitude > velocity.magnitude * dt * 0.2f) controller.Move(rest);
            }

            if (!Probe(StepUp + velocity.magnitude * dt * 1.2f, out var hit, out var normal) || normal.y < WalkableY)
            {
                // 走空了，或者踩到站不住的陡坡上。
                grounded = jumped = false;
                vertical = Mathf.Min(0f, along.y);
                airTop = Position.y;
                airTime = 0f;
                platform = null;
                Settle(before, along, dt);
                return;
            }
            Touch(hit, normal);

            // 坡面说得通的高差照走；多出来的是路沿，模型慢慢追。
            var kerb = Position.y - before.y - along.y * dt;
            if (Mathf.Abs(kerb) > 0.025f) lag = Mathf.Clamp(lag - kerb, -MostLag, MostLag);
            Settle(before, along, dt);

            safeIn -= dt;
            if (safeIn > 0f) return;
            safeIn = 0.4f;
            if (normal.y > 0.85f) safe = Position;
        }

        // 贴到地面上，记住踩着什么。
        void Touch(RaycastHit hit, Vector3 normal)
        {
            var gap = hit.distance - ProbeLift;
            if (gap > 0.004f) controller.Move(Vector3.down * gap);
            ground = normal;
            platform = hit.collider.transform;
            platformPoint = platform.InverseTransformPoint(Position);
        }

        void Leap()
        {
            grounded = false;
            jumped = true;
            vertical = Mathf.Sqrt(2f * Rise * JumpHeight);
            airTop = Position.y;
            airTime = 0f;
            sinceJumpAsked = 9f;
            platform = null;
            Jumped?.Invoke();
        }

        void Air(float dt)
        {
            airTime += dt;
            if (!jumped && airTime < Coyote && sinceJumpAsked < JumpBuffer) Leap();
            vertical = Mathf.Max(vertical - (vertical > 0f ? Rise : Fall) * dt, -Terminal);
            var before = Position;
            controller.stepOffset = 0.08f;  // 空中不自动迈台阶，不然贴着矮墙跳会被一格格提上去
            controller.slopeLimit = 90f;
            var touched = controller.Move((velocity + Vector3.up * vertical) * dt);
            if ((touched & CollisionFlags.Above) != 0 && vertical > 0f) vertical = 0f;
            airTop = Mathf.Max(airTop, Position.y);
            var still = (Position - before).sqrMagnitude < 1e-6f;
            Settle(before, velocity, dt);
            if (vertical > 0f) return;

            if (Probe(0.04f - vertical * dt * 0.5f, out var hit, out var normal))
            {
                if (normal.y >= WalkableY || still && airTime > 0.3f) // 卡在两面陡坡的夹缝里也算站住了，不然再也跳不起来
                {
                    Land(hit, normal);
                    return;
                }
                // 陡得站不住：顺着坡滑下去。
                var down = new Vector3(normal.x, 0f, normal.z).normalized;
                velocity = Vector3.ClampMagnitude(velocity + down * (14f * dt), 5f);
                vertical = Mathf.Max(vertical, -6f);
            }
            else if (airTime > 0.5f && !Physics.Raycast(Position + Vector3.up, Vector3.down, 80f, Solid, QueryTriggerInteraction.Ignore)) Rescue();
        }

        // 脚下什么都没有：碰撞有洞，或者落点放错了。回到刚才站着的地方；那里也没有就停在原地，不一直往下掉。
        void Rescue()
        {
            if (!holeReported) Debug.LogError($"大世界：{Position} 下面没有碰撞，人会掉出去；送回 {safe}");
            holeReported = true;
            Place(safe, Yaw);
        }

        void Land(RaycastHit hit, Vector3 normal)
        {
            var hang = airTime;
            grounded = true;
            vertical = airTime = 0f;
            Touch(hit, normal);
            var fell = airTop - Position.y;
            if (hang < Hop) return;
            if (fell > HardFall) slow = HardLanding;
            Landed?.Invoke(fell);
        }

        // 实际挪动的那一段还成速度：撞上东西就真的慢下来，坡面带来的缩短不算。
        void Settle(Vector3 before, Vector3 along, float dt)
        {
            var speed = velocity.magnitude;
            if (speed < 1e-3f) return;
            var flat = new Vector2(along.x, along.z).magnitude;
            var moved = Position - before;
            moved.y = 0f;
            velocity = flat > 1e-3f ? Vector3.ClampMagnitude(moved / dt * (speed / flat), speed) : Vector3.zero;
        }

        // 脚下 reach 米内的地面。球的半径比身体小一点，免得蹭到旁边的墙；球碰到的是棱时法线是斜的，再从上往下打一条
        // 射线问那块面到底有多陡。
        bool Probe(float reach, out RaycastHit hit, out Vector3 normal)
        {
            normal = Vector3.up;
            if (!Physics.SphereCast(Position + Vector3.up * (ProbeRadius + ProbeLift), ProbeRadius, Vector3.down, out hit, reach + ProbeLift, Solid, QueryTriggerInteraction.Ignore)) return false;
            normal = hit.normal;
            if (normal.y > 0.985f) return true;
            var inward = new Vector3(normal.x, 0f, normal.z).normalized * 0.02f;
            if (Physics.Raycast(hit.point - inward + Vector3.up * 0.1f, Vector3.down, out var face, 0.25f, Solid, QueryTriggerInteraction.Ignore) && face.normal.y > normal.y)
                normal = face.normal;
            return true;
        }

        void Carry()
        {
            if (!grounded || platform == null) return;
            var moved = platform.TransformPoint(platformPoint) - Position;
            if (moved.sqrMagnitude > 1e-8f && moved.sqrMagnitude < 4f) controller.Move(moved);
        }

        // ---------------------------------------------------------------- 样子

        // 每帧最后调：把模型摆到该在的地方，再让它动。前倾侧倾由 Figure 自己在腰上做。
        public void Animate(float dt)
        {
            if (body == null) return;
            body.Root.localPosition = Vector3.up * (lag + Lift);
            // 蹭着墙走走停停时速度会跳，动作看的是抹平过的。
            var speed = seat != null ? 0f : velocity.magnitude;
            shown = Mathf.SmoothDamp(shown, speed < 0.12f ? 0f : speed, ref shownChange, 0.07f, Mathf.Infinity, dt);
            if (!grounded && (jumped || airTime > Hop)) body.Air(vertical);
            body.Animate(dt, shown);
        }

        // ---------------------------------------------------------------- 脚本领着

        // 走到 to 站好，转向 yaw；到了、被挡住、超时或 cancel 就回来。只在玩家没在操纵时有用（对话、互动里）。pace 走多快，不写是小跑过去。
        public async Awaitable WalkTo(Vector3 to, float yaw, float seconds = 2.5f, Func<bool> cancel = null, float pace = 0f)
        {
            if (seat != null) Stand();
            while (seat != null && Body != null) await Awaitable.NextFrameAsync();
            bound = to;
            boundYaw = yaw;
            boundLeft = seconds;
            boundPace = pace;
            boundNear = float.MaxValue;
            boundStuck = 0f;
            while (bound != null && Body != null && (cancel == null || !cancel())) await Awaitable.NextFrameAsync();
            bound = null;
        }

        // 站着转过去看 at。
        public void Face(Vector3 at)
        {
            var way = at - Position;
            if (way.x * way.x + way.z * way.z > 0.01f) aim = Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg;
        }

        // ---------------------------------------------------------------- 坐

        // at：坐面中心；yaw：坐着朝哪边。坐着时 Position 就是坐面中心（IFigure 坐姿的根也在那）。
        public void Sit(Vector3 at, float yaw)
        {
            velocity = Vector3.zero;
            vertical = lag = 0f;
            bound = null;
            grounded = true;
            platform = null;
            seat = new Seating { From = Position, FromYaw = Yaw, At = at, Yaw = yaw, Exit = Beside(at, yaw) };
            controller.enabled = false;
            bored = false;
            body?.Pose("sit");
        }

        // 换场时直接坐在那儿，不演坐下的过程。椅子可能在另一层楼，先把身子放到椅子脚下那层地面上再找起身站的地方。
        public void SitAt(Vector3 at, float yaw)
        {
            var feet = Physics.Raycast(at + Vector3.down * 0.05f, Vector3.down, out var hit, 1.2f, Solid, QueryTriggerInteraction.Ignore)
                || Physics.Raycast(at + Vector3.up * 0.2f, Vector3.down, out hit, 0.3f, Solid, QueryTriggerInteraction.Ignore) ? hit.point.y : at.y - 0.43f;   // 后一条是直接坐在地上的
            Place(at, yaw);
            Teleport(new Vector3(at.x, feet, at.z));
            Sit(at, yaw);
            seat.T = 1f;
            Body.position = at;
            safe = seat.Exit;
            body?.Placed();
        }

        // 坐下前、起身后站在哪：椅子前面；前面有桌子就两侧和后面离人近的一处，都站不下就是现在站的地方。
        public Vector3 Beside(Vector3 at, float yaw)
        {
            var turn = Quaternion.Euler(0f, yaw, 0f);
            var best = Position;
            var near = float.MaxValue;
            foreach (var way in new[] { Vector3.forward * 0.62f, new Vector3(0.7f, 0f, 0.15f), new Vector3(-0.7f, 0f, 0.15f), Vector3.back * 0.8f })
            {
                if (!Footing(at + turn * way + Vector3.up * 0.3f, 1.8f, out var feet) || Mathf.Abs(feet.y - Position.y) > StepUp) continue;   // 隔壁那张椅子上面不算
                if (way.z > 0.5f) return feet;
                var far = (feet - Position).sqrMagnitude;
                if (far >= near) continue;
                near = far;
                best = feet;
            }
            return best;
        }

        // 站到 at 旁边 far 米的地方：先试 yaw 那一侧，再往两边绕；四周都站不下就是 at 自己。
        public static Vector3 Around(Vector3 at, float yaw, float far)
        {
            foreach (var turn in new[] { 0f, 45f, -45f, 90f, -90f, 135f, -135f, 180f })
            {
                var to = at + Quaternion.Euler(0f, yaw + turn, 0f) * Vector3.forward * far;
                if (Footing(to + Vector3.up * 0.7f, 1.4f, out var feet) && !Physics.Linecast(at + Vector3.up, feet + Vector3.up, Solid, QueryTriggerInteraction.Ignore)) return feet;
            }
            return at;
        }

        // from 往下 reach 米内有没有站得住人的地面。
        static bool Footing(Vector3 from, float reach, out Vector3 feet)
        {
            var found = Physics.Raycast(from, Vector3.down, out var hit, reach, Solid, QueryTriggerInteraction.Ignore) && hit.normal.y > WalkableY && Fits(hit.point);
            feet = hit.point;
            return found;
        }

        // 站得下一个人。
        public static bool Fits(Vector3 feet) =>
            !Physics.CheckCapsule(feet + Vector3.up * (StepUp + Radius), feet + Vector3.up * (Height - Radius), Radius, Solid, QueryTriggerInteraction.Ignore);

        public void Stand()
        {
            if (seat == null || seat.Leaving) return;
            seat = new Seating { From = Position, FromYaw = Yaw, At = seat.Exit, Yaw = seat.Yaw, Leaving = true, Wait = body == null ? 0f : Mathf.Max(0f, body.Play("standup") - StandSeconds) };
            body?.Pose(null);
        }

        void StepSeat(float dt)
        {
            if ((seat.Wait -= dt) > 0f) return;
            seat.T = Mathf.Min(1f, seat.T + dt / (seat.Leaving ? StandSeconds : SitSeconds));
            Body.position = Vector3.Lerp(seat.From, seat.At, Mathf.SmoothStep(0f, 1f, seat.T));
            aim = Yaw = Mathf.LerpAngle(seat.FromYaw, seat.Yaw, Mathf.SmoothStep(0f, 1f, seat.T * 1.5f));
            Body.rotation = Quaternion.Euler(0f, Yaw, 0f);
            if (!seat.Leaving || seat.T < 1f) return;
            seat = null;
            Teleport(Body.position);
        }

        public void Dispose()
        {
            if (body != null) body.Footfall -= OnFootfall;
            body?.Dispose();
            body = null;
            if (Body != null) UnityEngine.Object.Destroy(Body.gameObject);
        }
    }
}
