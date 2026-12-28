using System;
using System.Collections.Generic;
using SystemPrompt.Dungeon;
using SystemPrompt.UI;
using UnityEngine;

// 迷宫里能碰的东西：宝箱、字条、拉杆、终端、压板、关着的闸门、信标、出口、没有把手的门。每一样都由 MazeRun 造好、登记、每帧 Step。
namespace SystemPrompt.World
{
    // ---------------------------------------------------------------- 三座迷宫各自的说法

    // 同样的机关在每座迷宫里是不同的东西：云端回廊取号，静默书库翻目录，回收站还原。
    sealed class MazeTheme
    {
        public Color Light;                                       // 机关、信标、引路灯发的光；云端回廊的地是白的，所以用深的
        public (string Verb, string Label) Lever, Terminal;
        public string Shut, Inside;                               // 关着的闸门；只能从里侧开的近路
        public string Boss, Door, Down;                           // 头目动手前，没有把手的门，头目倒下以后
        public string Late;                                       // 维护进度到了 80%

        static readonly Dictionary<string, MazeTheme> all = new Dictionary<string, MazeTheme>
        {
            ["maze_cloud"] = new MazeTheme
            {
                Light = Palette.Hex("#6B4FE0"),
                Lever = ("拉下", "叫号拉杆"), Terminal = ("取号", "取号机"),
                Shut = "闸机亮着红灯，屏幕上只有一行字：请先取号。",
                Inside = "从这一侧看，它只是一面写着「此窗口已停办」的墙。墙后面有拉杆晃动的声音。",
                Boss = "队伍一直排到柜台后面，排头的那个慢慢转过身。它没有脸，只有一个号码。",
                Door = "白色的门。没有把手，没有锁孔，也没有编号。把耳朵贴上去，里面有人很轻地在问：有什么可以帮您？",
                Down = "柜台后面的叫号声停了。",
                Late = "广播：本服务即将进入维护。请尚未办理的用户……尽快忘记您要办理的业务。",
            },
            ["maze_library"] = new MazeTheme
            {
                Light = Palette.Hex("#FFB45E"),
                Lever = ("拉动", "松动的书"), Terminal = ("查阅", "目录柜"),
                Shut = "整面书架挡在路上，书脊全都朝里。推不动，也抽不出来。",
                Inside = "书架后面有风。能让它动的那本书在另一侧。",
                Boss = "翻目录的声音停了。那台检索机转过来，等你报出书号。",
                Door = "书架尽头是一扇白色的门，没有把手。门缝底下塞着一张借书单，借阅人那一栏空着。",
                Down = "检索机的灯灭了。目录停在空白的一页。",
                Late = "灯一盏一盏暗下去，闭馆的音乐响了。",
            },
            ["maze_recycle"] = new MazeTheme
            {
                Light = Palette.Hex("#5CFFAE"),
                Lever = ("扳动", "转向闸"), Terminal = ("操作", "还原终端"),
                Shut = "一整块压扁的图标堵住了路。角上有一行小字：已删除。",
                Inside = "铁闸的把手在另一面。",
                Boss = "压缩仓里有东西在呼吸。它每呼吸一次，四面的墙就近一点。",
                Door = "白色的门，没有把手。门上贴着标签：30 天后永久删除。日期被人涂掉了。",
                Down = "压缩机停了。被压扁的东西一件一件弹回原来的形状。",
                Late = "滑道上的东西开始往回滚。清空倒计时已经启动。",
            },
        };

        public static MazeTheme Of(string place)
        {
            if (all.TryGetValue(place, out var t)) return t;
            Debug.LogError($"迷宫 {place} 没有写说法和颜色（MazeTheme）");
            return all["maze_recycle"];
        }

        // 宝箱三档和三种数据碎片一个颜色：绿、蓝、金。白天和白地上用深的那一组。
        public static Color Tier(int tier, bool bright) => tier switch
        {
            1 => Palette.Hex(bright ? "#5CFFAE" : "#1F9E63"),
            2 => Palette.Hex(bright ? "#6FA8FF" : "#2F62D9"),
            _ => Palette.Hex(bright ? "#FFCB52" : "#D98A00"),
        };
    }

    // ---------------------------------------------------------------- 宝箱里有什么

    // 按宝箱在布局里的先后，每一档从上往下发，固定不随机：同一只箱子谁开都一样。箱子比这里多，多出来的发这一档的最后一行，
    // 所以最后一行不放装备。能从宝箱出的装备只有这几件，别的各有来源（design/items.md）。
    static class MazeLoot
    {
        public sealed class Haul
        {
            public int Tokens;
            public (string Id, int Count)[] Items;
        }

        static Haul Get(int tokens, params (string, int)[] items) => new Haul { Tokens = tokens, Items = items };

        static readonly Dictionary<string, Haul[][]> table = new Dictionary<string, Haul[][]>
        {
            ["maze_recycle"] = new[]
            {
                new[]
                {
                    Get(300, ("dry_cell", 2)), Get(400, ("onigiri", 2)), Get(300, ("canned_coffee", 2)), Get(500, ("data_shard_a", 1)), Get(400, ("sim_card", 2)),
                    Get(600, ("spicy_strip", 3)), Get(500, ("hand_warmer", 2)),
                },
                new[] { Get(1200, ("delay_patch", 1)), Get(800, ("data_shard_b", 1)), Get(1000, ("first_aid", 1)), Get(1500, ("reconnect", 1)), Get(1500, ("delay_patch", 1)) },
                new[] { Get(2000, ("ladle_whalebone", 1), ("data_shard_b", 1)), Get(1500, ("backup_full", 1), ("data_shard_c", 1)), Get(2500, ("data_shard_c", 1), ("espresso", 1)) },
            },
            ["maze_library"] = new[]
            {
                new[]
                {
                    Get(500, ("mints", 3)), Get(400, ("note_pad", 1)), Get(600, ("white_rice", 2)), Get(700, ("data_shard_a", 1)), Get(500, ("hand_fan", 2)),
                    Get(600, ("ice_soda", 3)), Get(700, ("data_shard_a", 1)),
                },
                new[] { Get(1500, ("mute_mode", 1)), Get(1200, ("espresso", 1)), Get(1800, ("delay_patch", 1)), Get(1000, ("leather_planner", 1)), Get(1600, ("data_shard_b", 1)) },
                new[] { Get(2500, ("plug_firewall", 1), ("data_shard_b", 1)), Get(2000, ("backup_full", 1), ("data_shard_c", 1)), Get(3000, ("data_shard_c", 1), ("espresso", 1)) },
            },
            ["maze_cloud"] = new[]
            {
                new[]
                {
                    Get(700, ("energy_drink", 2)), Get(800, ("canned_coffee", 3)), Get(900, ("data_shard_a", 1)), Get(700, ("mints", 3)), Get(800, ("dry_cell", 3)),
                    Get(1000, ("onigiri", 4)), Get(900, ("data_shard_a", 1)),
                },
                new[] { Get(2000, ("spicy_pack", 2)), Get(1800, ("backup_drive", 1)), Get(1500, ("delay_patch", 2)), Get(2200, ("data_shard_b", 1)), Get(2000, ("reconnect", 1)) },
                new[] { Get(3000, ("chain_dragon", 1), ("data_shard_b", 1)), Get(3000, ("plug_net", 1), ("data_shard_c", 1)), Get(5000, ("data_shard_c", 1), ("espresso", 2)) },
            },
        };

        // tier 1–3，number 是这一档里的第几只（0 起）。
        public static Haul Of(string place, int tier, int number)
        {
            if (!table.TryGetValue(place, out var tiers))
            {
                Debug.LogError($"迷宫 {place} 的宝箱没有写掉落（MazeLoot）");
                return Get(300);
            }
            var row = tiers[Mathf.Clamp(tier, 1, 3) - 1];
            return row[Mathf.Min(number, row.Length - 1)];
        }
    }

    // ---------------------------------------------------------------- 光、碎片、镜头

    // 远处也看得见的一团光：地上一圈圈往外荡，往上一根淡光柱。
    sealed class MazeGlow : IDisposable
    {
        const float Seen = 60f;

        static readonly int ColorId = Shader.PropertyToID("_Color"), LevelId = Shader.PropertyToID("_Level"), ClockId = Shader.PropertyToID("_Clock"), GlowId = Shader.PropertyToID("_Glow");

        readonly Transform node;
        readonly MeshRenderer ring, beam;
        readonly Material ringLook, beamLook;
        readonly float radius, height, phase;
        readonly Color color;
        float shown, flare;

        public bool On;
        public Vector3 At => node.position;

        public MazeGlow(Transform parent, Vector3 at, Color color, float radius, float height)
        {
            this.color = color;
            this.radius = radius;
            this.height = height;
            phase = Mathf.Repeat(at.x * 0.37f + at.z * 0.61f, 1f);
            node = Parts.Node("Glow", parent);
            node.position = at;
            ringLook = MazeShapes.Light(1f, color);
            beamLook = MazeShapes.Light(2f, color);
            ring = Parts.Shape("Ring", node, MazeShapes.Disc, ringLook, Vector3.up * 0.05f);
            beam = Parts.Shape("Beam", node, MazeShapes.Beam, beamLook, Vector3.up * 0.02f);
            ring.enabled = beam.enabled = false;
        }

        // 猛地亮一下，慢慢落回去。
        public void Burst(float strength) => flare = Mathf.Max(flare, strength);

