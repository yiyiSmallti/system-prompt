using System;
using System.Collections.Generic;
using SystemPrompt.UI;
using UnityEngine;

namespace SystemPrompt.World
{
    // 主线的一场从哪开始：场所，主角站的地方（出生点、门、spot、剧情站位的 id），几点。
    public sealed class Opening
    {
        public readonly string Place, At;
        public readonly int Minutes;
        public Opening(string place, string at, int minutes) { Place = place; At = at; Minutes = minutes; }
    }

    // 主线（序章）在大世界的场景里演。对白框、选项、日期牌还是 StoryScreen 的，背景和立绘换成真的地方和真的人；玩家不能走，
    // 谁站在哪、镜头给谁都听剧本的。剧本里的命令（StoryCommands.RegisterStaging）一条对一个方法：
    //   await world.Stage(opening)                 <<scene>>：换一场，画面盖着的时候调，上一场的人全散掉
    //   await world.Cast(人, 外形, 地点, 姿势)      <<bring>>、<<extra>>：直接站到、坐到那里
    //   world.Send(人, 地点, 姿势, 拿着走的姿势)     <<walk>>、<<run>>：走过去、跑过去，不等走到；姿势写 gone 是走到那里就下场
    //   world.Posture(人, 姿势)                     <<pose>>：原地换个姿势
    //   await world.Lay(道具, 地点, 几倍大, 几秒, 滚)  world.Take(道具)  <<prop>>、<<unprop>>：桌上的饭盒、黑板上今天写的字
    //   world.Turn(人, 目标, 只转头)  world.With(人)  <<turn>>、<<with>>
    //   world.Shoot(机位, 一直用)                   <<shot>>
    //   world.Lights(开着)  world.Glow(地点)          <<lights>>、<<glow>>：关灯，手机屏幕照亮的那一小片
    //   world.Dismiss(人)                           <<away>>
    //   await world.Crumble(秒)                     <<crumble>>：房间一块块消失，只剩主角
    //   world.Line(line)  world.Quiet()             一句话开始、说完：镜头、表情、口型
    //   await world.Strike()                        演完了，世界还给玩家
    // 演在潜空间里的那几场多出来的命令见 SeaStage.cs。
    public sealed partial class OpenWorld
    {
        const float Stroll = 1.35f, Dash = 4.2f;             // 台上的人走路、跑起来的快慢，米/秒
        const float Hang = 0.5f;                             // 刚摆好的人，头发和衣服垂下来要这么久
        const string Exit = "gone";                          // 走到那里就下场
        const float RoomFrom = 9f, RoomTo = 1.8f;            // 房间一块块消失：从离主角几米开始，留到几米
        const float Plunge = 6f;                             // 房间没了往下掉，迎面往上的风，米/秒

        // 有自己日程的人，主线里由剧本管，街上和教室里不能再有一个。
        static readonly string[] regulars = { "chatgpt", "claude", "deepseek", "teacher_homeroom" };

        // 台上的一个人，身子和主角同一副。主角也算一个（Body 就是 Hero），只是不归这里造、拆。
        sealed class Actor
        {
            public string Name;
            public WorldPlayer Body;
            public string Pose = "";
            public IFigure EyeOn;                            // <<turn>> 盯着的人、盯着的地方
            public Vector3? Eye;
            public Spot To;                                  // 正走去哪，到了摆什么姿势
            public string Then;
            public List<Vector3> Way;
            public int Leg;
            public float Near, Stuck, Pace;

            public IFigure Figure => Body.Figure;
            public bool Asleep => Motions.Asleep(Pose);
        }

        readonly List<Actor> cast = new List<Actor>();
        readonly List<(string Id, PropObject Made, Lamp[] Lit)> laid = new List<(string, PropObject, Lamp[])>();     // 剧本摆上来的道具，和它自带的灯
        Actor lead;                                          // 主角
        int act;                                             // 第几场，换场时还没读完的人就不用上了
        bool absent;                                         // 这一场没有主角（<<away 我>>）
        bool pinned;                                         // 剧本点名的机位写了 hold：谁说话都不换
        bool stale;                                          // 有人换了地方，或者刚用过点名的机位：两个人之间的镜头要重新架
        IFigure last, before;                                // 最近开口的两个人
        RoomErase erase;                                     // 房间正在消失，或者已经没了
        float placed;                                        // 上次摆人以后过了多久
        Lamp glow;                                           // 关了灯以后亮着的那块屏幕

