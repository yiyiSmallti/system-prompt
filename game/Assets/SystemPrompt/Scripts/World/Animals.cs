using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Playables;
using UnityEngine.Rendering;

namespace SystemPrompt.World
{
    // 猫狗鸽子乌鸦，还有池子里的锦鲤、鸭子，深夜的天鲸。模型和动作在 Resources/World/animals/。
    //   猫：布局里 kind=cat 的点，一点一只，可以摸；有人冲过来会躲开，过一会儿自己走回来。
    //   鸽子、麻雀：在玩家附近挑块空地，一群一群地啄食，人走近就一起飞到别处去。
    //   乌鸦：停在电线杆和路灯上，早上下来翻垃圾。狗：有的老人和大人牵着一只。
    // 走近了才造模型，一帧一只；走远了收掉。看不见的不动，越远动得越稀。
    sealed class Animals : IDisposable
    {
        const float Near = 50f, Gone = 66f;            // 这么近才造模型、这么远收掉

        public readonly CityLife Owner;
        public readonly Life Life;
        public readonly Town Town;
        public bool Settling { get; private set; }     // 画面盖着，哪里都能放

        readonly List<Keeper> keepers = new List<Keeper>();
        readonly List<Creature> all = new List<Creature>();
        readonly List<Vector3> around = new List<Vector3>();     // 玩家附近的路口，找空地从这里出发
        readonly List<Vector3> haunts = new List<Vector3>();     // 鸟爱去的地方
        Vector3 gathered = Vector3.one * float.MaxValue;
        bool made, ready;

        public Animals(CityLife owner, Life life)
        {
            Owner = owner;
            Life = life;
            Town = life.Town;
            keepers.Add(new Cats(this));
            if (!Town.City) return;
            foreach (var l in Town.Layouts)
                foreach (var s in l.Spots)
                    if (s.Id == "fountain" || s.Id == "clock" || s.Id == "stage" || s.Id == "well") haunts.Add(s.Pos);
            keepers.Add(new Flocks(this));
            keepers.Add(new Crows(this));
            keepers.Add(new Dogs(this));
            keepers.Add(new Ponds(this));
            keepers.Add(new SkyWhale(this));
        }

        public async Awaitable Ready()
        {
            foreach (var k in keepers)
                foreach (var id in k.Needs)
                {
                    await Breed.Of(id).Load();
                    if (Life.Root == null) return;
                }
            ready = true;
        }

        public void Come() { }

        // 场所藏起来了：模型收掉，谁在哪还记着。
        public void Leave()
        {
            foreach (var c in all) c.Strip();
        }

        public void Settle()
        {
            if (!ready) return;
            Settling = true;
            foreach (var k in keepers) k.Settle();
            for (var i = 0; i < all.Count; i++) Draw(all[i], 0f);
            Settling = false;
        }

        public void Step(float dt, List<Overhead> overheads)
        {
            if (!ready) return;
            made = false;
            foreach (var k in keepers) k.Step(dt, overheads);
            for (var i = 0; i < all.Count; i++) Draw(all[i], dt);
        }

        public void Add(Creature c) => all.Add(c);

        public void Remove(Creature c)
        {
            c.Strip();
            all.Remove(c);
        }

        void Draw(Creature c, float dt)
        {
            c.Tick(dt);
            var eye = Town.Eye;
            var away = (c.At - eye.At).magnitude;
            c.Seen = away < 160f && eye.Sees(c.At + Vector3.up * (c.Size * 0.4f), c.Size);
            if (c.Body == null)
            {
                // 已经在眼前了就等它出画面，不凭空冒出来。
                if (away > c.Reach || !c.Breed.Ready || !Settling && (made || c.Seen && away < c.Reach * 0.5f)) return;
                made = true;
                c.Dress(Life.Root);
                if (c.Body == null) return;
            }
            else if (away > c.Reach + Gone - Near) { c.Strip(); return; }
            c.Body.Root.SetPositionAndRotation(c.At, Quaternion.Euler(c.Pitch, c.Yaw, c.Roll));
            // 脚边的看不见也算：影子会进画面。
            c.Body.Step(dt, !c.Seen && away > 8f ? float.MaxValue : away < 12f ? 0f : away < 25f ? 0.03f : away < 45f ? 0.06f : 0.1f, away, c.Look);
        }

        // ---------------------------------------------------------------- 找地方

        // 离 near 这么远的一块能落脚的空地，找不到是 null（下一轮还会再找）。
        public Vector3? Field(Vector3 near, float least, float most, float room, Func<Vector3, bool> ok, int tries = 8)
        {
            Gather();
            if (around.Count == 0) return null;
            for (; tries > 0; tries--)
            {
                var at = around[Town.Dice.Next(around.Count)];
                var turn = Town.Roll(0f, Mathf.PI * 2f);
                at += new Vector3(Mathf.Sin(turn), 0f, Mathf.Cos(turn)) * Town.Roll(0.8f, 4.5f);
                var far = Track.Flat(at - near).magnitude;
                if (far < least || far > most || !Open(ref at, room) || !ok(at)) continue;
                return at;
            }
            return null;
        }

        void Gather()
        {
            if (Track.Flat(Town.Hero.At - gathered).sqrMagnitude < 100f) return;
            gathered = Town.Hero.At;
            around.Clear();
            foreach (var n in Town.Map.At) if (Track.Flat(n - gathered).sqrMagnitude < 3600f) around.Add(n);
            var nodes = around.Count;
            foreach (var h in haunts)
                if (Track.Flat(h - gathered).sqrMagnitude < 2500f)
                    for (var i = 0; i < nodes; i += 3) around.Add(h);       // 三成的机会去爱去的地方
        }

        // 平的，没有墙和柱子，不在车道上，不堵着门。
        bool Open(ref Vector3 at, float room)
        {
            if (!Town.Ground.Floor(at, out var y)) return false;
            at.y = y;
            for (var i = 0; i < 6; i++)
            {
                var way = Quaternion.Euler(0f, i * 60f, 0f) * Vector3.forward;
                if (!Town.Ground.Floor(at + way * room, out var edge) || Mathf.Abs(edge - y) > 0.14f || Town.Ground.Wall(at + Vector3.up * 0.3f, way, room + 0.3f) >= 0f) return false;
            }
            foreach (var l in Town.Layouts)
                foreach (var d in l.Doors) if ((d.Pos - at).sqrMagnitude < 16f) return false;
            foreach (var t in Town.Roads.Net.Tracks)
                if (t.Nearest(at, out var away) >= 0f && away < 2.6f + room) return false;
            return true;
        }

        public void Dispose()
        {
            foreach (var c in all) c.Strip();
            all.Clear();
            keepers.Clear();
        }
    }

    // 管一类动物的：有几只、在哪、什么时候来什么时候走。
    abstract class Keeper
    {
        protected readonly Animals Zoo;
        protected readonly Town Town;

        protected Keeper(Animals zoo)
        {
            Zoo = zoo;
            Town = zoo.Town;
        }

        public abstract IEnumerable<string> Needs { get; }       // 用到哪几种动物
        public abstract void Settle();
        public abstract void Step(float dt, List<Overhead> overheads);

        protected bool Day => Town.Night < 0.45f;
        protected float FromHero(Vector3 at) => Track.Flat(at - Town.Hero.At).magnitude;
        protected bool Unseen(Vector3 at) => Zoo.Settling || !Town.Eye.Sees(at + Vector3.up * 0.3f, 2f) || (at - Town.Eye.At).sqrMagnitude > 2500f;
    }

    // ---------------------------------------------------------------- 模型和动作

    // 一种动物。读过一次就一直留着。
    sealed class Breed
    {
        static readonly Dictionary<string, Breed> known = new Dictionary<string, Breed>();

        public readonly string Id;
        public readonly PropDef Def;                   // 目录里没有就是 null，那就永远不出现
        readonly Dictionary<string, AnimationClip> clips = new Dictionary<string, AnimationClip>();
        readonly Dictionary<string, bool> loops = new Dictionary<string, bool>();
        GameObject model;
        bool loading;

        public static Breed Of(string id) => known.TryGetValue(id, out var b) ? b : known[id] = new Breed(id);

        Breed(string id)
        {
            Id = id;
            Def = Catalog.Find(id);
            if (Def == null) Debug.LogError($"没有动物「{id}」：不在 animals/catalog.json 里");
        }

        public bool Ready { get; private set; }

        public async Awaitable Load()
        {
            while (loading) await Awaitable.NextFrameAsync();
            if (Ready || Def == null || model != null) return;
            loading = true;
            var path = LayoutReader.Root + Def.Folder + "/" + Id;
            var read = Resources.LoadAsync<GameObject>(path);
            await Awaitable.FromAsyncOperation(read);
            loading = false;
            model = read.asset as GameObject;
            if (model == null) Debug.LogError($"找不到动物模型 Resources/{path}.fbx");
            else
            {
                foreach (var clip in Resources.LoadAll<AnimationClip>(path)) clips[clip.name] = clip;
                Ready = true;
            }
        }

        public AnimationClip Clip(string act)
        {
            if (clips.TryGetValue(act, out var clip)) return clip;
            Debug.LogError($"动物 {Id} 没有动作 {act}（有的：{string.Join(" ", clips.Keys)}）");
            return clips[act] = null;
        }

        public bool Loops(string act) => loops.TryGetValue(act, out var loop) ? loop : loops[act] = Def == null || Def.Raw["clips"][act]["loop"].Bool(true);
        public float Seconds(string act) => Clip(act) is AnimationClip clip && clip != null ? clip.length : 1f;

        // 这个步子原速是多少米每秒。飞起来脚不沾地，模型那边量不出来，按各种鸟平时飞多快写在这里。
        public float Pace(string gait)
        {
            if (gait == "fly") return Id == "sparrow" ? 6.5f : Id == "crow" ? 7f : Id == "gull" ? 6f : 8f;
            var pace = Def == null ? 1f : Def.Raw["pace"][gait].Float();
            if (pace > 0f) return pace;
            Debug.LogError($"动物 {Id} 没写 {gait} 走多快（animals/catalog.json 的 pace）");
            return 1f;
        }

        // 随便一种毛色，头一种最常见。没有几种的是 null。
        public string Coat(Town town, float common) =>
            Def == null || Def.Variants.Length < 2 ? null : town.Luck(common) ? Def.Variants[0].Name : Def.Variants[town.Dice.Next(Def.Variants.Length)].Name;
    }

    // 看得见的那一份。动作自己推进：换动作时两段叠着过渡，远了攒几帧动一次；头朝哪看加在动作上面。
    sealed class Beast : IDisposable
    {
        const float Shade = 24f;                       // 再远不投影子

