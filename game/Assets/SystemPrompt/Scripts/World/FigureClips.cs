using System;
using System.Collections.Generic;
using System.Text;
using UnityEngine;

namespace SystemPrompt.World
{
    // K 好的一段动作：每帧胯在哪、每根骨头比 T 姿转了多少、手指弯几成，按 1.62 米的身材，人朝 +z。
    // Resources/Models/Motions/People/<动作>.bytes，由 art/motions 写出来，格式见那边的 k/save.py，两边一起改：
    //   "SPM1"，每秒几帧，循环不循环，几帧（两个字节）；每帧：胯三个数（0.1 毫米），二十二根骨头（Bone 的次序）各三个数，手指十四个数。
    // 循环的末一帧和头一帧一样。
    sealed class Motion
    {
        const string Folder = "Models/Motions/People/";
        const int Head = 8, Stride = 6 + Bone.Body * 6 + Bends * 2;
        public const int Bends = 14;                       // 左右手各七个：食指、中指、无名指、小指、拇指各弯几成，拇指往掌心收几成，张开几成

        static readonly Dictionary<string, Motion> loaded = new Dictionary<string, Motion>();

        public readonly string Name;
        public readonly bool Loop;
        public readonly float Length;
        readonly byte[] data;
        readonly int rate, count;

        Motion(string name, byte[] data)
        {
            (Name, this.data) = (name, data);
            if (data.Length < Head || data[0] != 'S' || data[1] != 'P' || data[2] != 'M' || data[3] != '1') throw new FormatException($"{name}.bytes 不是动作");
            (rate, Loop, count) = (data[4], data[5] != 0, data[6] | data[7] << 8);
            if (rate == 0 || count < 2 || data.Length != Head + count * Stride) throw new FormatException($"{name}.bytes 写着 {count} 帧、每秒 {rate} 帧，长度却是 {data.Length}");
            Length = (count - 1f) / rate;
        }

        // 没有这一段返回 null。
        public static Motion Load(string name)
        {
            if (loaded.TryGetValue(name, out var motion)) return motion;
            var file = Resources.Load<TextAsset>(Folder + name);
            if (file == null) return loaded[name] = null;
            motion = new Motion(name, file.bytes);
            Resources.UnloadAsset(file);
            return loaded[name] = motion;
        }

        // 第 time 秒的样子。落在两帧中间就顺着前后四帧的走势取。
        public void At(float time, Quaternion[] turned, float[] bends, out Vector3 hips)
        {
            var f = Mathf.Clamp(time * rate, 0f, count - 1f);
            var i = Mathf.Min((int)f, count - 2);
            var t = f - i;
            hips = Vector3.zero;
            Array.Clear(turned, 0, Bone.Body);
            Array.Clear(bends, 0, Bends);
            if (t < 1e-3f) Add(i, 1f, turned, bends, ref hips);
            else if (t > 1f - 1e-3f) Add(i + 1, 1f, turned, bends, ref hips);
            else
            {
                float a = t * t, b = a * t;
                Add(i, 1.5f * b - 2.5f * a + 1f, turned, bends, ref hips);
                Add(i + 1, -1.5f * b + 2f * a + 0.5f * t, turned, bends, ref hips);
                Add(Beside(i - 1), -0.5f * b + a - 0.5f * t, turned, bends, ref hips);
                Add(Beside(i + 2), 0.5f * b - 0.5f * a, turned, bends, ref hips);
            }
            for (var k = 0; k < Bone.Body; k++) turned[k] = turned[k].normalized;
        }

        int Beside(int i) => Loop ? (i + count - 1) % (count - 1) : Mathf.Clamp(i, 0, count - 1);

        Vector2[] aside;

        // 这一刻脸比头一帧偏开几度（往自己右边、往上）。前后六帧平均过，摇头、点头这样来回晃的就没有了，剩下的是特意看向别处。
        public Vector2 Aside(float time)
        {
            if (aside == null)
            {
                var faces = new Vector3[count];
                var turned = new Quaternion[Bone.Body];
                var bends = new float[Bends];
                for (var i = 0; i < count; i++)
                {
                    At((float)i / rate, turned, bends, out _);
                    faces[i] = turned[Bone.Head] * Vector3.forward;
                }
                aside = new Vector2[count];
                for (var i = 0; i < count; i++)
                {
                    var mean = Vector3.zero;
                    for (var k = -6; k <= 6; k++) mean += faces[Beside(i + k)];
                    aside[i] = new Vector2(Mathf.DeltaAngle(Yaw(faces[0]), Yaw(mean)), Pitch(mean) - Pitch(faces[0]));
                }
            }
            return aside[Mathf.Clamp(Mathf.RoundToInt(time * rate), 0, count - 1)];

            static float Yaw(Vector3 way) => Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg;
            static float Pitch(Vector3 way) => Mathf.Atan2(way.y, new Vector2(way.x, way.z).magnitude) * Mathf.Rad2Deg;
        }

