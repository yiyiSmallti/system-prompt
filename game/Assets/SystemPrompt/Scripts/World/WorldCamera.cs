using System;
using UnityEngine;
using UnityEngine.Rendering;

namespace SystemPrompt.World
{
    // 大世界的相机：走动时跟在玩家背后的轨道镜头，对话时的双人镜头和正反打。OpenWorld 每帧先 Look（读输入转镜头，玩家
    // 按这个方向走），玩家动完再 Step（摆相机）。
    public sealed class WorldCamera : IDisposable
    {
        // 离人多远、视角多宽；滚轮在这个基础上推拉。
        const float FarOutdoors = 4.8f, FarIndoors = 3.2f, ZoomIn = 0.42f, ZoomOut = 1.55f, ZoomNotch = 1.13f;
        const float FovOutdoors = 52f, FovIndoors = 56f, SprintFov = 4f;
        const float LowestPitch = -30f, HighestPitch = 68f, RestPitch = 13f;

        const float MouseYaw = 0.12f, MousePitch = 0.1f;            // 度/像素
        const float StickYaw = 165f, StickPitch = 100f, KeyYaw = 115f;  // 度/秒，推到底

        const float LensRadius = 0.16f;       // 比近裁剪面的角大一圈，镜头不会切进墙里
        const float Slim = 0.3f;              // 人左右各这么宽都看得过去的（灯柱、树干、细柱子）不算挡，让它从画面里划过去
        const float Patience = 0.45f, StillPatience = 0.18f;   // 擦过墙角、跑过一根根柱子：挡了这么久还没让开才靠近；站着时等得短
        const int Blocks = 1 << OpenWorld.WorldLayer | 1 << OpenWorld.SoftLayer;
        const int People = 1 << OpenWorld.PersonLayer | 1 << OpenWorld.CompanionLayer;

        readonly Transform body;
        readonly RaycastHit[] hits = new RaycastHit[16];
        readonly Collider[] near = new Collider[16];

        float yaw, pitch = RestPitch, seenYaw, seenPitch = RestPitch;
        float zoom = 1f, zoomWanted = 1f;
        float room = 1f;                      // 两边都是墙时小于 1，镜头主动靠近
        float boom = FarOutdoors, clearFor, coveredFor, patience;
        Vector3 perch;                        // 贴到人背后时从肩膀上看过去：镜头绕着的点离 focus 多少
        float shoulder = 1f;                  // 从哪边肩膀
        float slimFor, slimSide;              // 有根细东西正好挡在人前面：挡了多久、偏在哪边
        Vector3 focus, focusSpeed;
        float footing;                        // 站在地上时镜头看的高度；跳起来镜头只跟一小半
        float slope, fov = FovOutdoors, sinceLook = 9f;
        Renderer ceiling;
        float ceilingAt;

        public Camera Camera { get; }
        public bool Indoors { get; set; }
        // 拍照、过场自己摆相机：这里不再动它；关掉后从那时的画面平滑回来。
        public bool Held
        {
            get => held;
            set
            {
                if (held && !value) BlendFrom(0.4f);
                held = value;
            }
        }
        bool held;

        public float Yaw { get => yaw; set { seenYaw += value - yaw; yaw = value; } }
        public float Pitch { get => pitch; set { pitch = Mathf.Clamp(value, LowestPitch, HighestPitch); seenPitch = pitch; } }
        public Vector3 Forward => Quaternion.Euler(0f, yaw, 0f) * Vector3.forward;
        public float Distance => boom;

        // 室内的天花板：相机高过它或贴着它时藏掉，影子照投，外面的太阳才不会突然晒进屋里。
        public Renderer Ceiling
        {
            set
            {
                if (ceiling != null) ceiling.shadowCastingMode = ShadowCastingMode.On;
                ceiling = value;
                if (ceiling != null) ceilingAt = ceiling.bounds.min.y;
            }
        }

        public WorldCamera(Transform parent)
        {
            var go = new GameObject("World Camera");
            body = go.transform;
            body.SetParent(parent, false);
            Camera = go.AddComponent<Camera>();
            Camera.fieldOfView = FovOutdoors;
            Camera.nearClipPlane = 0.08f;
            Camera.farClipPlane = 1400f;
            Camera.enabled = false;
            FigureShadow.On(Camera);
        }

        // ---------------------------------------------------------------- 走动时