        public readonly PropObject Prop;
        public readonly Transform Root, Head, Neck, Throat;
        readonly Breed breed;
        readonly List<Renderer> looks = new List<Renderer>();
        readonly List<string> acts = new List<string>();
        readonly List<float> weights = new List<float>();
        PlayableGraph graph;
        AnimationMixerPlayable mixer;
        int now = -1;
        float over, owed, yaw, pitch;
        bool casts = true;

        public Beast(Breed breed, PropObject prop, bool collar)
        {
            this.breed = breed;
            Prop = prop;
            Root = prop.Root;
            foreach (var t in Root.GetComponentsInChildren<Transform>(true))
                if (t.name == "head") Head = t;
                else if (t.name == "neck") Neck = t;
                else if (t.name == "collar") Throat = t;
            foreach (var r in Root.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                // 包围盒是照站着量的，翅膀张开、趴下去时会伸到外面。
                var box = r.localBounds;
                box.Expand(box.size.magnitude * 0.6f);
                r.localBounds = box;
                r.lightProbeUsage = LightProbeUsage.Off;
                r.reflectionProbeUsage = ReflectionProbeUsage.Off;
                if (r.name == "Collar" && !collar) r.enabled = false;
                looks.Add(r);
            }
            if (!Root.TryGetComponent<Animator>(out var animator))
            {
                Debug.LogError($"动物 {breed.Id} 导入时没有带骨架（没有 Animator），动不了");
                return;
            }
            animator.applyRootMotion = false;
            animator.cullingMode = AnimatorCullingMode.AlwaysAnimate;
            graph = PlayableGraph.Create(breed.Id);
            graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
            mixer = AnimationMixerPlayable.Create(graph, 0);
            AnimationPlayableOutput.Create(graph, "Pose", animator).SetSourcePlayable(mixer);
            graph.Play();
        }

        public void Play(string act, float over, float rate)
        {
            if (!graph.IsValid()) return;
            var i = acts.IndexOf(act);
            if (i < 0)
            {
                var clip = breed.Clip(act);
                if (clip == null) return;
                i = mixer.AddInput(AnimationClipPlayable.Create(graph, clip), 0, 0f);
                acts.Add(act);
                weights.Add(0f);
            }
            var play = mixer.GetInput(i);
            if (!breed.Loops(act)) play.SetTime(0);
            else if (weights[i] <= 0f) play.SetTime(UnityEngine.Random.value * breed.Seconds(act));     // 一群不要同手同脚
            play.SetSpeed(rate);
            now = i;
            this.over = over;
        }

        public void Rate(float rate)
        {
            if (now >= 0) mixer.GetInput(now).SetSpeed(rate);
        }

        // every：攒够这么久才动一次。away：离镜头多远。
        public void Step(float dt, float every, float away, Vector3? look)
        {
            owed = Mathf.Min(owed + dt, 0.4f);
            if (every > 1f || owed < every || now < 0) return;
            var time = owed;
            owed = 0f;
            var total = 0f;
            for (var i = 0; i < weights.Count; i++) total += weights[i] = Mathf.MoveTowards(weights[i], i == now ? 1f : 0f, over <= 0f ? 1f : time / over);
            if (total <= 0f) total = weights[now] = 1f;
            for (var i = 0; i < weights.Count; i++) mixer.SetInputWeight(i, weights[i] / total);
            graph.Evaluate(time);
            Regard(look, time);
            if (away < Shade == casts) return;
            casts = !casts;
            foreach (var r in looks) r.shadowCastingMode = casts ? ShadowCastingMode.On : ShadowCastingMode.Off;
        }

        // 脖子和头各转一半；背后的不回头看。
        void Regard(Vector3? at, float time)
        {
            if (Head == null || Neck == null) return;
            float toYaw = 0f, toPitch = 0f;
            if (at.HasValue)
            {
                var way = Quaternion.Inverse(Root.rotation) * (at.Value - Head.position);
                var turn = Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg;
                if (Mathf.Abs(turn) < 125f)
                {
                    toYaw = Mathf.Clamp(turn, -72f, 72f);
                    toPitch = Mathf.Clamp(-Mathf.Atan2(way.y, Mathf.Sqrt(way.x * way.x + way.z * way.z)) * Mathf.Rad2Deg, -42f, 30f);
                }
            }
            var k = 1f - Mathf.Exp(-6f * time);
            yaw = Mathf.Lerp(yaw, toYaw, k);
            pitch = Mathf.Lerp(pitch, toPitch, k);
            if (Mathf.Abs(yaw) + Mathf.Abs(pitch) < 0.5f) return;
            var half = Root.rotation * Quaternion.Euler(pitch * 0.5f, yaw * 0.5f, 0f) * Quaternion.Inverse(Root.rotation);
            Neck.rotation = half * Neck.rotation;
            Head.rotation = half * Head.rotation;
        }

        public void Dispose()
        {
            if (graph.IsValid()) graph.Destroy();
            Prop.Dispose();
        }
    }

    // 一只动物：在哪、朝哪、在做什么。模型走近了才有，没有也照样过日子。
    abstract class Creature
    {
        public readonly Breed Breed;
        protected readonly Town Town;
        public string Coat;
        public bool Collar;
        public Vector3 At;                             // 脚底
        public float Yaw, Pitch, Roll, Speed, Scale = 1f;
        public Beast Body;
        public Vector3? Look;                          // 脸朝哪看
        public bool Seen;                              // 上一帧在画面里
        public float Reach = 50f;                      // 多近才造模型
        public string Act { get; private set; } = "idle";
        public float Left { get; private set; }        // 一次性的动作还剩几秒
        readonly Overhead over = new Overhead();
        float rate = 1f, floor, floorNext, sayFrom, sayTill = -1f;

        protected Creature(Breed breed, Town town)
        {
            Breed = breed;
            Town = town;
        }

        public float Size => Breed.Def == null ? 0.4f : Mathf.Max(Breed.Def.Size.x, Breed.Def.Size.y, Breed.Def.Size.z) * Scale;
        public Vector3 Crown => Body != null && Body.Head != null ? Body.Head.position + Vector3.up * (0.12f * Scale) : At + Vector3.up * (Breed.Def == null ? 0.4f : Breed.Def.Size.y * Scale);
        protected Vector3 Forward => new Vector3(Mathf.Sin(Yaw * Mathf.Deg2Rad), 0f, Mathf.Cos(Yaw * Mathf.Deg2Rad));

        public void Do(string act, float over = 0.25f, float rate = 1f)
        {
            var loops = Breed.Loops(act);
            if (act == Act && loops)
            {
                if (Mathf.Abs(rate - this.rate) < 0.04f) return;
                this.rate = rate;
                Body?.Rate(rate);
                return;
            }
            Act = act;
            this.rate = rate;
            Left = loops ? 0f : Breed.Seconds(act) / rate;
            Body?.Play(act, over, rate);
        }

        public void Tick(float dt) => Left = Mathf.Max(0f, Left - dt);

        public void Put(Vector3 at, float yaw)
        {
            At = at;
            floor = at.y;
            Yaw = yaw;
            Pitch = Roll = Speed = 0f;
        }

        // 贴着地：隔一会儿量一次脚下，抹平。
        protected void Stand(float dt)
        {
            if ((floorNext -= dt) <= 0f)
            {
                floorNext = 0.12f;
                if (Town.Ground.Floor(At, out var y)) floor = y;
            }
            At.y = Mathf.Lerp(At.y, floor, 1f - Mathf.Exp(-14f * dt));
        }

        // 朝 goal 走：先转过去再迈开，脚永远踩在朝着的方向上。到了返回 true。
        protected bool Walk(Vector3 goal, string gait, float pace, float most, float dt, float turn = 260f)
        {
            var way = Track.Flat(goal - At);
            var left = way.magnitude;
            if (left < 0.06f) { Speed = 0f; return true; }
            var yaw = Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg;
            Yaw = Crowd.Turn(Yaw, yaw, turn * dt);
            var off = Mathf.Abs(Mathf.DeltaAngle(Yaw, yaw));
            var go = most * Mathf.Clamp(1.15f - off / 75f, 0.12f, 1f);
            Speed = Mathf.MoveTowards(Speed, Mathf.Min(go, 0.1f + left * 5f), most * 5f * dt);
            At += Forward * Mathf.Min(Speed * dt, left);
            Stand(dt);
            Do(gait, 0.16f, Mathf.Max(0.55f, Speed / pace));
            return false;
        }

        // 头顶冒一声。
        protected void Say(string text, float seconds)
        {
            over.Line = text;
            sayFrom = Town.Now;
            sayTill = Town.Now + seconds;
        }

        protected void Speak(List<Overhead> overheads)
        {
            if (Town.Now > sayTill || Body == null) return;
            over.At = Crown + Vector3.up * 0.16f;
            over.LineAlpha = Mathf.Clamp01((Town.Now - sayFrom) / 0.15f) * Mathf.Clamp01((sayTill - Town.Now) / 0.3f);
            overheads.Add(over);
        }

        public virtual void Dress(Transform root)
        {
            var prop = PropObject.Make(Breed.Id, root, root.InverseTransformPoint(At), Yaw, Scale);
            if (prop == null) return;
            if (Coat != null) prop.Variant(Coat);
            Body = new Beast(Breed, prop, Collar);
            Body.Play(Act, 0f, rate);
        }

        public virtual void Strip()
        {
            Body?.Dispose();
            Body = null;
        }
    }

    // ---------------------------------------------------------------- 猫

    sealed class Cats : Keeper
    {
        const string Meeting = "cat_meeting", End = "oldtown:cat_end", Nest = "scarf_box";

        // 哪几个时段在（第几位就是第几个时段），0 是一直在。
        const int Work = 1 << 1 | 1 << 2 | 1 << 3, Home = 1 << 0 | 1 << 4 | 1 << 5;