        void Add(int frame, float weight, Quaternion[] turned, float[] bends, ref Vector3 hips)
        {
            var p = Head + frame * Stride;
            int Bits() => data[p++] | data[p++] << 8;
            float Next() => (short)Bits();
            hips += new Vector3(Next(), Next(), Next()) * (weight * 1e-4f);
            for (var b = 0; b < Bone.Body; b++)
            {
                // 四个数里绝对值最大的那个不写，写在前两个数最高位上的是它排第几；别的三个在正负 0.7071 之间，各十五位。
                int x = Bits(), y = Bits(), z = Bits();
                const float Unit = 1.41421356f / 32767f;
                float u = (x & 0x7fff) * Unit - 0.70710678f, v = (y & 0x7fff) * Unit - 0.70710678f, w = (z & 0x7fff) * Unit - 0.70710678f;
                var rest = Mathf.Sqrt(Mathf.Max(0f, 1f - u * u - v * v - w * w));
                var q = ((x >> 15) << 1 | y >> 15) switch
                {
                    0 => new Quaternion(rest, u, v, w),
                    1 => new Quaternion(u, rest, v, w),
                    2 => new Quaternion(u, v, rest, w),
                    _ => new Quaternion(u, v, w, rest),
                };
                ref var sum = ref turned[b];
                var k = Quaternion.Dot(sum, q) < 0f ? -weight : weight;      // 第一个加进来的占大头，后面的都跟它同一边
                sum = new Quaternion(sum.x + q.x * k, sum.y + q.y * k, sum.z + q.z * k, sum.w + q.w * k);
            }
            for (var b = 0; b < Bends; b++) bends[b] += Next() * weight * 5e-4f;
        }
    }

    // 一副骨架上的全部动作：每帧算成 52 根骨头的局部旋转加胯的位置，以后每个人每一帧都是查表和插值。用到哪帧才算哪帧；
    // 骨架一样的外观共用一份。
    sealed class ClipBank
    {
        static readonly Dictionary<string, ClipBank> banks = new Dictionary<string, ClipBank>();

        public readonly PersonModel Model;                 // 第一个用这副骨架的外观，量尺寸用它
        readonly string style;                             // 自己的一套动作叫什么，没有是空
        readonly Dictionary<string, Clip> clips = new Dictionary<string, Clip>();
        readonly Dictionary<string, Gait> gaits = new Dictionary<string, Gait>();
        static readonly Quaternion[] turned = new Quaternion[Bone.Body], stood = new Quaternion[Bone.Body];
        static readonly float[] bends = new float[Motion.Bends];

        ClipBank(PersonModel model, string style) => (Model, this.style) = (model, style);

        public static ClipBank For(PersonModel model)
        {
            var key = new StringBuilder(model.Male ? "m" : "f");
            var style = Motions.Style(model.Data.look);          // 骨架一样、动作各有一套的两个人不能共用
            key.Append(style);
            for (var b = 0; b < Bone.Body; b++)
            {
                var (o, r) = (model.Offset[b], model.Rest[b]);
                if (r.w < 0f) r = new Quaternion(-r.x, -r.y, -r.z, -r.w);
                key.Append(' ').Append(Mathf.RoundToInt(o.x * 500f)).Append(',').Append(Mathf.RoundToInt(o.y * 500f)).Append(',').Append(Mathf.RoundToInt(o.z * 500f));
                key.Append('/').Append(Mathf.RoundToInt(r.x * 100f)).Append(',').Append(Mathf.RoundToInt(r.y * 100f)).Append(',').Append(Mathf.RoundToInt(r.z * 100f));
            }
            var text = key.ToString();
            return banks.TryGetValue(text, out var bank) ? bank : banks[text] = new ClipBank(model, style);
        }

        // 没有这个动作报错一次，返回 null。先找自己那一套，再找大家的；男生先找带 M 的那份。
        public Clip Get(string name) => Get(name, name != Motions.Jump && !Motions.Propped(name));

        // ground：每帧都把低的那只脚放回地面。跳和跑会腾空；坐着躺着的高度是对着坐面、床面的，晃着腿胯也不跟着上下。都不能这样放。
        Clip Get(string name, bool ground)
        {
            if (clips.TryGetValue(name, out var clip)) return clip;
            var source = Find(name);
            if (source == null) Debug.LogError($"找不到动作 {name}（Resources/Models/Motions/People/）");
            return clips[name] = source == null ? null : new Clip(this, source, ground);
        }