        // mouse：这一帧的像素；stick：右摇杆；keys：Q/E，-1 到 1；wheel：滚轮格数。
        public void Look(float dt, Vector2 mouse, Vector2 stick, float keys, float wheel)
        {
            float Curve(float v) => Mathf.Sign(v) * v * v;   // 轻推慢慢挪，推到底才快
            var turnYaw = mouse.x * MouseYaw + Curve(stick.x) * StickYaw * dt + (Mathf.Abs(stick.x) > 0.1f ? 0f : keys * KeyYaw * dt);
            var turnPitch = -mouse.y * MousePitch - Curve(stick.y) * StickPitch * dt;
            yaw += turnYaw;
            pitch = Mathf.Clamp(pitch + turnPitch, LowestPitch, HighestPitch);
            sinceLook = Mathf.Abs(turnYaw) + Mathf.Abs(turnPitch) > 0.02f ? 0f : sinceLook + dt;
            if (wheel != 0f) zoomWanted = Mathf.Clamp(zoomWanted * (wheel > 0f ? 1f / ZoomNotch : ZoomNotch), ZoomIn, ZoomOut);
        }

        // 换了地方：不带过渡，直接在人背后。
        public void Snap(WorldPlayer hero, float behind)
        {
            yaw = seenYaw = behind;
            pitch = seenPitch = RestPitch;
            focus = hero.Focus;
            footing = focus.y;
            focusSpeed = Vector3.zero;
            slope = coveredFor = slimFor = 0f;
            room = 1f;
            blend = 1f;
            stage = null;
            fov = Indoors ? FovIndoors : FovOutdoors;
            boom = Reach();
            perch = Vector3.zero;
            // 头一遍量出背后有多少地方，贴着墙的话肩膀上那个点第二遍才定得下来。
            for (var i = 0; i < 2; i++) Orbit(0f, true);
        }

        public void Step(float dt, WorldPlayer hero, bool onPad)
        {
            Follow(dt, hero, onPad);
            if (held) return;
            Orbit(dt, false);
            Direct(dt);
            Compose();
            if (ceiling != null) ceiling.shadowCastingMode = body.position.y > ceilingAt - 0.3f ? ShadowCastingMode.ShadowsOnly : ShadowCastingMode.On;
        }

        float Reach()
        {
            var full = (Indoors ? FarIndoors : FarOutdoors) * zoom * room;
            // 俯视拉远一点，仰视凑近一点：仰视时机位贴着地，太远会钻进地里再被弹回来。
            return full * (seenPitch > 0f ? Mathf.Lerp(1f, 1.15f, seenPitch / HighestPitch) : Mathf.Lerp(1f, 0.6f, seenPitch / LowestPitch));
        }

        void Follow(float dt, WorldPlayer hero, bool onPad)
        {
            var target = hero.Focus;
            var speed = hero.Velocity;
            if (hero.Grounded || hero.Seated) footing = target.y;
            // 起跳时镜头只跟三成，人在画面里真的跳起来；往下掉就全跟。
            else target.y = target.y > footing ? footing + (target.y - footing) * 0.3f : target.y;

            patience = hero.Speed > 1.8f ? Patience : StillPatience;
            var flat = Vector3.SmoothDamp(new Vector3(focus.x, 0f, focus.z), new Vector3(target.x, 0f, target.z), ref focusSpeed, 0.065f, Mathf.Infinity, dt);
            var late = Mathf.Lerp(0.11f, 0.03f, -speed.y / 14f);
            focus = new Vector3(flat.x, Mathf.Lerp(focus.y, target.y, 1f - Mathf.Exp(-dt / late)), flat.z);

            // 横着走时镜头像被人拖着的一样慢慢甩过去，不用一直手动转；刚转过镜头就不动它。
            var side = Vector3.Dot(speed, Quaternion.Euler(0f, yaw, 0f) * Vector3.right);
            var idle = onPad ? Mathf.InverseLerp(0.35f, 1.1f, sinceLook) * 0.6f : Mathf.InverseLerp(0.9f, 2f, sinceLook) * 0.3f;
            if (stage == null && !hero.Seated) yaw += Mathf.Atan2(side * dt, boom) * Mathf.Rad2Deg * idle;
            // 停下来时正好有根杆子挡在人前面：慢慢挪开几度。
            if (stage == null && slimFor > 0.45f && sinceLook > 0.45f) yaw += slimSide * 13f * dt;

            // 上坡把镜头放低往上看，下坡抬高往下看。
            var ahead = Forward;
            var normal = hero.GroundNormal;
            var climb = hero.Grounded ? -(normal.x * ahead.x + normal.z * ahead.z) / Mathf.Max(normal.y, 0.3f) : 0f;
            slope = Mathf.Lerp(slope, Mathf.Clamp(-Mathf.Atan(climb) * Mathf.Rad2Deg * 0.45f, -10f, 16f), 1f - Mathf.Exp(-2.6f * dt));

            // 鼠标一帧一跳，抹掉一点点；摇杆本来就是连续的。
            var smooth = 1f - Mathf.Exp(-38f * dt);
            seenYaw = Mathf.Lerp(seenYaw, yaw, smooth);
            seenPitch = Mathf.Lerp(seenPitch, pitch, smooth);
            zoom = Mathf.Lerp(zoom, zoomWanted, 1f - Mathf.Exp(-9f * dt));
            fov = Mathf.Lerp(fov, (Indoors ? FovIndoors : FovOutdoors) + (hero.Sprinting ? SprintFov : 0f), 1f - Mathf.Exp(-4f * dt));
        }