        // 谁在哪：毛色、名字、有没有项圈；When 1 是「猫的集会」做完才来的，-1 是做完就走的，0 不管。没写到的点随便来一只。
        // 酱油、豆腐、味噌白天各自上班，早晚回猫道尽头。找到它们之前神社和书店是空的：大家都在找。
        static readonly (string Spot, string Coat, string Name, bool Collar, int When, int Slots)[] Cast =
        {
            ("sakura:cat_studio", "orange", "", false, 0, 0), ("campus_main:cat", "black", "", false, 0, 0), ("campus_sports:cat", "calico", "", false, 0, 0), ("riverside:pier_cat", "orange", "饼干", false, 0, 0),
            ("sakura:cat_oven", "orange", "", false, 0, 0), ("shrine:cat", "black", "大吉", true, 0, 0),
            ("residential:cat_house", "calico", "花花", true, 0, 0), ("residential:cat_tyre", "black", "煤球", true, 0, 0), ("residential:cat_pipe", "orange", "橘座", true, 0, 0),
            ("shopping:alley_cat", "white", "", false, -1, 0), ("shopping:alley_cat", "white", "", false, 1, Home), ("shopping:alley_cat", "orange", "味噌", true, 1, Work),
            ("shrine:cat_tofu", "white", "豆腐", true, 1, Work), ("bookshop:cat", "black", "酱油", true, 1, Work),
        };

        // 跟着委托来作客的：那几步里才在，坐着不走。
        static readonly Dictionary<string, string> Guests = new Dictionary<string, string>
        {
            ["shrine:feast_cat"] = "mirror_coins>feast !mirror_coins=done",
        };

        sealed class Place
        {
            public Spot Spot;
            public Vector3 At;
            public float Yaw;
            public string Coat, Name = "", Fixed;      // Fixed：一直这么待着，不走动也不理人
            public string If;
            public bool Collar, Set;                   // Set：高度就照写的，不贴地（趴在箱子里的）
            public int When, Slots;
            public float Scale = 1f;
            public Cat Cat;
        }

        readonly List<Place> places = new List<Place>();

        public Cats(Animals zoo) : base(zoo)
        {
            foreach (var l in Town.Layouts)
                foreach (var s in l.Spots)
                {
                    if (s.Kind != "cat") continue;
                    var name = OpenWorld.NameOf(s);
                    if (name == End) { Vigil(s); continue; }
                    if (Guests.TryGetValue(name, out var when))
                    {
                        places.Add(new Place { Spot = s, At = s.Pos, Yaw = s.Yaw, Coat = "calico", Fixed = "sit", If = when });
                        continue;
                    }
                    var listed = false;
                    foreach (var c in Cast)
                    {
                        if (c.Spot != name) continue;
                        listed = true;
                        places.Add(new Place { Spot = s, At = s.Pos, Yaw = s.Yaw, Coat = c.Coat, Name = c.Name, Collar = c.Collar, When = c.When, Slots = c.Slots });
                    }
                    if (listed) continue;
                    var coats = Breed.Of("cat").Def?.Variants;
                    places.Add(new Place { Spot = s, At = s.Pos, Yaw = s.Yaw, Coat = coats == null || coats.Length == 0 ? null : coats[(int)(Town.Fixed(name.Length, s.Id.Length, name[0]) * coats.Length)].Name });
                }
        }

        // 猫道尽头：三只公猫背对着来的人坐成一排（点的朝向就是它们看着的方向），守着木箱里的小葱和刚生的五只。任务做完就不守了，早晚回来待着；
        // 小葱和孩子一直在箱子里。
        void Vigil(Spot s)
        {
            Place Put(Vector3 from, float yaw, Vector3 off, float face, string coat, string name, string act, float scale, int when)
            {
                var p = new Place { Spot = s, At = from + Quaternion.Euler(0f, yaw, 0f) * off, Yaw = yaw + face, Coat = coat, Name = name, Fixed = act, Scale = scale, When = when };
                places.Add(p);
                return p;
            }
            Place Add(float right, float ahead, float face, string coat, string name, string act, float scale, int when) =>
                Put(s.Pos, s.Yaw, new Vector3(right, 0f, ahead), face, coat, name, act, scale, when);
            var toms = new[] { ("black", "酱油", 1f), ("white", "豆腐", 0.97f), ("orange", "味噌", 1.1f) };
            for (var i = 0; i < toms.Length; i++)
            {
                var (coat, name, scale) = toms[i];
                Add((i - 1) * 0.43f, 0f, 5f - i * 7f, coat, name, "sit", scale, -1);
                var back = Add((i - 1) * 0.75f, i == 1 ? -0.3f : 0.25f, 40f + i * 110f, coat, name, null, scale, 1);
                back.Collar = true;
                back.Slots = Home;
            }
            PropPlace box = null;
            foreach (var l in Town.Layouts) foreach (var p in l.Props) if (p.Id == Nest && Track.Flat(p.Pos - s.Pos).sqrMagnitude < 4f) box = p;
            if (box == null)
            {
                Debug.LogError($"{End} 跟前没有摆 {Nest}，小葱和五只小猫没有地方待");
                return;
            }
            // 箱子长边是自己的 x，搭着围巾的那一边朝公猫；围巾离箱底 8 厘米。小葱靠里，孩子挤在她肚子这一边。
            void In(float x, float z, float face, string coat, string name, float scale) => Put(box.Pos, box.Yaw, new Vector3(x, 0.08f, z), face, coat, name, "sleep", scale, 0).Set = true;
            In(0.03f, -0.07f, 90f, "calico", "小葱", 1f);
            var coats = new[] { "black", "white", "orange", "calico", "white" };
            for (var i = 0; i < coats.Length; i++) In(-0.17f + i * 0.085f, 0.085f + (i % 2) * 0.035f, 150f + i * 23f, coats[i], "", 0.3f);
        }

        public override IEnumerable<string> Needs { get { if (places.Count > 0) yield return "cat"; } }

        public override void Settle()
        {
            Turn();
            foreach (var p in places) p.Cat?.Settle();
        }

        // 该来的来、该走的走，都在看不见的时候。
        void Turn()
        {
            var quests = Zoo.Owner.Quests;
            var done = quests != null && quests.Done(Meeting);
            foreach (var p in places)
            {
                var on = (p.When == 0 || done == p.When > 0) && (p.Slots == 0 || (p.Slots >> Town.SlotIndex & 1) != 0) && (p.If == null || quests != null && quests.Holds(p.If));
                if (on == (p.Cat != null) || !Unseen(p.At)) continue;
                if (!on)
                {
                    Zoo.Remove(p.Cat);
                    p.Cat = null;
                    continue;
                }
                if (p.If == null && !p.Set && Town.Ground.Floor(p.At, out var y)) p.At.y = y;       // 作客的坐在凳子上，高度照布局写的
                p.Cat = new Cat(Zoo, p.Spot, p.At, p.Yaw, p.Name, p.Fixed) { Coat = p.Coat, Collar = p.Collar, Scale = p.Scale };
                p.Cat.Settle();
                Zoo.Add(p.Cat);
            }
        }

        float next;

        public override void Step(float dt, List<Overhead> overheads)
        {
            if ((next -= dt) <= 0f) { next = 1f; Turn(); }
            foreach (var p in places)
                if (p.Cat != null && FromHero(p.Cat.At) < 70f) p.Cat.Step(dt, overheads);
        }
    }

    sealed class Cat : Creature
    {
        enum Mood { Rest, Stroll, Flee, Wary, Back, Held }

        static readonly string[] Acts = { "sleep", "sit", "groom", "idle", "" };       // 最后一个是起来走两步
        static readonly (float, float)[] Spells = { (40f, 120f), (10f, 28f), (5f, 12f), (4f, 9f), (0f, 0f) };
        // 各时段做这几样的分量：早晨、上课、午休、放学后、晚上、深夜。
        static readonly float[][] Habits =
        {
            new[] { 1f, 3f, 3f, 2f, 2.5f }, new[] { 5f, 2f, 2f, 1f, 1f }, new[] { 4.5f, 2f, 2f, 1f, 1f }, new[] { 1.5f, 3f, 2f, 2f, 2.5f }, new[] { 1f, 3f, 1.5f, 2.5f, 3f }, new[] { 3f, 3f, 1f, 1.5f, 2f },
        };
        static readonly string[] Words = { "喵。", "喵？", "喵——" };
        const float Fright = 4.4f, Rush = 5.2f;        // 离多近、跑多快才吓得着它

        public readonly Spot Spot;
        readonly Animals zoo;
        readonly Vector3 home;
        readonly float homeYaw, walk, run;
        readonly string constant;                      // 一直这么待着
        readonly CatPet pet;
        Mood mood;
        Vector3 goal;
        float until, greet, stare, moved;

        public Cat(Animals zoo, Spot spot, Vector3 at, float yaw, string name, string constant) : base(Breed.Of("cat"), zoo.Town)
        {
            this.zoo = zoo;
            this.constant = constant;
            Spot = spot;
            home = at;
            homeYaw = yaw;
            walk = Breed.Pace("walk");
            run = Breed.Pace("run");
            if (constant == null) pet = new CatPet(this, name);
            Put(at, yaw);
        }

        public bool Calm => mood == Mood.Rest || mood == Mood.Stroll || mood == Mood.Held;

        public void Settle()
        {
            if (mood == Mood.Held) return;
            Put(home, homeYaw);
            mood = Mood.Rest;
            Choose(true);
        }

        public override void Dress(Transform root)
        {
            base.Dress(root);
            if (Body != null && pet != null) zoo.Owner.World.Add(pet);
        }

        public override void Strip()
        {
            if (Body != null && pet != null) zoo.Owner.World.Remove(pet);
            base.Strip();
        }

        public void Step(float dt, List<Overhead> overheads)
        {
            var hero = Town.Hero;
            var way = Track.Flat(hero.At - At);
            var away = Mathf.Abs(hero.At.y - At.y) < 2f ? way.magnitude : 99f;
            if (constant != null) return;
            if (Calm && mood != Mood.Held && away < Fright && Track.Flat(hero.Velocity).magnitude > Rush && Vector3.Dot(hero.Velocity, way) < 0f && Escape(hero.At) is Vector3 to)
            {
                goal = to;
                mood = Mood.Flee;
                moved = 0f;
            }
            switch (mood)
            {
                case Mood.Rest: Rest(dt, away); break;
                case Mood.Stroll:
                    if (away < 1.6f || Walk(goal, "walk", walk, walk, dt) || (moved += dt) > 6f) { mood = Mood.Rest; Choose(false, true); }
                    break;
                case Mood.Flee:
                    if (!Walk(goal, "run", run, run, dt, 620f) && (moved += dt) < 4f) break;
                    mood = Mood.Wary;
                    until = Town.Now + Town.Roll(5f, 9f);
                    Do("idle", 0.2f);
                    break;
                case Mood.Wary:
                    // 站在那里盯着，等人走开。
                    Yaw = Crowd.Turn(Yaw, Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg, 200f * dt);
                    if (Town.Now > until - 4f) Do("sit", 0.4f);
                    if (Town.Now < until || Track.Flat(hero.At - home).magnitude < 2.4f && Town.Now < until + 20f) break;
                    mood = Mood.Back;
                    moved = 0f;
                    break;
                case Mood.Back:
                    if (!Walk(home, "walk", walk, walk * 1.2f, dt) && (moved += dt) < 25f) break;
                    mood = Mood.Rest;
                    Choose(false, true);
                    break;
                case Mood.Held:
                    if (Act == "pet") break;
                    var face = Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg;
                    Yaw = Crowd.Turn(Yaw, face, 210f * dt);
                    Do(Mathf.Abs(Mathf.DeltaAngle(Yaw, face)) > 12f ? "walk" : "idle", 0.3f, 0.8f);
                    break;
            }
            Watch(away, dt);
            if (pet != null) pet.At = At;
            Speak(overheads);
        }