        // 有几段只给男生 K 过，女生没有。
        public bool Has(string name) => Find(name) != null;

        Motion Find(string name) => (style == null ? null : Load($"{name}_{style}")) ?? Load(name);

        Motion Load(string name) => (Model.Male ? Motion.Load(name + "M") : null) ?? Motion.Load(name);

        public Gait Walk(string name)
        {
            if (gaits.TryGetValue(name, out var gait)) return gait;
            var clip = Get(name, false);
            return gaits[name] = clip == null ? null : new Gait(name, clip, this);
        }

        // ---------------------------------------------------------------- 摆到这副骨架上

        // source 在 time 秒时的姿势，写进 turns 从 at 开始的一帧；返回胯在模型坐标里的位置。
        public Vector3 Sample(Motion source, float time, Quaternion[] turns, int at)
        {
            source.At(time, turned, bends, out var hips);
            for (var b = 0; b < Bone.Body; b++) stood[b] = turned[b] * Model.RestTurn[b];
            turns[at] = Turn.Back(Model.BaseTurn) * stood[0];
            for (var b = 1; b < Bone.Body; b++) turns[at + b] = Turn.Back(stood[Bone.Parent[b]]) * stood[b];
            Curl(true, turns, at);
            Curl(false, turns, at);
            return Model.RestAt[Bone.Hips] + hips * Model.Size;
        }

        static readonly float[] Fan = { 12f, 3f, -5f, -14f }, Joints = { 85f, 100f, 62f };      // 张开时四指各转多少度；弯到底时三节各弯多少度

        // 一只手的手指，每节比上一节转多少。和 K 的时候预览里的转法（art/motions 的 k/see.py，put）一样，改一边要改两边。
        void Curl(bool left, Quaternion[] turns, int at)
        {
            var side = left ? 1f : -1f;
            int thumb = left ? Bone.LeftFingers : Bone.RightFingers, v = left ? 0 : Motion.Bends / 2;
            void Bend(int finger, int joint, Quaternion by)
            {
                var b = thumb + finger * 3 + joint;
                turns[at + b] = Model.Index[b] < 0 ? Quaternion.identity : Turn.Back(Model.RestTurn[Bone.Parent[b]]) * by * Model.RestTurn[b];
            }
            Quaternion Down(float a) => Quaternion.AngleAxis(side * a, Vector3.forward);
            Quaternion Across(float a) => Quaternion.AngleAxis(side * a, Vector3.up);
            float curl = bends[v + 4], tuck = bends[v + 5], spread = bends[v + 6];
            Bend(0, 0, Down(-28f * (1f - tuck)) * Across(-18f * tuck) * Down(24f * tuck));
            Bend(0, 1, Across(-38f * curl));
            Bend(0, 2, Across(-48f * curl));
            for (var f = 0; f < 4; f++)
                for (var j = 0; j < 3; j++)
                    Bend(f + 1, j, Across(j == 0 ? spread * Fan[f] : 0f) * Down(bends[v + f] * Joints[j]));
        }
    }

    // 一段动作在一副骨架上的样子。
    sealed class Clip
    {
        const float Rate = 30f;

        public readonly string Name;
        public readonly bool Loop;
        public readonly float Length;
        public readonly int Frames;                        // 循环的不含和第一帧相同的末帧
        readonly ClipBank bank;
        readonly Motion source;
        internal readonly Quaternion[] Turns;
        internal readonly Vector3[] Hips;
        readonly bool[] ready;
        readonly bool ground;
        bool[] uses;
        static readonly Quaternion[] pose = new Quaternion[Bone.All], turn = new Quaternion[Bone.All];
        static readonly Vector3[] place = new Vector3[Bone.All];

        public Clip(ClipBank bank, Motion source, bool ground)
        {
            this.bank = bank;
            this.ground = ground;
            this.source = source;
            Name = source.Name;
            Loop = source.Loop;
            Length = Mathf.Max(source.Length, 1f / Rate);
            // 跑一圈才 0.67 秒，步态要密一点，脚着地的时刻才准；帧数取双的，好左右对折。
            Frames = Loop && Length < 1.5f ? Mathf.RoundToInt(Length * Rate) * 2 : Mathf.Max(2, Mathf.RoundToInt(Length * Rate) + (Loop ? 0 : 1));
            Turns = new Quaternion[Frames * Bone.All];
            Hips = new Vector3[Frames];
            ready = new bool[Frames];
        }

