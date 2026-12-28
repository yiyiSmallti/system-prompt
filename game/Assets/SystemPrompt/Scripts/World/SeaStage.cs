using System;
using System.Collections.Generic;
using SystemPrompt.Dungeon;
using UnityEngine;

namespace SystemPrompt.World
{
    // 主线演在潜空间里的那几场（Places 里 Kind 是 Sea 的）。地方是 DungeonWorld 那片真的海，从 GameRoot 借来用：海底、灯塔、
    // 水和画面归它（DungeonStage.cs），人、台词、镜头还是这边的（StoryStage.cs），机位每帧抄给它的相机。接着要走迷宫就把海还
    // 回去，主角站在哪就从哪走起。
    //   world.GiveBack()                             海还给迷宫，画面盖着的时候调
    //   world.Conjure(名字, 种类, 地点, 神情)           <<noise>>：从像素里聚起来一只噪声体
    //   world.Drift(名字, 地点, 停在几米外, 神情)        <<drift>>：飘过去；名字写 all 是全部
    //   world.Scatter(名字)                           <<noise 名字 off>>
    //   world.Beam(目标, 秒)                           <<lamp>>：灯塔的光照过去
    //   world.Crack(地点)  world.Column(地点)          <<crack>>、<<column>>：海底裂开一道缝，升起一根光柱
    //   world.Dim(秒, 深)  world.Lift(高, 秒)          <<dim>>、<<lift>>：海水暗下去；台上的人浮起来
    public sealed partial class OpenWorld
    {
        const float Glide = 1.7f, Rush = 3.4f;               // 噪声体平时飘多快，扑过来多快，米/秒
        const string All = "all";

        DungeonWorld sea;                                    // 正演在这片海里；不在海里、还给迷宫以后是 null
        readonly List<Swimmer> swimmers = new List<Swimmer>();
        readonly List<Stray> strays = new List<Stray>();
        float lifted, liftFrom, liftTo, liftTime, liftSeconds;
        Vector3 beamAt;                                      // 灯塔的光正转去照着哪，还要多久
        float beamIn = -1f;

        DungeonWorld Water => sea != null ? sea : throw new InvalidOperationException($"{Place.Name}不是潜空间，或者海已经还给迷宫了");

        // ---------------------------------------------------------------- 借、还

        async Awaitable<PlaceAssets> Borrow(PlaceDef place)
        {
            var lent = await Game.Sea(Dungeons.Get(place.Id));
            if (Gone || lent == null) return null;
            sea = lent;
            sea.Lend(true);
            return await PlaceAssets.Stage(place, holder.transform, sea.Harden);
        }

        public void GiveBack()
        {
            if (Gone || sea == null) return;
            var (at, yaw) = (Hero.Seated ? Hero.SafePosition : Hero.Position, Hero.Yaw);
            Dismiss();
            var water = sea;
            Ashore();
            water.Lend(false);
            water.Resume(at, yaw);
        }

        // 人从海里出来：身上那些光和海底的影子收掉。
        void Ashore()
        {
            foreach (var s in swimmers) s.Dry();
            swimmers.Clear();
            sea = null;
        }

        // 换一场：噪声体收走，浮着的人落回海底，灯塔松手，裂缝、光柱收起来，暗下去的水亮回来。
        void Still()
        {
            Scatter(All);
            lifted = liftFrom = liftTo = liftTime = liftSeconds = 0f;
            beamIn = -1f;
            if (Hero != null) Hero.Lift = 0f;
            if (sea != null) sea.Tidy();
        }

        // ---------------------------------------------------------------- 每帧

        // 人动完、镜头也动完以后。
        void Submerge(float dt)
        {
            var eye = sea.Camera;
            eye.transform.SetPositionAndRotation(Lens.Camera.transform.position, Lens.Camera.transform.rotation);
            eye.fieldOfView = Lens.Camera.fieldOfView;
            var middle = absent && cast.Count > 0 ? cast[0].Body : Hero;
            sea.Stand(middle.Position, middle.Yaw);
            if (beamIn >= 0f && (beamIn -= dt) < 0f) sea.Strike(beamAt);
            for (var i = swimmers.Count - 1; i >= 0; i--)
            {
                if (swimmers[i].Body == Hero || cast.Exists(a => a.Body == swimmers[i].Body)) continue;
                swimmers[i].Dry();
                swimmers.RemoveAt(i);
            }
            Swim(Hero, dt);
            foreach (var a in cast) Swim(a.Body, dt);
            foreach (var s in strays) s.Step(dt);
        }