        void Rest(float dt, float away)
        {
            Speed = 0f;
            Stand(dt);
            // 被人踩到跟前了，让开半步。
            if (away < 0.38f && Escape(Town.Hero.At, 0.8f) is Vector3 aside)
            {
                goal = aside;
                mood = Mood.Stroll;
                moved = 4f;
                return;
            }
            if (Left > 0f) return;
            // 醒着的看见人走近，打个招呼。
            if (away < 3.2f && away > 0.6f && Town.Now > greet && (Act == "sit" || Act == "idle") && Mathf.Abs(Mathf.DeltaAngle(Yaw, To(Town.Hero.At))) < 100f)
            {
                greet = Town.Now + Town.Roll(28f, 60f);
                Do("meow", 0.35f);
                Say(Words[Town.Dice.Next(Words.Length)], 1.8f);
                zoo.Owner.Hear("meow", At);
                until = Town.Now + Town.Roll(6f, 14f);
                return;
            }
            if (Breed.Loops(Act) && Town.Now < until) return;
            if (Act == "sleep") { Do("stretch", 0.8f); return; }       // 睡醒先伸懒腰
            Choose(false);
        }

        float To(Vector3 at) => Mathf.Atan2(at.x - At.x, at.z - At.z) * Mathf.Rad2Deg;

        void Choose(bool still, bool stay = false)
        {
            if (constant != null) { Do(constant, 0f); return; }
            var habits = Habits[Town.SlotIndex];
            var total = 0f;
            var kinds = still || stay ? 4 : 5;
            for (var i = 0; i < kinds; i++) total += habits[i];
            var r = Town.Roll(0f, total);
            var pick = 0;
            while (pick < kinds - 1 && (r -= habits[pick]) > 0f) pick++;
            if (pick == 4)
            {
                if (Path() is Vector3 to)
                {
                    goal = to;
                    mood = Mood.Stroll;
                    moved = 0f;
                    return;
                }
                pick = 1;
            }
            Do(Acts[pick], still ? 0f : 0.45f);
            until = Town.Now + Town.Roll(Spells[pick].Item1, Spells[pick].Item2);
        }

        // 家门口一步远的地方。拍照、找猫的任务都认这个点，不能走远。
        Vector3? Path()
        {
            for (var i = 0; i < 6; i++)
            {
                var a = Town.Roll(0f, Mathf.PI * 2f);
                var to = home + new Vector3(Mathf.Sin(a), 0f, Mathf.Cos(a)) * Town.Roll(0.3f, 1.1f);
                if (Track.Flat(to - At).magnitude > 0.5f && Free(ref to)) return to;
            }
            return null;
        }

        bool Free(ref Vector3 to)
        {
            if (!Town.Ground.Floor(to, out var y) || Mathf.Abs(y - At.y) > 0.3f || !Town.Ground.Clear(At + Vector3.up * 0.25f, to + Vector3.up * 0.25f)) return false;
            to.y = y;
            return true;
        }

        // 往哪躲：离人越远越好，不从人脚边窜过去，也不跑丢。
        Vector3? Escape(Vector3 from, float far = 3.6f)
        {
            var danger = Track.Flat(from - At).normalized;
            Vector3? best = null;
            var most = float.MinValue;
            for (var i = 0; i < 12; i++)
            {
                var way = Quaternion.Euler(0f, i * 30f + Town.Roll(-10f, 10f), 0f) * Vector3.forward;
                var to = At + way * (far * Town.Roll(0.75f, 1.1f));
                var score = Track.Flat(to - from).magnitude - Mathf.Max(0f, Vector3.Dot(way, danger)) * 4f - Mathf.Max(0f, Track.Flat(to - home).magnitude - 4.5f) * 3f;
                if (score <= most || !Free(ref to)) continue;
                most = score;
                best = to;
            }
            return best;
        }

        // 醒着的时候看着走近的人，看一会儿又走神。
        void Watch(float away, float dt)
        {
            stare -= dt;
            if (stare < -4f) stare = Town.Roll(2.5f, 6f);
            var on = mood == Mood.Wary || away < 6f && stare > 0f && (Act == "sit" || Act == "idle" || Act == "meow" || Act == "walk");
            Look = on && Town.Hero.Figure != null ? Town.Hero.Head : (Vector3?)null;
        }

        // ---------------------------------------------------------------- 摸一摸

        public void Hold()
        {
            mood = Mood.Held;
            Do("idle", 0.4f);
        }

        public void Enjoy()
        {
            Do("pet", 0.35f);
            Say("咕噜咕噜……", 2.6f);
            zoo.Owner.Hear("purr", At);
        }

        public void Release()
        {
            mood = Mood.Rest;
            greet = Town.Now + 20f;
            Do("sit", 0.5f);
            until = Town.Now + Town.Roll(6f, 14f);
        }
    }

    sealed class CatPet : Interactable
    {
        const float Arm = 0.62f;                       // 蹲在离猫多远的地方摸
        readonly Cat cat;

        public CatPet(Cat cat, string name)
        {
            this.cat = cat;
            Verb = "摸摸";
            Label = name != "" ? name : "猫";
            Radius = 1.7f;
            At = cat.At;
        }

        public override bool Available => cat.Body != null && cat.Calm;
        public override Vector3 Prompt => cat.Crown + Vector3.up * 0.12f;

        public override async Awaitable Use(IWorld world)
        {
            var w = (OpenWorld)world;
            cat.Hold();
            try
            {
                var way = Track.Flat(w.Hero.Position - cat.At);
                var side = way.sqrMagnitude > 0.01f ? Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg : w.Hero.Yaw + 180f;
                var stand = WorldPlayer.Around(cat.At, side, Arm);
                var to = Track.Flat(cat.At - stand);
                await w.Hero.WalkTo(stand, Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg, 1.4f, () => w.Gone);
                await Anim.Wait(0.35f, () => w.Gone);      // 步子收住了才蹲得下去
                if (w.Gone) return;
                w.Sound.Rustle();
                var me = w.Hero.Figure;
                me.LookAt(cat.Crown);
                var seconds = me.Play("petting");
                var touch = Motions.Hit("petting");
                await Anim.Wait(touch, () => w.Gone);
                if (w.Gone) return;
                cat.Enjoy();
                await Anim.Wait(seconds - touch, () => w.Gone);
            }
            finally
            {
                cat.Release();
                if (!w.Gone) w.Hero.Figure?.LookAt(null);
            }
            if (!w.Gone) world.Report(new WorldEvent(Happen.Pet, OpenWorld.NameOf(cat.Spot)));
        }
    }

    // ---------------------------------------------------------------- 飞

    // 飞一趟的路线：先离开吓着它的东西，绕个弯，再落下来。按路长走，起落慢、中间快。
    sealed class Flight
    {
        const int Steps = 36;

        readonly Vector3[] p = new Vector3[Steps + 1];
        readonly float[] s = new float[Steps + 1];
        readonly float cruise;
        public readonly bool Lands;
        public float Done, Time;
        public Vector3 At;
        int k;

        public float Left => s[Steps] - Done;

        // away 起飞往哪边；high 比两头高多少；swing 中间往旁边绕多少，右为正。
        public Flight(Vector3 from, Vector3 to, Vector3 away, float high, float swing, float cruise, bool lands)
        {
            this.cruise = cruise;
            Lands = lands;
            At = from;
            var flat = Track.Flat(to - from);
            var far = flat.magnitude;
            var way = far > 0.1f ? flat / far : away;
            var near = Mathf.Clamp01(far / 14f);
            var side = WalkMap.Right(way) * (swing * near);
            var top = Mathf.Max(from.y, to.y) + high;
            var first = (away.normalized * 0.8f + way * 0.7f).normalized * (2.4f * near + 0.4f);
            var c = new[]
            {
                from, from + first + Vector3.up * Mathf.Min(1.9f, high * 0.5f),
                Level(Vector3.Lerp(from, to, 0.32f) + side, Mathf.Lerp(from.y, top, 0.85f)), Level(Vector3.Lerp(from, to, 0.7f) + side * 0.8f, top),
                to - way * (lands ? 3f * near + 0.3f : 6f) + Vector3.up * (lands ? Mathf.Min(2.2f, high * 0.45f) : 0f), to,
            };
            for (var i = 0; i <= Steps; i++)
            {
                var t = i / (float)Steps * (c.Length - 1);
                var n = Mathf.Min((int)t, c.Length - 2);
                p[i] = Spline(n > 0 ? c[n - 1] : c[0] * 2f - c[1], c[n], c[n + 1], n + 2 < c.Length ? c[n + 2] : c[n + 1] * 2f - c[n], t - n);
                if (i > 0) s[i] = s[i - 1] + Vector3.Distance(p[i - 1], p[i]);
            }
        }

        static Vector3 Level(Vector3 v, float y) => new Vector3(v.x, y, v.z);

        static Vector3 Spline(Vector3 a, Vector3 b, Vector3 c, Vector3 d, float t) =>
            0.5f * (2f * b + (c - a) * t + (2f * a - 5f * b + 4f * c - d) * (t * t) + (3f * b - a - 3f * c + d) * (t * t * t));

        // 路上没有房子挡着。
        public bool Clear(IGround ground)
        {
            for (var i = 2; i < Steps - 2; i += 2)
                if (!ground.Clear(p[i], p[Mathf.Min(i + 2, Steps - 1)])) return false;
            return true;
        }

        // 飞完了返回 true。
        public bool Step(float dt)
        {
            Time += dt;
            var speed = Mathf.Min(cruise, 1.4f + 1.7f * Done);
            if (Lands) speed = Mathf.Min(speed, 0.8f + 1.7f * Left);
            Done += speed * dt;
            while (k < Steps - 1 && s[k + 1] < Done) k++;
            At = Vector3.Lerp(p[k], p[k + 1], (Done - s[k]) / Mathf.Max(s[k + 1] - s[k], 1e-4f));
            return Done >= s[Steps];
        }
    }