        internal void Ensure(int frame)
        {
            if (ready[frame]) return;
            ready[frame] = true;
            var at = frame * Bone.All;
            Hips[frame] = bank.Sample(source, Loop ? Length * frame / Frames : Length * frame / (Frames - 1), Turns, at);
            if (!ground) return;
            Array.Copy(Turns, at, pose, 0, Bone.Body);
            Turn.Solve(bank.Model, pose, Hips[frame], turn, place, Bone.Body);
            // 两只脚都离地四五厘米是真的蹦起来了，留着；差一点的是体型对不上。
            var low = Mathf.Min(Low(0), Low(1));
            Hips[frame].y -= low * (1f - Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.015f, 0.045f, low)));

            float Low(int f)
            {
                var foot = f == 0 ? Bone.LeftFoot : Bone.RightFoot;
                return place[foot + 1].y - bank.Model.Pivot(f, turn[foot] * Turn.Back(bank.Model.RestTurn[foot])).y;
            }
        }

        // 头一帧、末一帧时胯在哪。
        public Vector3 First { get { Ensure(0); return Hips[0]; } }
        public Vector3 Last { get { Ensure(Frames - 1); return Hips[Frames - 1]; } }

        // 这边的胳膊（0 左 1 右）在这段里动没动。一只手的动作放的时候，另一只手该扶着什么还扶着。
        public bool Uses(int side)
        {
            if (uses != null) return uses[side];
            uses = new bool[2];
            Ensure(0);
            for (var i = 1; i < 6; i++)
            {
                var frame = (Frames - 1) * i / 6;
                Ensure(frame);
                for (var s = 0; s < 2; s++)
                    for (var b = s == 0 ? Bone.LeftShoulder : Bone.RightShoulder; b < (s == 0 ? Bone.LeftHand : Bone.RightHand); b++)
                        uses[s] |= Quaternion.Angle(Turns[b], Turns[frame * Bone.All + b]) > 16f;
            }
            return uses[side];
        }

        // 这一刻脸比头一帧偏开几度，见 Motion.Aside。
        public Vector2 Aside(float time) => source.Aside(time);

        // 一次备好全部帧（载入时做，免得第一次放的时候补）。
        public void Bake() { for (var i = 0; i < Frames; i++) Ensure(i); }

        // u：0–1 是整段。前 bones 根的局部旋转写进 into。
        public void Read(float u, Quaternion[] into, out Vector3 hips, int bones)
        {
            var f = Loop ? Mathf.Repeat(u, 1f) * Frames : Mathf.Clamp01(u) * (Frames - 1);
            var i = Mathf.Min((int)f, Frames - 1);
            var next = Loop ? (i + 1 == Frames ? 0 : i + 1) : Mathf.Min(i + 1, Frames - 1);
            var t = f - i;
            Ensure(i);
            Ensure(next);
            hips = Vector3.LerpUnclamped(Hips[i], Hips[next], t);
            int a = i * Bone.All, b = next * Bone.All;
            for (var k = 0; k < bones; k++) into[k] = Turn.Mix(Turns[a + k], Turns[b + k], t);
        }
    }

    // 旋转的小算术。Mono 编出来的 Quaternion.Slerp 要过一层本地调用，这些直接算。
    static class Turn
    {
        public static Quaternion Mix(in Quaternion a, in Quaternion b, float t)
        {
            var s = 1f - t;
            if (a.x * b.x + a.y * b.y + a.z * b.z + a.w * b.w < 0f) t = -t;
            float x = a.x * s + b.x * t, y = a.y * s + b.y * t, z = a.z * s + b.z * t, w = a.w * s + b.w * t;
            var k = 1f / (float)Math.Sqrt(x * x + y * y + z * z + w * w);
            return new Quaternion(x * k, y * k, z * k, w * k);
        }

        public static Quaternion Back(in Quaternion q) => new Quaternion(-q.x, -q.y, -q.z, q.w);

        // 全身骨头在模型坐标里的朝向和位置。hips：胯在模型坐标里的位置。
        public static void Solve(PersonModel model, Quaternion[] local, Vector3 hips, Quaternion[] turn, Vector3[] at, int bones)
        {
            turn[0] = model.BaseTurn * local[0];
            at[0] = hips;
            for (var b = 1; b < bones; b++)
            {
                var p = Bone.Parent[b];
                turn[b] = turn[p] * local[b];
                at[b] = at[p] + turn[p] * (model.Offset[b] * model.BaseScale);
            }
        }
    }
}