        Vector3 orbitAt;
        Quaternion orbitTurn = Quaternion.identity;

        void Orbit(float dt, bool now)
        {
            orbitTurn = Quaternion.Euler(Mathf.Clamp(seenPitch + slope, LowestPitch, HighestPitch), seenYaw, 0f);
            var back = orbitTurn * Vector3.back;

            // 两边都窄（巷子、过道、货架之间）才靠近；只有一边是墙不算，沿着街边跑镜头不缩。
            var tight = Room(back);
            room = now ? tight : Mathf.Lerp(room, tight, 1f - Mathf.Exp(-2.2f * dt));
            var lean = Perch();
            perch = now ? lean : Vector3.Lerp(perch, lean, 1f - Mathf.Exp(-11f * dt));

            var wanted = Reach();
            var free = Free(focus + perch, back, wanted, out var hurry, out var slim);
            slimFor = slim ? slimFor + dt : 0f;
            if (now) boom = free;
            else if (free < boom)
            {
                // 过来也是六七帧到位，不是一下子跳过去。
                coveredFor += dt;
                clearFor = 0f;
                if (hurry || coveredFor > patience) boom = Mathf.Lerp(boom, free, 1f - Mathf.Exp(-26f * dt));
            }
            else
            {
                // 让开以后等一下再退回去，绕柱子时不来回抽。
                clearFor += dt;
                coveredFor = 0f;
                if (clearFor > 0.12f || free - boom < 0.4f) boom = Mathf.Min(free, boom + Mathf.Min((free - boom) * 4.5f, 7f) * dt);
            }
            orbitAt = focus + perch + back * boom;
            if (now) Put(orbitAt, orbitTurn, fov);
        }

        // 背后贴着墙、屋里转不开时镜头就在后脑勺上，满屏都是头：越近越挪到一侧肩膀上方看过去。
        Vector3 Perch()
        {
            var near = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(2f, 0.8f, boom));
            if (near <= 0f) return Vector3.zero;
            var right = Quaternion.Euler(0f, seenYaw, 0f) * Vector3.right;
            Vector3 Over(float side)
            {
                var off = (right * (0.38f * side) + Vector3.up * 0.3f) * near;
                var length = off.magnitude;
                var clear = Sweep(focus, off / length, length, LensRadius, out var touching);
                return off / length * (touching ? 0f : clear);
            }
            Vector3 here = Over(shoulder), there = Over(-shoulder);
            if (there.magnitude > here.magnitude + 0.15f) { shoulder = -shoulder; here = there; }
            return here;
        }

        // 从 from 沿 back 退多远不碰东西。now：等不得，镜头贴着东西、在楼里面，或者是一面躲不开的墙；slim：有细东西挡着，
        // 已经当它不在。
        float Free(Vector3 from, Vector3 back, float wanted, out bool now, out bool slim)
        {
            now = slim = false;
            var lens = from + back * wanted;
            var open = !Physics.CheckSphere(lens, LensRadius - 0.02f, Blocks, QueryTriggerInteraction.Ignore);
            var side = Vector3.Cross(Vector3.up, back).normalized * -Slim;   // 画面的右边
            bool Past(Vector3 off, float length) =>
                !Physics.Linecast(from, from + off, Blocks, QueryTriggerInteraction.Ignore) && !Physics.Raycast(from + off, back, length, Blocks, QueryTriggerInteraction.Ignore);

            var start = 0f;
            for (var i = 0; i < 4 && start < wanted; i++)
            {
                var at = from + back * start;
                var free = Sweep(at, back, wanted - start, LensRadius, out var touching);
                // 贴墙站着时球一开始就碰着墙，那一面用细的再量。
                if (touching) free = Mathf.Min(free, Sweep(at, back, wanted - start, 0.04f, out _));
                free += start;
                if (free >= wanted - 1e-3f) return wanted;

                var seen = !Physics.Raycast(at, back, out var hit, wanted - start, Blocks, QueryTriggerInteraction.Ignore);
                if (seen && open) return wanted;   // 中间只是擦了一下
                var past = free + Slim * 2f;
                bool right = Past(side, past), left = Past(-side, past);
                if (right && left && open)
                {
                    slim = true;
                    slimSide = Vector3.Dot(hit.normal, side) <= 0f ? 1f : -1f;   // 打在左半边，说明它偏右
                    start = past;
                    continue;
                }
                now = !open || !right && !left && !Past(side * 2.2f, past) && !Past(side * -2.2f, past)
                    || !Physics.Linecast(lens, at, Blocks, QueryTriggerInteraction.Ignore);   // 从镜头那边看不见这面墙：在它里面
                return Mathf.Max(free, 0.25f);
            }
            return wanted;
        }