    // 一只鸟：在一小块地上找吃的，停在高处，或者正飞着。
    class Bird : Creature
    {
        public Flight Flight;                          // 正飞着
        public Vector3 Field;                          // 在哪一块地上转悠
        public float Room;                             // 这块地多大；0 是停在高处
        public float Off = float.MaxValue;             // 几点起飞：一群里离得远的晚一点
        public Vector3 To, Away;                       // 起飞后去哪、先往哪边躲
        public float High, Swing;
        public bool Lost;                              // 飞走不回来的，到头就收掉
        public List<Bird> Mates;                       // 同一群的，别挤到一块儿去
        readonly string gait;
        readonly float pace, cruise;
        Vector3 goal;
        bool going;
        float until, mind, hurry = 1f, tried;

        public Bird(Breed breed, Town town, string gait) : base(breed, town)
        {
            this.gait = gait;
            pace = breed.Pace(gait);
            cruise = breed.Pace("fly") * town.Roll(0.9f, 1.05f);
            Collar = false;
        }

        public bool Down => Flight == null && Off == float.MaxValue;

        public void Land(Vector3 at, float yaw)
        {
            Flight = null;
            Off = float.MaxValue;
            going = false;
            until = Town.Now + Town.Roll(0f, 1.5f);
            Put(at, yaw);
            Do("idle", 0f);
        }

        // 定好去哪，到点就飞。
        public void Fly(Vector3 to, Vector3 away, float high, float swing, float wait, bool lost)
        {
            To = to;
            Away = away;
            High = high;
            Swing = swing;
            Lost = lost;
            Off = Town.Now + wait;
        }

        // 飞到头了返回 true。
        public bool Step(float dt)
        {
            if (Flight == null && Town.Now >= Off)
            {
                Off = float.MaxValue;
                Flight = new Flight(At, To, Away, High, Swing, cruise, !Lost);
                Look = null;
                Do("takeoff", 0.08f);
            }
            if (Flight != null) return Soar(dt);
            if (Room > 0f) Forage(dt);
            return false;
        }

        bool Soar(float dt)
        {
            var was = At;
            var over = Flight.Step(dt);
            At = Flight.At;
            var d = At - was;
            var flat = Mathf.Sqrt(d.x * d.x + d.z * d.z);
            if (flat > 1e-4f)
            {
                var yaw = Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg;
                var turn = Mathf.DeltaAngle(Yaw, yaw);
                Yaw += turn * (1f - Mathf.Exp(-9f * dt));
                Roll = Mathf.Lerp(Roll, Mathf.Clamp(-turn * 1.8f, -40f, 40f), 1f - Mathf.Exp(-6f * dt));
                var slope = Mathf.Clamp(-Mathf.Atan2(d.y, flat) * Mathf.Rad2Deg * 0.5f, -32f, 26f);
                Pitch = Mathf.Lerp(Pitch, Flight.Lands && Flight.Left < 1.6f ? 0f : slope, 1f - Mathf.Exp(-7f * dt));
            }
            if (Flight.Lands && Flight.Left < 1.5f) { if (Act != "land") Do("land", 0.15f); }
            else if (Left <= 0f) Do("fly", 0.15f);
            if (!over) return false;
            Flight = null;
            Put(To, Yaw);
            Do("idle", 0.2f);
            until = Town.Now + Town.Roll(0.4f, 1.6f);
            going = false;
            return true;
        }

        // 走两步，啄几口，抬头看看。有人从旁边过就让开。
        void Forage(float dt)
        {
            if ((mind -= dt) <= 0f)
            {
                mind = 0.16f;
                foreach (var p in Town.People)
                {
                    var way = Track.Flat(At - p.At);
                    var far = way.magnitude;
                    if (far > 2.4f || Mathf.Abs(p.At.y - At.y) > 1f) continue;
                    var clear = 0.6f;
                    if (p.Velocity.sqrMagnitude > 0.2f)
                    {
                        // 迎面走来的早点往旁边让，不在他前头跑。
                        var side = WalkMap.Right(p.Velocity.normalized);
                        var off = Vector3.Dot(way, side);
                        if (Vector3.Dot(way, p.Velocity) < 0f || Mathf.Abs(off) > clear) continue;
                        way = side * (off >= 0f ? 1f : -1f);
                        clear += 0.25f - Mathf.Abs(off);
                    }
                    else if (far > clear) continue;
                    else { way /= Mathf.Max(far, 0.01f); clear = 0.7f; }
                    goal = At + way * clear;
                    going = true;
                    hurry = 3.2f;
                    tried = 0f;
                    break;
                }
                if (!going && Mates != null)
                    foreach (var b in Mates)
                    {
                        var way = Track.Flat(At - b.At);
                        if (b == this || way.sqrMagnitude > 0.05f || !b.Down) continue;
                        goal = At + (way.sqrMagnitude > 1e-4f ? way.normalized : Forward) * 0.3f;
                        going = true;
                        tried = 0f;
                        break;
                    }
            }
            if (going)
            {
                if (!Walk(goal, gait, pace, pace * hurry, dt, 460f) && (tried += dt) < 5f) return;
                going = false;
                hurry = 1f;
                until = 0f;
            }
            Speed = 0f;
            Stand(dt);
            if (Town.Now < until) return;
            var luck = Town.Roll(0f, 1f);
            if (luck < 0.5f) { Do("peck", 0.12f, Town.Roll(0.9f, 1.2f)); until = Town.Now + Town.Roll(1.2f, 3.6f); }
            else if (luck < 0.7f) { Do("idle", 0.15f); until = Town.Now + Town.Roll(0.8f, 2.6f); }
            else
            {
                var a = Town.Roll(0f, Mathf.PI * 2f);
                goal = Field + new Vector3(Mathf.Sin(a), 0f, Mathf.Cos(a)) * (Room * Mathf.Sqrt(Town.Roll(0f, 1f)));
                going = true;
                tried = 0f;
            }
        }
    }

    // ---------------------------------------------------------------- 鸽子、麻雀

    sealed class Flocks : Keeper
    {
        sealed class Flock
        {
            public string Id;
            public int Least, Most;
            public float Room, Fear;                   // 占多大一块地；人走到多近就飞
            public readonly List<Bird> Birds = new List<Bird>();
            public Vector3 Field;
            public float Next;                         // 没有鸟时，几点再来
            public bool Up;                            // 正在换地方
        }

        readonly Flock[] flocks =
        {
            new Flock { Id = "pigeon", Least = 5, Most = 8, Room = 1.8f, Fear = 2.7f }, new Flock { Id = "pigeon", Least = 3, Most = 5, Room = 1.4f, Fear = 2.7f },
            new Flock { Id = "sparrow", Least = 4, Most = 6, Room = 1.2f, Fear = 3.4f },
        };
        readonly List<Vector3> bells = new List<Vector3>();
        int rung = -1;

        public Flocks(Animals zoo) : base(zoo)
        {
            foreach (var l in Town.Layouts)
                foreach (var s in l.Spots) if (s.Name.Contains("钟楼") || s.Name.Contains("钟柱")) bells.Add(s.Pos);
        }

        public override IEnumerable<string> Needs { get { yield return "pigeon"; yield return "sparrow"; } }

        public override void Settle()
        {
            foreach (var f in flocks)
            {
                Clear(f);
                if (Day) Come(f, 8f, 34f);
            }
        }

        void Clear(Flock f)
        {
            foreach (var b in f.Birds) Zoo.Remove(b);
            f.Birds.Clear();
            f.Up = false;
            f.Next = Town.Now + Town.Roll(4f, 14f);
        }

        bool Far(Vector3 at, Flock but)
        {
            foreach (var f in flocks) if (f != but && f.Birds.Count > 0 && Track.Flat(f.Field - at).sqrMagnitude < 100f) return false;
            return true;
        }

        void Come(Flock f, float least, float most)
        {
            var at = Zoo.Field(Town.Hero.At, least, most, f.Room, p => Far(p, f) && Unseen(p) && Quiet(p), Zoo.Settling ? 24 : 5);
            if (at == null) { f.Next = Town.Now + 1.2f; return; }
            f.Field = at.Value;
            var breed = Breed.Of(f.Id);
            for (var n = Town.Dice.Next(f.Least, f.Most + 1); n > 0; n--)
            {
                var b = new Bird(breed, Town, f.Id == "sparrow" ? "hop" : "walk") { Coat = breed.Coat(Town, 0.7f), Scale = Town.Roll(0.94f, 1.06f), Field = f.Field, Room = f.Room, Mates = f.Birds };
                b.Land(Around(f), Town.Roll(0f, 360f));
                f.Birds.Add(b);
                Zoo.Add(b);
            }
        }

        // 没有人正站在那里。
        bool Quiet(Vector3 at)
        {
            foreach (var p in Town.People) if (Track.Flat(p.At - at).sqrMagnitude < 4f) return false;
            return true;
        }

        Vector3 Around(Flock f)
        {
            var a = Town.Roll(0f, Mathf.PI * 2f);
            var at = f.Field + new Vector3(Mathf.Sin(a), 0f, Mathf.Cos(a)) * (f.Room * Mathf.Sqrt(Town.Roll(0f, 1f)));
            if (Town.Ground.Floor(at, out var y)) at.y = y;
            return at;
        }

        public override void Step(float dt, List<Overhead> overheads)
        {
            // 整点前一分钟，钟楼边上的先飞起来，然后钟才响。
            Vector3? bell = null;
            if (Town.Minutes % 60 == 59 && rung != Town.Minutes / 60)
            {
                rung = Town.Minutes / 60;
                foreach (var b in bells) if (FromHero(b) < 70f) bell = b;
            }
            bell = Town.Bang ?? bell;
            foreach (var f in flocks)
            {
                if (f.Birds.Count == 0)
                {
                    if (Day && Town.Now > f.Next) Come(f, 17f, 46f);
                    continue;
                }
                if (!f.Up)
                {
                    if (Scared(f) is Vector3 from) Startle(f, from, !Day);
                    else if (bell.HasValue && Track.Flat(f.Field - bell.Value).magnitude < 32f) Startle(f, bell.Value, false);
                    else if (!Day) Startle(f, f.Field - Track.Flat(Town.Eye.Forward), true);
                }
                var seen = false;
                var up = false;
                for (var i = f.Birds.Count - 1; i >= 0; i--)
                {
                    var b = f.Birds[i];
                    if (b.Step(dt) && b.Lost) { Zoo.Remove(b); f.Birds.RemoveAt(i); continue; }
                    seen |= b.Seen;
                    up |= !b.Down;
                }
                f.Up = up;
                if (f.Birds.Count == 0) f.Next = Town.Now + Town.Roll(8f, 25f);
                else if (!seen && (FromHero(f.Field) > 72f || !Day)) Clear(f);
            }
        }

