using System;
using System.Collections.Generic;
using UnityEngine;

namespace SystemPrompt.World
{
    // 跟着玩家走的同伴。身子和玩家是同一套走法（WorldPlayer），这里只管往哪走、看哪里：慢走时并排，跑起来在侧后，地方窄
    // 就跟在身后；直着过不去先踩玩家走过的路（玩家跳过的矮墙她也跳），再走路网；实在跟丢了，从镜头外面跑过来。玩家停下
    // 她也停下，看玩家在看的东西；玩家坐下，旁边有空位她也坐。
    public sealed class WorldFollower : IDisposable
    {
        const float Lost = 22f;                    // 离这么远就不追了，换个镜头外的地方出来
        const float Crumb = 0.7f;                  // 玩家每走这么远记一个脚印
        const int Crumbs = 50;
        const int Solid = 1 << OpenWorld.WorldLayer;

        // 玩家的一个脚印；Leapt：从上一个脚印到这里腾空过，跳过了矮墙，或者跳下了台子。
        struct Print
        {
            public Vector3 At;
            public bool Leapt;
        }

        readonly WorldPlayer hero, body;
        readonly List<Print> trail = new List<Print>();   // 旧的在前
        Vector3 heroStood;                         // 玩家最近一次脚在地上的位置，起跳点
        bool heroAir;

        float heading;                             // 玩家往哪边走，转弯时慢慢跟，位置不甩来甩去
        float side = 1f, sideFor;                  // 1 在玩家右边，-1 左边
        float wide = 1f, wideFor;                  // 玩家身边有多宽：1 能并排，0 只能跟在身后
        bool resting = true;
        float still = 9f, walking;                 // 玩家停了多久、走了多久
        float blocking;                            // 站着时夹在镜头和玩家中间多久了
        float think;                               // 隔一会儿才重新找路
        Vector3 goal;
        bool direct = true;
        Vector3? over, landing;                    // 走到 goal 就起跳、跳到 over；正在跳向 landing
        float leaping;
        float veer = 1f;                           // 绕柱子时上一次往哪边
        List<Vector3> way;                         // 路网上的路
        int step;
        float wayAge, stuck, reappearIn;
        bool seatAsked;
        bool posted;                               // 剧情让她站到别处、坐到别处去了，说完话才又跟着
        (Vector3 At, float Yaw)? seat;
        float seatFor;

        int gaze;                                  // 0 随便看 1 看玩家 2 看玩家看的东西
        float gazeFor;

        public string Id { get; }
        public IFigure Figure => body.Figure;
        public string Look => body.Look;
        public Vector3 Position => body.Position;
        public float Yaw => body.Yaw;
        public float Speed => body.Speed;
        public bool Seated => body.Seated;
        // 对话时盯着说话的人；不是 null 就只看这里。
        public Vector3? Attention { get; set; }
        // 玩家坐的地方旁边有没有空座位。
        public Func<Vector3, (Vector3 At, float Yaw)?> SeatBeside;

        public WorldFollower(Transform parent, string id, Figure figure, WorldPlayer hero)
        {
            Id = id;
            this.hero = hero;
            body = new WorldPlayer(parent, figure, "Companion", OpenWorld.CompanionLayer);
        }

        public bool Indoors { set => body.Indoors = value; }

        // 剧情里叫她到那里去（<<bring>>）：站着，或者坐在 at 那张凳子上；说完话 Free，接着跟着走。
        public void Post(Vector3 at, float yaw, bool sit)
        {
            posted = true;
            seat = null;
            if (sit) body.SitAt(at, yaw);
            else body.Place(at, yaw);
        }

        // 叫她自己走过去（<<walk>>），走到了就在那里等着；说完话 Free。
        public Awaitable WalkTo(Vector3 at, float yaw, float pace)
        {
            posted = true;
            seat = null;
            return body.WalkTo(at, yaw, 20f, () => !posted, pace);
        }

        public void Free()
        {
            if (!posted) return;
            posted = resting = false;
            trail.Clear();
            way = null;
            think = 0f;
        }
        public bool Shown { set => body.Body.gameObject.SetActive(value); }
        public void Wear(Figure figure) => body.Wear(figure);