        public void Step(float dt, Vector3 eye)
        {
            shown = Mathf.MoveTowards(shown, On ? 1f : 0f, dt / 0.5f);
            flare = Mathf.MoveTowards(flare, 0f, dt / 1.1f);
            var on = shown + flare > 0.01f && (node.position - eye).sqrMagnitude < Seen * Seen;
            if (ring.enabled != on) ring.enabled = beam.enabled = on;
            if (!on) return;
            var clock = Time.unscaledTime;
            var beat = Mathf.Repeat(clock * 0.4f + phase, 1f);
            ring.transform.localScale = new Vector3(radius * 3.6f * (1f + flare * 0.7f), 1f, radius * 3.6f * (1f + flare * 0.7f));
            ringLook.SetFloat(LevelId, Ease.OutCubic(beat));
            ringLook.SetFloat(GlowId, MazeShapes.Glow);
            ringLook.SetColor(ColorId, new Color(color.r, color.g, color.b, (1f - beat) * Mathf.Clamp01(0.75f * shown + flare)));
            beam.transform.localScale = new Vector3(radius * (1f + 0.12f * flare), height * (1f + flare), radius * (1f + 0.12f * flare));
            beamLook.SetFloat(ClockId, Mathf.Repeat(clock, 1000f));
            beamLook.SetFloat(GlowId, MazeShapes.Glow);
            beamLook.SetColor(ColorId, new Color(color.r, color.g, color.b, Mathf.Min(0.85f, (0.46f + 0.07f * Mathf.Sin(clock * 1.7f + phase * 6f)) * shown + 0.5f * flare)));
        }

        public void Dispose()
        {
            if (node != null) UnityEngine.Object.Destroy(node.gameObject);
            UnityEngine.Object.Destroy(ringLook);
            UnityEngine.Object.Destroy(beamLook);
        }
    }

    static class MazeJolt
    {
        // 晃一下界面。不能晃 Game.Frame：它靠自己的 translate 居中，晃完整个界面会停在右下角。
        public static void Shake(OpenWorld world, float strength, float seconds)
        {
            if (!world.Game.Settings.reduceFlash && world.Lines is WorldScreen screen) Fx.Shake(screen.Root, strength, seconds);
        }
    }

    // 一把小碎片，炸开、落地、淡掉，自己收拾：纸屑往下掉，光屑往上飘。
    sealed class MazeSparks : MonoBehaviour
    {
        struct Bit
        {
            public Vector3 At, Way, Axis;
            public float Size, Angle, Spin, Life;
            public Color Color;
            public bool Down;
        }

        Bit[] bits;
        Mesh mesh;
        Material look;
        Vector3[] points;
        Color[] colors;
        bool rising;
        float age, floor;

        public static void Pop(Transform parent, Vector3 at, Color[] palette, int count, float speed, bool rising)
        {
            var s = Parts.Node("Sparks", parent).gameObject.AddComponent<MazeSparks>();
            s.rising = rising;
            s.floor = Physics.Raycast(at + Vector3.up * 0.3f, Vector3.down, out var hit, 4f, 1 << OpenWorld.WorldLayer, QueryTriggerInteraction.Ignore) ? hit.point.y + 0.015f : at.y;
            s.bits = new Bit[count];
            for (var i = 0; i < count; i++)
            {
                var out_ = UnityEngine.Random.insideUnitCircle;
                s.bits[i] = new Bit
                {
                    At = at + new Vector3(out_.x, 0f, out_.y) * 0.14f,
                    Way = new Vector3(out_.x * 0.75f, UnityEngine.Random.Range(0.55f, 1.15f), out_.y * 0.75f) * speed,
                    Axis = UnityEngine.Random.onUnitSphere,
                    Size = UnityEngine.Random.Range(0.022f, 0.052f) * (rising ? 0.8f : 1f),
                    Angle = UnityEngine.Random.Range(0f, 360f),
                    Spin = UnityEngine.Random.Range(-620f, 620f),
                    Life = UnityEngine.Random.Range(0.9f, rising ? 1.7f : 2.4f),
                    Color = palette[i % palette.Length],
                };
            }
            s.Build(count);
        }

        void Build(int count)
        {
            points = new Vector3[count * 4];
            colors = new Color[count * 4];
            var tris = new int[count * 6];
            for (var i = 0; i < count; i++)
            {
                var (v, t) = (i * 4, i * 6);
                (tris[t], tris[t + 1], tris[t + 2], tris[t + 3], tris[t + 4], tris[t + 5]) = (v, v + 1, v + 2, v, v + 2, v + 3);
            }
            mesh = new Mesh { name = "Sparks" };
            mesh.MarkDynamic();
            mesh.vertices = points;
            mesh.triangles = tris;
            look = MazeShapes.Light(4f, Color.white);
            look.SetFloat("_Glow", rising ? Mathf.Max(0.3f, MazeShapes.Glow) : 0f);
            Parts.Shape("Bits", transform, mesh, look);
            Update();
        }

        void Update()
        {
            var dt = Mathf.Min(Time.unscaledDeltaTime, 0.05f);
            age += dt;
            var left = false;
            for (var i = 0; i < bits.Length; i++)
            {
                ref var b = ref bits[i];
                var fade = Mathf.Clamp01((b.Life - age) / 0.4f);
                left |= fade > 0f;
                if (!b.Down)
                {
                    b.Way *= Mathf.Exp(-(rising ? 2.6f : 2.1f) * dt);
                    b.Way.y += (rising ? 0.9f : -5.2f) * dt;
                    b.At += b.Way * dt;
                    b.Angle += b.Spin * dt;
                    if (!rising && b.At.y <= floor && b.Way.y < 0f)
                    {
                        b.At.y = floor;
                        b.Down = true;
                        b.Axis = Vector3.right;
                        b.Angle = 90f;
                    }
                }
                var turn = Quaternion.AngleAxis(b.Angle, b.Axis);
                var (x, y) = (turn * Vector3.right * b.Size, turn * Vector3.up * b.Size * (rising ? 1f : 0.62f));
                var c = b.Color;
                c.a *= fade;
                for (var k = 0; k < 4; k++)
                {
                    points[i * 4 + k] = b.At + (k is 0 or 3 ? -x : x) + (k < 2 ? -y : y);
                    colors[i * 4 + k] = c;
                }
            }
            mesh.vertices = points;
            mesh.colors = colors;
            mesh.RecalculateBounds();
            if (!left) Destroy(gameObject);
        }

        void OnDestroy()
        {
            Destroy(mesh);
            Destroy(look);
        }
    }

    // 借一下镜头。近处从现在的机位推过去，远处黑一下切过去；看完 Back 还给玩家，原来朝哪看还朝哪看。
    sealed class MazeShot
    {
        readonly OpenWorld world;
        readonly float yaw, pitch;
        bool cut;

        public MazeShot(OpenWorld world)
        {
            this.world = world;
            yaw = world.Lens.Yaw;
            pitch = world.Lens.Pitch;
        }

        // 围着 look 找一个没被挡住的机位：从 ahead 那一侧起，左右错开着试。最远的也不到 least 就算没有。
        public static bool Perch(Vector3 look, Vector3 ahead, float far, float up, float least, out Vector3 at, params float[] angles)
        {
            at = look;
            var best = least;
            ahead.y = 0f;
            foreach (var angle in angles)
            {
                var way = (Quaternion.Euler(0f, angle, 0f) * ahead.normalized * far + Vector3.up * up).normalized;
                var free = Physics.SphereCast(look, 0.22f, way, out var wall, far, 1 << OpenWorld.WorldLayer, QueryTriggerInteraction.Ignore) ? wall.distance : far;
                if (free <= best + 0.35f) continue;
                best = free;
                at = look + way * free;
            }
            return best > least;
        }

        public async Awaitable Push(Vector3 to, Vector3 look, float fov, float seconds)
        {
            var lens = world.Camera.transform;
            world.Lens.Held = true;
            var (from, turn, wide) = (lens.position, lens.rotation, world.Camera.fieldOfView);
            var end = Quaternion.LookRotation(look - to);
            await Anim.Tween(seconds, t =>
            {
                if (world.Gone) return;
                lens.SetPositionAndRotation(Vector3.Lerp(from, to, t), Quaternion.Slerp(turn, end, t));
                world.Camera.fieldOfView = Mathf.Lerp(wide, fov, t);
            }, Ease.InOutCubic, () => world.Gone);
        }

        public async Awaitable Cut(Vector3 to, Vector3 look, float fov)
        {
            await world.Fade(1f, 0.16f);
            if (world.Gone) return;
            cut = true;
            world.Lens.Held = true;
            world.Camera.transform.SetPositionAndRotation(to, Quaternion.LookRotation(look - to));
            world.Camera.fieldOfView = fov;
            await world.Fade(0f, 0.2f);
        }

        // 切过来以后镜头自己慢慢往前走一点，画面不死。
        public async Awaitable Drift(Vector3 by, float seconds)
        {
            var lens = world.Camera.transform;
            var from = lens.position;
            await Anim.Tween(seconds, t =>
            {
                if (!world.Gone && world.Lens.Held) lens.position = from + by * t;      // 镜头已经还给玩家了就别再拽
            }, Ease.Linear, () => world.Gone || !world.Lens.Held);
        }

        public async Awaitable Back()
        {
            if (world.Gone) return;
            if (!cut)
            {
                world.Lens.Held = false;
                return;
            }
            await world.Fade(1f, 0.16f);
            if (world.Gone) return;
            world.Lens.Held = false;
            world.Lens.Snap(world.Hero, yaw);
            world.Lens.Pitch = pitch;
            await world.Fade(0f, 0.2f);
        }
    }

    // ---------------------------------------------------------------- 宝箱

    // 箱子里的东西升起来排开、转着看清楚，再飞到人怀里。先 Load（模型要读盘），箱盖弹开时 Show。
    sealed class MazeHaul
    {
        const float Widest = 0.42f;

        readonly OpenWorld world;
        readonly MazeLoot.Haul haul;
        readonly List<(Transform Node, PropObject Model, string Id, int Count)> shown = new List<(Transform, PropObject, string, int)>();
        readonly Transform root;

        public MazeHaul(OpenWorld world, MazeLoot.Haul haul)
        {
            this.world = world;
            this.haul = haul;
            root = Parts.Node("Haul", world.Root);
        }