        float Sweep(Vector3 from, Vector3 dir, float length, float radius, out bool touching)
        {
            touching = false;
            var best = length;
            var count = Physics.SphereCastNonAlloc(from, radius, dir, hits, length, Blocks, QueryTriggerInteraction.Ignore);
            for (var i = 0; i < count; i++)
            {
                if (hits[i].distance <= 0f) touching = true;
                else if (hits[i].distance < best) best = hits[i].distance;
            }
            return best;
        }

        // 镜头背后左右各探两根，取同一对里宽的那边：1 是空旷，越小越窄。
        float Room(Vector3 back)
        {
            var length = (Indoors ? FarIndoors : FarOutdoors) * zoom;
            float open = 1f, weight = 1f;
            for (var i = 0; i < 2; i++)
            {
                var angle = i == 0 ? 28f : 55f;
                var w = i == 0 ? 1f : 0.7f;
                open += w * Mathf.Max(Whisker(back, angle, length), Whisker(back, -angle, length));
                weight += w;
            }
            return Mathf.Lerp(0.5f, 1f, Mathf.InverseLerp(0.45f, 1f, open / weight));
        }

        float Whisker(Vector3 back, float angle, float length)
        {
            var dir = Quaternion.Euler(0f, angle, 0f) * back;
            dir.y *= 0.4f; // 俯视时别去量地面
            return Physics.Raycast(focus, dir.normalized, out var hit, length, Blocks, QueryTriggerInteraction.Ignore) ? hit.distance / length : 1f;
        }

        // ---------------------------------------------------------------- 合成：轨道、对话镜头和两者之间的过渡

        struct Shot
        {
            public Vector3 At;
            public Quaternion Turn;
            public float Fov;
        }

        Shot from;
        float blend = 1f, blendTime = 0.4f;

        void BlendFrom(float seconds)
        {
            from = new Shot { At = body.position, Turn = body.rotation, Fov = Camera.fieldOfView };
            blend = 0f;
            blendTime = seconds;
        }

        void Compose()
        {
            var to = stage != null && stage.Shown ? stage.Now : new Shot { At = orbitAt, Turn = orbitTurn, Fov = fov };
            if (blend < 1f)
            {
                var t = Mathf.SmoothStep(0f, 1f, blend);
                to = new Shot { At = Vector3.Lerp(from.At, to.At, t), Turn = Quaternion.Slerp(from.Turn, to.Turn, t), Fov = Mathf.Lerp(from.Fov, to.Fov, t) };
            }
            Put(to.At, to.Turn, to.Fov);
        }

        void Put(Vector3 at, Quaternion turn, float angle)
        {
            body.SetPositionAndRotation(at, turn);
            Camera.fieldOfView = angle;
        }

        // ---------------------------------------------------------------- 对话

        const float HeadTop = 0.26f, Chin = 0.13f;       // 从眼睛往上到头顶（带头发），往下到下巴

        // 一场对话的站位和当前机位。
        sealed class Stage
        {
            public IFigure Hero;
            IFigure other;
            public IFigure Other             // 对面的人；话说到一半走掉了的是 null，镜头停在原处
            {
                get => other?.Root != null ? other : null;
                set => other = value;
            }
            public void Recast(IFigure was, IFigure now) { if (other == was) other = now; }
            public Vector3? Thing;           // 没有对面的人时看着什么
            public bool Scenery;             // 看的是远处，不是手边的一样东西
            public float Side;               // 机位一直在两人连线的这一侧，不跳轴
            public Shot Now;
            public bool Shown;
            public IFigure On;               // 镜头正给着谁
            public int Kind;                 // 0 双人 1 过肩 2 近景
            public float Held;               // 这个机位用了多久
            public int Lines;                // 这个机位里说了几句
            public Vector3 Drift;
            public CameraShot Plan;          // 剧本点名的机位，照它走，不自己换
            public Booth Booth;              // 对面那个人守着的地方自带的机位，有的先用它
        }
        Stage stage;

        public bool Staged => stage != null;

        // 镜头对着的人离镜头多远，不在说话、看戏时是 0。走过路人的时候用（CityLife）。
        public float Focus
        {
            get
            {
                if (stage == null || !stage.Shown || held) return 0f;
                float Deep(IFigure f) => f?.Root != null ? Vector3.Dot(f.Eyes - body.position, body.forward) : 0f;
                return stage.Plan != null ? 2.5f : Mathf.Clamp(Mathf.Max(Deep(stage.Hero), Deep(stage.Other)), 0f, 8f);
            }
        }