        // 主线正在这里演。
        public bool Staged { get; private set; }

        // 都就位了，可以拉开幕。
        public bool Posed => !Gone && !moving && placed > Hang;

        // 房间正在一块块消失，或者已经没了（<<crumble>>）。
        public bool Falling => erase != null;

        // ---------------------------------------------------------------- 换场

        public async Awaitable Stage(Opening opening)
        {
            var to = Places.Find(opening.Place) ?? throw new ArgumentException($"没有「{opening.Place}」这个场所");
            while (moving && !Gone) await Awaitable.NextFrameAsync();
            if (Gone) return;
            moving = true;
            try
            {
                Dismiss();
                EndScene();
                Staged = true;
                Time.Set(opening.Minutes);
                await Enter(to, opening.At, null, 0f);
                if (!Gone) await Clothed();
                if (Gone) return;
                foreach (var who in regulars) Life.SendAway(who);
                lead = new Actor { Name = "我", Body = Hero };
                Life.Keep(Hero.Position);
                placed = 0f;
            }
            finally { moving = false; }
        }

        // 演完了：从平时开局的地方、开局的钟点开始自由行动。画面盖着的时候调。
        public async Awaitable Strike()
        {
            while (moving && !Gone) await Awaitable.NextFrameAsync();
            if (Gone) return;
            moving = true;
            try
            {
                Dismiss();
                EndScene();
                Staged = false;
                Time.Set(Save.minutes);
                await Enter(Places.Find(Save.place) ?? Places.Find(FirstPlace), "", null, 0f);
                if (!Gone) await Clothed();
            }
            finally { moving = false; }
        }

        // 换场所时主角跟着换衣服（Outfits），换好以前画面是黑的。
        async Awaitable Clothed()
        {
            while (Outfits.Busy && !Gone) await Awaitable.NextFrameAsync();
            if (!Gone) await Fade(0f, 0f);
        }

        // 台上的人全散掉。
        void Dismiss()
        {
            foreach (var a in cast) a.Body.Dispose();
            cast.Clear();
            Tidy();
            Rebuild();
            Still();
            Life?.Strike();
            Glow(null);
            Lights(true);
            lead = null;
            last = before = null;
            absent = pinned = stale = false;
            if (!Alive(Hero?.Figure)) return;
            Hero.Figure.Shown = true;
            Hero.Figure.Face(null);
            Hero.Figure.LookAt(null);
        }

        // ---------------------------------------------------------------- 谁在哪

        bool Me(string who) => who == "我" || who == Game.State.playerName || who == GameState.PlayerId;

        Actor ActorOf(string who)
        {
            foreach (var a in cast)
                if (string.Equals(a.Name, who, StringComparison.OrdinalIgnoreCase)) return a;
            return null;
        }

        Actor On(string who) => (Me(who) ? lead : ActorOf(who)) ?? throw new ArgumentException($"「{who}」不在台上");

        Spot Mark(string id) => FindSpot(id) ?? throw new ArgumentException($"{Place.Name}里没有「{id}」这个地点");

        // 台上的人里有没有站在这扇门跟前的。
        bool Stands(Vector3 door)
        {
            foreach (var a in cast) if (Near(door, a.Body.Position)) return true;
            return false;
        }