        // 谁吓着它们了：玩家走到跟前、冲过来，路上有人跑过去。
        Vector3? Scared(Flock f)
        {
            var hero = Town.Hero;
            var speed = Track.Flat(hero.Velocity).magnitude;
            var fear = speed > 5.2f ? f.Fear * 2.1f : speed > 2.6f ? f.Fear * 1.5f : speed > 0.3f ? f.Fear : f.Fear * 0.6f;
            foreach (var b in f.Birds)
                if (Track.Flat(b.At - hero.At).sqrMagnitude < fear * fear && Mathf.Abs(b.At.y - hero.At.y) < 3f) return hero.At;
            foreach (var p in Town.People)
                if (p.Speed > 2.4f && Track.Flat(p.At - f.Field).sqrMagnitude < (f.Room + 1.6f) * (f.Room + 1.6f)) return p.At;
            return null;
        }

        void Startle(Flock f, Vector3 from, bool leave)
        {
            var out_ = Track.Flat(f.Field - from);
            out_ = out_.sqrMagnitude > 0.01f ? out_.normalized : Quaternion.Euler(0f, Town.Roll(0f, 360f), 0f) * Vector3.forward;
            var here = f.Field;
            var next = leave ? null : Zoo.Field(here + out_ * 16f, 0f, 30f, f.Room, p => Track.Flat(p - from).magnitude > 15f && FromHero(p) < 55f && Far(p, f) && Quiet(p), 16);
            var to = next ?? here + Quaternion.Euler(0f, Town.Roll(-40f, 40f), 0f) * out_ * 70f + Vector3.up * 26f;
            var swing = Town.Roll(3f, 9f) * (Town.Luck(0.5f) ? 1f : -1f);
            // 高度整群一起定：低着飞过得去就低着飞。
            var high = 0f;
            foreach (var h in new[] { 3.4f, 6f, 10f, 16f, 24f })
                if (new Flight(here + Vector3.up * 0.3f, to, out_, high = h, swing, 7f, next != null).Clear(Town.Ground)) break;
            var least = float.MaxValue;
            foreach (var b in f.Birds) least = Mathf.Min(least, Track.Flat(b.At - from).magnitude);
            f.Field = to;
            f.Up = true;
            foreach (var b in f.Birds)
            {
                b.Field = to;
                var wait = (Track.Flat(b.At - from).magnitude - least) * 0.1f + Town.Roll(0f, 0.25f);
                b.Fly(next != null ? Around(f) : to + UnityEngine.Random.insideUnitSphere * 3f, out_, high + Town.Roll(-0.7f, 0.9f), swing + Town.Roll(-1.6f, 1.6f), wait, next == null);
            }
            Zoo.Owner.Hear("wings", here);
        }
    }

    // ---------------------------------------------------------------- 乌鸦

    sealed class Crows : Keeper
    {
        const int Many = 3;

        // 能停的高处：灯头上、电线杆的横担和顶上。按模型尺寸的几成算（x 宽、y 高、z 长）。
        static readonly (string Prop, Vector3 At)[] Perches =
        {
            ("lamp_street", new Vector3(0f, 0.988f, 0.65f)), ("utility_pole", new Vector3(0.4f, 0.944f, 0f)), ("utility_pole", new Vector3(-0.4f, 0.944f, 0f)), ("utility_pole", Vector3.up),
        };

        sealed class Crow : Bird
        {
            public float Next;                         // 几点挪地方
            public Crow(Breed breed, Town town) : base(breed, town, "hop") { }
        }

        readonly List<Vector3> roosts = new List<Vector3>(), scraps = new List<Vector3>();      // 高处；垃圾边上
        readonly List<Crow> crows = new List<Crow>();
        float next;

        public Crows(Animals zoo) : base(zoo)
        {
            foreach (var l in Town.Layouts)
            {
                foreach (var p in l.Props)
                {
                    var turn = Quaternion.Euler(0f, p.Yaw, 0f);
                    if (p.Id == "bins") scraps.Add(p.Pos + turn * Vector3.forward * 1.3f);
                    foreach (var (id, at) in Perches)
                        if (id == p.Id && Catalog.Find(id) is PropDef def) roosts.Add(p.Pos + turn * (Vector3.Scale(at, def.Size) * p.Scale));
                }
                foreach (var s in l.Spots) if (s.Id == "garbage") scraps.Add(s.Pos);
            }
        }

        public override IEnumerable<string> Needs { get { yield return "crow"; } }

        public override void Settle()
        {
            foreach (var c in crows) Zoo.Remove(c);
            crows.Clear();
            for (var i = 0; i < Many && Day; i++) Come();
        }

        void Come()
        {
            // 头一只早上直接在垃圾边上。
            var low = Town.Slot == "morning" && crows.Count == 0 ? Scrap(12f, 60f) : null;
            var at = low ?? Roost(Town.Hero.At, 14f, 60f, true);
            if (at == null || !Unseen(at.Value)) return;
            var c = new Crow(Breed.Of("crow"), Town) { Next = Town.Now + Town.Roll(12f, 60f), Reach = 58f };
            Perch(c, at.Value, low != null);
            c.Land(at.Value, Town.Roll(0f, 360f));
            crows.Add(c);
            Zoo.Add(c);
        }

        static void Perch(Crow c, Vector3 at, bool low)
        {
            c.Field = at;
            c.Room = low ? 0.9f : 0f;
        }

        Vector3? Roost(Vector3 near, float least, float most, bool any)
        {
            Vector3? best = null;
            var luck = 0f;
            foreach (var r in roosts)
            {
                var far = Track.Flat(r - near).magnitude;
                if (far < least || far > most || Mathf.Abs(r.y - near.y) > 25f || Taken(r)) continue;
                var l = any ? Town.Roll(0.01f, 1f) : 1f / (1f + far);
                if (l <= luck) continue;
                luck = l;
                best = r;
            }
            return best;
        }

        Vector3? Scrap(float least, float most)
        {
            Vector3? best = null;
            foreach (var s in scraps)
            {
                var far = FromHero(s);
                if (far < least || far > most || Taken(s) || best.HasValue && Town.Luck(0.5f)) continue;
                var at = s;
                if (!Town.Ground.Floor(at, out at.y)) continue;
                best = at;
            }
            return best;
        }

        bool Taken(Vector3 at)
        {
            foreach (var c in crows) if ((c.Field - at).sqrMagnitude < 4f) return true;
            return false;
        }

        public override void Step(float dt, List<Overhead> overheads)
        {
            if (Day && crows.Count < Many && Town.Now > next)
            {
                next = Town.Now + 2f;
                Come();
            }
            for (var i = crows.Count - 1; i >= 0; i--)
            {
                var c = crows[i];
                if (c.Step(dt) && c.Lost || !c.Seen && (!Day || FromHero(c.At) > 95f)) { Zoo.Remove(c); crows.RemoveAt(i); continue; }
                if (!c.Down) continue;
                var hero = Town.Hero;
                var low = c.Room > 0f;
                var away = Track.Flat(c.At - hero.At).magnitude;
                var speed = Track.Flat(hero.Velocity).magnitude;
                if (low && Mathf.Abs(c.At.y - hero.At.y) < 3f && away < (speed > 5.2f ? 6.5f : speed > 0.3f ? 3.4f : 2f)) { Go(c, Roost(c.At, 5f, 45f, false), false, hero.At); continue; }
                // 高处的歪着头看走近的人。
                c.Look = !low && away < 12f && hero.Figure != null ? hero.Head : (Vector3?)null;
                if (Town.Now < c.Next && Day) continue;
                c.Next = Town.Now + (low ? Town.Roll(35f, 90f) : Town.Roll(25f, 75f));
                if (!Day) { Go(c, null, false, hero.At); continue; }
                if (!low && Town.Slot == "morning" && Town.Luck(0.6f) && Scrap(9f, 60f) is Vector3 food) Go(c, food, true, c.At);
                else if (Roost(c.At, 9f, 40f, true) is Vector3 to) Go(c, to, false, low ? hero.At : c.At);
            }
        }

        void Go(Crow c, Vector3? to, bool low, Vector3 from)
        {
            var way = to.HasValue ? Track.Flat(to.Value - c.At) : Quaternion.Euler(0f, Town.Roll(0f, 360f), 0f) * Vector3.forward * 80f;
            var away = Track.Flat(c.At - from);
            away = away.sqrMagnitude > 0.01f ? away.normalized : way.normalized;
            var goal = to ?? c.At + way + Vector3.up * 24f;
            var swing = Town.Roll(-3f, 3f);
            var high = 0f;
            foreach (var h in new[] { 1.4f, 4f, 8f, 14f, 22f })
                if (new Flight(c.At + Vector3.up * 0.2f, goal, away, high = h, swing, 8f, to.HasValue).Clear(Town.Ground)) break;
            Perch(c, goal, low);
            c.Fly(goal, away, high, swing, 0f, !to.HasValue);
            if (FromHero(c.At) < 25f) Zoo.Owner.Hear("caw", c.At);
        }
    }

    // ---------------------------------------------------------------- 狗

    sealed class Dogs : Keeper
    {
        const int Many = 2;
        readonly List<Dog> dogs = new List<Dog>();
        float next;

        public Dogs(Animals zoo) : base(zoo) { }

        public override IEnumerable<string> Needs { get { yield return "dog"; } }

        public override void Settle()
        {
            foreach (var d in dogs) Zoo.Remove(d);
            dogs.Clear();
            Find();
        }

        // 哪几个独自走路的人是出来遛狗的：早上、放学后、晚上多些，按这个人自己的运气定，不会一会儿有一会儿没有。
        void Find()
        {
            if (dogs.Count >= Many) return;
            var chance = Town.Slot == "late_night" ? 0f : Town.Slot == "class" || Town.Slot == "lunchtime" ? 0.1f : 0.3f;
            foreach (var w in Zoo.Life.Crowd.Walkers)
            {
                if (w.Figure == null || w.Route == null || w.Route.Errand || w.Route.Party.Count > 1 || w.Who != "elder" && w.Who != "adult" || w.Pace > 1.5f) continue;
                if (Town.Fixed(w.Route.Seed, 7) > chance * (w.Who == "elder" ? 1.6f : 1f) || !Unseen(w.At) || FromHero(w.At) > 70f || dogs.Exists(d => d.Master == w)) continue;
                var dog = new Dog(Zoo, w) { Coat = Breed.Of("dog").Coat(Town, 0.6f), Collar = true, Scale = Town.Roll(0.85f, 1.08f) };
                dogs.Add(dog);
                Zoo.Add(dog);
                if (dogs.Count >= Many) return;
            }
        }