        // 对话开始：other 是对面的人，没有就给 thing（正在看的东西）；都没有就留在原来的镜头。third 是在场的同伴，机位放到他
        // 对侧，不让他的后背挡在画面里。cut：从剧本点名的机位过来，直接切。booth：这地方自带的机位（OpenWorld.BoothOf）。
        public void Open(IFigure hero, IFigure other, Vector3? thing, IFigure third = null, bool cut = false, Booth booth = null)
        {
            var s = new Stage { Hero = hero, Other = other, Thing = thing, Booth = booth, Side = 1f, Scenery = other == null && thing is Vector3 t && Vector3.Distance(t, hero.Eyes) > 6f };
            if (other != null)
            {
                var across = Vector3.Cross(Vector3.up, Flat(other.Eyes - hero.Eyes));
                var aside = third != null && Vector3.Distance(third.Eyes, hero.Eyes) < 4f ? Vector3.Dot(third.Eyes - hero.Eyes, across) : 0f;
                // 两个人朝着同一边（并排坐着看黑板）：从他们对着的那一侧拍，不拍后脑勺。
                var facing = Vector3.Dot(hero.Root.forward + other.Root.forward, across);
                var side = Mathf.Abs(facing) > 1f ? facing : Mathf.Abs(aside) > 0.3f ? -aside : Vector3.Dot(body.position - (hero.Eyes + other.Eyes) / 2f, across);
                s.Side = side >= 0f ? 1f : -1f;
            }
            stage = s;
            if (other == null && thing == null || !Shoot(other != null ? 0 : 1, other)) return;
            // 离得不远就推过去，差得太多直接切。
            if (cut) blend = 1f;
            else if (Quaternion.Angle(body.rotation, s.Now.Turn) < 100f) BlendFrom(0.55f);
        }

        // 说着话换了一身：人模换了，机位不动。
        public void Recast(IFigure was, IFigure now)
        {
            if (stage == null) return;
            if (stage.Hero == was) stage.Hero = now;
            if (stage.On == was) stage.On = now;
            stage.Recast(was, now);
        }

        // 剧本点名的机位，直接切过去，一直用到换下一个。
        public void Show(CameraShot plan)
        {
            stage = new Stage { Plan = plan, Shown = true };
            Direct(0f);
            blend = 1f;
        }

        // 镜头正架在这两个人之间。
        public bool Between(IFigure hero, IFigure other) => stage != null && stage.Shown && stage.Hero == hero && stage.Other == other;

        // 主角在旁边看着时说话的人：迎面给一个近景。
        public void Solo(IFigure who)
        {
            stage = new Stage { Hero = who, Thing = who.Eyes + who.Root.forward * 1.5f, Side = 1f };
            Cut(2, who);
        }

        // 一个人拿着东西端详：斜前方给个半身，手里的也在画面里。前面都挡着才给脸。
        // standing：站着看的按站直的眼睛高度找，刚蹲下挖完、捡完的，这一刻头还低着。
        public void Study(IFigure who, bool standing)
        {
            var ahead = Flat(who.Root.forward);
            var eyes = standing ? who.Root.position + Vector3.up * (who.Height * 0.92f) + ahead * 0.06f : who.Eyes;
            foreach (var back in new[] { 1.9f, 1.45f })
                foreach (var turn in new[] { -32f, -58f, 58f, -85f, 85f, 32f })                       // 东西举在右手里，从右前方拍正好挡住脸
                {
                    var at = eyes + Quaternion.Euler(0f, turn, 0f) * ahead * back + Vector3.down * 0.06f;
                    if (!Sees(eyes, at) || !Sees(eyes + Vector3.down * 0.45f, at)) continue;
                    var shot = Aim(at, eyes + Vector3.down * 0.24f, back > 1.6f ? 36f : 45f);
                    stage = new Stage { Hero = who, On = who, Side = 1f, Now = shot, Shown = true, Drift = shot.Turn * new Vector3(0f, 0f, 0.012f) };
                    blend = 1f;
                    return;
                }
            Solo(who);
        }