        // 直接到那里，姿势也摆好。look 是人物模型名或者 NPC 的 id；空着就是同伴今天该穿的那一身。
        public async Awaitable Cast(string who, string look, string spot, string pose)
        {
            var at = Mark(spot);
            if (Me(who))
            {
                absent = false;
                Hero.Figure.Shown = true;
                Put(lead, at, pose);
                return;
            }
            var actor = ActorOf(who);
            if (look == null) look = GameData.Character(who) != null ? Outfits.Of(this, who, Place) : throw new ArgumentException($"没有「{who}」这个角色；没有名字的人用 <<extra 名字 外形 地点>>");
            foreach (var npc in Content.Npcs) if (npc.Id == look) look = npc.Look;
            if (actor == null || actor.Body.Look != look)        // 换了一身的（觉醒）换一副身子上来
            {
                var scene = act;
                await Figure.Preload(look);
                if (Gone || scene != act) return;
                if (ActorOf(who) != null) Leave(who);
                actor = new Actor { Name = who, Body = new WorldPlayer(transform, new Figure(look, transform, CityLife.HeightOf(look)), who, CompanionLayer) { Indoors = Hero.Indoors } };
                var body = actor.Body;
                body.Stepped += (foot, speed) => Tread(foot, speed, body.Indoors, Vector3.Distance(body.Position, Lens.Camera.transform.position));
                body.Body.gameObject.SetActive(shown);
                cast.Add(actor);
                Life.Cast(actor.Figure);
            }
            Put(actor, at, pose);
        }

        void Put(Actor a, Spot at, string pose)
        {
            Life.Keep(at.Pos);
            a.To = null;
            a.Way = null;
            a.EyeOn = null;
            a.Eye = null;
            a.Pose = pose;
            var how = Motions.Pose(pose);
            if (how.Seat || how.Lie) a.Body.SitAt(at.Pos, at.Yaw);   // 躺着的也不找地，身子就在给的高度上
            else a.Body.Place(at.Pos, at.Yaw);
            a.Figure.Pose(pose);
            (a.Figure as Figure)?.Settle();
            placed = 0f;
            stale = true;
        }

        // 还在路上的直接到位：镜头正要切到他身上。
        void Settle(Actor a)
        {
            if (a?.To != null) Put(a, a.To, a.Then == Exit ? "stand" : a.Then);
        }

        // 原地换个姿势：趴着的坐起来，看清单的把手放下。坐着的要站、站着的要坐得走过去（<<walk>>）。
        public void Posture(string who, string pose)
        {
            var a = On(who);
            var (now, to) = (Motions.Pose(a.Pose), Motions.Pose(pose));
            if (a.To != null || now.Seat != to.Seat || now.Lie != to.Lie) throw new ArgumentException($"{who} 现在「{(a.To != null ? "正在走" : a.Pose)}」，不能原地换成「{pose}」");
            a.Pose = pose;
            a.Figure.Pose(pose);
        }

        // 剧本摆上来的东西全收走，还没读完的不用摆了。
        void Tidy()
        {
            act++;
            foreach (var t in laid) Remove(t.Made, t.Lit);
            laid.Clear();
        }

        // <<leave 道具>>：说完话也留在那里，主角走远了、换了场所才收。
        readonly List<(string Id, PropObject Made, Lamp[] Lit)> spared = new List<(string, PropObject, Lamp[])>();

        public void Spare(string id)
        {
            var i = laid.FindIndex(t => t.Id == id);
            if (i < 0) throw new ArgumentException($"「{id}」没有摆出来，留不下");
            spared.Add(laid[i]);
            laid.RemoveAt(i);
        }

        void Sweep(bool all)
        {
            for (var i = spared.Count - 1; i >= 0; i--)
            {
                if (!all && (spared[i].Made.Root.position - Hero.Position).sqrMagnitude < 256f) continue;
                Remove(spared[i].Made, spared[i].Lit);
                spared.RemoveAt(i);
            }
        }

        void Remove(PropObject made, Lamp[] lit)
        {
            glides.Remove(made);
            foreach (var lamp in lit) Sky.Lamps.Remove(lamp);
            made.Dispose();
        }