        void Swim(WorldPlayer who, float dt)
        {
            var s = swimmers.Find(x => x.Body == who);
            if (s == null) swimmers.Add(s = new Swimmer(who));
            s.Step(dt);
        }

        // 浮着的人各晃各的。
        void Buoy(float dt)
        {
            if (sea == null) return;
            liftTime += dt;
            lifted = liftSeconds > 0f ? Mathf.Lerp(liftFrom, liftTo, Mathf.SmoothStep(0f, 1f, liftTime / liftSeconds)) : liftTo;
            float Bob(int i) => lifted < 0.01f ? 0f : lifted + 0.05f * Mathf.Clamp01(lifted) * Mathf.Sin(UnityEngine.Time.time * 1.1f + i * 1.9f);
            Hero.Lift = Bob(0);
            for (var i = 0; i < cast.Count; i++) cast[i].Body.Lift = Bob(i + 1);
        }

        // 脚落地：海底荡开一圈，扬起一点沙。
        void Tread(Vector3 at, float speed, bool indoors, float far)
        {
            if (sea != null) sea.Footfall(at, speed);
            else Sound.Step(speed, indoors, far);
        }

        // ---------------------------------------------------------------- 剧本叫海做的事

        // kind：clickbait 标题党型、repost 转发型、coldfact 冷知识型。mood：NoiseMood 的名字，小写。
        public void Conjure(string name, string kind, string spot, string mood)
        {
            if (kind != "clickbait" && kind != "repost" && kind != "coldfact") throw new ArgumentException($"没有「{kind}」这种噪声体");
            var (at, how) = (Mark(spot), Mood(mood));
            Scatter(name);
            strays.Add(new Stray(name, kind, at.Pos, at.Yaw, how, Water.transform, strays.Count * 1.37f + 0.6f));
        }

        // gap：停在离那里几米的地方，脸朝着它（一圈围上来的）；0 是飘到那里，脸朝地点写的方向。mood 不写是照旧。
        public void Drift(string name, string spot, float gap, string mood)
        {
            var at = Mark(spot);
            var found = false;
            foreach (var s in strays)
            {
                if (name != All && s.Name != name) continue;
                found = true;
                if (mood != null) s.Mood = Mood(mood);
                s.Go(at.Pos, at.Yaw, gap);
            }
            if (!found) throw new ArgumentException($"台上没有叫「{name}」的噪声体");
        }

        public void Scatter(string name)
        {
            for (var i = strays.Count - 1; i >= 0; i--)
            {
                if (name != All && strays[i].Name != name) continue;
                strays[i].Dispose();
                strays.RemoveAt(i);
            }
        }

        static NoiseMood Mood(string name) => Enum.TryParse<NoiseMood>(name, true, out var mood) ? mood : throw new ArgumentException($"噪声体没有「{name}」这个神情");

        // 灯塔的光用 seconds 秒转过去照着谁、照着哪；off 是松开，接着转自己的；soft 是从此变成柔和的蓝色，秒数写 0 是一上来就已经变了。
        public void Beam(string target, float seconds)
        {
            beamIn = -1f;
            if (target == "off") Water.Aim(null, seconds);
            else if (target == "soft") Water.Soften(seconds <= 0f);
            else
            {
                beamAt = Me(target) || ActorOf(target) != null ? On(target).Body.Position : Mark(target).Pos;
                beamIn = seconds;
                Water.Aim(beamAt + Vector3.up, seconds);
            }
        }

        public void Crack(string spot)
        {
            var at = Mark(spot);
            Water.Crack(at.Pos, at.Yaw);
        }

        public void Column(string spot) => Water.Raise(Mark(spot).Pos);

        // depth：1 是全黑，0.4 左右还看得见人。
        public void Dim(float seconds, float depth)
        {
            var scene = act;
            Water.Blackout(seconds, () => Gone || scene != act, depth).Forget();
        }