        public async Awaitable Load()
        {
            foreach (var (id, count) in haul.Items)
            {
                var node = Parts.Node(id, root);
                node.gameObject.SetActive(false);
                PropObject model = null;
                if (Catalog.Find(id) is PropDef def)
                {
                    var scale = Widest / Mathf.Max(0.05f, Mathf.Max(def.Size.x, Mathf.Max(def.Size.y, def.Size.z)));
                    model = await PropObject.MakeAsync(id, node, Vector3.down * (def.Size.y * scale * 0.5f), 0f, scale);
                    if (world.Gone) return;
                }
                else Debug.LogError($"宝箱里的「{id}」没有模型");
                shown.Add((node, model, id, count));
            }
        }

        // from 是箱口，across 是排开的方向。
        public async Awaitable Show(Vector3 from, Vector3 across, float rise, float hold)
        {
            var n = shown.Count;
            var turn = Mathf.Atan2(across.x, across.z) * Mathf.Rad2Deg - 90f;
            Vector3 Rest(int i) => from + Vector3.up * rise + across * ((i - (n - 1) * 0.5f) * 0.56f);
            foreach (var s in shown) s.Node.gameObject.SetActive(true);
            await Anim.Tween(0.42f + 0.09f * n + hold, t =>
            {
                if (world.Gone) return;
                var time = t * (0.42f + 0.09f * n + hold);
                for (var i = 0; i < n; i++)
                {
                    var k = Mathf.Clamp01((time - i * 0.09f) / 0.42f);
                    var node = shown[i].Node;
                    node.position = Vector3.LerpUnclamped(from, Rest(i), Ease.OutBack(k)) + Vector3.up * (0.02f * Mathf.Sin(time * 4f + i));
                    node.localScale = Vector3.one * Mathf.Clamp01(k * 1.6f);
                    node.rotation = Quaternion.Euler(0f, turn + 420f * (1f - Ease.OutCubic(k)) + 26f * Mathf.Sin(time * 1.6f + i), 0f);
                }
            }, Ease.Linear, () => world.Gone);
            if (world.Gone) return;

            // 一样一样收进来：右下角冒条跟着跳。
            var state = world.Game.State;
            for (var i = 0; i < n; i++)
            {
                var (node, model, id, count) = shown[i];
                var start = node.position;
                await Anim.Tween(0.2f, t =>
                {
                    if (world.Gone) return;
                    node.position = Vector3.Lerp(start, world.Hero.Position + Vector3.up * 1.05f, t);
                    node.localScale = Vector3.one * (1f - 0.85f * t);
                }, Ease.InCubic, () => world.Gone);
                if (world.Gone) return;
                model?.Dispose();
                node.gameObject.SetActive(false);
                state.AddItem(id, count);
                world.Game.Audio.Sfx("confirm", 0.55f);
                world.Report(new WorldEvent(Happen.Got, id, count));
            }
            if (haul.Tokens > 0)
            {
                state.tokens += haul.Tokens;
                world.Game.Audio.Sfx("coin", 0.7f);
            }
            UnityEngine.Object.Destroy(root.gameObject);
        }
    }

    // 三档：快递箱抖两下弹开，保险箱转两下慢慢开，服务器箱推近了开。开过的一直敞着，空的。
    sealed class MazeChest : Interactable, IDisposable
    {
        static readonly string[] models = { "chest_a", "chest_b", "chest_c" }, names = { "快递箱", "保险箱", "服务器箱" };

        readonly MazeRun run;
        readonly OpenWorld world;
        readonly Chest chest;
        readonly int tier, number;
        readonly string key;
        readonly PropObject box;
        readonly MazeGlow glow;
        readonly Transform lid;
        readonly Quaternion shut;
        readonly Vector3 hinge = Vector3.right;
        readonly float swing;
        bool opened;

        // number：这一档里的第几只。
        public MazeChest(MazeRun run, Chest chest, int number)
        {
            this.run = run;
            this.chest = chest;
            this.number = number;
            world = run.World;
            tier = Mathf.Clamp(chest.Tier, 1, 3);
            key = WorldSave.Key(run.Place, chest.Id);
            At = chest.Pos;
            Radius = 2f;
            Verb = "打开";
            Label = names[tier - 1];
            Priority = 1;
            box = PropObject.Make(models[tier - 1], world.Root, world.Root.InverseTransformPoint(chest.Pos), chest.Yaw, 1f, true);
            opened = world.Save.chests.Contains(key);
            if (box == null) return;
            var color = MazeTheme.Tier(tier, run.Bright);
            glow = new MazeGlow(world.Root, chest.Pos, color, tier == 3 ? 0.75f : 0.6f, tier switch { 1 => 1.7f, 2 => 2.6f, _ => 4.2f }) { On = !opened };
            if (!box.Parts.TryGetValue("A_lid", out lid))
            {
                Debug.LogError($"宝箱模型 {box.Def.Id} 没有盖子 A_lid");
                return;
            }
            shut = Quaternion.Inverse(box.Root.rotation) * lid.rotation;
            var (centre, size) = Shell(box.Root, lid);
            var arm = centre - box.Root.InverseTransformPoint(lid.position);
            // 立着、转轴在侧边的是一扇门，往外开；躺着的是盖子，往后掀。
            if (size.y > size.z * 1.6f && Mathf.Abs(arm.x) > size.x * 0.25f)
            {
                hinge = Vector3.up;
                swing = arm.x > 0f ? -118f : 118f;
            }
            else swing = arm.z >= 0f ? -112f : 112f;
            if (opened) Lift(1f);
        }

        public override bool Available => !opened && box != null;
        public override Vector3 Prompt => At + Vector3.up * 0.95f;

        void Lift(float k)
        {
            if (lid != null) lid.rotation = box.Root.rotation * Quaternion.AngleAxis(swing * k, hinge) * shut;
        }

        // 一个部件在 root 坐标里的中心和大小。
        static (Vector3 Centre, Vector3 Size) Shell(Transform root, Transform part)
        {
            var (low, high) = (Vector3.positiveInfinity, Vector3.negativeInfinity);
            foreach (var f in part.GetComponentsInChildren<MeshFilter>(true))
            {
                if (f.sharedMesh == null) continue;
                var to = root.worldToLocalMatrix * f.transform.localToWorldMatrix;
                var b = f.sharedMesh.bounds;
                for (var i = 0; i < 8; i++)
                {
                    var p = to.MultiplyPoint3x4(b.center + Vector3.Scale(b.extents, new Vector3((i & 1) * 2 - 1, (i & 2) - 1, (i & 4) / 2 - 1)));
                    (low, high) = (Vector3.Min(low, p), Vector3.Max(high, p));
                }
            }
            return ((low + high) * 0.5f, high - low);
        }

        public void Step(float dt, Vector3 eye) => glow?.Step(dt, eye);

        public override async Awaitable Use(IWorld to)
        {
            var hero = world.Hero;
            var audio = world.Game.Audio;
            var front = box.Root.forward;
            var stand = At + front * (box.Def.Size.z * 0.5f + 0.62f);
            var haul = new MazeHaul(world, MazeLoot.Of(run.Place, tier, number));
            var ready = haul.Load();
            if (WorldPlayer.Fits(stand)) await hero.WalkTo(stand, chest.Yaw + 180f, 0.9f);
            else hero.Face(At);
            if (world.Gone) return;
            opened = true;
            WorldSave.Mark(world.Save.chests, key);

            // 人背对着镜头，箱子正好被挡住：转到侧面看。
            var mouth = At + Vector3.up * (box.Def.Size.y * 0.8f);
            var shot = new MazeShot(world);
            var look = At + Vector3.up * (tier == 3 ? 0.85f : 0.75f) + front * 0.25f;
            var side = MazeShot.Perch(look, front, tier == 3 ? 2.7f : 3.1f, tier == 3 ? 0.35f : 0.75f, 1.5f, out var at, 72f, -72f, 48f, -48f, 100f, -100f);
            if (side) shot.Push(at, look, tier == 3 ? 40f : 44f, tier == 3 ? 0.7f : 0.45f).Forget();
            hero.Figure.Play("pickup");
            await ready;
            if (world.Gone) return;

            var light = MazeTheme.Tier(tier, true);
            var spill = Color.Lerp(light, Color.white, 0.4f);        // 照到墙上的掺点白，纯色的灯会把青色的墙照成荧光绿
            Lamp lamp = null;
            if (tier == 1)
            {
                await Anim.Wait(0.18f);
                for (var i = 0; i < 2 && !world.Gone; i++)
                {
                    audio.Sfx("chalk", 0.5f);
                    await Shake(0.2f, 4.5f);
                }
                if (world.Gone) return;
                audio.Sfx("slap", 0.8f);
                MazeSparks.Pop(world.Root, mouth, new[] { Palette.Hex("#D9B27A"), Palette.Hex("#F4EFE2"), Palette.Hex("#C99A5B"), light }, 34, 3.6f, false);
                glow.Burst(0.45f);
                Open(0.3f, Ease.OutBack).Forget();
            }
            else if (tier == 2)
            {
                await Anim.Wait(0.24f);
                for (var i = 0; i < 2 && !world.Gone; i++)
                {
                    audio.Sfx("key", 0.8f);
                    await Shake(0.16f, 1.6f);
                    await Anim.Wait(0.14f);
                }
                if (world.Gone) return;
                audio.Sfx("rise", 0.55f);
                lamp = world.Sky.Lamps.Add(mouth + front * 0.3f + Vector3.up * 0.4f, spill * 0.6f, 4.5f);
                MazeSparks.Pop(world.Root, mouth, new[] { light, Color.white }, 26, 2f, true);
                glow.Burst(0.8f);
                await Open(0.55f, Ease.InOutCubic);
            }
            else
            {
                lamp = world.Sky.Lamps.Add(mouth + front * 0.3f + Vector3.up * 0.4f, spill * 0.12f, 6.5f);
                await Anim.Wait(0.5f);
                for (var i = 1; i <= 3 && !world.Gone; i++)
                {
                    audio.Sfx("cursor", 0.6f + 0.15f * i);
                    glow.Burst(0.18f * i);
                    lamp.Color = spill * (0.14f * i);
                    await Shake(0.12f, 0.7f);
                    await Anim.Wait(0.13f);
                }
                if (world.Gone) return;
                audio.Sfx("levelup", 0.85f);
                lamp.Color = spill * 0.85f;
                MazeSparks.Pop(world.Root, mouth, new[] { light, Color.white, Palette.Hex("#FFE9B0") }, 60, 3.2f, true);
                if (!world.Game.Settings.reduceFlash) Fx.Flash(world.Game.Frame, light.WithAlpha(0.5f), 0.3f);
                glow.Burst(1.25f);
                await Open(0.75f, Ease.OutCubic);
            }
            if (world.Gone) return;
            glow.On = false;
            hero.Figure.Face(tier == 1 ? null : "smile");
            await haul.Show(mouth, box.Root.right, tier == 3 ? 0.75f : 0.62f, tier switch { 1 => 0.55f, 2 => 0.75f, _ => 1.1f });
            if (world.Gone) return;
            await shot.Back();
            if (world.Gone) return;
            hero.Figure.Face(null);
            Dim(lamp).Forget();
            run.Stir(1f);
            world.Report(new WorldEvent(Happen.Open, run.Place + ":" + chest.Id));
        }