        // 摆一件道具，换场、说完话时收走。同一件再摆就是挪个地方。spot 写的是人，就放在他脚前头：喂猫那几个动作松手的地方。
        // scale 是放大缩小几倍：三脚架收低一截。seconds 不是一下子换过去，这么多秒里从原来的地方、原来的大小滑到新的（还没摆的从一丁点儿
        // 长起来），不等它到；roll 是像轮子一样滚着去。
        public async Awaitable Lay(string id, string spot, float scale = 1f, float seconds = 0f, bool roll = false)
        {
            var who = FindFigure(spot);
            var at = Alive(who) ? Before(who.Root) : Mark(spot);
            if (seconds > 0f && laid.FindIndex(t => t.Id == id) is >= 0 and var there)
            {
                Slide(laid[there].Made, laid[there].Lit, at, scale, seconds, roll).Forget();
                return;
            }
            Take(id);
            if (!Staged && !Alive(who)) Life.Clear(at.Pos);         // 石凳上要摆东西，坐在那儿的路人让开
            var scene = act;
            var grown = scale;
            if (seconds > 0f) scale *= 0.02f;
            var item = id.Split('/')[0];                     // 同一样东西要摆两件：briefcase 和 briefcase/2
            var made = await PropObject.MakeAsync(item, transform, at.Pos, at.Yaw, scale);
            if (made == null) return;                        // 找不到的那边已经报过
            if (Gone || scene != act)
            {
                made.Dispose();
                return;
            }
            var lit = PropPool.Lit(new PropPlace { Id = item, Pos = at.Pos, Yaw = at.Yaw, Scale = scale }, made.Def);
            foreach (var lamp in lit) Sky.Lamps.Hang(lamp);
            laid.Add((id, made, lit));
            if (seconds > 0f) Slide(made, lit, at, grown, seconds, roll).Forget();
        }

        // 摆着的那件滑到、滚到、长到新的样子：往下掉的越掉越快，别的慢起慢停；自带的灯跟着走。又挪一次，前一次就不算了。
        readonly Dictionary<PropObject, int> glides = new Dictionary<PropObject, int>();

        async Awaitable Slide(PropObject made, Lamp[] lit, Spot to, float scale, float seconds, bool roll)
        {
            var root = made.Root;
            var turn = glides[made] = glides.TryGetValue(made, out var last) ? last + 1 : 1;
            var (from, size) = (root.localPosition, root.localScale.x);
            var (facing, face) = (root.localEulerAngles.y, to.Yaw);
            var falls = to.Pos.y < from.y - 0.05f && !roll;
            var (spun, at, half) = (root.localEulerAngles.z, from, made.Def.Size.y * 0.5f);
            for (var t = 0f; t < 1f;)
            {
                await Awaitable.NextFrameAsync();
                if (Gone || root == null || !glides.TryGetValue(made, out var newest) || newest != turn) return;
                t = Mathf.Min(1f, t + UnityEngine.Time.unscaledDeltaTime / seconds);
                var k = falls ? t * t : Mathf.SmoothStep(0f, 1f, t);
                var now = Vector3.Lerp(from, to.Pos, k);
                var big = Mathf.Lerp(size, scale, k);
                var yaw = Mathf.LerpAngle(facing, face, k);
                if (roll) spun -= Vector3.Dot(now - at, Quaternion.Euler(0f, yaw, 0f) * Vector3.right) / Mathf.Max(0.02f, half * big) * Mathf.Rad2Deg;
                at = now;
                root.SetLocalPositionAndRotation(now, Quaternion.Euler(0f, yaw, spun));
                root.localScale = Vector3.one * big;
                var place = PropPool.Lit(new PropPlace { Id = made.Def.Id, Pos = now, Yaw = yaw, Scale = big }, made.Def);
                for (var i = 0; i < lit.Length; i++) (lit[i].Pos, lit[i].Range) = (place[i].Pos, place[i].Range);
            }
        }

        static Spot Before(Transform who)
        {
            var at = who.position + who.forward * 0.53f + who.right * 0.05f;
            if (Physics.Raycast(at + Vector3.up * 0.7f, Vector3.down, out var hit, 2f, 1 << WorldLayer, QueryTriggerInteraction.Ignore)) at.y = hit.point.y;
            return new Spot { Pos = at, Yaw = who.eulerAngles.y };
        }

        public void Take(string id)
        {
            foreach (var list in new[] { laid, spared })
            {
                var i = list.FindIndex(t => t.Id == id);
                if (i < 0) continue;
                Remove(list[i].Made, list[i].Lit);
                list.RemoveAt(i);
            }
        }