        // 换人说话了；who 是 null 表示旁白、屏幕上的字这类没有嘴的。
        public void Speaker(IFigure who)
        {
            var s = stage;
            if (s == null || s.Other == null) return;
            s.Lines++;
            if (who == null) return;
            if (who != s.Hero && who != s.Other)
            {
                // 旁边的同伴插话：双人镜头里不一定有他，给个近景。
                if (s.On != who) Cut(2, who);
            }
            else if (s.On == who && s.Kind != 0)
            {
                // 同一个人说了好几句，换个景别，不一直是同一张脸。
                if (s.Held > 7f && s.Lines > 2) Cut(s.Booth != null ? 0 : s.Kind == 1 ? 2 : 1, who);
            }
            // 一人一句抢着说时不来回切，留在双人镜头里。
            else if (s.Held < 1.3f && s.Kind != 0) Cut(0, who);
            else if (s.Kind != 0 || s.Held > 0.9f || s.Lines > 1) Cut(1, who);
        }

        // 轮到玩家选了：镜头给对面，看他等着回答。
        public void Asking()
        {
            var s = stage;
            if (s?.Other != null && (s.On != s.Other || s.Kind == 2)) Cut(1, s.Other);
        }

        public void Close()
        {
            var s = stage;
            stage = null;
            if (s == null || !s.Shown || held) return;
            if (Quaternion.Angle(body.rotation, orbitTurn) < 80f) BlendFrom(0.45f);
            else blend = 1f;
        }

        void Cut(int kind, IFigure who)
        {
            if (Shoot(kind, who)) blend = 1f;
        }

        // 要的景别摆不下就换一个：过道里没有双人镜头的地方，就用过肩和近景；看东西时先退到背后，再不行才给特写。画面里有别人
        // 挡着就换，都挡着就绕到侧面给近景，店里太挤、怎么绕都有人才将就。插话的人和主角躲着看的人，画面里只能是他自己的脸，
        // 不拿别的景别凑。
        bool Shoot(int kind, IFigure who)
        {
            var second = kind != 1 ? 1 : stage.Other != null ? 2 : 0;
            bool Any(bool clear) => Take(kind, who, clear) || Take(second, who, clear) || Take(3 - kind - second, who, clear);
            bool Face(bool clear) => Take(2, who, clear) || Third(who) && Take(1, who, clear) || Take(2, who, clear, 45f) || Take(2, who, clear, 65f) || Take(2, who, clear, 90f);
            var found = who == null ? Any(true) || Any(false)
                : Third(who) ? Face(true) || Face(false)
                : stage.Other == null ? Face(true) || Face(false) || Any(false)
                : Any(true) || Face(true) || Any(false);
            if (found) stage.Shown = true;
            return found;
        }

        // 不是面对面说话的那两个，是在旁边插话的。
        bool Third(IFigure who) => who != null && stage.Other != null && who != stage.Hero && who != stage.Other;

        static Vector3 Flat(Vector3 v)
        {
            v.y = 0f;
            return v.sqrMagnitude > 1e-4f ? v.normalized : Vector3.forward;
        }

        // 摆一个机位；这一侧被挡住就去另一侧，还不行就往两人中间挤一挤；都不行返回 false。双人镜头两张脸都得看得见。clear：
        // 路人也不能挡，收银机、货架这些也不能遮到下巴。slant 是近景偏开正脸多少度。
        bool Take(int kind, IFigure who, bool clear, float slant = 26f)
        {
            var s = stage;
            if (s.Booth != null && s.Other != null && !Third(who) && (kind == 0 ? s.Booth.Two : who == s.Hero ? s.Booth.Me : s.Booth.You) is CameraShot plan)
            {
                var own = Aim(plan.Pos, plan.Look, plan.Fov);
                own.Turn *= Quaternion.Euler(0f, 0f, plan.Roll);
                Use(own, kind == 0 ? 0 : 1);
                return true;
            }
            if (kind == 2 && s.Scenery) return false;   // 远处的风景没有特写
            foreach (var squeeze in new[] { 1f, 0.7f, 0.45f })
                foreach (var side in new[] { s.Side, -s.Side })
                {
                    var shot = Frame(s, kind, who, side, squeeze, slant, out var subject);
                    var both = kind == 0 || s.Other == null;
                    if (!Sees(subject, shot.At) || both && !Sees(s.Hero.Eyes, shot.At)) continue;
                    if (clear && (Crossed(subject, shot.At, who) || both && Crossed(s.Hero.Eyes, shot.At, who))) continue;
                    if (clear && kind > 0 && who != null && !Sees(subject + Vector3.down * 0.22f, shot.At)) continue;
                    s.Side = side;
                    Use(shot, kind);
                    return true;
                }
            return false;

            void Use(Shot shot, int size)
            {
                s.Now = shot;
                s.Kind = size;
                s.On = who;
                s.Held = 0f;
                s.Lines = 0;
                s.Drift = shot.Turn * new Vector3(0f, 0f, 0.012f);
            }
        }