        // 换了地方：站到玩家身边。
        public void Join()
        {
            trail.Clear();
            way = null;
            seat = null;
            seatAsked = heroAir = posted = false;
            resting = direct = true;
            over = landing = null;
            stuck = blocking = 0f;
            wide = 1f;
            heroStood = hero.Position;
            heading = hero.Yaw;
            goal = hero.Position;
            var turn = Quaternion.Euler(0f, hero.Yaw, 0f);
            foreach (var off in new[] { new Vector3(1f, 0f, -0.5f), new Vector3(-1f, 0f, -0.5f), new Vector3(1f, 0f, 0.5f), new Vector3(-1f, 0f, 0.5f), new Vector3(0f, 0f, -1.1f), new Vector3(0f, 0f, 1.3f) })
            {
                var at = hero.Position + turn * off;
                if (!Ground(ref at) || !Clear(hero.Position, at) || !WorldPlayer.Fits(at)) continue;
                side = off.x < 0f ? -1f : 1f;
                body.Place(at, hero.Yaw);
                return;
            }
            body.Place(hero.Position, hero.Yaw);
        }

        // ---------------------------------------------------------------- 每帧

        public void Step(float dt, IWorld world)
        {
            if (dt <= 0f) return;
            Remember(dt);
            if (posted) body.Idle(dt);
            else if (hero.Seated) Sit(dt);
            else
            {
                seat = null;
                seatAsked = false;
                if (body.Seated)
                {
                    body.Stand();
                    body.Idle(dt);
                }
                else Walk(dt, world);
            }
            Gaze(dt, world);
        }

        public void Animate(float dt) => body.Animate(dt);

        void Remember(float dt)
        {
            var moving = !hero.Seated && hero.Speed > 0.5f;
            still = moving ? 0f : still + dt;
            walking = moving ? walking + dt : 0f;
            if (moving)
            {
                var v = hero.Velocity;
                heading = Mathf.LerpAngle(heading, Mathf.Atan2(v.x, v.z) * Mathf.Rad2Deg, 1f - Mathf.Exp(-5f * dt));
            }
            if (!hero.Grounded)
            {
                if (!heroAir) Tread(heroStood, false);
                heroAir = true;
                return;
            }
            var leg = trail.Count == 0 ? float.MaxValue : (trail[trail.Count - 1].At - hero.Position).sqrMagnitude;
            if (!heroAir && leg > 9f) trail.Clear();        // 玩家被剧情挪走了：以前的脚印接不上，踩着它们只会在原地打转
            if (heroAir || leg > Crumb * Crumb) Tread(hero.Position, heroAir);
            heroAir = false;
            heroStood = hero.Position;
        }

        void Tread(Vector3 at, bool leapt)
        {
            trail.Add(new Print { At = at, Leapt = leapt });
            if (trail.Count > Crumbs) trail.RemoveAt(0);
        }

        static Vector3 Flat(Vector3 v) { v.y = 0f; return v; }