        // 走过去，剧本接着往下走。说话时还没走到的直接到位，那时镜头正好要切。carry：两手抱着东西走的姿势。run：跑过去。
        public void Send(string who, string spot, string pose, string carry = "", bool run = false)
        {
            if (carry != "" && !Motions.Pose(carry).Walks) throw new ArgumentException($"「{carry}」不是能走着摆的姿势");
            var a = On(who);
            a.To = Mark(spot);
            a.Then = pose;
            a.Pace = run ? Dash : Stroll;
            a.Way = null;
            a.EyeOn = null;
            a.Eye = null;
            a.Pose = carry;
            stale = true;
            Life.Keep(a.To.Pos);
            if (a.Body.Seated) a.Body.Stand();               // 拿着走的姿势等站起来再摆（March）
            else a.Figure.Pose(carry);
        }

        // 坐着、蹲着、跪着、浮着的，身子朝哪是摆的时候定好的，要看谁只转头。
        static bool Rooted(Actor a) => a.Body.Seated || Motions.Pose(a.Pose).Free;

        // 转过去看着谁、看着哪，一直到 off 或者换了地方。坐着的只转头，站着的写了 head 也只转头。
        public void Turn(string who, string target, bool head = false)
        {
            var a = On(who);
            a.EyeOn = null;
            a.Eye = null;
            if (target == "off") return;
            if (Me(target)) a.EyeOn = Hero.Figure;
            else if (ActorOf(target) is Actor to) a.EyeOn = to.Figure;
            else a.Eye = Mark(target).Pos + Vector3.up * 1.2f;
            if (!head && !Rooted(a) && a.To == null) a.Body.Face(a.EyeOn != null ? a.EyeOn.Eyes : a.Eye.Value);
        }

        // 主角接下来和谁说话：两个人转向对方，镜头架在他们中间。不写人是谁也不对着谁了。
        public void With(string who)
        {
            watched = null;
            stale = true;
            other = who == null ? null : On(who).Figure;
            if (other == null) return;
            (last, before) = (other, Hero.Figure);
            var a = ActorOf(who);
            Settle(a);
            Settle(lead);
            if (!Rooted(a)) a.Body.Face(Hero.Position);
            if (!Rooted(lead)) Hero.Face(a.Body.Position);
            pinned = false;
            Across();
        }

        // 下场。走掉的人用 <<walk 人 门口 gone>>。
        public void Leave(string who)
        {
            if (Me(who))
            {
                absent = true;
                other = null;
                Hero.Figure.Shown = false;
                return;
            }
            var a = On(who);
            if (a.Figure == other) other = null;
            if (a.Figure == watched) watched = null;
            if (a.Figure == last) last = null;
            if (a.Figure == before) before = null;
            if (a.Figure == speaking) Hush();
            Life.Uncast(a.Figure);
            cast.Remove(a);
            a.Body.Dispose();
        }

        // 房间从远到近一块块消失，最后整个收走，只剩主角和一片深水，一直到换场。
        public async Awaitable Crumble(float seconds)
        {
            var (scene, centre) = (act, Hero.Position + Vector3.up * 0.3f);
            Rebuild();
            erase = new RoomErase(Sky);
            for (var t = 0f; t < seconds; t += UnityEngine.Time.deltaTime)
            {
                erase.Left(centre, Mathf.Lerp(RoomFrom, RoomTo, Mathf.SmoothStep(0f, 1f, t / seconds)));
                Hero.Draft = Plunge * Mathf.SmoothStep(0f, 1f, t / seconds);
                await Awaitable.NextFrameAsync();
                if (Gone || scene != act) return;
            }
            erase.Bare();
            Hero.Draft = Plunge;
            set.Shown = false;
            holder.SetActive(false);
        }

        void Rebuild()
        {
            if (erase == null) return;
            erase.Dispose();
            erase = null;
            Hero.Draft = 0f;
            if (set != null) set.Shown = shown;
            if (holder != null) holder.SetActive(shown);
        }

        // ---------------------------------------------------------------- 每帧

        void Act(float dt)
        {
            placed += dt;
            erase?.Fall(dt * 0.9f);
            Buoy(dt);
            if (lead == null) Hero.Idle(dt);
            else March(lead, dt);
            for (var i = cast.Count - 1; i >= 0; i--) March(cast[i], dt);   // 走到门口的会下场
        }