        // 从被拍的脸到机位之间没有东西，机位也不在墙里。
        bool Sees(Vector3 subject, Vector3 at)
        {
            var way = at - subject;
            var length = way.magnitude;
            return Sweep(subject, way / length, length, 0.1f, out _) >= length - 0.02f && !Physics.CheckSphere(at, 0.12f, Blocks, QueryTriggerInteraction.Ignore);
        }

        // 有不相干的人站在脸和机位之间，或者就在镜头跟前；拍插话的人时，主角和对面那位也算不相干。人的碰撞体只到肩膀，从胸口高低量。
        bool Crossed(Vector3 subject, Vector3 at, IFigure who)
        {
            bool Of(IFigure figure, Transform t) => figure != null && (t.IsChildOf(figure.Root) || figure.Root.IsChildOf(t));
            var low = Vector3.down * 0.3f;
            var third = Third(who);
            var count = Physics.OverlapCapsuleNonAlloc(subject + low, at + low, 0.2f, near, People, QueryTriggerInteraction.Ignore);
            for (var i = 0; i < count; i++)
            {
                var t = near[i].transform;
                if (!Of(who, t) && (third || !Of(stage.Hero, t) && !Of(stage.Other, t))) return true;
            }
            return false;
        }

        Shot Frame(Stage s, int kind, IFigure who, float side, float squeeze, float skew, out Vector3 subject)
        {
            var a = s.Hero.Eyes;
            var b = s.Other != null ? s.Other.Eyes : s.Thing ?? a + s.Hero.Root.forward * 1.5f;
            var way = Flat(b - a);
            var apart = Mathf.Max(0.9f, Vector3.Distance(new Vector3(a.x, 0f, a.z), new Vector3(b.x, 0f, b.z)));
            var across = Vector3.Cross(Vector3.up, way) * side;

            if (kind < 2 && s.Other == null)
            {
                // 看东西：站在他斜后方，他占画面一边，东西在另一边；放得低的跟着一起低下去，远处的风景只朝那边看。身边站着人
                // 就退到背后高一点，越过大家的头看过去。
                var look = a + (b - a) * Mathf.Min(0.6f, 1.6f / Vector3.Distance(a, b));
                subject = s.Scenery ? a + way * 1.2f : b;
                return kind == 1
                    ? Aim(a - way * (1.4f * squeeze) + across * (1.25f * squeeze) + Vector3.up * 0.22f, look, 38f)
                    : Aim(a - way * (2.5f * squeeze) + across * (0.6f * squeeze) + Vector3.up * (0.85f * squeeze), look, 42f);
            }
            if (kind == 0)
            {
                // 从侧后方看两个人，对面那位的脸多露一点；两人都装得下。
                const float angle = 36f;
                var mid = (a + b) / 2f;
                var wide = Mathf.Tan(angle * 0.5f * Mathf.Deg2Rad) * Mathf.Max(Camera.aspect, 1.2f);
                var far = Mathf.Clamp((apart * 0.44f + 0.62f) / wide, 2f, 5f);
                var look = (across * (0.87f * squeeze) - way * 0.5f).normalized;
                subject = b;
                // 一坐一站时两张脸差着半米：头顶不出画，下巴不压到对白框底下；光抬低镜头不够，就退远一点。
                // 隔得远时近的那位偏到画面边上：朝两张脸的正中看，左右也得都装得下。
                var right = Vector3.Cross(Vector3.up, -look);
                for (; ; far += 0.3f)
                {
                    var at = mid + look * far + Vector3.up * 0.06f;
                    float low = -90f, high = 90f, least = 90f, most = -90f;
                    foreach (var eyes in new[] { a, b })
                    {
                        var deep = Vector3.Dot(at - eyes, look);
                        low = Mathf.Max(low, Slope(eyes.y + HeadTop - at.y, deep) - Reach(0.84f));
                        high = Mathf.Min(high, Slope(eyes.y - Chin - at.y, deep) + Reach(0.4f));
                        var aside = Slope(Vector3.Dot(eyes - at, right), deep);
                        least = Mathf.Min(least, aside);
                        most = Mathf.Max(most, aside);
                    }
                    if ((low > high || most - least > 2f * Reach(0.7f * Mathf.Max(Camera.aspect, 1.2f))) && far < 6f) continue;
                    var tilt = Mathf.Min(Mathf.Max(Slope(-0.26f, far), low), high);
                    return Aim(at, at + Quaternion.Euler(0f, (least + most) / 2f, 0f) * -look + Vector3.up * Mathf.Tan(tilt * Mathf.Deg2Rad), angle);
                }

                float Slope(float up, float along) => Mathf.Atan2(up, along) * Mathf.Rad2Deg;
                float Reach(float part) => Mathf.Atan(part * Mathf.Tan(angle * 0.5f * Mathf.Deg2Rad)) * Mathf.Rad2Deg;    // 从画面正中往外半幅高的 part 倍，差几度
            }
            // 隔着几张桌子说话时，肩膀后面看过去人太小：过肩换成远一点的近景，露到腰。插话的人没有谁的肩膀可越。
            var third = Third(who);
            if (kind == 1 && apart < 2.4f && !third)
            {
                // 过肩：在听的人肩后，看说话的人；听的人只占画面一边，说话的人偏向空的那一侧。
                var speaking = who == s.Hero ? a : b;
                var listening = who == s.Hero ? b : a;
                var toward = who == s.Hero ? -way : way;
                subject = speaking;
                var at = listening - toward * 0.62f + across * (0.56f * squeeze) + Vector3.up * 0.09f;
                var shot = Aim(at, speaking + Vector3.down * 0.13f, 34f);
                var turn = Vector3.SignedAngle(Flat(speaking - at), Flat(listening - at), Vector3.up);
                shot.Turn = Quaternion.Euler(0f, Mathf.Sign(turn) * 5f, 0f) * shot.Turn;
                return shot;
            }
            // 近景：站在他看着的方向略偏一点。插话的人先从那两位中间看过去，被他们挡着就到他自己脸前面去。
            var face = who?.Eyes ?? b;
            var gaze = who == s.Hero ? way : !third ? -way : kind == 1 ? Flat(who.Root.forward) : Flat((a + b) / 2f - face);
            var slant = Vector3.Dot(Vector3.Cross(Vector3.up, gaze), across) >= 0f ? skew : -skew;
            var back = kind != 1 ? 1.4f : third ? 1.7f : 2.3f;
            subject = face;
            // 没有人的是东西的特写，稍微俯着看。
            return Aim(face + Quaternion.Euler(0f, slant * squeeze, 0f) * gaze * back + Vector3.up * (who == null ? 0.5f : 0.03f), face + Vector3.down * (back * 0.065f), 30f);
        }