        Awaitable Open(float seconds, Func<float, float> ease) => Anim.Tween(seconds, t => { if (!world.Gone) Lift(t); }, ease, () => world.Gone);

        async Awaitable Shake(float seconds, float degrees)
        {
            var rest = Quaternion.Euler(0f, chest.Yaw, 0f);
            await Anim.Tween(seconds, t =>
            {
                if (world.Gone) return;
                box.Root.localRotation = rest * Quaternion.Euler(0f, 0f, degrees * Mathf.Sin(t * Mathf.PI * 3f) * (1f - t));
            }, Ease.Linear, () => world.Gone);
        }

        async Awaitable Dim(Lamp lamp)
        {
            if (lamp == null) return;
            var from = lamp.Color;
            await Anim.Tween(1.4f, t => lamp.Color = from * (1f - t), Ease.Linear, () => world.Gone);
            if (!world.Gone) world.Sky.Lamps.Remove(lamp);
        }

        public void Dispose()
        {
            glow?.Dispose();
            box?.Dispose();
        }
    }

    // ---------------------------------------------------------------- 字条

    // 浮着的一张便签。读过还在，只是不再发光。
    sealed class MazeNote : Interactable, IDisposable
    {
        readonly MazeRun run;
        readonly OpenWorld world;
        readonly Note note;
        readonly int number;
        readonly string key;
        readonly PropObject slip;
        readonly Transform node;
        readonly MazeGlow glow;
        readonly bool flat;
        readonly Vector3 rest;

        public MazeNote(MazeRun run, Note note, int number)
        {
            this.run = run;
            this.note = note;
            this.number = number;
            world = run.World;
            key = WorldSave.Key(run.Place, note.Id);
            // 写在地上的点往上浮到胸口高；本来就在桌上、墙上的就在原处。
            var low = Physics.Raycast(note.Pos + Vector3.up * 0.15f, Vector3.down, out var floor, 0.6f, 1 << OpenWorld.WorldLayer, QueryTriggerInteraction.Ignore);
            At = low ? floor.point : note.Pos;
            rest = low ? floor.point + Vector3.up * 1.28f : note.Pos + Vector3.up * 0.12f;
            Radius = 2f;
            Verb = "阅读";
            Label = "字条";
            node = Parts.Node("Note", world.Root);
            node.position = rest;
            const float scale = 1.35f;
            slip = PropObject.Make("sticky_note", node, Vector3.zero, 0f, scale);
            if (slip != null)
            {
                // 模型是平放的：立起来，中心对准转轴。
                flat = slip.Def.Size.y < slip.Def.Size.z * 0.5f;
                var middle = Vector3.up * (slip.Def.Size.y * scale * 0.5f);
                var up = flat ? Quaternion.Euler(-90f, 0f, 0f) : Quaternion.identity;
                slip.Root.SetLocalPositionAndRotation(up * -middle, up);
            }
            glow = new MazeGlow(world.Root, low ? At : rest + Vector3.down * 0.6f, run.Theme.Light, 0.34f, 1.7f) { On = !world.Save.notes.Contains(key) };
        }

        public override Vector3 Prompt => rest + Vector3.up * 0.3f;

        public void Step(float dt, Vector3 eye)
        {
            glow.Step(dt, eye);
            var way = eye - rest;
            if (way.sqrMagnitude > 45f * 45f) return;
            var t = Time.unscaledTime + number * 1.3f;
            way.y = 0f;
            node.SetPositionAndRotation(rest + Vector3.up * (0.05f * Mathf.Sin(t * 1.6f)),
                Quaternion.LookRotation(way.sqrMagnitude > 0.01f ? way : Vector3.forward) * Quaternion.Euler(0f, 24f * Mathf.Sin(t * 0.7f), 5f * Mathf.Sin(t * 1.1f)));
        }

        public override async Awaitable Use(IWorld to)
        {
            world.Hero.Face(At);
            world.Hero.Figure.Play("pickup");
            await Anim.Wait(Motions.Hit("pickup"));
            if (world.Gone) return;
            world.Game.Audio.Sfx("chalk", 0.6f);
            WorldSave.Mark(world.Save.notes, key);
            glow.On = false;
            glow.Burst(0.4f);
            var page = new MazePaper(world.Game, run.Place, note.Text, number, run.NoteCount);
            page.Open();
            while (!world.Gone && page.IsOpen) await Awaitable.NextFrameAsync();
            if (!world.Gone) world.Report(new WorldEvent(Happen.Read, run.Place + ":" + note.Id));
        }

        public void Dispose()
        {
            glow.Dispose();
            slip?.Dispose();
            if (node != null) UnityEngine.Object.Destroy(node.gameObject);
        }
    }

    // ---------------------------------------------------------------- 机关

    static class MazePrompt
    {
        // 提示往人这边挪一点：不然会隔着机器自己的外壳，算成够不着。
        public static Vector3 Near(OpenWorld world, Vector3 at, float by, float up)
        {
            var hero = world.Hero.Position;
            return Vector3.MoveTowards(at, new Vector3(hero.x, at.y, hero.z), by) + Vector3.up * up;
        }
    }

    // 一处机关：拉杆或终端。人站到跟前、转过去，动手，然后交给 MazeRun 去开该开的。
    abstract class MazeDevice : Interactable, IDisposable
    {
        protected readonly MazeRun Run;
        protected readonly OpenWorld World;
        protected readonly Vector3 Stand, Body;                   // 人站哪、机器在哪
        public readonly Switch Def;
        readonly MazeGlow glow;

        protected MazeDevice(MazeRun run, Switch def)
        {
            Run = run;
            World = run.World;
            Def = def;
            var ahead = Quaternion.Euler(0f, def.Yaw, 0f) * Vector3.forward;
            // 布局没写 model 的，pos 可能是人站的地方，也可能是机器本身：站得下人的就是人站的地方。
            if (def.Model is Vector3 machine) (Stand, Body) = (def.Pos, machine);
            else if (WorldPlayer.Fits(def.Pos)) (Stand, Body) = (def.Pos, def.Pos + ahead * 0.95f);
            else (Stand, Body) = (def.Pos + ahead * 0.95f, def.Pos);
            if (World.Assets.Mover("A_" + def.Id) is MovingPart handle) Body = new Vector3(handle.T.position.x, def.Pos.y, handle.T.position.z);
            At = Vector3.Lerp(Stand, Body, 0.5f);
            Radius = 2.2f;
            Priority = 1;
            glow = new MazeGlow(World.Root, Body, run.Theme.Light, 0.42f, 2f);
        }

        // 还能扳：没扳过，或者是能来回扳的。
        public override bool Available => !Run.Moving && (!Run.IsOn(Def.Id) || Run.TwoWay(Def));
        public override Vector3 Prompt => MazePrompt.Near(World, Body, 0.45f, 1.35f);

        public virtual void Step(float dt, Vector3 eye)
        {
            glow.On = !Run.IsOn(Def.Id) || Run.TwoWay(Def);
            glow.Step(dt, eye);
        }

        protected async Awaitable Approach()
        {
            var way = Body - Stand;
            await World.Hero.WalkTo(Stand, Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg, 1f);
        }

        protected void Flare() => glow.Burst(0.7f);

        public virtual void Dispose() => glow.Dispose();
    }

    sealed class MazeLever : MazeDevice
    {
        public MazeLever(MazeRun run, Switch def) : base(run, def) => (Verb, Label) = run.Theme.Lever;

        public override async Awaitable Use(IWorld to)
        {
            await Approach();
            if (World.Gone) return;
            World.Hero.Figure.Play("press");
            await Anim.Wait(Motions.Hit("press"));
            if (World.Gone) return;
            World.Game.Audio.Sfx("key", 0.9f);
            Flare();
            await Run.Flip(Def);
        }
    }

    // 三座迷宫三种终端：取号机、目录柜、还原终端（MazePages）。做成了才算扳过。
    sealed class MazeTerminal : MazeDevice
    {
        public MazeTerminal(MazeRun run, Switch def) : base(run, def) => (Verb, Label) = run.Theme.Terminal;

        public override async Awaitable Use(IWorld to)
        {
            await Approach();
            if (World.Gone) return;
            World.Hero.Figure.Play("press");
            await Anim.Wait(Motions.Hit("press"));
            if (World.Gone) return;
            World.Game.Audio.Sfx("cursor", 0.8f);
            MazePage page = Run.Place switch
            {
                "maze_cloud" => new MazeTicket(World.Game),
                "maze_library" => new MazeCatalog(World.Game, Def, Run.CluesOf(Def)),
                _ => new MazeRestore(World.Game, Def.Id),
            };
            page.Open();
            while (!World.Gone && page.IsOpen) await Awaitable.NextFrameAsync();
            if (World.Gone || !page.Solved) return;
            Flare();
            await Run.Flip(Def);
        }
    }