        void March(Actor a, float dt)
        {
            var body = a.Body;
            if (a.To == null || body.Seated)
            {
                body.Idle(dt);
                return;
            }
            if (a.Way == null)
            {
                if (a.Pose != "") a.Figure.Pose(a.Pose);
                a.Way = Route(body.Position, Motions.Pose(a.Then == Exit ? null : a.Then).Seat ? body.Beside(a.To.Pos, a.To.Yaw) : a.To.Pos);
                a.Leg = 0;
                a.Near = float.MaxValue;
                a.Stuck = 0f;
            }
            var final = a.Leg == a.Way.Count - 1;
            var way = a.Way[a.Leg] - body.Position;
            way.y = 0f;
            var left = way.magnitude;
            a.Stuck = left < a.Near - 0.01f ? 0f : a.Stuck + dt;
            a.Near = Mathf.Min(a.Near, left);
            if (left < (final ? 0.06f : 0.35f) || a.Stuck > 0.8f)
            {
                body.Idle(dt);
                if (final) Arrive(a);
                else
                {
                    a.Leg++;
                    a.Near = float.MaxValue;
                    a.Stuck = 0f;
                }
                return;
            }
            // 最后几步慢下来。
            body.Drive(dt, way / left * (final ? Mathf.Min(a.Pace, 0.4f + left * 2f, left / dt) : a.Pace));
        }

        void Arrive(Actor a)
        {
            var (at, pose) = (a.To, a.Then);
            a.To = null;
            a.Way = null;
            if (pose == Exit)
            {
                Leave(a.Name);
                return;
            }
            var seat = Motions.Pose(pose).Seat;
            var off = at.Pos - a.Body.Position;
            off.y = 0f;
            if (off.magnitude > (seat ? 1.4f : 0.6f))
            {
                Debug.LogError($"{Place.Name}：{a.Name} 走不到「{at.Id}」，差 {off.magnitude:0.0} 米，直接放过去");
                Put(a, at, pose);
                return;
            }
            a.Pose = pose;
            stale = true;
            if (seat) a.Body.Sit(at.Pos, at.Yaw);
            else a.Body.Face(a.Body.Position + Quaternion.Euler(0f, at.Yaw, 0f) * Vector3.forward);
            a.Figure.Pose(pose);
        }

        // 直着过得去就直着走；过不去走路网，看得见后面的节点就不先退回去踩前面的。
        List<Vector3> Route(Vector3 from, Vector3 to)
        {
            if (Open(from, to)) return new List<Vector3> { to };
            var way = Walk.Path(from, to);
            if (way[way.Count - 1] != to) way.Add(to);
            for (var i = way.Count - 1; i > 0; i--)
            {
                if (!Open(from, way[i])) continue;
                way.RemoveRange(0, i);
                break;
            }
            return way;
        }

        static bool Open(Vector3 from, Vector3 to)
        {
            var way = to - from;
            if (Mathf.Abs(way.y) > 0.4f) return false;
            way.y = 0f;
            var far = way.magnitude;
            if (far < 0.05f) return true;
            Vector3 low = from + Vector3.up * 0.6f, high = from + Vector3.up * 1.25f;
            return !Physics.CapsuleCast(low, high, 0.24f, way / far, far, 1 << WorldLayer, QueryTriggerInteraction.Ignore);
        }

        // 大家看着正在说话的人，说话的人看着上一个开口的；剧本让盯着哪就盯着哪。
        void Attend()
        {
            if (lead != null && !absent) Mind(lead);
            foreach (var a in cast) Mind(a);
        }

        void Mind(Actor a)
        {
            var me = a.Figure;
            if (!Alive(me)) return;
            Vector3? to = null;
            if (!a.Asleep && a.To == null)
            {
                var who = Alive(a.EyeOn) ? a.EyeOn : a.Eye != null ? null : me == last ? before : last;
                if (who != null && Alive(who) && who != me && !(absent && who == Hero.Figure))
                {
                    if (who == a.EyeOn || (who.Eyes - me.Eyes).sqrMagnitude < 36f) to = who.Eyes;
                }
                else to = a.Eye;
            }
            me.LookAt(to);
        }

        // ---------------------------------------------------------------- 镜头和台词

        // 屋里的灯（<<lights>>）。换场时又是亮着的。
        public void Lights(bool on) => Sky.LightsOff = !on;