        static Shot Aim(Vector3 at, Vector3 to, float angle) => new Shot { At = at, Turn = Quaternion.LookRotation(to - at), Fov = angle };

        void Direct(float dt)
        {
            blend = Mathf.Min(1f, blend + dt / blendTime);
            if (stage == null) return;
            stage.Held += dt;
            if (stage.Plan is CameraShot p)
            {
                var t = p.To == null && p.Turn == null ? 0f : Mathf.SmoothStep(0f, 1f, stage.Held / p.Seconds);
                var at = Vector3.Lerp(p.Pos, p.To ?? p.Pos, t);
                stage.Now = Aim(at, Vector3.Lerp(p.Look, p.Turn ?? p.Look, t), p.Fov);
                stage.Now.Turn *= Quaternion.Euler(0f, 0f, p.Roll);
                // 不推不转的也往前挪一点点。
                if (p.To == null) stage.Now.At += stage.Now.Turn * new Vector3(0f, 0f, 0.012f * Mathf.Min(stage.Held, 8f));
                return;
            }
            // 停着的画面往前慢慢推一点，不死。
            if (stage.Held < 8f) stage.Now.At += stage.Drift * dt;
            if (stage.Kind > 0 && stage.On is IFigure who && who.Root != null) Keep(who.Eyes, dt);
        }

        // 近景里的人仰头大笑、弯腰鞠躬，脸快出画了，镜头跟着抬一点、低一点；还在画面里的不动。
        void Keep(Vector3 eyes, float dt)
        {
            var to = Quaternion.Inverse(stage.Now.Turn) * (eyes - stage.Now.At);
            if (to.z < 0.4f) return;
            float half = stage.Now.Fov * 0.5f, wide = Mathf.Atan(Mathf.Tan(half * Mathf.Deg2Rad) * Mathf.Max(Camera.aspect, 1.2f)) * Mathf.Rad2Deg;
            float Slope(float off) => Mathf.Atan2(off, to.z) * Mathf.Rad2Deg;
            float over = Mathf.Max(0f, Slope(to.y + HeadTop) - half * 0.97f), under = Mathf.Max(0f, -half * 0.44f - Slope(to.y - Chin));
            float aside = Slope(to.x), out_ = Mathf.Sign(aside) * Mathf.Max(0f, Mathf.Abs(aside) - wide * 0.72f);
            if (over + under + Mathf.Abs(out_) < 0.01f) return;
            var k = 1f - Mathf.Exp(-dt / 0.16f);
            var turn = stage.Now.Turn.eulerAngles;
            stage.Now.Turn = Quaternion.Euler(turn.x + (under - over) * k, turn.y + out_ * k, 0f);
        }

        public void Dispose()
        {
            Ceiling = null;
            if (body != null) UnityEngine.Object.Destroy(body.gameObject);
        }
    }
}