    // 压板：踩上去就沉下去，响一声。不用按键，MazeRun 每帧问它有没有人。
    sealed class MazePlate : IDisposable
    {
        const float Reach = 0.95f;

        public readonly Switch Def;
        readonly MazeRun run;
        readonly MazeGlow glow;
        readonly MeshRenderer pad;
        readonly Material padLook;
        bool held;

        public MazePlate(MazeRun run, Switch def)
        {
            this.run = run;
            Def = def;
            glow = new MazeGlow(run.World.Root, def.Pos + Vector3.up * 0.16f, run.Theme.Light, 0.8f, 1.1f);
            padLook = MazeShapes.Light(1f, run.Theme.Light);
            padLook.SetFloat("_Level", 0.92f);
            pad = Parts.Shape("Pad", run.World.Root, MazeShapes.Disc, padLook);
            pad.transform.position = def.Pos + Vector3.up * 0.2f;
            pad.transform.localScale = new Vector3(1.7f, 1f, 1.7f);
        }

        // 这一帧刚踩上去是 true；站着不动不会再报。
        public bool Step(float dt, Vector3 eye, bool live)
        {
            var on = run.IsOn(Def.Id);
            var open = !on || run.TwoWay(Def);
            glow.On = open;
            glow.Step(dt, eye);
            pad.enabled = (Def.Pos - eye).sqrMagnitude < 50f * 50f;
            padLook.SetFloat("_Glow", MazeShapes.Glow);
            padLook.SetColor("_Color", run.Theme.Light.WithAlpha(open ? 0.95f : 0.35f));
            var hero = run.World.Hero;
            var way = hero.Position - Def.Pos;
            var near = Mathf.Abs(way.y) < 0.7f && way.x * way.x + way.z * way.z < Reach * Reach;
            if (!near) held = false;
            if (!live || !near || held || !open || !hero.Grounded) return false;
            held = true;
            glow.Burst(0.9f);
            return true;
        }

        public void Dispose()
        {
            glow.Dispose();
            if (pad != null) UnityEngine.Object.Destroy(pad.gameObject);
            UnityEngine.Object.Destroy(padLook);
        }
    }

    // 关着的闸门：看一眼，知道该去找什么。开了就没有了。
    sealed class MazeGate : Interactable
    {
        readonly OpenWorld world;
        readonly MovingPart part;
        readonly string text;

        public MazeGate(OpenWorld world, MovingPart part, Vector3 at, string text)
        {
            this.world = world;
            this.part = part;
            this.text = text;
            At = at;
            Radius = 2.4f;
            Label = "";
            Priority = -1;
        }

        public override bool Available => part.Open < 0.05f;
        public override Vector3 Prompt => MazePrompt.Near(world, At, 0.7f, 1.4f);

        public override async Awaitable Use(IWorld to) => await world.Look(At + Vector3.up * 1.4f, text);
    }

    // 从终端铺到闸门的一条光，沿着路网贴着地走。
    sealed class MazeTrail : IDisposable
    {
        const float Half = 0.26f, Pace = 16f;

        readonly MeshRenderer draw;
        readonly Material look;
        readonly Mesh mesh;
        readonly float length;
        float lit;

        // now：不用一段段亮过去，直接全亮（读档进来）。
        public MazeTrail(Transform parent, IList<Vector3> way, Color color, bool now)
        {
            var points = new List<Vector3>();
            var uv = new List<Vector2>();
            var colors = new List<Color>();
            var tris = new List<int>();
            for (var i = 1; i < way.Count; i++)
            {
                var part = way[i] - way[i - 1];
                part.y = 0f;
                var far = part.magnitude;
                if (far < 0.05f) continue;
                var dir = part / far;
                var side = new Vector3(dir.z, 0f, -dir.x) * Half;
                var steps = Mathf.Max(1, Mathf.CeilToInt(far));
                for (var k = 0; k <= steps; k++)
                {
                    var p = Vector3.Lerp(way[i - 1], way[i], k / (float)steps);
                    if (Physics.Raycast(p + Vector3.up * 1.4f, Vector3.down, out var floor, 3f, 1 << OpenWorld.WorldLayer, QueryTriggerInteraction.Ignore)) p.y = floor.point.y;
                    p.y += 0.055f;
                    points.Add(p - side);
                    points.Add(p + side);
                    uv.Add(new Vector2(0f, length + far * k / steps));
                    uv.Add(new Vector2(1f, length + far * k / steps));
                    colors.Add(Color.white);
                    colors.Add(Color.white);
                    if (k == 0) continue;
                    var v = points.Count - 4;
                    tris.AddRange(new[] { v, v + 2, v + 3, v, v + 3, v + 1 });
                }
                length += far;
            }
            mesh = new Mesh { name = "Trail" };
            mesh.SetVertices(points);
            mesh.SetUVs(0, uv);
            mesh.SetColors(colors);
            mesh.SetTriangles(tris, 0);
            mesh.RecalculateNormals();
            mesh.RecalculateBounds();
            look = MazeShapes.Light(3f, color.WithAlpha(0.85f));
            draw = Parts.Shape("Trail", parent, mesh, look);
            lit = now ? length + 1f : 0f;
        }

        public void Step(float dt)
        {
            lit = Mathf.Min(length + 1f, lit + Pace * dt);
            look.SetFloat("_Level", lit);
            look.SetFloat("_Clock", Mathf.Repeat(Time.unscaledTime, 1000f));
            look.SetFloat("_Glow", MazeShapes.Glow);
        }

        public void Dispose()
        {
            if (draw != null) UnityEngine.Object.Destroy(draw.gameObject);
            UnityEngine.Object.Destroy(mesh);
            UnityEngine.Object.Destroy(look);
        }
    }

    // ---------------------------------------------------------------- 信标、出口、没有把手的门

    // 走近了自己亮，回满；连上能存档、去别的亮着的信标、离开。战败、维护归零、断线重连都回最近的这一座。
    sealed class MazeBeacon : Interactable, IDisposable
    {
        const float Wakes = 2.6f;

        public readonly string Id;
        readonly MazeRun run;
        readonly OpenWorld world;
        readonly MazeGlow glow;
        readonly Lamp lamp;
        bool lit;

        public MazeBeacon(MazeRun run, string id, Vector3 pos)
        {
            this.run = run;
            Id = id;
            world = run.World;
            At = pos;
            Radius = 2.5f;
            Verb = "连接";
            Label = "信标";
            Priority = 1;
            lit = world.Save.Lit(run.Place, id);
            glow = new MazeGlow(world.Root, pos, MazeTheme.Tier(1, run.Bright), 1.15f, 5.5f) { On = lit };
            lamp = world.Sky.Lamps.Add(pos + Vector3.up * 2.4f, Color.black, 9f);
            if (lit) lamp.Color = Spill;
        }

        static Color Shine => Palette.Hex("#5BE39A");
        static Color Spill => Color.Lerp(Shine, Color.white, 0.25f) * 0.26f;     // 照在墙上的：信标多半挨着墙，浓了整面墙发绿
        public override Vector3 Prompt => MazePrompt.Near(world, At, 0.6f, 1.5f);

        public void Step(float dt, Vector3 eye, bool live)
        {
            glow.Step(dt, eye);
            if (lit || !live) return;
            var way = world.Hero.Position - At;
            if (Mathf.Abs(way.y) < 1.6f && way.x * way.x + way.z * way.z < Wakes * Wakes) Wake();
        }

        void Wake()
        {
            lit = glow.On = true;
            glow.Burst(1f);
            lamp.Color = Spill;
            MazeSparks.Pop(world.Root, At + Vector3.up * 1.4f, new[] { Shine, Color.white }, 34, 2.2f, true);
            world.Save.Light(run.Place, Id);
            WifiBeacon.Heal(world.Game.State);
            world.Game.Audio.Sfx("rise", 0.7f);
            world.Game.Notice("信标已点亮：HP 和 SP 回满，可以在这里存档");
            world.Report(new WorldEvent(Happen.Open, run.Place + ":" + Id));
        }

        public override async Awaitable Use(IWorld to)
        {
            world.Hero.Face(At);
            if (!lit) Wake();
            else
            {
                world.Save.Light(run.Place, Id);
                WifiBeacon.Heal(world.Game.State);
                glow.Burst(0.6f);
                world.Game.Audio.Sfx("confirm", 0.7f);
            }
            while (!world.Gone)
            {
                var others = run.Beacons.FindAll(b => b != this && b.lit);
                var choices = new List<string> { "存档" };
                if (others.Count > 0) choices.Add("去别的信标");
                choices.Add("离开潜空间");
                choices.Add("算了");
                var pick = await world.Ask(At + Vector3.up * 1.4f, choices.ToArray());
                if (world.Gone || pick < 0 || pick == choices.Count - 1) return;
                if (pick == 0)
                {
                    world.Game.SaveLoad.OpenSave();
                    while (!world.Gone && world.Game.ModalOpen) await Awaitable.NextFrameAsync();
                    return;
                }
                if (choices[pick] == "离开潜空间")
                {
                    await run.Leave();
                    return;
                }
                var names = others.ConvertAll(b => run.NameOf(b));
                names.Add("返回");
                pick = await world.Ask(At + Vector3.up * 1.4f, names.ToArray());
                if (world.Gone) return;
                if (pick < 0 || pick >= others.Count) continue;
                await run.Travel(others[pick]);
                return;
            }
        }

        public void Dispose()
        {
            glow.Dispose();
            if (world.Sky != null) world.Sky.Lamps.Remove(lamp);
        }
    }

    sealed class MazeExit : Interactable
    {
        readonly MazeRun run;

        public MazeExit(MazeRun run, Door door)
        {
            this.run = run;
            At = door.Pos;
            Radius = Mathf.Max(1.7f, door.Width * 0.5f + 1f);
            Verb = "离开";
            Label = run.World.Place.Name;
        }