        public void Lift(float height, float seconds)
        {
            _ = Water;                                       // 只有海里浮得起来
            (liftFrom, liftTo, liftTime, liftSeconds) = (lifted, height, 0f, seconds);
            if (seconds <= 0f) lifted = height;              // 一上来就浮在那儿，紧接着再往下落
        }

        // ---------------------------------------------------------------- 海里的人和噪声体

        // 台上的一个人在海里多出来的：海底的影子，主角和 DeepSeek 手腕上、腰间的光。换了衣服就是换了一副身子，跟着重新挂。
        sealed class Swimmer
        {
            const float Across = 0.95f;                      // 脚下那团影子多宽

            public readonly WorldPlayer Body;
            IFigure worn;
            MeshRenderer shade;
            SeaTrinkets glow;

            public Swimmer(WorldPlayer body) => Body = body;

            public void Step(float dt)
            {
                if (worn != Body.Figure)
                {
                    Dry();
                    Wet();
                }
                if (shade == null) return;
                // 浮起来时影子留在海底，离得越高越小。
                var feet = worn.Root.position;
                shade.transform.position = new Vector3(feet.x, 0.02f, feet.z);
                var size = Across * Mathf.Clamp01(1f - feet.y / 2f);
                shade.transform.localScale = new Vector3(size, 1f, size);
                glow?.Step(dt);
            }

            void Wet()
            {
                worn = Body.Figure;
                if (!(worn is Figure figure) || figure.Root == null) return;
                SeaShade.Add(figure.Root, true);
                shade = SeaArt.Shadow(figure.Root, Across);
                var who = Outfits.Who(figure.Look);
                if ((who == "deepseek" || who.StartsWith("player_", StringComparison.Ordinal)) && figure.Joint(Bone.Head) != figure.Root) glow = new SeaTrinkets(figure, who == "deepseek");
            }

            public void Dry()
            {
                if (worn != null && worn.Root != null) SeaShade.Remove(worn.Root);
                if (shade != null) Destroy(shade.gameObject);
                glow?.Dispose();
                worn = null;
                shade = null;
                glow = null;
            }
        }

        // 台上的一只噪声体。
        sealed class Stray : IDisposable
        {
            public readonly string Name;
            public NoiseMood Mood;
            readonly Transform root;
            readonly NoiseLook look;
            Vector3 to;
            float yaw, facing;

            public Stray(string name, string kind, Vector3 at, float yaw, NoiseMood mood, Transform parent, float seed)
            {
                (Name, Mood) = (name, mood);
                root = Parts.Node("Noise " + name, parent, at);
                look = new NoiseLook(kind, root, seed);
                SeaArt.Shadow(root, NoiseLook.ShadowSize);
                look.Unform();
                look.Assemble(0f);
                to = at;
                this.yaw = facing = yaw;
                root.rotation = Quaternion.Euler(0f, yaw, 0f);
            }

            public void Go(Vector3 at, float yaw, float gap)
            {
                var way = at - root.position;
                way.y = 0f;
                var far = way.magnitude;
                to = gap > 0f && far > 0.01f ? at - way / far * Mathf.Min(gap, far) : at;
                facing = gap > 0f ? Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg : yaw;
            }

            public void Step(float dt)
            {
                var way = to - root.position;
                way.y = 0f;
                var left = way.magnitude;
                if (left > 0.03f) root.position += way * Mathf.Min(1f, Mathf.Min(Mood == NoiseMood.Angry ? Rush : Glide, 0.3f + left * 1.6f) * dt / left);
                yaw = Mathf.MoveTowardsAngle(yaw, left > 0.4f ? Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg : facing, 200f * dt);
                root.rotation = Quaternion.Euler(0f, yaw, 0f);
                look.BaseMood = Mood;
                look.Animate(dt, Mood == NoiseMood.Angry ? 1f : Mood == NoiseMood.Wary ? 0.4f : 0f);
            }

            public void Dispose()
            {
                if (root == null) return;
                Parts.Free(root.gameObject);
                Destroy(root.gameObject);
            }
        }
    }
}