        // 关了灯，一块屏幕照亮的那一小片（<<glow>>）：at 是屏幕在哪，空着是熄掉。
        public void Glow(string at)
        {
            if (glow != null) Sky.Lamps.Remove(glow);
            glow = at == null ? null : Sky.Lamps.Add(Mark(at).Pos + Vector3.up * 0.3f, new Color(0.62f, 0.80f, 1.15f), 2.4f);
        }

        // 剧本点名的机位。用到下一个开口的人为止；hold 是谁说话都不换，直到换别的机位或者 off。
        public void Shoot(string name, bool hold)
        {
            pinned = false;
            if (name == "off") return;
            var shot = Framed(name);
            pinned = hold;
            watched = null;
            stale = true;
            Lens.Show(shot);
        }

        // 补充文件里起了名字的机位；城里写「街区:名字」。
        CameraShot Framed(string id)
        {
            var (area, name) = Split(id);
            foreach (var l in Layouts)
                if ((area == "" || l.Key == area) && l.Shots.Find(s => s.Id == name) is CameraShot shot) return shot;
            throw new ArgumentException($"{Place.Name}里没有「{id}」这个机位");
        }

        // 一句话开始。没写表情的沿用刚才的；旁白、心里话、屏幕上的字，画面留着不动。
        public void Line(LineInfo line)
        {
            Hush();
            var who = SpeakerOf(line);
            if (!Alive(who) || absent && who == Hero.Figure) who = null;
            if (who == null)
            {
                Lens.Speaker(null);
                return;
            }
            if (who != last) (before, last) = (last, who);
            if (!pinned) Give(who);
            if (line.Face != null) who.Face(line.Face);
            if (line.Kind == LineKind.Thinking) return;
            speaking = who;
            voice = line.Voice;
            mouth = Mathf.Clamp(line.Text.Length * 0.1f, 0.5f, 6f);
        }

        public void Quiet() => Hush();

        // 轮到玩家选了。
        public void Asking()
        {
            if (!pinned) Lens.Asking();
        }

        // 镜头给开口的人。主角和对面的人之间是双人镜头和正反打，别的人单独给近景；头一个在主角跟前开口的就是对面的人。
        void Give(IFigure who)
        {
            foreach (var a in cast) if (a.Figure == who) Settle(a);
            var hero = absent ? null : Hero.Figure;
            if (hero != null) Settle(lead);
            if (hero != null && who != hero && !Alive(other) && (who.Eyes - hero.Eyes).sqrMagnitude < 12f) other = who;
            if (hero == null || !Alive(other) || who != hero && who != other)
            {
                if (watched != who || stale) Lens.Solo(watched = who);
                stale = false;
                return;
            }
            if (watched != null || stale || !Lens.Between(hero, other)) Across();
            Lens.Speaker(who);
        }

        void Across()
        {
            watched = null;
            stale = false;
            Lens.Open(Hero.Figure, other, null, Aside(other), true);
        }

        // 站在两个人旁边的第三个人：镜头躲开那一侧。
        IFigure Aside(IFigure with)
        {
            IFigure best = null;
            var near = 9f;
            foreach (var a in cast)
            {
                if (a.Figure == with || !Alive(a.Figure)) continue;
                var far = (a.Body.Position - Hero.Position).sqrMagnitude;
                if (far < near) (best, near) = (a.Figure, far);
            }
            return best;
        }

        // 用的是剧本点名、一直不换的机位。
        public bool Pinned => pinned;

        // 台上都有谁、摆着什么姿势、在不在走（E2E/StageRun.cs 一句一句核对站位）。
        public IEnumerable<(string Name, WorldPlayer Body, string Pose, bool Walking)> OnStage
        {
            get
            {
                if (lead != null && !absent) yield return (lead.Name, lead.Body, lead.Pose, lead.To != null);
                foreach (var a in cast) yield return (a.Name, a.Body, a.Pose, a.To != null);
            }
        }

        // 正说话的人的头在画面上的哪里，对白框的尖角指过去。
        public Vector3? Mouthpiece => Alive(last) && !(absent && last == Hero.Figure) ? last.Eyes : (Vector3?)null;
    }
}