        public override Vector3 Prompt => At + Vector3.up * 1.35f;

        public override async Awaitable Use(IWorld to)
        {
            var w = run.World;
            var pick = await w.Ask(At + Vector3.up * 1.3f, "回到现实", "再待一会");
            if (!w.Gone && pick == 0) await run.Leave();
        }
    }

    // 头目厅后面那扇没有把手的门，留给主线：头目倒下后门缝里透出光来，能看，打不开。任务要用它时先放任务的对话。
    // 布局里只有门前站人的点（sealed_door，面朝门），门立在它前面。
    sealed class MazeDoor : Interactable, IDisposable
    {
        const float Before = 0.93f;             // 人站在门前多远

        readonly MazeRun run;
        readonly Spot spot;
        readonly MazeGlow glow;
        readonly PropObject door;
        readonly Transform shine;
        Lamp lamp;
        bool looked;

        public MazeDoor(MazeRun run, Spot spot)
        {
            this.run = run;
            this.spot = spot;
            At = spot.Pos;
            Radius = 2.6f;
            Label = spot.Name;
            Priority = 1;
            glow = new MazeGlow(run.World.Root, spot.Pos, run.Bright ? Color.white : run.Theme.Light, 0.9f, 3.4f);
            var root = run.World.Root;
            door = PropObject.Make("white_door", root, root.InverseTransformPoint(spot.Pos + Quaternion.Euler(0f, spot.Yaw, 0f) * Vector3.forward * Before), spot.Yaw + 180f, 1f, true);
            if (door == null) return;
            if (door.Parts.TryGetValue("A_light", out shine)) shine.gameObject.SetActive(run.BossDown);
            else Debug.LogError("白门的模型 white_door 没有门缝里的光 A_light");
        }

        public override bool Available => run.BossDown;
        public override Vector3 Prompt => At + Vector3.up * 1.5f;

        public void Step(float dt, Vector3 eye)
        {
            glow.On = run.BossDown;
            glow.Step(dt, eye);
            if (!run.BossDown || lamp != null) return;
            if (shine != null) shine.gameObject.SetActive(true);
            lamp = run.World.Sky.Lamps.Add(At + Vector3.up * 1.8f, Color.white, 8f);
        }

        public override async Awaitable Use(IWorld to)
        {
            var w = run.World;
            var name = OpenWorld.NameOf(spot);
            var node = w.NodeFor?.Invoke(name);
            if (node != null)
            {
                await w.Talk(node, this);
                if (!w.Gone) w.Report(new WorldEvent(Happen.Read, name));
                return;
            }
            if (!looked) await w.Look(At + Vector3.up * 1.5f, run.Theme.Door);
            if (w.Gone) return;
            if (!looked) w.Report(new WorldEvent(Happen.Read, name));
            looked = true;
            var pick = await w.Ask(At + Vector3.up * 1.5f, "回到现实", "再待一会");
            if (!w.Gone && pick == 0) await run.Leave();
        }

        public void Dispose()
        {
            glow.Dispose();
            door?.Dispose();
            if (lamp != null && run.World.Sky != null) run.World.Sky.Lamps.Remove(lamp);
        }
    }
}

// ---------------------------------------------------------------- 弹出来的几页：字条、取号机、目录柜、还原终端

namespace SystemPrompt.UI
{
    using SystemPrompt.World;
    using UnityEngine.UIElements;

    // 小窗，后面的迷宫还看得见。终端办成了 Solved 才是 true。
    abstract class MazePage : Modal
    {
        public bool Solved { get; protected set; }
        public override bool CoversScreen => false;
        public override bool OwnStick => true;

        protected MazePage(GameRoot game) : base(game, "sp-mazepage", false) { }

        protected static VisualElement Block(VisualElement parent, float width, float height, FlexDirection flow = FlexDirection.Column)
        {
            var e = Ui.El(null, parent);
            if (width > 0f) e.style.width = width;
            if (height > 0f) e.style.height = height;
            e.style.flexDirection = flow;
            e.style.flexShrink = 0f;
            return e;
        }

        protected static Label Line(VisualElement parent, string text, float size, Color color, FontKind font = FontKind.Regular)
        {
            var l = Ui.Text(text, null, parent, font);
            l.style.fontSize = size;
            l.style.color = color;
            l.style.marginLeft = l.style.marginRight = l.style.marginTop = l.style.marginBottom = 0f;
            l.style.paddingLeft = l.style.paddingRight = l.style.paddingTop = l.style.paddingBottom = 0f;
            l.pickingMode = PickingMode.Ignore;
            return l;
        }

        protected static void Pad(VisualElement e, float x, float y)
        {
            e.style.paddingLeft = e.style.paddingRight = x;
            e.style.paddingTop = e.style.paddingBottom = y;
        }

        // 一串粗细不一的竖条，条形码用；同一个 seed 画出来一样。
        protected static VisualElement Bars(VisualElement parent, float width, float height, Color color, int seed)
        {
            var e = Block(parent, width, height);
            e.pickingMode = PickingMode.Ignore;
            e.generateVisualContent += mgc =>
            {
                var r = new System.Random(seed);
                var p = mgc.painter2D;
                p.fillColor = color;
                for (var x = 0f; x < width - 6f;)
                {
                    var w = 2f + r.Next(3) * 2f;
                    p.BeginPath();
                    p.MoveTo(new Vector2(x, 0f));
                    p.LineTo(new Vector2(x + w, 0f));
                    p.LineTo(new Vector2(x + w, height));
                    p.LineTo(new Vector2(x, height));
                    p.ClosePath();
                    p.Fill();
                    x += w + 2f + r.Next(3) * 2f;
                }
            };
            return e;
        }

        // 盖上去的章。
        protected static VisualElement Stamp(VisualElement parent, string top, string text, Color ink, float size)
        {
            var e = Ui.El(null, parent);
            e.pickingMode = PickingMode.Ignore;
            e.style.position = Position.Absolute;
            Pad(e, 18f, 8f);
            e.style.alignItems = Align.Center;
            Shape.Backdrop(e, Shape.Crooked(5), Color.clear).Stroke(ink, 5);
            if (top != null) Line(e, top, size * 0.4f, ink, FontKind.Bold);
            Line(e, text, size, ink, FontKind.Black);
            return e;
        }

        protected async Awaitable Slam(VisualElement stamp, float angle)
        {
            Game.Audio.Sfx("slam", 0.7f);
            Ui.Turn(stamp, angle);
            await Anim.Tween(0.2f, t =>
            {
                Ui.Zoom(stamp, Mathf.LerpUnclamped(2.2f, 1f, t));
                Ui.Opacity(stamp, Mathf.Clamp01(t * 2f));
            }, Ease.OutBack);
        }

        protected void Refuse(VisualElement e)
        {
            Game.Audio.Sfx("crack", 0.6f);
            Anim.Tween(0.28f, t => Ui.Offset(e, Mathf.Sin(t * Mathf.PI * 5f) * 14f * (1f - t), 0f), Ease.Linear).Forget();
        }
    }

    // 一张字条，三座迷宫三种纸：客服工单，目录卡，回收站里的旧文件。
    sealed class MazePaper : MazePage
    {
        public MazePaper(GameRoot game, string place, string text, int number, int count) : base(game)
        {
            var sheet = Block(Root, 0f, 0f);
            sheet.style.alignItems = Align.Center;
            var paper = place switch
            {
                "maze_cloud" => Order(sheet, text, number),
                "maze_library" => Card(sheet, text, number),
                _ => File(sheet, text, number),
            };
            Ui.Turn(paper, number % 2 == 0 ? -1.4f : 1.1f);
            var foot = Line(sheet, $"字条 {number + 1} / {count}", 24f, Palette.Paper, FontKind.MonoBold);
            foot.style.marginTop = 34f;
            WorldUi.Hints(Root, "Enter 收起", "A 收起");
        }

        public override void HandleInput()
        {
            if (GameInput.Consume(Btn.Confirm) || GameInput.Consume(Btn.Cancel)) Close();
        }

        static VisualElement Order(VisualElement parent, string text, int number)
        {
            var (ink, main) = (Palette.Hex("#221B46"), Palette.Hex("#5B41CF"));
            var e = Block(parent, 860f, 0f);
            e.style.minHeight = 420f;
            Shape.Backdrop(e, Shape.Box(), Palette.Hex("#FCFBFF")).Shadow(new Vector2(14, 16), Palette.Ink.WithAlpha(0.55f));
            var head = Block(e, 0f, 74f, FlexDirection.Row);
            Ui.Bg(head, main);
            Pad(head, 34f, 0f);
            head.style.alignItems = Align.Center;
            head.style.justifyContent = Justify.SpaceBetween;
            Line(head, "云端回廊　客户服务中心", 28f, Color.white, FontKind.Black);
            Line(head, $"No. {number + 1:0000}", 26f, Palette.Hex("#E3C77A"), FontKind.MonoBold);
            var body = Block(e, 0f, 0f);
            Pad(body, 44f, 40f);
            body.style.flexGrow = 1f;
            var words = Line(body, Ui.GluePunctuation(text), 34f, ink);
            words.style.whiteSpace = WhiteSpace.Normal;
            var foot = Block(e, 0f, 84f, FlexDirection.Row);
            Pad(foot, 44f, 0f);
            foot.style.alignItems = Align.Center;
            foot.style.justifyContent = Justify.SpaceBetween;
            foot.style.borderTopWidth = 2f;
            foot.style.borderTopColor = main.WithAlpha(0.35f);
            Bars(foot, 300f, 44f, ink, 40 + number);
            Line(foot, "请妥善保管，遗失不补", 20f, ink.WithAlpha(0.6f), FontKind.Bold);
            return e;
        }