        void Walk(float dt, IWorld world)
        {
            var gap = Flat(hero.Position - body.Position).magnitude;
            var drop = Mathf.Abs(hero.Position.y - body.Position.y);

            if (landing is Vector3 land)
            {
                // 跟着跳：空中大约半秒，按剩下的距离给速度。
                leaping += dt;
                var to = Flat(land - body.Position);
                body.Drive(dt, to.normalized * Mathf.Clamp(to.magnitude / Mathf.Max(0.12f, 0.52f - leaping), 0.6f, 6.4f));
                if (leaping > 0.15f && body.Grounded || leaping > 1.6f)
                {
                    landing = null;
                    think = 0f;
                }
                return;
            }

            // 玩家停下，她走到差不多的地方就站住；玩家动身她慢半拍，像是看见才跟上。站的地方正好挡着镜头，就挪到旁边去。
            var toLens = Flat(world.Camera.transform.position - hero.Position).normalized;
            var hiding = gap > 0.5f && gap < 4f && wide > 0f && Vector3.Dot(toLens, Flat(body.Position - hero.Position) / gap) > 0.92f;
            blocking = hiding && resting ? blocking + dt : 0f;
            if (resting) resting = gap < 3.4f && drop < 1.2f && walking < 0.22f && blocking < 0.7f;
            else resting = still > 0.2f && gap < 2.2f && drop < 1.2f && !hiding;
            if (resting)
            {
                stuck = 0f;
                // 玩家朝她走过来：往旁边让一步。
                var away = Flat(body.Position - hero.Position);
                body.Drive(dt, gap < 0.72f ? (away.sqrMagnitude > 1e-4f ? away.normalized : Quaternion.Euler(0f, heading + 90f * side, 0f) * Vector3.forward) * 1.3f : Vector3.zero);
                return;
            }

            think -= dt;
            sideFor += dt;
            wayAge += dt;
            if (think <= 0f)
            {
                think = 0.12f;
                Plan(world, gap, toLens);
            }

            Vector3 wish;
            if (direct)
            {
                var error = Flat(Slot() - body.Position);
                var lead = Flat(hero.Velocity);
                wish = lead + error * 2.4f;
                wish = Vector3.ClampMagnitude(wish, Mathf.Max(hero.Speed * 1.14f, Mathf.Min(1.4f + error.magnitude * 1.6f, 6.2f)));
                // 走到前头去了就放慢等着，不掉头往回走。
                if (hero.Speed > 0.5f && error.magnitude < 3f)
                {
                    var ahead = lead / hero.Speed;
                    var forward = Vector3.Dot(wish, ahead);
                    if (forward < hero.Speed * 0.3f) wish += ahead * (hero.Speed * 0.3f - forward);
                }
                else if (error.magnitude < 0.25f) wish = Vector3.zero;
            }
            else
            {
                var to = Flat(goal - body.Position);
                if (over != null && to.magnitude < 0.4f && body.Grounded)
                {
                    landing = over;
                    leaping = 0f;
                    if (Jumpable(body.Position, over.Value)) body.AskJump();
                    return;
                }
                wish = to.magnitude > 0.05f ? to.normalized * Mathf.Clamp(Mathf.Max(hero.Speed * 1.12f, gap * 0.9f), 2.6f, 6.6f) : Vector3.zero;
            }
            body.Drive(dt, Around(wish, direct ? 9f : Flat(goal - body.Position).magnitude));

            stuck = wish.sqrMagnitude > 1f && body.Speed < 0.4f ? stuck + dt : Mathf.Max(0f, stuck - dt * 2f);
            if (gap < Lost && drop < 6f && (stuck < 2.2f || gap < 3f)) return;
            reappearIn -= dt;
            if (reappearIn > 0f) return;
            reappearIn = 0.4f;
            Reappear(world, gap);
        }

        // 想待在哪：并排或侧后；越窄越往后收，只剩一个人的宽度就在玩家走过的路上隔一步。
        Vector3 Slot()
        {
            if (wide <= 0f) return Behind(1.7f);
            var fast = Mathf.InverseLerp(2f, 5.5f, hero.Speed);
            var turn = Quaternion.Euler(0f, heading, 0f);
            var back = Mathf.Lerp(0.15f, 1.3f, fast) + (1f - wide) * 1.1f;
            // 还在另一边的话从玩家身后绕，不从面前穿过去。
            if (Vector3.Dot(body.Position - hero.Position, turn * Vector3.right) * side < 0f) back += 1f;
            return hero.Position + turn * new Vector3(side * wide * Mathf.Lerp(0.95f, 1.05f, fast), 0f, -back);
        }

        Vector3 Behind(float far)
        {
            var from = hero.Position;
            for (var i = trail.Count - 1; i >= 0; i--)
            {
                var leg = Vector3.Distance(from, trail[i].At);
                if (leg >= far) return Vector3.Lerp(from, trail[i].At, far / leg);
                far -= leg;
                from = trail[i].At;
            }
            return from;
        }

        // 玩家的这一边站得下多宽：1、六成、四成、没有。
        float Room(float s)
        {
            var turn = Quaternion.Euler(0f, heading, 0f);
            foreach (var w in Widths)
                if (Clear(hero.Position, hero.Position + turn * new Vector3(s * w, 0f, -0.3f))) return w;
            return 0f;
        }
        static readonly float[] Widths = { 1f, 0.62f, 0.4f };