        public override void Step(float dt, List<Overhead> overheads)
        {
            for (var i = dogs.Count - 1; i >= 0; i--)
            {
                var d = dogs[i];
                if (d.Master.Figure != null) { d.Step(dt, overheads); continue; }
                Zoo.Remove(d);
                dogs.RemoveAt(i);
            }
            if ((next -= dt) > 0f) return;
            next = 0.7f;
            Find();
        }
    }

    // 牵着的狗：跟在主人身边，走走停停闻一闻，主人停下就坐着等。
    sealed class Dog : Creature
    {
        const int Beads = 9;                           // 绳子几个点
        const float Rope = 1.75f;                      // 绳子多长

        public readonly Walker Master;
        readonly Animals zoo;
        readonly float side, walk, run;
        readonly Vector3[] beads = new Vector3[Beads];
        LineRenderer leash;
        Transform hand;
        Vector3 velocity;
        float sniff, nextSniff, idle, greet;

        public Dog(Animals zoo, Walker master) : base(Breed.Of("dog"), zoo.Town)
        {
            this.zoo = zoo;
            Master = master;
            side = master.Side > 0.78f ? -1f : 1f;     // 贴着边走的人，狗走里侧
            walk = Breed.Pace("walk");
            run = Breed.Pace("run");
            nextSniff = Town.Now + Town.Roll(4f, 18f);
            Put(Heel, master.Yaw);
            velocity = master.Velocity;
            Do("walk", 0f);
        }

        Vector3 Heel => Master.At + Master.Forward * 0.55f + WalkMap.Right(Master.Forward) * (side * 0.58f);

        public void Step(float dt, List<Overhead> overheads)
        {
            var gap = Track.Flat(Heel - At);
            var rope = Track.Flat(Master.At - At).magnitude;
            var hero = Track.Flat(Town.Hero.At - At).magnitude;
            var waiting = Master.Speed < 0.15f;
            if (rope > 12f) { Put(Heel, Master.Yaw); gap = Vector3.zero; }
            if (hero < 2.8f && Town.Now > greet && sniff <= 0f && rope < Rope)
            {
                greet = Town.Now + Town.Roll(40f, 90f);
                if (Town.Luck(0.6f))
                {
                    Do("bark", 0.15f);
                    Say("汪！", 1.4f);
                    zoo.Owner.Hear("bark", At);
                }
            }
            if (Act == "bark" && Left > 0f) velocity = Vector3.MoveTowards(velocity, Vector3.zero, 6f * dt);
            else if (sniff > 0f)
            {
                sniff -= dt;
                velocity = Vector3.MoveTowards(velocity, Vector3.zero, 6f * dt);
                if (rope > Rope) sniff = 0f;
                Do("sniff", 0.3f);
            }
            else
            {
                var wish = waiting && gap.magnitude < 0.45f ? Vector3.zero : Master.Velocity + gap * 1.7f;
                velocity = Vector3.MoveTowards(velocity, Vector3.ClampMagnitude(wish, run), 5f * dt);
                Speed = velocity.magnitude;
                if (Speed > 0.12f)
                {
                    idle = 0f;
                    Yaw = Crowd.Turn(Yaw, Mathf.Atan2(velocity.x, velocity.z) * Mathf.Rad2Deg, 330f * dt);
                    if (Speed > walk * 2.4f) Do("run", 0.2f, Speed / run);
                    else Do("walk", 0.2f, Mathf.Max(0.6f, Speed / walk));
                }
                else
                {
                    // 有人走到跟前就摇尾巴，不然等久了坐下。
                    idle += dt;
                    Do(hero < 2.6f ? "wag" : idle > 2.2f ? "sit" : "idle", 0.35f);
                }
                if (Town.Now > nextSniff && !waiting) Sniff();
            }
            At += velocity * dt;
            Stand(dt);
            Look = hero < 4f && sniff <= 0f && Town.Hero.Figure != null ? Town.Hero.Head : (Vector3?)null;
            Tie();
            Speak(overheads);
        }

        // 停下来闻闻，主人站着等它。过马路时不许。
        void Sniff()
        {
            nextSniff = Town.Now + Town.Roll(14f, 38f);
            var map = Town.Map;
            var link = Master.Route.Links[Mathf.Min(Master.Leg, Master.Route.Links.Count - 1)];
            if (Master.Rest > 0f || map.Zebra[link] != null || map.Bare[link] || map.Width[link] < 2f) return;
            sniff = Town.Roll(1.6f, 3.2f);
            Master.Rest = sniff + 0.4f;
            Master.RestYaw = Mathf.Atan2(At.x - Master.At.x, At.z - Master.At.z) * Mathf.Rad2Deg;
            Master.Doing = "stand";
            Master.Still = true;
            Master.Gaze = null;
        }

        public override void Dress(Transform root)
        {
            base.Dress(root);
            if (Body == null) return;
            leash = new GameObject("Leash").AddComponent<LineRenderer>();
            leash.transform.SetParent(root, false);
            leash.positionCount = Beads;
            leash.widthMultiplier = 0.016f;
            leash.numCapVertices = 1;
            leash.sharedMaterial = Body.Prop.Look("M_collar");
            leash.startColor = leash.endColor = new Color32(255, 0, 128, 255);      // 场景材质拿顶点色当遮蔽和摆动，这是「都没有」
            leash.shadowCastingMode = ShadowCastingMode.Off;
            foreach (var t in Master.Figure.Root.GetComponentsInChildren<Transform>()) if (t.name == Bone.Name[side > 0f ? Bone.RightHand : Bone.LeftHand]) hand = t;
        }

        public override void Strip()
        {
            base.Strip();
            if (leash != null) UnityEngine.Object.Destroy(leash.gameObject);
            leash = null;
            hand = null;
        }

        void Tie()
        {
            if (leash == null) return;
            leash.enabled = Seen;
            if (!Seen) return;
            var from = hand != null ? hand.position + Vector3.down * 0.05f : Master.At + Vector3.up * 0.75f + WalkMap.Right(Master.Forward) * (side * 0.22f);
            var to = Body.Throat != null ? Body.Throat.position : At + Vector3.up * (0.4f * Scale);
            var slack = Mathf.Clamp(Rope - Vector3.Distance(from, to), 0.03f, 0.9f);
            for (var i = 0; i < Beads; i++)
            {
                var t = i / (Beads - 1f);
                beads[i] = Vector3.Lerp(from, to, t) + Vector3.down * (slack * 0.42f * 4f * t * (1f - t));
                beads[i].y = Mathf.Max(beads[i].y, At.y + 0.02f);
            }
            leash.SetPositions(beads);
        }
    }

    // ---------------------------------------------------------------- 水里的、天上的

    // 在一片水面（或一块天）里慢慢转悠。
    sealed class Swimmer : Creature
    {
        readonly Func<Vector3> pick;                   // 下一处往哪去
        readonly string move, rest;                    // 动的时候、歇着的时候放哪个动作
        readonly float pace, most, turn;
        Vector3 goal;
        float until, level, dive;

        public Swimmer(Breed breed, Town town, Func<Vector3> pick, string move, string rest, float speed, float turn) : base(breed, town)
        {
            this.pick = pick;
            this.move = move;
            this.rest = rest;
            this.turn = turn;
            pace = breed.Pace(move);
            most = pace * speed;
            Put(pick(), town.Roll(0f, 360f));
            level = At.y;
            goal = pick();
            dive = town.Now + town.Roll(15f, 60f);
            Speed = most;
            Do(move, 0f);
        }

        public void Step(float dt)
        {
            if (Left > 0f) return;                     // 正扎猛子
            if (rest != null && Town.Now < until)
            {
                Speed = Mathf.MoveTowards(Speed, 0f, most * dt);
                At += Forward * (Speed * dt);
                Do(rest, 0.5f);
                return;
            }
            var way = Track.Flat(goal - At);
            if (way.magnitude < Mathf.Max(0.4f, most * 0.6f))
            {
                goal = pick();
                level = goal.y;
                if (rest == null || !Town.Luck(0.4f)) return;
                until = Town.Now + Town.Roll(2f, 7f);
                if (rest != "idle" || Town.Now < dive) return;
                dive = Town.Now + Town.Roll(35f, 90f);
                Do("dive", 0.3f);
                return;
            }
            var yaw = Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg;
            var off = Mathf.DeltaAngle(Yaw, yaw);
            var by = Mathf.Clamp(off, -turn * dt, turn * dt) * Mathf.Clamp(Mathf.Abs(off) / 30f, 0.15f, 1f);
            Yaw += by;
            Roll = Mathf.Lerp(Roll, move == "fly" ? Mathf.Clamp(-by / Mathf.Max(dt, 1e-4f) * 0.8f, -32f, 32f) : 0f, 1f - Mathf.Exp(-3f * dt));
            Speed = Mathf.MoveTowards(Speed, most * Mathf.Clamp(1.2f - Mathf.Abs(off) / 160f, 0.35f, 1f), most * dt);
            At += Forward * (Speed * dt);
            At.y = Mathf.Lerp(At.y, level, 1f - Mathf.Exp(-0.6f * dt));
            Do(move, 0.4f, Mathf.Max(0.5f, Speed / pace));
        }
    }

    // 锦鲤、鸭子、河上的海鸥。
    sealed class Ponds : Keeper
    {
        // 哪个点旁边的水里有什么：几只、聚在点跟前多大一片（0 是整片水）、背离水面多深。
        static readonly (string Spot, string Id, int Many, float Crowd, float Under)[] Waters =
        {
            ("shrine:pond", "koi", 8, 3.4f, 0.13f), ("campus_main:pond", "koi", 4, 0f, 0.13f), ("riverside:lotus", "duck", 3, 0f, 0.06f), ("campus_sports:pool", "duck", 1, 0f, 0.06f),
        };
        const string Pier = "riverside:pier_end";
        const float Come = 62f, Gone = 85f;

        sealed class Water
        {
            public Spot By;
            public int Kind;                           // Waters 第几条；-1 是海鸥
            public float Tried;
            public readonly List<Swimmer> In = new List<Swimmer>();
        }

        readonly List<Water> waters = new List<Water>();