        static VisualElement Card(VisualElement parent, string text, int number)
        {
            const float rule = 54f, top = 92f;
            var ink = Palette.Hex("#3B2A1C");
            var e = Block(parent, 820f, 0f);
            e.style.minHeight = 460f;
            Shape.Backdrop(e, Shape.Box(), Palette.Hex("#F6ECD4")).Shadow(new Vector2(14, 16), Palette.Ink.WithAlpha(0.55f));
            var lines = Ui.El(null, e);
            Ui.Fill(lines);
            lines.pickingMode = PickingMode.Ignore;
            lines.generateVisualContent += mgc =>
            {
                var r = mgc.visualElement.contentRect;
                var p = mgc.painter2D;
                void Rule(Vector2 a, Vector2 b, Color c, float w)
                {
                    p.strokeColor = c;
                    p.lineWidth = w;
                    p.BeginPath();
                    p.MoveTo(a);
                    p.LineTo(b);
                    p.Stroke();
                }
                for (var y = top + rule; y < r.height - 40f; y += rule) Rule(new Vector2(0f, y), new Vector2(r.width, y), Palette.Hex("#7FA6C9").WithAlpha(0.55f), 2f);
                Rule(new Vector2(0f, top), new Vector2(r.width, top), Palette.Hex("#C8513F").WithAlpha(0.8f), 3f);
                Rule(new Vector2(118f, 0f), new Vector2(118f, r.height), Palette.Hex("#C8513F").WithAlpha(0.45f), 2f);
                p.fillColor = Palette.Ink.WithAlpha(0.7f);
                p.BeginPath();
                p.Arc(new Vector2(r.width * 0.5f, r.height - 30f), 13f, Angle.Degrees(0f), Angle.Degrees(360f));
                p.Fill();
            };
            var head = Block(e, 0f, top, FlexDirection.Row);
            head.style.paddingLeft = 142f;
            head.style.paddingRight = 40f;
            head.style.alignItems = Align.Center;
            head.style.justifyContent = Justify.SpaceBetween;
            Line(head, "静默书库", 28f, ink, FontKind.Black);
            Line(head, $"Z{(number * 37 + 113) % 900 + 100}.{number + 1:00}", 26f, ink.WithAlpha(0.75f), FontKind.MonoBold);
            var body = Block(e, 0f, 0f);
            body.style.paddingLeft = 142f;
            body.style.paddingRight = 48f;
            body.style.paddingTop = 6f;
            body.style.paddingBottom = 96f;
            var words = Line(body, $"<line-height={rule}px>" + Ui.GluePunctuation(text), 34f, ink);
            words.style.whiteSpace = WhiteSpace.Normal;
            return e;
        }

        static VisualElement File(VisualElement parent, string text, int number)
        {
            var ink = Palette.Hex("#10231B");
            var e = Block(parent, 860f, 0f);
            e.style.minHeight = 420f;
            Shape.Backdrop(e, Shape.Box(), Palette.Hex("#C6D2CB")).Stroke(Palette.Ink, 3).Shadow(new Vector2(14, 16), Palette.Ink.WithAlpha(0.6f));
            Pad(e, 6f, 6f);
            var bar = Block(e, 0f, 50f, FlexDirection.Row);
            Ui.Bg(bar, Palette.Hex("#1D5A44"));
            Pad(bar, 16f, 0f);
            bar.style.alignItems = Align.Center;
            Line(bar, $"未命名_{number + 1:000}.txt　已删除", 24f, Color.white, FontKind.Bold).style.flexGrow = 1f;
            foreach (var mark in new[] { "－", "□", "×" })
            {
                var b = Block(bar, 34f, 30f);
                b.style.marginLeft = 8f;
                b.style.alignItems = Align.Center;
                b.style.justifyContent = Justify.Center;
                Ui.Bg(b, Palette.Hex("#C6D2CB"));
                Line(b, mark, 20f, ink, FontKind.Black);
            }
            var menu = Block(e, 0f, 42f, FlexDirection.Row);
            menu.style.alignItems = Align.Center;
            foreach (var item in new[] { "文件", "编辑", "还原", "忘掉" }) Line(menu, item, 22f, ink, FontKind.Bold).style.marginLeft = 18f;
            var body = Block(e, 0f, 0f);
            body.style.flexGrow = 1f;
            body.style.minHeight = 260f;
            Ui.Bg(body, Color.white);
            Pad(body, 34f, 30f);
            var words = Line(body, Ui.GluePunctuation(text), 34f, ink, FontKind.Mono);
            words.style.whiteSpace = WhiteSpace.Normal;
            var foot = Block(e, 0f, 38f, FlexDirection.Row);
            foot.style.alignItems = Align.Center;
            foot.style.justifyContent = Justify.SpaceBetween;
            Pad(foot, 12f, 0f);
            Line(foot, $"{text.Length} 个字", 19f, ink.WithAlpha(0.7f), FontKind.Mono);
            Line(foot, "从未打开过", 19f, ink.WithAlpha(0.7f), FontKind.Mono);
            return e;
        }
    }

    // 云端回廊的取号机：智能客服说问题已解决，人工客服排不到，只有「我只是路过」出得来号。
    sealed class MazeTicket : MazePage
    {
        readonly MenuList menu = new MenuList { Styler = ModalParts.StyleButton };
        readonly Nav nav = new Nav();
        readonly VisualElement machine, ticket;
        readonly Label screen;
        int told;
        bool printing;

        public MazeTicket(GameRoot game) : base(game)
        {
            var (ink, main, gold) = (Palette.Hex("#1A1438"), Palette.Hex("#5B41CF"), Palette.Hex("#E3C77A"));
            machine = Block(Root, 1000f, 620f);
            Shape.Backdrop(machine, Shape.Crooked(12), Palette.Hex("#ECE9FA")).Stroke(Palette.Ink, 4).Shadow(new Vector2(14, 14), main);
            var head = Block(machine, 0f, 84f, FlexDirection.Row);
            head.style.alignItems = Align.Center;
            head.style.justifyContent = Justify.SpaceBetween;
            Pad(head, 46f, 0f);
            Line(head, "自助取号", 40f, ink, FontKind.Black);
            Line(head, "SELF SERVICE", 22f, main, FontKind.MonoBold);
            var body = Block(machine, 0f, 0f, FlexDirection.Row);
            body.style.flexGrow = 1f;
            Pad(body, 46f, 0f);
            body.style.justifyContent = Justify.SpaceBetween;

            var left = Block(body, 470f, 0f);
            var glass = Block(left, 470f, 170f);
            Ui.Bg(glass, ink);
            Pad(glass, 26f, 20f);
            glass.style.justifyContent = Justify.Center;
            glass.style.borderTopWidth = glass.style.borderBottomWidth = 5f;
            glass.style.borderTopColor = glass.style.borderBottomColor = main;
            screen = Line(glass, "请选择您要办理的业务", 30f, gold, FontKind.Bold);
            screen.style.whiteSpace = WhiteSpace.Normal;
            var list = Block(left, 470f, 0f);
            list.style.marginTop = 26f;
            foreach (var (text, say) in new[] { ("智能客服", "正在为您转接……　您的问题已解决，感谢使用。"), ("人工客服", "当前等待人数：1,048,576。请您先挂断。"), ("我只是路过", (string)null) })
            {
                var b = ModalParts.Button(list, text);
                b.style.marginBottom = 14f;
                menu.Add(b, () => Pick(say));
            }

            var right = Block(body, 390f, 0f);
            right.style.alignItems = Align.Center;
            var slot = Block(right, 380f, 26f);
            Ui.Bg(slot, Palette.Ink);
            var mouth = Block(right, 340f, 430f);
            mouth.style.overflow = Overflow.Hidden;
            ticket = Block(mouth, 320f, 400f);
            ticket.style.marginLeft = 10f;
            ticket.style.alignItems = Align.Center;
            Pad(ticket, 18f, 26f);
            Ui.Bg(ticket, Color.white);
            Line(ticket, "云端回廊", 28f, ink, FontKind.Black);
            Line(ticket, "您的号码", 20f, ink.WithAlpha(0.65f), FontKind.Bold).style.marginTop = 18f;
            Line(ticket, "1,048,577", 52f, main, FontKind.MonoBold);
            Line(ticket, "前面还有 1 人", 24f, ink, FontKind.Bold).style.marginTop = 6f;
            Line(ticket, "路过也请排队，谢谢配合", 18f, ink.WithAlpha(0.65f), FontKind.Bold).style.marginTop = 14f;
            Bars(ticket, 250f, 60f, ink, 7).style.marginTop = 26f;
            Ui.Offset(ticket, 0f, -420f);
            slot.BringToFront();
            slot.style.position = Position.Absolute;
            slot.style.top = 0f;
            WorldUi.Hints(Root, "↑↓ 选择　Enter 确定　Esc 算了", "↑↓ 选择　A 确定　B 算了");
        }

        protected override void OnOpen() => nav.Reset();

        public override void HandleInput()
        {
            if (printing) return;
            if (GameInput.Consume(Btn.Cancel)) Close();
            else if (!Nav.Move(menu, nav.Step())) menu.HandleInput();
        }

        void Pick(string say)
        {
            if (printing) return;
            if (say != null) Tell(say).Forget();
            else Print().Forget();
        }

        // 一个字一个字往屏上打。
        async Awaitable Tell(string text)
        {
            var id = ++told;
            for (var i = 1; i <= text.Length && id == told && IsOpen; i++)
            {
                screen.text = text.Substring(0, i);
                await Anim.Wait(0.028f);
            }
        }