        void Plan(IWorld world, float gap, Vector3 toLens)
        {
            // 夹在镜头和玩家中间会挡住玩家，换边；换来换去难看，至少待两秒。
            var right = Quaternion.Euler(0f, heading, 0f) * Vector3.right;
            bool InTheWay(float s) => Vector3.Dot(toLens, right * s) > 0.55f;
            var here = Room(side);
            if (sideFor > 2f && (here < 1f || InTheWay(side)))
            {
                var there = Room(-side);
                if (there > here && !InTheWay(-side) || there >= here && InTheWay(side) && !InTheWay(-side))
                {
                    side = -side;
                    sideFor = 0f;
                    here = there;
                }
            }
            // 路过一根灯柱不算变窄：窄了一阵才往后收，宽了一阵才并上来。
            wideFor = Mathf.Approximately(here, wide) ? 0f : wideFor + 0.12f;
            if (wideFor > (here < wide ? 0.34f : 0.7f)) { wide = here; wideFor = 0f; }

            over = null;
            var slot = Slot();
            // 玩家直着看得见：直接去，路上的柱子、桌角由 Around 绕开。
            direct = gap < 9f && (Clear(body.Position, slot) || Clear(body.Position, hero.Position));
            if (direct)
            {
                way = null;
                return;
            }
            // 踩玩家走过的路：最新的、现在直着能走到的那个脚印。
            for (var i = trail.Count - 1; i >= 0 && i > trail.Count - 26; i--)
            {
                var far = Flat(trail[i].At - body.Position).sqrMagnitude;
                if (far > 144f || !Clear(body.Position, trail[i].At)) continue;
                over = i + 1 < trail.Count && trail[i + 1].Leapt ? trail[i + 1].At : (Vector3?)null;
                if (far < 0.3f && over == null) break;   // 就在脚下还看不到更新的：换路网
                goal = trail[i].At;
                way = null;
                return;
            }
            if (way == null || wayAge > 1.5f)
            {
                way = world.Walk.Path(body.Position, hero.Position);
                step = 0;
                wayAge = 0f;
            }
            while (step < way.Count - 1 && (Flat(way[step] - body.Position).sqrMagnitude < 0.5f || Clear(body.Position, way[step + 1]))) step++;
            goal = way[step];
        }

        // 前面有柱子、桌角、别的东西挡着：往旁边偏一点绕过去，绕开之前不换边。
        Vector3 Around(Vector3 wish, float far)
        {
            var speed = wish.magnitude;
            var ahead = Mathf.Min(far, 0.5f + speed * 0.22f);
            if (speed < 0.6f || ahead < 0.3f || Passes(body.Position, wish / speed * ahead)) return wish;
            foreach (var angle in Turns)
                foreach (var s in new[] { veer, -veer })
                {
                    var bent = Quaternion.Euler(0f, angle * s, 0f) * wish;
                    if (!Passes(body.Position, bent / speed * ahead)) continue;
                    veer = s;
                    return bent;
                }
            return wish;
        }
        static readonly float[] Turns = { 25f, 50f, 78f };

        static bool Passes(Vector3 from, Vector3 way)
        {
            const float r = 0.24f;
            var length = way.magnitude;
            return length < 0.01f || !Physics.CapsuleCast(from + Vector3.up * (WorldPlayer.StepUp + 0.1f + r), from + Vector3.up * (WorldPlayer.Height - r), r, way / length, length, Solid, QueryTriggerInteraction.Ignore);
        }

        // 直着走得过去：身子不碰墙，一路脚下都有地（水渠、台阶边上不直着跨）。
        static bool Clear(Vector3 from, Vector3 to)
        {
            var line = Flat(to - from);
            var length = line.magnitude;
            if (!Passes(from, line)) return false;
            var y = from.y;
            for (var d = 0.5f; d < length; d += 0.5f)
            {
                var at = from + line * (d / length);
                if (!Physics.Raycast(new Vector3(at.x, y + 0.7f, at.z), Vector3.down, out var hit, 1.4f, Solid, QueryTriggerInteraction.Ignore)) return false;
                y = hit.point.y;
            }
            return Mathf.Abs(y - to.y) < 0.9f;
        }

        // 要跳才过得去：中间挡着矮墙、落点高一截，或者隔着一道沟；只是走下台子就不用跳。
        static bool Jumpable(Vector3 from, Vector3 to)
        {
            if (to.y - from.y > WorldPlayer.StepUp || !Passes(from, Flat(to - from))) return true;
            var mid = (from + to) / 2f + Vector3.up * 0.5f;
            return !Physics.Raycast(mid, Vector3.down, out var hit, 3f, Solid, QueryTriggerInteraction.Ignore) || hit.point.y < Mathf.Min(from.y, to.y) - 0.4f;
        }

        static bool Ground(ref Vector3 at)
        {
            if (!Physics.Raycast(at + Vector3.up * 1.1f, Vector3.down, out var hit, 2.6f, Solid, QueryTriggerInteraction.Ignore) || hit.normal.y < 0.75f) return false;
            at = hit.point;
            return true;
        }