        public Ponds(Animals zoo) : base(zoo)
        {
            foreach (var l in Town.Layouts)
                foreach (var s in l.Spots)
                {
                    var name = OpenWorld.NameOf(s);
                    if (name == Pier) waters.Add(new Water { By = s, Kind = -1 });
                    for (var i = 0; i < Waters.Length; i++) if (Waters[i].Spot == name) waters.Add(new Water { By = s, Kind = i });
                }
        }

        public override IEnumerable<string> Needs { get { yield return "koi"; yield return "duck"; yield return "gull"; } }

        public override void Settle()
        {
            foreach (var w in waters) if (w.In.Count == 0) Fill(w);
        }

        public override void Step(float dt, List<Overhead> overheads)
        {
            foreach (var w in waters)
            {
                var far = FromHero(w.By.Pos);
                if (w.In.Count == 0) { if (Town.Now > w.Tried) Fill(w); continue; }
                if (far > Gone || w.Kind < 0 && !Day && !w.In.Exists(s => s.Seen))
                {
                    foreach (var s in w.In) Zoo.Remove(s);
                    w.In.Clear();
                    continue;
                }
                foreach (var s in w.In) s.Step(dt);
            }
        }

        void Fill(Water w)
        {
            w.Tried = Town.Now + 3f;
            if (FromHero(w.By.Pos) > Come) return;
            if (w.Kind < 0)
            {
                if (!Day) return;
                for (var i = 0; i < 3; i++)
                {
                    var high = w.By.Pos.y + 8f + i * 2.2f;
                    Vector3 Sky() => new Vector3(w.By.Pos.x + Town.Roll(-14f, 26f), high + Town.Roll(-1f, 1f), w.By.Pos.z + Town.Roll(-32f, 32f));
                    Join(w, new Swimmer(Breed.Of("gull"), Town, Sky, "fly", null, 0.75f, 42f) { Reach = 80f });
                }
                return;
            }
            var (_, id, many, crowd, under) = Waters[w.Kind];
            if (Surface(w.By) is not (Bounds box, bool deep)) return;
            var breed = Breed.Of(id);
            if (breed.Def == null) return;
            var y = box.center.y - under - (id == "koi" ? breed.Def.Size.y : 0f);
            var ahead = w.By.Pos + Quaternion.Euler(0f, w.By.Yaw, 0f) * Vector3.forward * (crowd + 1.2f);
            Vector3 Spot()
            {
                var at = box.center;
                for (var i = 0; i < 6; i++)
                {
                    var margin = 0.55f;
                    at = crowd > 0f && Town.Luck(0.8f) ? ahead + new Vector3(Town.Roll(-crowd, crowd), 0f, Town.Roll(-crowd, crowd))
                        : new Vector3(Town.Roll(box.min.x, box.max.x), 0f, Town.Roll(box.min.z, box.max.z));
                    at.x = Mathf.Clamp(at.x, box.min.x + margin, box.max.x - margin);
                    at.z = Mathf.Clamp(at.z, box.min.z + margin, box.max.z - margin);
                    at.y = box.center.y;
                    // 池子不一定是方的：底下量得到地、又不比水面低的是岸。
                    if (!deep || !Town.Ground.Floor(at, out var floor) || floor < at.y - 0.1f) break;
                }
                at.y = y;
                return at;
            }
            for (var i = 0; i < many; i++) Join(w, new Swimmer(breed, Town, Spot, "swim", id == "duck" ? "idle" : null, Town.Roll(0.6f, 1.05f), id == "duck" ? 70f : 85f) { Coat = breed.Coat(Town, 0.3f), Scale = Town.Roll(0.8f, 1.1f) });
        }

        void Join(Water w, Swimmer s)
        {
            w.In.Add(s);
            Zoo.Add(s);
        }

        // 点旁边那片水：场景里用水材质的面，挨着的并成一块。Deep：碰撞体在水面以下，量得出岸。街区还没装好是 null。
        (Bounds, bool)? Surface(Spot by)
        {
            var piece = (Zoo.Owner.World as OpenWorld)?.Assets?.Piece(by.Area);
            if (piece == null || !piece.Ready) return null;
            var found = piece.Waters;
            var best = -1;
            var least = 12f;
            for (var i = 0; i < found.Count; i++)
            {
                var near = found[i].ClosestPoint(by.Pos);
                var far = Track.Flat(near - by.Pos).magnitude;
                if (far >= least || found[i].size.x * found[i].size.z < 3f) continue;
                least = far;
                best = i;
            }
            if (best < 0)
            {
                Debug.LogError($"{OpenWorld.NameOf(by)} 跟前没有水面（材质 kind=water 的面），放不了鱼和鸭子");
                return null;
            }
            var pool = found[best];
            for (var grown = true; grown;)
            {
                grown = false;
                foreach (var b in found)
                {
                    var touch = pool;
                    touch.Expand(new Vector3(0.4f, 0.3f, 0.4f));
                    if (!touch.Intersects(b) || pool.Contains(b.min) && pool.Contains(b.max) || Mathf.Abs(b.center.y - pool.center.y) > 0.15f) continue;
                    pool.Encapsulate(b);
                    grown = true;
                }
            }
            var middle = pool.center;
            return (pool, !Town.Ground.Floor(middle, out var y) || y < middle.y - 0.1f);
        }
    }

    // 深夜有一头发着光的鲸从身后的屋顶上游过来，到前面压低了横着拐过去，跃起来翻个身，再往天上去。一晚上一回。
    sealed class SkyWhale : Keeper
    {
        const float Scale = 3f;
        // 游出多远：到玩家头顶、压到最低、开始拐弯、跃起来、往上走、淡进夜空、没了。
        const float Behind = 45f, Down = Behind + 16f, Bend = Behind + 20f, Leap = Behind + 44f, Rise = Behind + 60f, Fade = Behind + 90f, Till = Behind + 120f;

        // 压到多低、往哪边拐，从好看的挑起，挑头一条不穿房子的。
        static readonly (float Low, float Turn)[] Routes = { (12.5f, 52f), (12.5f, -52f), (16f, 52f), (16f, -52f), (21f, 40f), (21f, -40f) };

        Swim whale;
        float next = -1f;
        int came = -1;

        sealed class Swim : Creature
        {
            readonly float ground, course, turn, low, pace;
            float went;
            bool leapt;

            public Swim(Town town, Vector3 hero, float course, float low, float turn) : base(Breed.Of("whale_sky"), town)
            {
                this.course = course;
                this.low = low;
                this.turn = turn;
                ground = hero.y;
                pace = Breed.Pace("swim") * SkyWhale.Scale;
                Scale = SkyWhale.Scale;
                Reach = 140f;
                // 先偏在一边，拐的时候从正前方横过去。
                var way = Way(0f);
                Put(hero - way * Behind - WalkMap.Right(way) * (Mathf.Sign(turn) * 6f) + Vector3.up * High(0f), course);
                Do("swim", 0f);
            }

            static float Ease(float from, float to, float at) => Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(from, to, at));
            Vector3 Way(float went) => Quaternion.Euler(0f, course + turn * Ease(Bend, Bend + 26f, went), 0f) * Vector3.forward;
            float High(float went) => went < Down ? Mathf.Lerp(21f, low, Ease(Behind - 25f, Down, went)) : Mathf.Lerp(low, 40f, Ease(Rise, Till, went));

            Vector3 Ahead(Vector3 at, float went, float step)
            {
                at += Way(went) * step;
                at.y = ground + High(went + step);
                return at;
            }

            // 一路上肚子和两边的鳍都不蹭着房子。
            public bool Clear()
            {
                const float Leg = 5f;
                var at = At;
                for (var w = 0f; w < Till; w += Leg)
                {
                    var to = Ahead(at, w, Leg);
                    var side = WalkMap.Right(Way(w)) * 3.2f;
                    for (var i = -1; i <= 1; i++)
                        if (!Town.Ground.Clear(at + side * i + Vector3.down, to + side * i + Vector3.down)) return false;
                    at = to;
                }
                return true;
            }

            // 游没了返回 true。
            public bool Step(float dt)
            {
                var step = pace * dt;
                var was = At.y;
                At = Ahead(At, went, step);
                went += step;
                var way = Way(went);
                var yaw = Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg;
                var bank = Mathf.DeltaAngle(Yaw, yaw) / Mathf.Max(dt, 1e-4f);
                Yaw = yaw;
                Roll = Mathf.Lerp(Roll, Mathf.Clamp(-bank * 2.2f, -24f, 24f), 1f - Mathf.Exp(-2f * dt));
                Pitch = Mathf.Lerp(Pitch, -Mathf.Atan2(At.y - was, Mathf.Max(step, 1e-4f)) * Mathf.Rad2Deg, 1f - Mathf.Exp(-1.5f * dt));
                if (!leapt && went > Leap) { leapt = true; Do("breach", 0.5f); }
                else if (Left <= 0f) Do("swim", 0.6f);
                if (Body != null) Body.Root.localScale = Vector3.one * (Scale * Ease(Till, Fade, went));
                return went > Till;
            }

            public override void Dress(Transform root)
            {
                base.Dress(root);
                if (Body == null) return;
                // 夜空里它自己亮着，不然是一团黑影。
                var skin = Body.Prop.Look("M_whale");
                var glow = new MaterialPropertyBlock();
                glow.SetFloat("_Night", 1.2f);
                foreach (var r in Body.Root.GetComponentsInChildren<Renderer>())
                {
                    var i = skin == null ? -1 : Array.IndexOf(r.sharedMaterials, skin);
                    if (i >= 0) r.SetPropertyBlock(glow, i);
                }
            }
        }

        public SkyWhale(Animals zoo) : base(zoo) { }

        public override IEnumerable<string> Needs { get { yield return "whale_sky"; } }

        public override void Settle()
        {
            if (whale != null) Zoo.Remove(whale);
            whale = null;
            next = -1f;
        }

        public override void Step(float dt, List<Overhead> overheads)
        {
            if (whale != null)
            {
                if (!whale.Step(dt)) return;
                Zoo.Remove(whale);
                whale = null;
                return;
            }
            if (Town.Slot != "late_night" || came == Town.Day || Breed.Of("whale_sky").Def == null) { next = -1f; return; }
            if (next < 0f) next = Town.Now + Town.Roll(40f, 110f);
            if (Town.Now < next) return;
            next = Town.Now + 3f;
            var way = Track.Flat(Town.Eye.Forward);
            foreach (var (low, turn) in Routes)
            {
                var swim = new Swim(Town, Town.Hero.At, Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg, low, turn);
                if (Town.Eye.Sees(swim.At, 9f) || !swim.Clear()) continue;
                came = Town.Day;
                whale = swim;
                Zoo.Add(swim);
                return;
            }
        }
    }
}