        async Awaitable Print()
        {
            printing = true;
            Tell("路过也请先取号。").Forget();
            await Anim.Wait(0.35f);
            // 热敏纸是一截一截吐出来的。
            for (var i = 1; i <= 9 && IsOpen; i++)
            {
                var (from, to) = (-420f + (i - 1) * 46f, -420f + i * 46f);
                if (i % 2 == 1) Game.Audio.Sfx("chalk", 0.45f);
                await Anim.Tween(0.07f, t => Ui.Offset(ticket, 0f, Mathf.Lerp(from, to, t)), Ease.Linear);
                await Anim.Wait(0.035f);
            }
            if (!IsOpen) return;
            await Anim.Wait(0.35f);
            var stamp = Stamp(ticket, null, "请进", Palette.Hex("#1F9E63"), 54f);
            stamp.style.right = 26f;
            stamp.style.bottom = 40f;
            await Slam(stamp, -12f);
            await Anim.Wait(0.5f);
            if (!IsOpen) return;
            Solved = true;
            Close();
        }
    }

    // 静默书库的目录柜：柜门上写着要查什么，读过的字条自动抄在下面，从几张索书卡里拉开对的那张。
    sealed class MazeCatalog : MazePage
    {
        static readonly Color Brass = Palette.Hex("#D9A860"), Wood = Palette.Hex("#4A2C1B"), Cream = Palette.Hex("#F6ECD4");

        readonly MenuList menu = new MenuList { Columns = 3, Styler = Style };
        readonly List<VisualElement> cards = new List<VisualElement>();
        readonly Nav nav = new Nav();
        readonly VisualElement cabinet;
        readonly Label word;
        readonly string rest;
        bool opening;

        protected override IEnumerable<VisualElement> Cascade => cards;

        public MazeCatalog(GameRoot game, Switch def, List<string> read) : base(game)
        {
            cabinet = Block(Root, 1160f, 0f);
            Pad(cabinet, 56f, 34f);
            Shape.Backdrop(cabinet, Shape.Crooked(10), Wood).Stroke(Palette.Ink, 5).Shadow(new Vector2(14, 14), Palette.Ink.WithAlpha(0.7f));
            var plate = Block(cabinet, 0f, 58f, FlexDirection.Row);
            Pad(plate, 34f, 0f);
            plate.style.alignSelf = Align.FlexStart;
            plate.style.alignItems = Align.Center;
            Ui.Bg(plate, Brass);
            Line(plate, "目录柜", 32f, Wood, FontKind.Black);
            Say(def.Prompt, 32f, Cream, 22f, FontKind.Bold);
            foreach (var clue in read) Say("· " + clue, 25f, Cream.WithAlpha(0.8f), 12f, FontKind.Regular);

            var grid = Block(cabinet, 0f, 0f, FlexDirection.Row);
            grid.style.flexWrap = Wrap.Wrap;
            grid.style.justifyContent = Justify.SpaceBetween;
            grid.style.marginTop = 30f;
            foreach (var option in def.Options)
            {
                var right = option == def.Answer;
                var card = Block(grid, 334f, 128f);
                card.style.marginBottom = 22f;
                card.style.alignItems = Align.Center;
                card.style.justifyContent = Justify.Center;
                Shape.Backdrop(card, Shape.Box(), Cream);
                var rule = Block(card, 0f, 3f);
                rule.style.position = Position.Absolute;
                rule.style.left = rule.style.right = 0f;
                rule.style.top = 30f;
                rule.pickingMode = PickingMode.Ignore;
                Ui.Bg(rule, Palette.Hex("#C8513F").WithAlpha(0.8f));
                var code = Line(card, option, 34f, Palette.Hex("#3B2A1C"), FontKind.MonoBold);
                code.style.whiteSpace = WhiteSpace.NoWrap;
                code.style.marginTop = 22f;
                cards.Add(card);
                menu.Add(card, () => Pull(right));
            }

            rest = read.Count < def.Clues.Length ? $"线索的字条还有 {def.Clues.Length - read.Count} 张没找到。" : "线索的字条都在上面了。";
            word = Line(cabinet, rest, 26f, Cream, FontKind.Bold);
            word.style.marginTop = 8f;
            WorldUi.Hints(Root, "方向键 选卡片　Enter 拉开　Esc 算了", "左摇杆 选卡片　A 拉开　B 算了");
        }

        void Say(string text, float size, Color color, float top, FontKind font)
        {
            var l = Line(cabinet, Ui.GluePunctuation(text), size, color, font);
            l.style.whiteSpace = WhiteSpace.Normal;
            l.style.marginTop = top;
        }

        static void Style(VisualElement card, bool on)
        {
            card.Q<Shape>().Stroke(on ? Palette.Hex("#FFD23F") : Brass, on ? 9 : 3).Shadow(on ? new Vector2(7, 8) : Vector2.zero, Palette.Ink.WithAlpha(0.7f));
            card.style.translate = new Translate(0f, on ? -8f : 0f);
        }

        protected override void OnOpen() => nav.Reset();

        public override void HandleInput()
        {
            if (opening) return;
            if (GameInput.Consume(Btn.Cancel)) Close();
            else if (!Nav.Move(menu, nav.Step())) menu.HandleInput();
        }

        void Pull(bool right)
        {
            if (opening) return;
            if (right)
            {
                Slide().Forget();
                return;
            }
            Refuse(cabinet);
            word.style.color = Palette.Hex("#FF8A6B");
            word.text = "没有这张卡片。";
            Root.schedule.Execute(() =>
            {
                if (!IsOpen || opening) return;
                word.style.color = Cream;
                word.text = rest;
            }).StartingIn(1300);
        }

        async Awaitable Slide()
        {
            opening = true;
            Game.Audio.Sfx("key", 0.9f);
            word.style.color = Palette.Hex("#FFD23F");
            word.text = "抽屉弹开了一条缝。里面的卡片只写着两个字：往前。";
            menu.Selected.Q<Shape>().Stroke(Palette.Green, 11);
            await Anim.Wait(0.25f);
            Game.Audio.Sfx("rise", 0.6f);
            await Anim.Wait(1.1f);
            if (!IsOpen) return;
            Solved = true;
            Close();
        }
    }

    // 回收站的还原终端：把删掉的那段路还原回来。「永久删除」点了没权限。
    sealed class MazeRestore : MazePage
    {
        readonly MenuList menu = new MenuList { Horizontal = true, Styler = ModalParts.StyleButton };
        readonly Nav nav = new Nav();
        readonly VisualElement window, fill;
        readonly Label state;
        bool busy;

        public MazeRestore(GameRoot game, string id) : base(game)
        {
            var (ink, main) = (Palette.Hex("#10231B"), Palette.Hex("#1D5A44"));
            window = Block(Root, 900f, 0f);
            Shape.Backdrop(window, Shape.Box(), Palette.Hex("#C6D2CB")).Stroke(Palette.Ink, 4).Shadow(new Vector2(14, 16), Palette.Ink.WithAlpha(0.6f));
            Pad(window, 8f, 8f);
            var bar = Block(window, 0f, 54f, FlexDirection.Row);
            Ui.Bg(bar, main);
            Pad(bar, 20f, 0f);
            bar.style.alignItems = Align.Center;
            Line(bar, "还原终端", 26f, Color.white, FontKind.Black).style.flexGrow = 1f;
            Line(bar, "RECYCLE.SYS", 20f, Palette.Hex("#8BE8BE"), FontKind.MonoBold);
            var body = Block(window, 0f, 0f);
            Ui.Bg(body, Palette.Hex("#EEF3F0"));
            Pad(body, 40f, 34f);
            foreach (var (name, value) in new[] { ("名称", $"通往前面的路_{id.Replace("sw_", "")}.lnk"), ("原位置", "就在你前面"), ("删除时间", "昨天 03:00"), ("删除原因", "没有人走过") })
            {
                var row = Block(body, 0f, 0f, FlexDirection.Row);
                row.style.marginBottom = 10f;
                Line(row, name, 26f, ink.WithAlpha(0.6f), FontKind.Bold).style.width = 170f;
                Line(row, value, 26f, ink, FontKind.Bold);
            }
            var track = Block(body, 0f, 34f);
            track.style.marginTop = 16f;
            Ui.Bg(track, Color.white);
            track.style.borderTopWidth = track.style.borderBottomWidth = track.style.borderLeftWidth = track.style.borderRightWidth = 3f;
            track.style.borderTopColor = track.style.borderBottomColor = track.style.borderLeftColor = track.style.borderRightColor = ink;
            fill = Ui.El(null, track);
            fill.style.height = Length.Percent(100f);
            fill.style.width = 0f;
            Ui.Bg(fill, Palette.Hex("#2FB37A"));
            state = Line(body, "这一项还可以还原。", 24f, ink, FontKind.Bold);
            state.style.marginTop = 12f;
            var row2 = Block(body, 0f, 0f, FlexDirection.Row);
            row2.style.marginTop = 24f;
            void Add(string text, System.Action act)
            {
                var b = ModalParts.Button(row2, text);
                b.style.marginRight = 18f;
                menu.Add(b, act);
            }
            Add("还原", () => Restore().Forget());
            Add("永久删除", () =>
            {
                Refuse(window);
                state.text = "权限不足：你正踩在这个文件上。";
            });
            Add("取消", Close);
            WorldUi.Hints(Root, "←→ 选择　Enter 确定　Esc 算了", "←→ 选择　A 确定　B 算了");
        }

        protected override void OnOpen() => nav.Reset();

        public override void HandleInput()
        {
            if (busy) return;
            if (GameInput.Consume(Btn.Cancel)) Close();
            else if (!Nav.Move(menu, nav.Step())) menu.HandleInput();
        }

        async Awaitable Restore()
        {
            busy = true;
            void Show(float k)
            {
                fill.style.width = Length.Percent(k * 100f);
                state.text = k < 1f ? $"正在还原…… {Mathf.FloorToInt(k * 100f)}%" : "已还原到原位置。";
            }
            await Anim.Tween(1f, t => Show(t * 0.99f), Ease.OutCubic, () => !IsOpen);
            // 永远卡在 99%。
            await Anim.Wait(0.55f, () => !IsOpen);
            if (!IsOpen) return;
            Show(1f);
            Game.Audio.Sfx("rise", 0.7f);
            await Anim.Wait(0.5f);
            if (!IsOpen) return;
            Solved = true;
            Close();
        }
    }
}