        // 跟丢了：在玩家附近找个镜头看不见的地方，从那里跑过来。她自己还在画面里就先不动。
        void Reappear(IWorld world, float gap)
        {
            var lens = world.Camera;
            if (gap < 40f && Seen(lens, body.Position)) return;
            var best = float.MaxValue;
            var at = Vector3.zero;
            void Try(Vector3 p)
            {
                var away = Vector3.Distance(p, hero.Position);
                if (away < 3.5f || away > 15f || away >= best || Mathf.Abs(p.y - hero.Position.y) > 3f) return;
                if (Seen(lens, p) || !Ground(ref p) || !WorldPlayer.Fits(p)) return;
                best = away;
                at = p;
            }
            foreach (var p in trail) Try(p.At);
            if (best == float.MaxValue)
                foreach (var p in world.Walk.Nodes) Try(p);
            if (best == float.MaxValue) return;
            var to = Flat(hero.Position - at);
            body.Place(at, Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg);
            stuck = 0f;
            think = 0f;
            way = null;
        }

        static bool Seen(Camera lens, Vector3 feet)
        {
            for (var h = 0.2f; h < 1.6f; h += 0.65f)
            {
                var p = feet + Vector3.up * h;
                var v = lens.WorldToViewportPoint(p);
                if (v.z > 0f && v.x > -0.08f && v.x < 1.08f && v.y > -0.08f && v.y < 1.08f
                    && !Physics.Linecast(lens.transform.position, p, Solid, QueryTriggerInteraction.Ignore)) return true;
            }
            return false;
        }

        // ---------------------------------------------------------------- 坐

        void Sit(float dt)
        {
            if (body.Seated)
            {
                body.Idle(dt);
                return;
            }
            if (!seatAsked && hero.Settled)
            {
                seatAsked = true;
                seatFor = 0f;
                seat = SeatBeside?.Invoke(hero.Position);
            }
            seatFor += dt;
            if (seat is (Vector3 at, float yaw) && seatFor < 5f)
            {
                var to = Flat(at + Quaternion.Euler(0f, yaw, 0f) * Vector3.forward * 0.5f - body.Position);
                if (to.magnitude < 0.45f)
                {
                    body.Sit(at, yaw);
                    seat = null;
                }
                else body.Drive(dt, to.normalized * Mathf.Min(2f, 0.7f + to.magnitude * 1.5f));
                return;
            }
            body.Drive(dt, Vector3.zero);
        }

        // ---------------------------------------------------------------- 看哪里

        void Gaze(float dt, IWorld world)
        {
            if (Figure == null) return;
            if (Attention is Vector3 there)
            {
                Watch(there);
                return;
            }
            var idle = resting || hero.Seated;
            gazeFor -= dt;
            if (gazeFor <= 0f)
            {
                // 走着的时候多半看路，偶尔看玩家一眼；停下来就看看玩家在看什么。
                gaze = gaze != 0 ? 0 : idle ? (UnityEngine.Random.value < 0.6f ? 2 : 1) : hero.Speed < 2.5f ? 1 : 0;
                gazeFor = gaze == 0 ? UnityEngine.Random.Range(1.2f, idle ? 3f : 6f) : gaze == 1 ? UnityEngine.Random.Range(1f, 2.2f) : UnityEngine.Random.Range(2.5f, 4.5f);
            }
            // 能互动的东西就在跟前：她也凑过来看。
            var near = idle && still > 0.5f ? world.Nearest : null;
            if (near != null && Vector3.Distance(near.At, body.Position) < 6f && gaze != 1) Watch(near.Prompt);
            else if (gaze == 2 && idle && Sight(world.Camera) is Vector3 sight) Watch(sight);
            else if (gaze == 1) Watch(hero.Figure?.Eyes ?? hero.Focus);
            else Figure.LookAt(null);
        }

        void Watch(Vector3 at)
        {
            Figure.LookAt(at);
            // 头转不过去的，身子跟着转。
            if (body.Seated || body.Speed > 0.3f) return;
            var to = Flat(at - body.Position);
            if (to.sqrMagnitude > 0.2f && Mathf.Abs(Mathf.DeltaAngle(body.Yaw, Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg)) > 62f) body.Face(at);
        }

        // 镜头正中间对着的东西；天空和脚边的地面不算。
        Vector3? Sight(Camera lens)
        {
            var t = lens.transform;
            var past = Vector3.Distance(t.position, hero.Position) + 1.5f;
            return Physics.Raycast(t.position + t.forward * past, t.forward, out var hit, 40f, Solid, QueryTriggerInteraction.Ignore) && hit.distance > 2f ? hit.point : (Vector3?)null;
        }

        public void Dispose() => body.Dispose();
    }
}
