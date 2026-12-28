using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;
using Random = System.Random;

namespace SystemPrompt.World
{
    public enum Signal { Green, Yellow, Red }

    // ---------------------------------------------------------------- 路网

    // 一条车道，整理过的：折线变成均匀的点，和前后的车道连好。进路口（Zone）的那段要先拿到放行。
    sealed class Track
    {
        const float Grain = 1.5f;

        public string Id;
        public Vector3[] P;
        public float Length, Grid;                 // Grid：相邻两点隔多远
        public float[] Limit;                      // 每个点上最快开多少，前面的弯已经留好刹车距离
        public readonly List<Track> Next = new List<Track>(), Prev = new List<Track>();
        public Junction Zone;                      // 这段在哪个路口里面
        public float Stop;                         // 前面是路口时，停在哪
        public bool Ns;                            // 开到头时朝南北
        public float Turn;                         // 从头到尾转了多少度，右转为正
        public bool Blind;                         // 往前开出不去（断头）
        public readonly List<(float S, float Across, Zebra Zebra)> Zebras = new List<(float, float, Zebra)>();
        // 和同一个路口里别的线碰在一起的地方，它的车尾过了 OtherTo 才算让开。Wide 是有一辆是公交时用的：车长，拐弯时车身往里切。
        public readonly List<(Track Other, float OtherTo)> Clash = new List<(Track, float)>(), Wide = new List<(Track, float)>();
        public readonly List<(float Rear, float Front, Car Car)> Taken = new List<(float, float, Car)>();   // 每帧重记

        public static Track Make(string id, IList<Vector3> points)
        {
            var clean = new List<Vector3>();
            foreach (var p in points)
                if (clean.Count == 0 || Flat(p - clean[clean.Count - 1]).sqrMagnitude > 0.01f) clean.Add(p);
            if (clean.Count < 2) return null;
            var t = new Track { Id = id };
            t.Shape(Smooth(clean));
            return t;
        }

        void Shape(List<Vector3> fine)
        {
            var total = 0f;
            for (var i = 1; i < fine.Count; i++) total += Flat(fine[i] - fine[i - 1]).magnitude;
            var n = Mathf.Max(1, Mathf.CeilToInt(total / Grain));
            Length = total;
            Grid = total / n;
            P = new Vector3[n + 1];
            P[0] = fine[0];
            var at = 0f;
            for (int i = 1, k = 1; i < fine.Count && k <= n; i++)
            {
                var step = Flat(fine[i] - fine[i - 1]).magnitude;
                while (k <= n && at + step >= k * Grid - 1e-4f)
                {
                    P[k] = Vector3.Lerp(fine[i - 1], fine[i], step < 1e-5f ? 1f : (k * Grid - at) / step);
                    k++;
                }
                at += step;
            }
            P[n] = fine[fine.Count - 1];
            var d = Heading(Length);
            Ns = Mathf.Abs(d.z) > Mathf.Abs(d.x);
            Turn = 0f;
            for (var i = 1; i < n; i++) Turn += Vector3.SignedAngle(Flat(P[i] - P[i - 1]), Flat(P[i + 1] - P[i]), Vector3.up);
            Stop = Length;
        }

        // 折角的地方用 Catmull-Rom 接圆，直路原样。
        static List<Vector3> Smooth(List<Vector3> p)
        {
            var bends = false;
            for (var i = 1; i < p.Count - 1 && !bends; i++) bends = Vector3.Angle(Flat(p[i] - p[i - 1]), Flat(p[i + 1] - p[i])) > 2f;
            if (!bends) return p;
            var fine = new List<Vector3> { p[0] };
            for (var i = 0; i < p.Count - 1; i++)
            {
                Vector3 a = p[i], b = p[i + 1];
                var length = (b - a).magnitude;
                var before = i > 0 ? p[i - 1] : a - (b - a);
                var after = i + 2 < p.Count ? p[i + 2] : b + (b - a);
                // 长短悬殊的两段之间按长度收切线，不然会甩出去。
                var ma = (b - before) * (length / ((a - before).magnitude + length));
                var mb = (after - a) * (length / ((after - b).magnitude + length));
                var steps = Mathf.Max(1, Mathf.CeilToInt(length / 0.75f));
                for (var k = 1; k <= steps; k++) fine.Add(Hermite(a, ma, b, mb, k / (float)steps));
            }
            return fine;
        }

        public static Vector3 Hermite(Vector3 a, Vector3 ma, Vector3 b, Vector3 mb, float t)
        {
            float t2 = t * t, t3 = t2 * t;
            return a * (2f * t3 - 3f * t2 + 1f) + ma * (t3 - 2f * t2 + t) + b * (3f * t2 - 2f * t3) + mb * (t3 - t2);
        }

        public static Vector3 Flat(Vector3 v) => new Vector3(v.x, 0f, v.z);

        public Vector3 At(float s)
        {
            var f = Mathf.Clamp(s / Grid, 0f, P.Length - 1);
            var i = Mathf.Min((int)f, P.Length - 2);
            return Vector3.LerpUnclamped(P[i], P[i + 1], f - i);
        }

        public Vector3 Heading(float s)
        {
            var i = Mathf.Clamp((int)(s / Grid), 0, P.Length - 2);
            return Flat(P[i + 1] - P[i]).normalized;
        }

        public float LimitAt(float s)
        {
            var f = Mathf.Clamp(s / Grid, 0f, P.Length - 1);
            var i = Mathf.Min((int)f, P.Length - 2);
            return Mathf.Lerp(Limit[i], Limit[i + 1], f - i);
        }

        // 离这点最近的位置。
        public float Nearest(Vector3 at, out float away)
        {
            var best = 0f;
            var bestSq = float.MaxValue;
            for (var i = 0; i < P.Length - 1; i++)
            {
                var d = Flat(P[i + 1] - P[i]);
                var k = Mathf.Clamp01(Vector3.Dot(Flat(at - P[i]), d) / Mathf.Max(d.sqrMagnitude, 1e-6f));
                var sq = Flat(at - P[i] - d * k).sqrMagnitude;
                if (sq >= bestSq) continue;
                bestSq = sq;
                best = (i + k) * Grid;
            }
            away = Mathf.Sqrt(bestSq);
            return best;
        }

        // 右转贴着路沿拐：先直着开，再走一个半径不超过 most 的弯。画得太大的弧会从人行道的角上切过去。
        public void Tighten(float most)
        {
            Vector3 a = P[0], b = P[P.Length - 1], da = Heading(0f), db = Heading(Length), ab = Flat(b - a);
            var cross = da.x * db.z - da.z * db.x;
            if (Mathf.Abs(cross) < 0.3f) return;
            // 进来和出去的两条直线交在哪：离 a 多远、离 b 多远。
            float x = (ab.x * db.z - ab.z * db.x) / cross, y = (da.x * ab.z - da.z * ab.x) / cross;
            if (x < 1f || y < 1f) return;
            var turn = Vector3.Angle(da, db) * Mathf.Deg2Rad;
            var r = Mathf.Min(most, Mathf.Min(x, y) / Mathf.Tan(turn / 2f));
            float cut = r * Mathf.Tan(turn / 2f), arc = r * turn, all = x + y - cut * 2f + arc;
            var inward = new Vector3(da.z, 0f, -da.x) * -Mathf.Sign(cross);
            var centre = a + da * (x - cut) + inward * r;
            var fine = new List<Vector3>();
            if (x - cut > 0.2f) fine.Add(a);
            for (var i = 0; i <= 12; i++)
            {
                var w = turn * i / 12f;
                var p = centre + (da * Mathf.Sin(w) - inward * Mathf.Cos(w)) * r;
                p.y = Mathf.Lerp(a.y, b.y, (x - cut + arc * i / 12f) / all);
                fine.Add(p);
            }
            if (y - cut > 0.2f) fine.Add(b);
            Shape(fine);
        }

        // 从 s 处切开，返回后半段；连线都接好。
        public Track Split(float s)
        {
            var i = Mathf.Clamp(Mathf.RoundToInt(s / Grid), 1, P.Length - 2);
            var cut = P[i];
            var head = new List<Vector3>(P).GetRange(0, i + 1);
            var tail = new List<Vector3>(P).GetRange(i, P.Length - i);
            head[i] = tail[0] = cut;
            var rest = new Track { Id = Id + "+" };
            rest.Shape(tail);
            Shape(head);
            foreach (var n in Next)
            {
                n.Prev[n.Prev.IndexOf(this)] = rest;
                rest.Next.Add(n);
            }
            Next.Clear();
            Link(this, rest);
            return rest;
        }

        public static void Link(Track a, Track b)
        {
            if (a == b || a.Next.Contains(b)) return;
            a.Next.Add(b);
            b.Prev.Add(a);
        }
    }

    // 一个要排队进的地方：有红绿灯的路口，或者两条线并成一条的小口子（没有灯，直行的先走）。
    sealed class Junction
    {
        // 一轮：南北绿、黄、全红，东西绿、黄、全红。
        public const float Green = 14f, Yellow = 2.6f, Clear = 2f, Half = Green + Yellow + Clear, Cycle = Half * 2f;
        public const float WalkFlash = 5f;                 // 行人绿灯最后这几秒在闪，不再放人上去

        public string Id;
        public Vector3 Centre;
        public bool Lit;
        public float Time;                                 // 在一轮里的位置
        public readonly List<Track> Tracks = new List<Track>();
        public readonly List<Car> Inside = new List<Car>();   // 已经放行、还没走完的

        // 朝南北（或东西）开的车看到的灯；left：这种灯色还剩几秒。
        public Signal Light(bool ns, out float left)
        {
            var t = Mathf.Repeat(ns ? Time : Time - Half, Cycle);
            if (t < Green) { left = Green - t; return Signal.Green; }
            if (t < Green + Yellow) { left = Green + Yellow - t; return Signal.Yellow; }
            left = Cycle - t;
            return Signal.Red;
        }
    }

    // 斑马线。人和车在这里商量谁先走：有灯的看灯，没灯的车让人。
    public sealed class Zebra
    {
        public Vector3 At;              // 路中央
        public Vector3 Along, Road;     // 人走的方向、车走的方向（水平单位向量）
        public float Half;              // 沿路的半宽
        public float Reach = 4f;        // 从路中央到路沿
        internal Junction Junction;     // 管这条线的红绿灯，没有是 null
        internal bool Ns;               // 横在南北向的路上
        internal float Asked = -9f;     // 上次有人在路边等着过，那时的时间
        internal float Held;            // 车等太久了，路边的人先别上来，还剩几秒
        internal float Promised;        // 刚答应了人过，他还在往路沿走，车照样要让
        internal bool Threat;           // 有车正压在线上，或者快到了、刹不舒服
        internal readonly List<(float U, float Speed)> On = new List<(float, float)>();   // 在线上的人：离路中央多远、朝哪边走
        internal readonly List<float> Under = new List<float>();                          // 车身正压着线的车道，离路中央多远

        public bool HasLight => Junction != null;

        // 迈上去、要走 seconds 秒，行不行。
        public bool Go(float seconds)
        {
            if (Threat) return false;
            if (Junction != null)
            {
                // 跟着平行方向的车一起放行。
                var light = Junction.Light(!Ns, out var left);
                if (light != Signal.Green || left < Junction.WalkFlash + 1f || left + Junction.Yellow + Junction.Clear < seconds) return false;
            }
            else if (Held > 0f) return false;
            Promised = 2.4f;
            return true;
        }

        // 走到 u 这里、朝 way（正负 1）走，前面一步就是车身：先别走。
        public bool Blocked(float u, float way)
        {
            foreach (var across in Under)
                if ((across - u) * way > 0f && Mathf.Abs(across - u) < 2.2f) return true;
            return false;
        }

        // 灯在闪：已经在路上的人快走两步。
        public bool Hurry => Junction != null && !(Junction.Light(!Ns, out var left) == Signal.Green && left > Junction.WalkFlash);

        // 在路边等着过（每帧说一声），没灯的地方车会停下来让。
        internal void Ask(float now) => Asked = now;

        // 离路中央多远，带正负。
        public float Offset(Vector3 p) => (p.x - At.x) * Along.x + (p.z - At.z) * Along.z;
        internal float Aside(Vector3 p) => (p.x - At.x) * Road.x + (p.z - At.z) * Road.z;
    }

    // 把布局里的车道和斑马线整理成能开的路网。
    sealed class RoadNet
    {
        public const float Cruise = 9.5f;                          // 米/秒，城里的车速
        const float Sideways = 2.3f, Ease = 1.9f;                  // 过弯的横向加速度、提前收油的减速度
        const float CarWidth = 2.1f, BusWidth = 3.6f;              // 两条线离得比这近就算碰上
        // 校门前「学校前慢行」。
        static readonly (Vector3 At, float Radius, float Speed)[] Slow = { (new Vector3(0f, 0f, 80f), 30f, 5.6f) };

        public readonly List<Track> Tracks = new List<Track>();
        public readonly List<Junction> Junctions = new List<Junction>();
        public readonly List<Zebra> Zebras = new List<Zebra>();
        public readonly List<string> Problems = new List<string>();

        public RoadNet(IReadOnlyList<Layout> layouts)
        {
            var byKey = new Dictionary<string, Track>();
            var made = new List<(Track Track, Lane Lane, string Key)>();
            foreach (var l in layouts)
                foreach (var lane in l.Lanes)
                {
                    var t = Track.Make(lane.Id, lane.Points);
                    if (t == null) { Problems.Add($"{l.Key} 的车道 {lane.Id} 太短"); continue; }
                    Tracks.Add(t);
                    made.Add((t, lane, l.Key));
                    byKey[l.Key + "/" + lane.Id] = t;
                    if (!byKey.ContainsKey(lane.Id)) byKey[lane.Id] = t;
                }
            foreach (var (t, lane, key) in made)
                foreach (var next in lane.Next ?? Array.Empty<string>())
                    if (byKey.TryGetValue(key + "/" + next, out var to) || byKey.TryGetValue(next, out to)) Track.Link(t, to);
                    else Problems.Add($"{key} 的车道 {lane.Id} 接到不存在的 {next}");
            if (Tracks.Count == 0) return;

            JoinLoose();
            Lights(layouts);
            foreach (var t in Tracks) if (t.Zone != null && t.Turn > 45f) t.Tighten(4.4f);
            Merges();
            foreach (var j in Junctions) Clashes(j);
            foreach (var t in Tracks) Limits(t);
            Stripes(layouts);
            Blinds();
        }

        // 各件自己画的车道（站前的环形车道）两头是散的，接到最近的那条路上。
        void JoinLoose()
        {
            foreach (var t in new List<Track>(Tracks))
            {
                if (t.Next.Count == 0) JoinEnd(t);
                if (t.Prev.Count == 0) JoinStart(t);
            }
        }

        void JoinEnd(Track t)
        {
            Vector3 end = t.P[t.P.Length - 1], way = t.Heading(t.Length);
            foreach (var o in Tracks)
                if (o != t && Track.Flat(o.P[0] - end).magnitude < 1.5f && Vector3.Dot(o.Heading(0f), way) > 0.5f) { Track.Link(t, o); return; }
            if (!Beside(t, end, way, out var road, out var s, out var away)) return;
            var at = s + Mathf.Max(7f, away * 2.5f);
            if (at > road.Length - 12f) return;
            var rest = road.Split(at);
            Tracks.Add(rest);
            Bridge(t, rest, end, way, rest.P[0], rest.Heading(0f));
        }

        void JoinStart(Track t)
        {
            Vector3 start = t.P[0], way = t.Heading(0f);
            foreach (var o in Tracks)
                if (o != t && Track.Flat(o.P[o.P.Length - 1] - start).magnitude < 1.5f && Vector3.Dot(o.Heading(o.Length), way) > 0.5f) { Track.Link(o, t); return; }
            if (!Beside(t, start, way, out var road, out var s, out var away)) return;
            var at = s - Mathf.Max(7f, away * 2.5f);
            if (at < 12f) return;
            Tracks.Add(road.Split(at));
            Bridge(road, t, road.P[road.P.Length - 1], road.Heading(road.Length), start, way);
        }

        bool Beside(Track t, Vector3 at, Vector3 way, out Track road, out float s, out float away)
        {
            road = null;
            s = 0f;
            away = 9f;
            foreach (var o in Tracks)
            {
                if (o == t || o.Length < 40f) continue;
                var k = o.Nearest(at, out var d);
                if (d >= away || Vector3.Dot(o.Heading(k), way) < -0.2f) continue;
                road = o;
                s = k;
                away = d;
            }
            return road != null;
        }

        void Bridge(Track from, Track to, Vector3 a, Vector3 da, Vector3 b, Vector3 db)
        {
            var reach = Track.Flat(b - a).magnitude;
            if (reach < 0.5f) { Track.Link(from, to); return; }
            var points = new List<Vector3>();
            for (var k = 0; k <= 12; k++) points.Add(Track.Hermite(a, da * reach, b, db * reach, k / 12f));
            var link = Track.Make(from.Id + ">" + to.Id, points);
            Tracks.Add(link);
            Track.Link(from, link);
            Track.Link(link, to);
        }

        // 斑马线上写着同一个路口 id 的归一组；中间那些短的连接线是路口里面。
        void Lights(IReadOnlyList<Layout> layouts)
        {
            var groups = new Dictionary<string, List<Vector3>>();
            foreach (var l in layouts)
                foreach (var c in l.Crossings)
                    if (!string.IsNullOrEmpty(c.Light))
                    {
                        if (!groups.TryGetValue(c.Light, out var list)) groups[c.Light] = list = new List<Vector3>();
                        list.Add(c.Pos);
                    }
            foreach (var g in groups)
            {
                var centre = Vector3.zero;
                foreach (var p in g.Value) centre += p / g.Value.Count;
                var j = new Junction { Id = g.Key, Centre = centre, Lit = true };
                // 几个路口错开，沿一条路开过去不会一路全红。
                j.Time = Mathf.Repeat((centre.x + centre.z * 0.5f) / Cruise + Junctions.Count * 3f, Junction.Cycle);
                foreach (var t in Tracks)
                    if (t.Zone == null && t.Length < 40f && Track.Flat(t.At(t.Length / 2f) - centre).magnitude < 13f)
                    {
                        t.Zone = j;
                        j.Tracks.Add(t);
                    }
                if (j.Tracks.Count == 0) Problems.Add($"红绿灯 {g.Key} 附近没有路口里的车道");
                Junctions.Add(j);
            }
        }

        // 没有灯、但几条线并进同一条的地方：切出并线前的一小段，也按路口管，直行的先走。
        void Merges()
        {
            foreach (var t in new List<Track>(Tracks))
            {
                if (t.Prev.Count < 2 || t.Zone != null) continue;
                var loose = t.Prev.FindAll(p => p.Zone == null);
                if (loose.Count == 0 || loose.Count + t.Prev.FindAll(p => p.Zone != null && !p.Zone.Lit).Count < 2) continue;
                var j = new Junction { Id = "merge " + t.Id, Centre = t.P[0] };
                foreach (var p in loose)
                {
                    var last = p;
                    if (p.Length > 24f)
                    {
                        last = p.Split(p.Length - 9f);
                        Tracks.Add(last);
                    }
                    last.Zone = j;
                    j.Tracks.Add(last);
                }
                Junctions.Add(j);
            }
        }

        static void Clashes(Junction j)
        {
            foreach (var a in j.Tracks)
                foreach (var b in j.Tracks)
                {
                    // 同一个口子出来的几条线，靠跟车就分得开。
                    if (a == b || a.Prev.Exists(b.Prev.Contains)) continue;
                    if (Touch(a, b, CarWidth, out var narrow)) a.Clash.Add((b, narrow));
                    if (Touch(a, b, BusWidth, out var wide)) a.Wide.Add((b, wide));
                }
        }

        static bool Touch(Track a, Track b, float width, out float to)
        {
            to = -1f;
            foreach (var p in a.P)
            {
                var k = b.Nearest(p, out var away);
                if (away <= width) to = Mathf.Max(to, k);
            }
            if (to < 0f) return false;
            to = Mathf.Min(b.Length, to + 1f);
            return true;
        }

        static void Limits(Track t)
        {
            var n = t.P.Length;
            t.Limit = new float[n];
            for (var i = 0; i < n; i++)
            {
                var v = Cruise;
                // 曲率用前后各 3 米的方向差算，点距小的地方单点夹角太跳。
                var around = Mathf.Max(1, Mathf.RoundToInt(3f / t.Grid));
                int a = Mathf.Max(0, i - around), b = Mathf.Min(n - 1, i + around);
                if (b - a >= 2)
                {
                    var bend = Vector3.Angle(Track.Flat(t.P[a + 1] - t.P[a]), Track.Flat(t.P[b] - t.P[b - 1])) * Mathf.Deg2Rad / ((b - a - 1) * t.Grid);
                    if (bend > 0.004f) v = Mathf.Min(v, Mathf.Sqrt(Sideways / bend));
                }
                foreach (var z in Slow)
                    if (Track.Flat(t.P[i] - z.At).magnitude < z.Radius) v = Mathf.Min(v, z.Speed);
                t.Limit[i] = Mathf.Max(2.6f, v);
            }
            for (var i = n - 2; i >= 0; i--) t.Limit[i] = Mathf.Min(t.Limit[i], Mathf.Sqrt(t.Limit[i + 1] * t.Limit[i + 1] + 2f * Ease * t.Grid));
        }

        void Stripes(IReadOnlyList<Layout> layouts)
        {
            foreach (var l in layouts)
                foreach (var c in l.Crossings)
                {
                    Track near = null;
                    float at = 0f, best = 7f;
                    foreach (var t in Tracks)
                    {
                        if (t.Zone != null && Mathf.Abs(t.Turn) > 20f) continue;     // 转弯线的方向说明不了路的方向
                        var s = t.Nearest(c.Pos, out var away);
                        if (away >= best) continue;
                        best = away;
                        near = t;
                        at = s;
                    }
                    if (near == null) { Problems.Add($"{l.Key} 的斑马线 {c.Pos} 附近没有车道"); continue; }
                    var road = near.Heading(at);
                    road = Mathf.Abs(road.x) > Mathf.Abs(road.z) ? new Vector3(1f, 0f, 0f) : new Vector3(0f, 0f, 1f);
                    var z = new Zebra { At = c.Pos, Road = road, Along = new Vector3(road.z, 0f, road.x), Half = c.Width / 2f, Ns = road.z != 0f };
                    if (!string.IsNullOrEmpty(c.Light)) z.Junction = Junctions.Find(j => j.Id == c.Light);
                    Zebras.Add(z);
                    foreach (var t in Tracks)
                        for (var i = 0; i < t.P.Length - 1; i++)
                        {
                            float a = z.Aside(t.P[i]), b = z.Aside(t.P[i + 1]);
                            if (a * b > 0f || a == b) continue;
                            var k = a / (a - b);
                            var across = z.Offset(Vector3.Lerp(t.P[i], t.P[i + 1], k));
                            if (Mathf.Abs(across) < z.Reach + 0.5f) t.Zebras.Add(((i + k) * t.Grid, across, z));
                        }
                }
            foreach (var t in Tracks)
            {
                t.Zebras.Sort((a, b) => a.S.CompareTo(b.S));
                t.Stop = t.Length;
                if (!t.Next.Exists(n => n.Zone != null)) continue;
                // 停止线退到路口前那条斑马线的外面。
                foreach (var (s, _, z) in t.Zebras)
                    if (t.Length - s < 14f) { t.Stop = Mathf.Max(1f, s - z.Half - 1f); break; }
            }
        }

        // 走进去就出不来的车道，车不往那边拐。
        void Blinds()
        {
            for (var changed = true; changed;)
            {
                changed = false;
                foreach (var t in Tracks)
                    if (!t.Blind && t.Next.TrueForAll(n => n.Blind)) t.Blind = changed = true;
            }
        }
    }

    // ---------------------------------------------------------------- 车

    sealed class CarKind
    {
        public string Id;
        public float Length = 4.2f, Width = 1.75f, Height = 1.5f, Base = 2.6f, Nose = 0.8f;   // Base 轴距，Nose 车头到前轴
        public float Weight = 1f, Push = 2f, Pace = 1f;                                      // 出现的机会、加速度、比限速快慢
    }

    sealed class Car
    {
        public CarKind Kind;
        public int Seed;
        public readonly List<Track> Way = new List<Track>();   // 尾巴还压着的、正在开的、接下来要开的
        public int On;                                         // 车头在 Way 的第几条
        public float S, Speed, Push;                           // 车头在那条上的位置；现在的加速度
        public float Mood = 1f;                                // 这个司机比别人快慢一点
        public Track Granted;                                  // 路口已经放行的那段
        public float Waited, Blocked;                          // 停了多久；被玩家挡住多久
        public float LeadGap, LeadSpeed;                       // 前车的车尾离我的车头多远、开多快
        public Zebra Yields;                                   // 正在让哪条斑马线
        public int Blinker;                                    // -1 左 0 没打 1 右
        public bool Brakes;
        public Vector3 At;                                     // 车身中心，地面
        public Vector3 Forward = Vector3.forward;
        public BusRun Bus;
        public object Body;                                    // 画面那边的东西

        public Track Lane => Way[On];
        public float Length => Kind.Length;
        public bool Long => Kind.Length > 7f;

        // 车头前面 ahead 米处（负的是车头后面）。
        public Vector3 Point(float ahead)
        {
            var i = On;
            var s = S + ahead;
            while (s < 0f && i > 0) s += Way[--i].Length;
            while (s > Way[i].Length && i < Way.Count - 1) s -= Way[i++].Length;
            var t = Way[i];
            if (s < 0f) return t.P[0] + t.Heading(0f) * s;
            return s > t.Length ? t.P[t.P.Length - 1] + t.Heading(t.Length) * (s - t.Length) : t.At(s);
        }

        // 前后轴的中点压着车道中线走，车身自然跟着弯；长车拐弯时头和尾都甩在线外面，不会切到人行道上。
        public void Settle()
        {
            Vector3 front = Point(-Kind.Nose), rear = Point(-Kind.Nose - Kind.Base);
            var d = Track.Flat(front - rear);
            if (d.sqrMagnitude > 0.01f) Forward = d.normalized;
            var middle = Vector3.Lerp((front + rear) / 2f, Point(-Kind.Nose - Kind.Base / 2f), 0.85f);
            At = middle + Forward * (Kind.Nose + Kind.Base / 2f - Kind.Length / 2f);
        }
    }

    // 公交的班次：按顺序去下一站，停下、开门、等人、关门。
    sealed class BusRun
    {
        public int Target;
        public float Dwell;        // 还要停多久，大于 0 是停着
        public float Doors;        // 门开了多少 0–1
    }

    sealed class BusStop
    {
        public Track Track;
        public float S;
        public Vector3 At;
        public float[] Toll;       // 从每条车道开头开到这一站还有多远，选路用
    }

    // 路上的人，给车看的。
    struct Afoot
    {
        public Vector3 At, Velocity;
        public bool Free;          // 玩家和跟着他的人：不一定走斑马线，在路上哪里都要让
    }

    // 车流本身：不碰场景物体，只算谁在哪、开多快。
    sealed class RoadTraffic
    {
        const float Comfort = 2.6f, Hardest = 8f;     // 舒服的刹车、急刹
        const float Gap = 2f, Headway = 1.15f;        // 停下时车距、行驶中的跟车时距
        const float Lane = 1.45f;                     // 人离车道中线近过这个就挡路

        public readonly RoadNet Net;
        public readonly List<Car> Cars = new List<Car>();
        public readonly List<BusStop> Stops = new List<BusStop>();
        readonly Random dice;
        readonly List<Track> roads = new List<Track>();    // 能放车的路段
        float roadLength;

        public float Now { get; private set; }

        public RoadTraffic(RoadNet net, int seed)
        {
            Net = net;
            dice = new Random(seed);
            foreach (var t in net.Tracks)
                if (t.Zone == null && !t.Blind && t.Length > 18f) { roads.Add(t); roadLength += t.Length; }
        }

        public float RoadLength => roadLength;

        // ---------------------------------------------------------------- 放车、收车

        // 在路上随便找个空当；ok 说这个位置行不行（镜头外、够远）。
        public Car Put(CarKind kind, Func<Vector3, bool> ok, int tries = 12)
        {
            for (var n = 0; n < tries && roads.Count > 0; n++)
            {
                var r = (float)dice.NextDouble() * roadLength;
                var i = 0;
                while (i < roads.Count - 1 && r > roads[i].Length) r -= roads[i++].Length;
                var t = roads[i];
                var s = Mathf.Lerp(kind.Length + 1f, Mathf.Max(kind.Length + 1f, Mathf.Min(t.Stop, t.Length) - 6f), (float)dice.NextDouble());
                if (!Vacant(t, s - kind.Length - 7f, s + 9f) || ok != null && !ok(t.At(s - kind.Length / 2f))) continue;
                var car = new Car
                {
                    Kind = kind, Seed = dice.Next(), S = s, Mood = Mathf.Lerp(0.86f, 1.08f, (float)dice.NextDouble()) * kind.Pace,
                };
                car.Way.Add(t);
                car.Speed = t.LimitAt(s) * 0.7f;
                Cars.Add(car);
                Plan(car);
                car.Settle();
                Mark(car);
                return car;
            }
            return null;
        }

        static bool Vacant(Track t, float from, float to)
        {
            foreach (var (rear, front, _) in t.Taken) if (front > from && rear < to) return false;
            return true;
        }

        // 有车离开路面（收走、开出断头路）时。
        public Action<Car> Left;

        public void Remove(Car car)
        {
            Release(car);
            Cars.Remove(car);
            Left?.Invoke(car);
        }

        static void Release(Car car)
        {
            car.Granted?.Zone.Inside.Remove(car);
            car.Granted = null;
        }

        // ---------------------------------------------------------------- 公交站

        public void AddStop(Vector3 at)
        {
            Track best = null;
            float s = 0f, near = 9f;
            foreach (var t in Net.Tracks)
            {
                if (t.Zone != null || t.Blind) continue;
                var k = t.Nearest(at, out var away);
                // 站牌在路的右边：在左边的是对面那条车道。
                var right = Vector3.Cross(Vector3.up, t.Heading(k));
                if (Vector3.Dot(Track.Flat(at - t.At(k)), right) < -1f) away += 3f;
                if (away >= near) continue;
                near = away;
                best = t;
                s = k;
            }
            if (best == null || Stops.Exists(x => x.Track == best && Mathf.Abs(x.S - s) < 15f)) return;
            var stop = new BusStop { Track = best, S = Mathf.Clamp(s + 5f, 12f, Mathf.Max(12f, best.Stop - 2f)), At = at };
            Stops.Add(stop);
            stop.Toll = Tolls(best);
        }

        // 从 goal 倒着铺一遍最短路。
        float[] Tolls(Track goal)
        {
            var toll = new float[Net.Tracks.Count];
            for (var i = 0; i < toll.Length; i++) toll[i] = float.MaxValue;
            var open = new List<Track> { goal };
            toll[Net.Tracks.IndexOf(goal)] = 0f;
            while (open.Count > 0)
            {
                var k = 0;
                for (var i = 1; i < open.Count; i++) if (toll[Net.Tracks.IndexOf(open[i])] < toll[Net.Tracks.IndexOf(open[k])]) k = i;
                var t = open[k];
                open.RemoveAt(k);
                var here = toll[Net.Tracks.IndexOf(t)];
                foreach (var p in t.Prev)
                {
                    var i = Net.Tracks.IndexOf(p);
                    if (here + p.Length >= toll[i]) continue;
                    toll[i] = here + p.Length;
                    open.Add(p);
                }
            }
            return toll;
        }

        // ---------------------------------------------------------------- 选路

        // 保证前面至少看得到 45 米。
        void Plan(Car car)
        {
            var seen = car.Lane.Length - car.S;
            for (var i = car.On + 1; i < car.Way.Count; i++) seen += car.Way[i].Length;
            while (seen < 45f)
            {
                var last = car.Way[car.Way.Count - 1];
                var next = Choose(car, last);
                if (next == null) return;
                car.Way.Add(next);
                seen += next.Length;
            }
        }

        Track Choose(Car car, Track from)
        {
            if (from.Next.Count == 0) return null;
            if (from.Next.Count == 1) return from.Next[0];
            if (car.Bus != null && Stops.Count > 0)
            {
                var toll = Stops[car.Bus.Target].Toll;
                Track best = null;
                var least = float.MaxValue;
                foreach (var n in from.Next)
                {
                    var c = toll[Net.Tracks.IndexOf(n)];
                    if (c >= least) continue;
                    least = c;
                    best = n;
                }
                if (best != null) return best;
            }
            var total = 0f;
            foreach (var n in from.Next) total += Taste(n);
            if (total <= 0f) return from.Next[0];
            var r = (float)dice.NextDouble() * total;
            foreach (var n in from.Next)
            {
                r -= Taste(n);
                if (r <= 0f) return n;
            }
            return from.Next[from.Next.Count - 1];
        }

        static float Taste(Track t)
        {
            if (t.Blind) return 0f;
            var straight = Mathf.Abs(t.Turn) < 25f;
            // 前面堵着就少往那边去。
            var crowd = 1f;
            foreach (var n in t.Next) crowd += n.Taken.Count * 12f / Mathf.Max(20f, n.Length);
            return (straight ? 1f : t.Turn > 0f ? 0.62f : 0.42f) / crowd;
        }

        // ---------------------------------------------------------------- 每帧

        public void Step(float dt, IReadOnlyList<Afoot> people)
        {
            Now += dt;
            foreach (var j in Net.Junctions) j.Time = Mathf.Repeat(j.Time + dt, Junction.Cycle);
            Watch(dt, people);
            for (var i = 0; i < Net.Tracks.Count; i++) Net.Tracks[i].Taken.Clear();
            for (var i = 0; i < Cars.Count; i++) Mark(Cars[i]);
            for (var i = 0; i < Cars.Count; i++) Drive(Cars[i], dt, people);
            for (var i = Cars.Count - 1; i >= 0; i--)
                if (Cars[i].S > Cars[i].Lane.Length + Cars[i].Length + 1f) Remove(Cars[i]);     // 开出了断头路
        }

        // 车身压着哪几条车道的哪一段。
        static void Mark(Car car)
        {
            float front = car.S, rear = car.S - car.Length;
            car.Lane.Taken.Add((Mathf.Max(rear, 0f), Mathf.Min(front, car.Lane.Length), car));
            for (var i = car.On - 1; i >= 0 && rear < 0f; i--)
            {
                var t = car.Way[i];
                rear += t.Length;
                t.Taken.Add((Mathf.Max(rear, 0f), t.Length, car));
            }
        }

        // 斑马线上有谁、路边有没有人等。
        void Watch(float dt, IReadOnlyList<Afoot> people)
        {
            for (var i = 0; i < Net.Zebras.Count; i++)
            {
                var z = Net.Zebras[i];
                z.On.Clear();
                z.Under.Clear();
                z.Threat = false;
                z.Held = Mathf.Max(0f, z.Held - dt);
                z.Promised = Mathf.Max(0f, z.Promised - dt);
                for (var k = 0; k < people.Count; k++)
                {
                    var p = people[k];
                    var aside = z.Aside(p.At);
                    if (aside > z.Half + 1f || aside < -z.Half - 1f) continue;
                    var u = z.Offset(p.At);
                    if (u > z.Reach + 1.6f || u < -z.Reach - 1.6f) continue;
                    var speed = p.Velocity.x * z.Along.x + p.Velocity.z * z.Along.z;
                    // 站在路边不动的不算，等红灯的、聊天的都在那里。
                    if (Mathf.Abs(u) < z.Reach + (Mathf.Abs(speed) > 0.3f ? 0.6f : 0.1f)) z.On.Add((u, speed));
                    // 玩家站在线头上朝着马路走，也算要过。
                    else if (p.Free && z.Junction == null && speed * u < -0.5f) z.Ask(Now);
                }
            }
        }

        void Drive(Car car, float dt, IReadOnlyList<Afoot> people)
        {
            var kind = car.Kind;
            var v = car.Speed;
            var lane = car.Lane;
            var look = Mathf.Min(44f, v * v / (2f * Comfort) + v * 1.6f + 9f);

            // 限速：眼前的，和前面弯道要求现在就开始收油的。
            var top = RoadNet.Cruise * car.Mood;
            var ahead = -car.S;
            for (var i = car.On; i < car.Way.Count && ahead < look; i++)
            {
                var t = car.Way[i];
                var here = i == car.On ? t.LimitAt(car.S) : Mathf.Sqrt(t.Limit[0] * t.Limit[0] + 3.6f * Mathf.Max(0f, ahead));
                top = Mathf.Min(top, here * Mathf.Min(car.Mood, 1.04f));
                ahead += t.Length;
            }
            var push = kind.Push * (1f - Mathf.Pow(v / Mathf.Max(top, 0.5f), 4f));

            push = Mathf.Min(push, BehindOthers(car, v, look));
            push = Mathf.Min(push, AtJunction(car, v, look, dt));
            push = Mathf.Min(push, AtZebras(car, v, look, dt));
            push = Mathf.Min(push, ForPeople(car, v, look, dt, people));
            if (car.Bus != null) push = Mathf.Min(push, ForStop(car, v, look, dt));

            push = Mathf.Clamp(push, -Hardest, kind.Push);
            // 踏板不会一帧踩到底，车身的点头才像真的；急刹除外。
            car.Push = push < -4f ? push : Mathf.MoveTowards(car.Push, push, 9f * dt);
            v = Mathf.Max(0f, v + car.Push * dt);
            if (v < 0.12f && push <= 0.02f) v = 0f;
            car.Speed = v;
            car.Waited = v < 0.2f ? car.Waited + dt : 0f;
            car.Brakes = car.Push < -0.7f || v < 0.1f;
            car.S += v * dt;
            while (car.S > car.Lane.Length && car.On < car.Way.Count - 1)
            {
                car.S -= car.Lane.Length;
                car.On++;
            }
            if (car.On > 0) Behind(car);
            Plan(car);
            car.Settle();
            Signal(car);
        }

        // 尾巴离开的车道丢掉；车尾出了路口，把放行还回去。
        static void Behind(Car car)
        {
            var rear = car.S - car.Length - 1f;
            var keep = car.On;
            while (keep > 0 && rear < 0f) rear += car.Way[--keep].Length;
            if (car.Granted != null && car.Way.IndexOf(car.Granted) < keep) Release(car);
            // 多留一条：后轴在车尾前面，但拐弯出来时要用到前一条的方向。
            keep = Mathf.Max(0, keep - 1);
            if (keep == 0) return;
            car.Way.RemoveRange(0, keep);
            car.On -= keep;
        }

        // 智能驾驶模型：前面 gap 米处有个速度 other 的东西。
        static float Follow(float v, float other, float gap, float spare, float push)
        {
            if (gap < 0.05f) return -Hardest;
            var want = spare + Mathf.Max(0f, v * Headway + v * (v - other) / (2f * Mathf.Sqrt(push * Comfort)));
            var r = want / gap;
            return push * (1f - r * r);
        }

        // 停在前面 gap 米处。
        static float Halt(float v, float gap, float push)
        {
            if (gap <= 0.15f) return v > 0.4f ? -Hardest : -Comfort;
            // 需要的减速度够小就先不管，临近了再均匀刹住。
            var need = v * v / (2f * gap);
            if (need < 1.3f && gap > 3f) return push;
            if (v < 0.9f * Mathf.Sqrt(gap)) return Mathf.Min(push, 0.7f);      // 停早了，往前挪到线上
            return -Mathf.Max(need * 1.06f, gap < 1.2f && v > 0.5f ? 1.5f : 0f);
        }

        float BehindOthers(Car car, float v, float look)
        {
            var push = car.Kind.Push;
            var least = push;
            var d = -car.S;
            car.LeadGap = 99f;
            for (var i = car.On; i < car.Way.Count && d < look; i++)
            {
                var t = car.Way[i];
                var found = false;
                for (var k = 0; k < t.Taken.Count; k++)
                {
                    var (rear, front, other) = t.Taken[k];
                    if (other == car || d + front < 0.01f) continue;
                    var gap = d + rear;
                    if (gap < -car.Length) continue;      // 在我后面
                    if (gap < 0f && Vector3.Dot(other.At - car.At, car.Forward) < 0f) continue;
                    least = Mathf.Min(least, Follow(v, other.Speed, gap, Gap, push));
                    if (gap < car.LeadGap) { car.LeadGap = gap; car.LeadSpeed = other.Speed; }
                    found = true;
                }
                // 同一个口子分出去的车，尾巴还没让开。
                if (t.Zone != null && i > 0)
                    foreach (var sibling in car.Way[i - 1].Next)
                    {
                        if (sibling == t) continue;
                        for (var k = 0; k < sibling.Taken.Count; k++)
                        {
                            var (rear, _, other) = sibling.Taken[k];
                            if (other == car || rear > 7f || d + rear < 0f) continue;
                            if (Track.Flat(sibling.At(rear) - t.At(rear)).sqrMagnitude > 4.4f) continue;
                            least = Mathf.Min(least, Follow(v, other.Speed, d + rear, Gap, push));
                        }
                    }
                if (found) break;
                d += t.Length;
            }
            return least;
        }

        // 前面的路口：放行了才过停止线。
        float AtJunction(Car car, float v, float look, float dt)
        {
            var d = -car.S;
            for (var i = car.On; i < car.Way.Count - 1 && d < look; i++)
            {
                Track t = car.Way[i], into = car.Way[i + 1];
                if (into.Zone != null && into != car.Granted && into.Zone != t.Zone)
                {
                    var line = d + t.Stop;
                    // 已经压过线了（黄灯没刹住）：走完。
                    if (line < -1.5f && i == car.On || FirstInLine(car, t, into.Zone, i == car.On ? car.S : 0f) && Enter(car, t, into, v, line))
                    {
                        Release(car);
                        car.Granted = into;
                        into.Zone.Inside.Add(car);
                        return car.Kind.Push;
                    }
                    return Halt(v, line, car.Kind.Push);
                }
                d += t.Length;
            }
            return car.Kind.Push;
        }

        // 前面没有还没放行的车。后车先拿到放行的话，两辆会互相等死。
        static bool FirstInLine(Car car, Track t, Junction j, float s)
        {
            for (var k = 0; k < t.Taken.Count; k++)
            {
                var (_, front, other) = t.Taken[k];
                if (other != car && front > s && (other.Granted == null || other.Granted.Zone != j)) return false;
            }
            return true;
        }

        bool Enter(Car car, Track from, Track into, float v, float line)
        {
            // 离得还远，不急着问。
            if (line > v * v / (2f * 1.6f) + 5f) return false;
            var j = into.Zone;
            if (j.Lit)
            {
                var light = j.Light(from.Ns, out _);
                if (light == global::SystemPrompt.World.Signal.Red) return false;
                if (light == global::SystemPrompt.World.Signal.Yellow)
                {
                    // 刹得住就停；在线上等着左转的，趁黄灯走掉。
                    var stoppable = v * v / (2f * Mathf.Max(line, 0.1f)) < 3.4f;
                    if (stoppable && !(car.Waited > 2f && into.Turn < -40f)) return false;
                }
            }
            for (var i = 0; i < j.Inside.Count; i++)
            {
                var other = j.Inside[i];
                if (other == car || other.Granted == into) continue;
                foreach (var c in car.Long || other.Long ? into.Wide : into.Clash)
                    if (c.Other == other.Granted && !Past(other, c.Other, c.OtherTo)) return false;
            }
            if (!Room(car, into)) return false;
            for (var i = 0; i < Cars.Count; i++)
            {
                var other = Cars[i];
                if (other == car || other.Granted != null && other.Granted.Zone == j) continue;
                if (First(car, from, into, other, j)) return false;
            }
            return true;
        }

        // other 的车尾过了 to。
        static bool Past(Car other, Track t, float to)
        {
            var i = other.Way.IndexOf(t);
            if (i < 0) return true;
            if (i > other.On) return false;
            var rear = other.S - other.Length;
            for (var k = other.On; k > i; k--) rear += other.Way[k - 1].Length;
            return rear > to;
        }

        // 出了路口有没有地方停，别堵在路口中间。
        static bool Room(Car car, Track into)
        {
            var i = car.Way.IndexOf(into);
            if (i < 0 || i + 1 >= car.Way.Count) return true;
            var exit = car.Way[i + 1];
            var need = car.Length + 2.5f;
            foreach (var (s, _, z) in exit.Zebras) if (s < 8f) need += s + z.Half;      // 出口的斑马线上也不能停
            for (var k = 0; k < exit.Taken.Count; k++)
            {
                var (rear, _, other) = exit.Taken[k];
                if (other != car && rear < need && other.Speed < 2f) return false;
            }
            return true;
        }

        // 对面那辆该先走：直行让过左转、大路让过小路；一样的话离得近的先走，等久了的也先走。
        bool First(Car car, Track from, Track into, Car other, Junction j)
        {
            for (int i = other.On, n = Mathf.Min(other.Way.Count - 1, other.On + 2); i < n; i++)
            {
                var t = other.Way[i + 1];
                if (t.Zone != j) continue;
                var clash = false;
                foreach (var c in car.Long || other.Long ? into.Wide : into.Clash) clash |= c.Other == t;
                if (!clash) return false;
                if (j.Lit && j.Light(other.Way[i].Ns, out _) != global::SystemPrompt.World.Signal.Green) return false;
                var d = other.Way[i].Stop - other.S;
                for (var k = other.On; k < i; k++) d += other.Way[k].Length;
                var soon = d / Mathf.Max(other.Speed, 2.5f);
                if (soon > 3.4f || other.Waited > 0.5f && other.Yields != null) return false;
                float mine = Rank(into, car), its = Rank(t, other);
                return its > mine || Mathf.Approximately(its, mine) && (d < from.Stop - car.S || other.Waited > car.Waited);
            }
            return false;
        }

        static float Rank(Track t, Car car) => (Mathf.Abs(t.Turn) < 25f ? 3f : t.Turn > 0f ? 2f : 1f) + (car.Waited > 14f ? 3f : 0f);

        float AtZebras(Car car, float v, float look, float dt)
        {
            var least = car.Kind.Push;
            Zebra yields = null;
            var d = -car.S;
            var from = car.On;
            while (from > 0 && d > -car.Length) d -= car.Way[--from].Length;      // 尾巴底下的也算
            for (var i = from; i < car.Way.Count && d < look; i++)
            {
                var t = car.Way[i];
                foreach (var (s, across, z) in t.Zebras)
                {
                    var edge = d + s - z.Half;                 // 到斑马线近边
                    if (edge > look) continue;
                    if (edge < -0.3f)
                    {
                        // 已经压上去了：开走，走完之前别让人上来。堵在上面不动的，人从别的车道照走，到它跟前再停。
                        if (edge + z.Half * 2f + car.Length > -0.5f)
                        {
                            z.Threat |= v > 0.4f;
                            z.Under.Add(across);
                        }
                        continue;
                    }
                    var need = v * v / (2f * Mathf.Max(edge - 0.6f, 0.05f));
                    if (need > 2.4f) z.Threat = true;
                    var give = need < 4.6f && (z.Promised > 0f || z.Junction == null && z.Held <= 0f && Now - z.Asked < 0.35f);
                    give |= z.On.Count > 0 && Crossing(z, across, edge, v, car.Length);
                    // 线那边堵着、过去就得停在线上：先停在外面。
                    var full = car.LeadSpeed < 1.5f && car.LeadGap > edge && car.LeadGap - edge - z.Half * 2f < car.Length + 0.8f;
                    if (give) yields = z;
                    if (give || full) least = Mathf.Min(least, Halt(v, edge - 0.9f, car.Kind.Push));
                }
                d += t.Length;
            }
            // 人一拨接一拨，车等了太久：请后面的人等一等，放几辆过去。
            if (yields != null && yields.Junction == null && car.Waited > 9f) yields.Held = Mathf.Max(yields.Held, 4.5f);
            car.Yields = yields;
            return least;
        }

        // 我开过去的这段时间里，线上有没有人在我这条道上，或者会走进来。
        static bool Crossing(Zebra z, float across, float edge, float v, float length)
        {
            const float clear = 1.65f;              // 人离车道中线多远才不碍事
            var pace = Mathf.Max(v, 2.2f);
            float comes = edge / pace - 0.7f, gone = (edge + z.Half * 2f + length) / pace + 0.6f;
            for (var i = 0; i < z.On.Count; i++)
            {
                var (u, speed) = z.On[i];
                var off = u - across;
                var leaving = off * speed > 0f;
                if (Mathf.Abs(off) < clear && !(leaving && Mathf.Abs(off) > 1.25f)) return true;
                if (leaving || Mathf.Abs(speed) < 0.1f) continue;
                float enters = (Mathf.Abs(off) - clear) / Mathf.Abs(speed), leaves = (Mathf.Abs(off) + clear) / Mathf.Abs(speed);
                if (enters < gone && leaves > comes) return true;
            }
            return false;
        }

        // 不走斑马线的人（玩家）站在路中间：停下来等。
        float ForPeople(Car car, float v, float look, float dt, IReadOnlyList<Afoot> people)
        {
            var least = car.Kind.Push;
            var held = false;
            for (var k = 0; k < people.Count; k++)
            {
                if (!people[k].Free) continue;
                var to = Track.Flat(people[k].At - car.At);
                if (to.sqrMagnitude > (look + 8f) * (look + 8f) || Vector3.Dot(to, car.Forward) < 0f) continue;
                var velocity = Track.Flat(people[k].Velocity);
                for (var d = 0.4f; d < look; d += 1.2f)
                {
                    var p = car.Point(d);
                    var off = Track.Flat(people[k].At - p);
                    // 朝车道跑过来的，按到达时的位置看。
                    var then = off + velocity * Mathf.Min(1f, d / Mathf.Max(v, 3f));
                    if (Mathf.Min(off.sqrMagnitude, then.sqrMagnitude) > Lane * Lane) continue;
                    least = Mathf.Min(least, Halt(v, d - 1.5f, car.Kind.Push));
                    held |= v < 0.6f;
                    break;
                }
            }
            car.Blocked = held ? car.Blocked + dt : 0f;
            return least;
        }

        float ForStop(Car car, float v, float look, float dt)
        {
            var bus = car.Bus;
            if (Stops.Count == 0) return car.Kind.Push;
            if (bus.Dwell > 0f)
            {
                bus.Dwell -= dt;
                bus.Doors = Mathf.MoveTowards(bus.Doors, bus.Dwell > 1.6f ? 1f : 0f, dt / 1.1f);
                if (bus.Dwell > 0f) return -Comfort;
                bus.Doors = 0f;
                bus.Target = (bus.Target + 1) % Stops.Count;
                // 后面的路按下一站重新选；已经放行的路口不能改。
                var keep = Mathf.Max(car.On, car.Granted != null ? car.Way.IndexOf(car.Granted) : 0) + 1;
                if (keep < car.Way.Count) car.Way.RemoveRange(keep, car.Way.Count - keep);
                Plan(car);
                return car.Kind.Push;
            }
            var stop = Stops[bus.Target];
            var d = -car.S;
            for (var i = car.On; i < car.Way.Count && d < look; i++)
            {
                if (car.Way[i] == stop.Track)
                {
                    var gap = d + stop.S;
                    if (gap < -1.5f) { d += car.Way[i].Length; continue; }       // 刚好错过，兜一圈再来
                    if (gap < 0.9f && v < 0.25f) bus.Dwell = 8.5f;
                    return Halt(v, gap, car.Kind.Push);
                }
                d += car.Way[i].Length;
            }
            return car.Kind.Push;
        }

        // 快到路口或正在拐弯时打灯；公交出站也打。
        void Signal(Car car)
        {
            car.Blinker = 0;
            var d = -car.S;
            for (var i = car.On; i < car.Way.Count && d < 26f; i++)
            {
                var t = car.Way[i];
                if (t.Zone != null && Mathf.Abs(t.Turn) > 25f) { car.Blinker = t.Turn > 0f ? 1 : -1; return; }
                d += t.Length;
            }
            if (car.Bus != null && car.Bus.Dwell > 0f) car.Blinker = car.Bus.Dwell < 2.5f ? -1 : 1;
        }
    }

    // ---------------------------------------------------------------- 画面

    // 车流的样子：每辆车一件 PropObject，轮子转、车灯亮、公交开门；还有红绿灯和电车。车怎么开在 RoadTraffic 里。
    sealed class Streets : IDisposable
    {
        internal const string Folder = "vehicles";
        const string BusId = "bus_city", TaxiId = "car_taxi";
        const int Buses = 2;

        // 出现的机会、加速度、比限速快慢。
        static readonly (string Id, float Weight, float Push, float Pace)[] Cast =
        {
            ("car_kei", 5f, 2.1f, 1f), ("car_sedan", 5f, 2.2f, 1.02f), (TaxiId, 3f, 2.3f, 1.05f), ("car_van", 2f, 1.9f, 0.98f), ("truck_small", 2f, 1.5f, 0.93f),
            ("scooter", 2f, 2.4f, 1f), ("car_ice", 0.4f, 1.5f, 0.8f), ("car_police", 0.4f, 2.1f, 0.95f), (BusId, 0f, 1.1f, 0.88f),
        };

        // 几点路上一共有多少辆，中间按时间过渡。大约一半在眼前这几条街上。
        static readonly (int At, int Cars)[] Hours =
        {
            (0, 16), (60, 10), (180, 5), (300, 6), (390, 16), (450, 30), (510, 40), (600, 34), (960, 34), (1050, 40), (1170, 38), (1260, 28), (1380, 20), (1440, 16),
        };

        // 离玩家这么近的车才挡人；这么远以内的坐着骑车的人。
        const float Solid = 30f, Riders = 55f;

        readonly CityLife owner;
        readonly Life life;
        readonly Town town;
        readonly RoadTraffic roads;
        readonly List<Afoot> feet = new List<Afoot>();
        readonly List<CarKind> kinds = new List<CarKind>();
        readonly Dictionary<string, Stack<CarBody>> garage = new Dictionary<string, Stack<CarBody>>();
        readonly Dictionary<string, GameObject> plains = new Dictionary<string, GameObject>();
        readonly List<CarBody> all = new List<CarBody>();
        readonly List<PropObject> parked = new List<PropObject>();
        readonly List<(float Away, Car Car)> lit = new List<(float, Car)>();
        readonly SignalLights signals;
        CarKind bus;
        Transform holder;
        Beams beams;
        Train local, express;
        bool ready, loading;
        float tend, now;
        readonly string stays = "";      // 什么时候电车停在站里不走（Layout.Train）
        bool? told;                      // 剧情里说了停着、开走，说完话之前听剧情的

        public Streets(CityLife owner, Life life)
        {
            this.owner = owner;
            this.life = life;
            town = life.Town;
            roads = town.Roads;
            signals = new SignalLights(roads.Net);
            roads.Left = car => Undress(car);
            foreach (var l in town.Layouts)
            {
                foreach (var (at, _) in l.BusBays) roads.AddStop(at);
                foreach (var p in l.Props) if (p.Id == "bus_stop") roads.AddStop(p.Pos);
                if (l.Train != "") stays = l.Train;
            }
        }

        // 电车停稳、站台那一侧的门开着。
        public bool TrainWaiting => local != null && local.Waiting;

        // 站台边那趟车的门开了多少，站台安全门跟着它开。
        public float TrainDoors => local != null ? local.Doors : 0f;

        // 剧情里让站台边那趟车停着（true）、关门开走（false），null 是说完了，照常跑。
        public void Order(bool? stay)
        {
            told = stay;
            if (local == null || stay == null) return;
            if (stay.Value) local.Keep(true);
            else local.Leave();
        }

        void Dispatch()
        {
            if (told != null) return;
            var stay = stays != "" && town.Holds(stays);
            if (stay && !local.Kept) local.Keep(local.Away(town.Hero.At) > 90f);      // 人已经在站台上了，就看着它开进来
            else if (!stay) local.Kept = false;
        }

        // ---------------------------------------------------------------- 读模型

        public async Awaitable Ready()
        {
            while (loading) await Awaitable.NextFrameAsync();
            if (life.Root == null) return;
            signals.Wire((owner.World as OpenWorld)?.Assets?.Piece(Places.Roads));
            if (ready) return;
            loading = true;
            try { await Load(); }
            finally { loading = false; }
        }

        async Awaitable Load()
        {
            holder = new GameObject("Traffic").transform;
            holder.SetParent(life.Root, false);
            beams = new Beams(holder);
            foreach (var (id, weight, push, pace) in Cast)
            {
                var body = await Build(id);
                if (holder == null) return;
                if (body == null) continue;
                var kind = new CarKind { Id = id, Weight = weight, Push = push, Pace = pace };
                body.Measure(kind);
                Park(body);
                if (id == BusId) bus = kind;
                else kinds.Add(kind);
            }
            var stop = (owner.World as OpenWorld)?.FindSpot("station:train_stop") ?? Spot("train_stop");
            local = await Train.Make(this, -235f, -1f, stop?.Pos);
            express = await Train.Make(this, -239f, 1f, null);
            if (holder == null) return;
            ready = true;
        }

        Spot Spot(string id)
        {
            foreach (var l in town.Layouts)
                foreach (var s in l.Spots) if (s.Id == id) return s;
            return null;
        }

        internal async Awaitable<CarBody> Build(string id)
        {
            var load = Resources.LoadAsync<GameObject>(LayoutReader.Root + Folder + "/" + id + "_far");
            var prop = await PropObject.MakeAsync(id, holder, Vector3.zero, 0f);
            await Awaitable.FromAsyncOperation(load);
            if (prop == null) return null;
            if (holder == null) { prop.Dispose(); return null; }
            if (load.asset is GameObject far) plains[id] = far;
            else Debug.LogError($"找不到模型 Resources/{LayoutReader.Root}{Folder}/{id}_far.fbx：远处的车只好用正式模型");
            return Fit(id, prop);
        }

        CarBody Fit(string id, PropObject prop)
        {
            plains.TryGetValue(id, out var far);
            var body = new CarBody(prop, far);
            all.Add(body);
            return body;
        }

        void Park(CarBody body)
        {
            body.Root.gameObject.SetActive(false);
            var id = body.Prop.Def.Id;
            if (!garage.TryGetValue(id, out var spare)) garage[id] = spare = new Stack<CarBody>();
            spare.Push(body);
        }

        CarBody Dress(Car car)
        {
            CarBody body;
            if (garage.TryGetValue(car.Kind.Id, out var spare) && spare.Count > 0) body = spare.Pop();
            else
            {
                var prop = PropObject.Make(car.Kind.Id, holder, Vector3.zero, 0f);
                if (prop == null) return null;
                body = Fit(car.Kind.Id, prop);
            }
            var paints = body.Prop.Def.Paints;
            // 头一种颜色多一些：街上白车最多。
            if (paints.Length > 0) body.Paint(paints[Mathf.Max(0, car.Seed % (paints.Length + 2) - 2)]);
            body.Root.gameObject.SetActive(true);
            body.Fresh(car.Seed);
            car.Body = body;
            return body;
        }

        void Undress(Car car)
        {
            if (!(car.Body is CarBody body)) return;
            car.Body = null;
            Dismount(body);
            Dim(body);
            Park(body);
        }

        // ---------------------------------------------------------------- 每帧

        public void Step(float dt)
        {
            if (!ready) return;
            now += dt;
            Feet();
            roads.Step(dt, feet);
            if ((tend -= dt) <= 0f)
            {
                tend = 0.4f;
                Tend();
                Dispatch();
            }
            var night = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.16f, 0.42f, town.Night));
            beams.Begin(town.Eye.At);
            for (var i = 0; i < roads.Cars.Count; i++) Draw(roads.Cars[i], night, dt);
            Headlights(night);
            local.Step(dt, town, owner, night, beams);
            express.Step(dt, town, owner, night, beams);
            beams.End();
            signals.Step();
        }

        void Feet()
        {
            feet.Clear();
            for (var i = -2; i < town.People.Count; i++)
            {
                var p = i == -2 ? town.Hero : i == -1 ? town.Friend : town.People[i];
                // 天桥上的不算。
                if (p == null || p.At.y > 2.5f) continue;
                feet.Add(new Afoot { At = p.At, Velocity = p.Velocity, Free = p.Free || p is Walker w && w.Route != null && town.Map.Bare[w.Route.Links[Mathf.Min(w.Leg, w.Route.Links.Count - 1)]] });
            }
        }

        void Draw(Car car, float night, float dt)
        {
            var body = car.Body as CarBody ?? Dress(car);
            if (body == null) return;
            var hero = Track.Flat(car.At - town.Hero.At).magnitude;
            body.Show(car, Vector3.Distance(car.At, town.Eye.At), hero < Solid && Mathf.Abs(town.Hero.At.y - car.At.y) < 4f, now, dt);
            // 被人挡着走不了：按两下喇叭，闪一下灯。
            if (car.Blocked > 1.6f && now > body.Horn)
            {
                body.Horn = now + town.Roll(4f, 7f);
                body.Flash = 0.45f;
                owner.Honk(car.At);
            }
            if (body.Slid) owner.Hear("doors", car.At);
            body.Shine(beams, night, car.Brakes, car.Blinker, now);
            Ride(body, hero, dt);
        }

        // 车上看得见人的位置（小摩托）坐一个人。
        void Ride(CarBody body, float away, float dt)
        {
            if (body.Prop.Def.Sits.Length == 0) return;
            if (away > Riders + (body.Rider != null ? 6f : 0f)) { Dismount(body); return; }
            if (body.Rider == null)
            {
                var key = life.Crowd.Wardrobe.Pick("adult", town, body.Root.position);
                if (key == null) return;
                body.Rider = owner.Passer(key);
                if (body.Rider == null) { life.Crowd.Wardrobe.Back(key); return; }
                body.RiderLook = key;
                body.Rider.Pose(body.Prop.Def.Size.x < 1f ? "ride" : "drive");      // 小摩托宽七十厘米，汽车都在一米五以上
                body.Rider.Shown = true;
            }
            var (at, yaw) = body.Prop.Def.Sits[0];
            body.Rider.Root.SetPositionAndRotation(body.Root.TransformPoint(at), body.Root.rotation * Quaternion.Euler(0f, yaw, 0f));
            body.Rider.Animate(dt, 0f);
        }

        void Dismount(CarBody body)
        {
            if (body.Rider == null) return;
            body.Rider.Pose(null);
            body.Rider.Dispose();
            body.Rider = null;
            life.Crowd.Wardrobe.Back(body.RiderLook);
        }

        // 离玩家最近的三辆车，车头前面真的照亮：人、墙、地都算。天没黑透时灯的亮灭按位置错开，会动的灯会闪，所以只在全黑以后加。
        void Headlights(float night)
        {
            var lamps = WorldSky.Current?.Lamps;
            if (lamps == null) return;
            lit.Clear();
            if (town.Night > 0.62f)
                foreach (var car in roads.Cars)
                {
                    var away = Track.Flat(car.At - town.Hero.At).sqrMagnitude;
                    if (away < 1600f) lit.Add((away, car));
                }
            lit.Sort(Nearer);
            foreach (var body in all)
            {
                if (body.Beam == null) continue;
                var keep = false;
                for (var i = 0; i < lit.Count && i < 3; i++) keep |= lit[i].Car.Body == body;
                if (!keep) Dim(body);
            }
            for (var i = 0; i < lit.Count && i < 3; i++)
            {
                var car = lit[i].Car;
                if (!(car.Body is CarBody body)) continue;
                body.Beam ??= lamps.Add(car.At, new Color(1f, 0.93f, 0.8f), 6.5f, "car");
                body.Beam.Pos = car.At + car.Forward * (car.Length / 2f + 3f) + Vector3.up * 0.7f;
                // 一闪一闪换灯看得出来，远的那盏先淡掉。
                body.Beam.Range = 6.5f * Mathf.Clamp01((40f - Mathf.Sqrt(lit[i].Away)) / 12f) + 0.5f;
            }
        }

        static readonly Comparison<(float Away, Car Car)> Nearer = (a, b) => a.Away.CompareTo(b.Away);

        static void Dim(CarBody body)
        {
            if (body.Beam == null) return;
            WorldSky.Current?.Lamps?.Remove(body.Beam);
            body.Beam = null;
        }

        // ---------------------------------------------------------------- 有多少车

        int Target()
        {
            for (var i = 1; i < Hours.Length; i++)
            {
                var (to, cars) = Hours[i];
                if (town.Minutes > to) continue;
                var (from, before) = Hours[i - 1];
                return Mathf.RoundToInt(Mathf.Lerp(before, cars, (town.Minutes - from) / (float)(to - from)) * (town.Weekend ? 0.85f : 1f));
            }
            return Hours[0].Cars;
        }

        CarKind Pick()
        {
            var total = 0f;
            foreach (var k in kinds) total += k.Weight;
            var r = town.Roll(0f, total);
            foreach (var k in kinds) if ((r -= k.Weight) <= 0f) return k;
            return kinds.Count > 0 ? kinds[kinds.Count - 1] : null;
        }

        // 不在画面里，或者有楼挡着。
        bool Unseen(Vector3 at) => !town.Eye.Sees(at + Vector3.up, 4f) || Track.Flat(at - town.Eye.At).sqrMagnitude > 1600f && !town.Ground.Clear(town.Eye.At, at + Vector3.up * 1.8f);

        // 多了少了，都在看不见的地方补。
        void Tend()
        {
            var want = Target();
            var have = 0;
            foreach (var c in roads.Cars) if (c.Bus == null) have++;
            if (have < want && Pick() is CarKind kind) roads.Put(kind, at => Track.Flat(at - town.Hero.At).sqrMagnitude > 1600f && Unseen(at), 6);
            if (have <= want + 1) return;
            Car far = null;
            var most = 3600f;
            foreach (var c in roads.Cars)
            {
                var away = Track.Flat(c.At - town.Hero.At).sqrMagnitude;
                if (c.Bus != null || away < most || !Unseen(c.At)) continue;
                most = away;
                far = c;
            }
            if (far != null) roads.Remove(far);
        }

        // 一次摆满：重新撒一遍车，再空转两秒让它们各就各位。
        public void Settle()
        {
            if (!ready) return;
            for (var i = roads.Cars.Count - 1; i >= 0; i--) roads.Remove(roads.Cars[i]);
            foreach (var body in all) body.Beam = null;            // 灯换场所时已经清过了
            bool Clear(Vector3 at) => Track.Flat(at - town.Hero.At).sqrMagnitude > 200f;
            for (var i = 0; i < Buses && bus != null && roads.Stops.Count > 0; i++)
            {
                var car = roads.Put(bus, Clear, 60);
                if (car != null) car.Bus = new BusRun { Target = i * roads.Stops.Count / Buses };
            }
            for (int i = 0, n = Target(); i < n && Pick() is CarKind kind; i++) roads.Put(kind, Clear, 30);
            feet.Clear();
            feet.Add(new Afoot { At = town.Hero.At, Free = true });
            for (var i = 0; i < 40; i++) roads.Step(0.05f, feet);
            foreach (var car in roads.Cars) if (car.Body == null) Dress(car);      // 趁画面还盖着把车身备齐，别等亮起来的第一帧一起造
            Rank();
            if (told == null) local.Kept = stays != "" && town.Holds(stays);
            local.Settle(town);
            express.Settle(town);
        }

        // 车站前等客的出租车，和停在公交位上歇着的一辆公交。
        void Rank()
        {
            foreach (var p in parked) p.Dispose();
            parked.Clear();
            foreach (var l in town.Layouts)
            {
                for (var i = 0; i < l.TaxiBays.Count; i++)
                    if (Town.Fixed(i, town.Day, town.SlotIndex) < (town.SlotIndex >= 4 ? 0.95f : 0.7f)) Stand(TaxiId, l.TaxiBays[i], i);
                // 位子不在车道边上（公交开不进来）才停。
                var free = l.BusBays.FindIndex(b => !roads.Stops.Exists(s => (s.At - b.Pos).sqrMagnitude < 1f));
                if (free >= 0 && bus != null) Stand(BusId, l.BusBays[Mathf.Min(free + 1, l.BusBays.Count - 1)], town.Day);
            }
        }

        void Stand(string id, (Vector3 Pos, float Yaw) bay, int seed)
        {
            var car = PropObject.Make(id, holder, holder.InverseTransformPoint(bay.Pos), bay.Yaw, 1f, true);
            if (car == null) return;
            var paints = car.Def.Paints;
            if (paints.Length > 0) car.Paint("M_paint", paints[seed % paints.Length]);
            parked.Add(car);
        }

        public void Dispose()
        {
            roads.Left = null;
            foreach (var body in all)
            {
                Dismount(body);
                Dim(body);
                body.Dispose();
            }
            all.Clear();
            garage.Clear();
            foreach (var p in parked) p.Dispose();
            parked.Clear();
            local?.Dispose();
            express?.Dispose();
            beams?.Dispose();
            if (holder != null) Object.Destroy(holder.gameObject);
            ready = false;
        }
    }

    // ---------------------------------------------------------------- 一辆车

    // 从模型上认出轮子、车门和灯的位置。
    sealed class CarBody : IDisposable
    {
        const float Plain = 52f, Slack = 5f;               // 多远换成 _far
        const float Alive = 45f;                           // 多远以内轮子转、车身晃
        static readonly Color TailOff = new Color(0.50f, 0.17f, 0.18f), TailOn = new Color(1.35f, 0.32f, 0.26f);
        static readonly Color White = new Color(1f, 0.94f, 0.80f), Red = new Color(1f, 0.20f, 0.13f), Amber = new Color(1f, 0.60f, 0.14f);

        struct Wheel
        {
            public Transform T;
            public Quaternion Still;
            public Vector3 Axle, Up;                       // 在父物体的坐标里
            public float Radius;
            public bool Front;
        }

        public readonly PropObject Prop;
        public readonly Transform Root;
        public readonly Doors Doors;
        public IFigure Rider;
        public string RiderLook;
        public Lamp Beam;
        public float Horn, Flash;                          // 下次什么时候能再按喇叭；还要闪多久
        public bool Slid;                                  // 公交车门这一帧刚开始开或关

        readonly List<Renderer> fine = new List<Renderer>(), plain = new List<Renderer>();
        readonly List<string[]> slots = new List<string[]>();
        readonly List<Wheel> wheels = new List<Wheel>();
        readonly List<Vector3> heads = new List<Vector3>(), tails = new List<Vector3>(), turns = new List<Vector3>();   // 灯在哪，车的坐标
        readonly BoxCollider box;
        readonly Vector3 size;
        readonly bool narrow;                              // 两个轮子的，拐弯往里倒
        float spin, steer, pitch, roll, yaw, beat;
        bool far, braking, first = true;

        public CarBody(PropObject prop, GameObject farModel)
        {
            Prop = prop;
            Root = prop.Root;
            size = prop.Def.Size;
            Root.GetComponentsInChildren(true, fine);
            var doors = new List<Transform>();
            foreach (var part in prop.Parts)
            {
                if (part.Key.StartsWith("A_wheel", StringComparison.Ordinal)) wheels.Add(Axle(part.Value));
                else if (part.Key.StartsWith("A_door", StringComparison.Ordinal)) doors.Add(part.Value);
            }
            var front = float.MinValue;
            foreach (var w in wheels) front = Mathf.Max(front, At(w.T).z);
            for (var i = 0; i < wheels.Count; i++)
            {
                var w = wheels[i];
                w.Front = At(w.T).z > front - 0.3f && size.z < 12f;           // 电车的轴不转向
                wheels[i] = w;
            }
            narrow = wheels.Count == 2 && size.x < 1f;
            Doors = new Doors(Root, doors);
            foreach (var r in fine)
            {
                if (!r.TryGetComponent<MeshFilter>(out var f) || f.sharedMesh == null) continue;
                var look = r.sharedMaterials;
                for (var i = 0; i < look.Length && i < f.sharedMesh.subMeshCount; i++)
                {
                    var name = look[i] != null ? look[i].name : "";
                    var into = name == "M_head" ? heads : name == "M_tail" ? tails : name == "M_turn" ? turns : null;
                    if (into != null) Lamps(Doors.Around(Root, r.transform, f.sharedMesh.GetSubMesh(i).bounds), into, name);
                }
            }
            if (farModel != null)
            {
                var t = Object.Instantiate(farModel, Root).transform;
                t.name = "Far";
                t.SetLocalPositionAndRotation(Vector3.zero, Quaternion.identity);
                t.localScale = Vector3.one;
                t.GetComponentsInChildren(true, plain);
                foreach (var r in plain)
                {
                    slots.Add(Array.ConvertAll(r.sharedMaterials, m => m != null ? m.name : ""));
                    r.enabled = false;
                    r.lightProbeUsage = LightProbeUsage.Off;
                    r.reflectionProbeUsage = ReflectionProbeUsage.Off;
                    r.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
                }
                Match();
            }
            box = Root.gameObject.AddComponent<BoxCollider>();
            box.size = new Vector3(size.x * 0.94f, size.y, size.z * 0.98f);
            box.center = Vector3.up * (size.y / 2f);
            box.enabled = false;
            Root.gameObject.layer = OpenWorld.PersonLayer;
            var solid = Root.gameObject.AddComponent<Rigidbody>();
            solid.isKinematic = true;
            solid.useGravity = false;
        }

        Vector3 At(Transform t) => Root.InverseTransformPoint(t.position);

        Wheel Axle(Transform t) => new Wheel
        {
            T = t, Still = t.localRotation, Radius = Mathf.Max(0.1f, At(t).y),
            Axle = t.parent.InverseTransformDirection(Root.right).normalized, Up = t.parent.InverseTransformDirection(Root.up).normalized,
        };

        // 一种材质的几盏灯画在一起，只知道整块的范围：灯在四个角上，或者（小摩托）就一盏。
        static void Lamps(Bounds b, List<Vector3> into, string name)
        {
            var sides = b.extents.x > 0.16f ? new[] { -0.86f, 0.86f } : new[] { 0f };
            foreach (var x in sides)
            {
                if (name != "M_tail") into.Add(new Vector3(b.center.x + b.extents.x * x, b.center.y, b.max.z));
                if (name != "M_head") into.Add(new Vector3(b.center.x + b.extents.x * x, b.center.y, b.min.z));
            }
        }

        // 轴距和车头到前轴多远，拐弯照着算。
        public void Measure(CarKind kind)
        {
            kind.Width = size.x;
            kind.Height = size.y;
            kind.Length = size.z;
            kind.Base = size.z * 0.6f;
            kind.Nose = size.z * 0.18f;
            float front = float.MinValue, rear = float.MaxValue;
            foreach (var w in wheels)
            {
                front = Mathf.Max(front, At(w.T).z);
                rear = Mathf.Min(rear, At(w.T).z);
            }
            if (front - rear < 0.5f) { Debug.LogError($"{kind.Id} 的模型里没有两排 A_wheel_* 轮子，轴距按车长估"); return; }
            kind.Base = front - rear;
            kind.Nose = size.z / 2f - front;
        }

        public void Paint(Color color)
        {
            Prop.Paint("M_paint", color);
            Match();
        }

        // 简模用正式模型那几份材质，换了颜色一起换。
        void Match()
        {
            for (var i = 0; i < plain.Count; i++)
                plain[i].sharedMaterials = Array.ConvertAll(slots[i], name =>
                {
                    var look = Prop.Look(name);
                    if (look == null) Debug.LogError($"{Prop.Def.Id}_far 用到的材质 {name}，{Prop.Def.Id} 里没有");
                    return look;
                });
        }

        // 从车库里拿出来重新用。
        public void Fresh(int seed)
        {
            first = true;
            beat = seed % 72 * 0.01f;
            Horn = Flash = 0f;
            Brake(false);
        }

        public void Solid(bool on)
        {
            if (box.enabled != on) box.enabled = on;
        }

        public void Show(Car car, float away, bool solid, float now, float dt)
        {
            Swap(away > (far ? Plain - Slack : Plain));
            Solid(solid);
            var forward = car.Forward;
            var turned = Mathf.Atan2(forward.x, forward.z) * Mathf.Rad2Deg;
            if (away < Alive)
            {
                // 刹车点头、拐弯侧倾，幅度很小：整件一起动，大了轮子会陷进地里。
                var rate = first ? 0f : Mathf.DeltaAngle(yaw, turned) / Mathf.Max(dt, 0.001f) * Mathf.Deg2Rad;
                var k = first ? 1f : 1f - Mathf.Exp(-6f * dt);
                var side = car.Speed * rate;                                    // 横向加速度，右转为正
                pitch = Mathf.Lerp(pitch, Mathf.Clamp(-car.Push * 0.2f, -0.55f, 0.75f), k);
                roll = Mathf.Lerp(roll, narrow ? Mathf.Clamp(-side * 6f, -20f, 20f) : Mathf.Clamp(side * 0.3f, -0.7f, 0.7f), k);
                var ahead = Track.Flat(car.Point(0.8f - car.Kind.Nose) - car.Point(-car.Kind.Nose));
                steer = Mathf.Lerp(steer, Mathf.Clamp(Vector3.SignedAngle(forward, ahead, Vector3.up) * 1.2f, -36f, 36f), k);
                spin = Mathf.Repeat(spin + car.Speed * dt * Mathf.Rad2Deg, 360f * 64f);
                foreach (var w in wheels)
                {
                    var roll_ = Quaternion.AngleAxis(Mathf.Repeat(spin / w.Radius, 360f), w.Axle) * w.Still;
                    w.T.localRotation = w.Front ? Quaternion.AngleAxis(steer, w.Up) * roll_ : roll_;
                }
            }
            yaw = turned;
            first = false;
            Root.SetPositionAndRotation(car.At, Quaternion.Euler(pitch, yaw, roll));
            Slid = car.Bus != null && Doors.Set(car.Bus.Doors);
            if (car.Brakes != braking) Brake(car.Brakes);
            Flash = Mathf.Max(0f, Flash - dt);
        }

        internal void Brake(bool on)
        {
            braking = on;
            Prop.Paint("M_tail", on ? TailOn : TailOff);
        }

        internal void Swap(bool toFar)
        {
            if (toFar == far || plain.Count == 0) return;
            far = toFar;
            foreach (var r in fine) r.enabled = !far;
            foreach (var r in plain) r.enabled = far;
        }

        internal void Spin(float by)
        {
            spin = Mathf.Repeat(spin + by * Mathf.Rad2Deg, 360f * 64f);
            foreach (var w in wheels) w.T.localRotation = Quaternion.AngleAxis(Mathf.Repeat(spin / w.Radius, 360f), w.Axle) * w.Still;
        }

        // 灯上的亮团和车头前面地上的一摊光。
        public void Shine(Beams beams, float night, bool brakes, int blinker, float now, bool front = true, bool rear = true)
        {
            var flash = Flash > 0f && Mathf.Repeat(Flash, 0.225f) > 0.09f ? 1f : 0f;
            var on = Mathf.Max(night, flash);
            if (on > 0.01f && front)
            {
                foreach (var p in heads) beams.Spark(Root, p, 1f, White * on, 0.42f);
                if (night > 0.01f && heads.Count > 0 && size.z < 12f) beams.Pool(Root, size, White * (night * (Beam != null ? 0.16f : 0.3f)));
            }
            var red = Mathf.Max(night * 0.32f, brakes ? 0.62f : 0f);
            if (red > 0.01f && rear) foreach (var p in tails) beams.Spark(Root, p, p.z > 0f ? 1f : -1f, Red * red, brakes ? 0.34f : 0.26f);
            if (blinker == 0 || Mathf.Repeat(now + beat, 0.72f) > 0.4f) return;
            foreach (var p in turns)
                if (p.x * blinker > 0f) beams.Spark(Root, p, p.z > 0f ? 1f : -1f, Amber, 0.3f);
        }

        public void Dispose() => Prop.Dispose();
    }

    // 车门：挨着的两扇往两边分，单独一扇往车尾方向退；先往外顶出来一点再滑，不从车身里穿过去。
    sealed class Doors
    {
        const float Out = 0.07f;

        struct Leaf
        {
            public Transform T;
            public Vector3 Shut, Go, Push;                 // 在父物体的坐标里
            public float Side;
        }

        readonly List<Leaf> leaves = new List<Leaf>();
        // 每个门洞的正中：沿车身的位置，在哪一侧（右 1 左 -1）。
        public readonly List<(float Z, float Side)> Ways = new List<(float, float)>();
        float open = -1f, side;

        public Doors(Transform root, List<Transform> parts)
        {
            var found = new List<(Transform T, Bounds Box)>();
            foreach (var t in parts)
                if (t.TryGetComponent<MeshFilter>(out var f) && f.sharedMesh != null) found.Add((t, Around(root, t, f.sharedMesh.bounds)));
            found.Sort((a, b) => a.Box.center.z.CompareTo(b.Box.center.z));
            foreach (var s in new[] { -1f, 1f })
            {
                var row = found.FindAll(d => d.Box.center.x * s > 0f);
                for (var i = 0; i < row.Count; i++)
                {
                    var pair = i + 1 < row.Count && row[i + 1].Box.min.z - row[i].Box.max.z < 0.15f;
                    Ways.Add((pair ? (row[i].Box.min.z + row[i + 1].Box.max.z) / 2f : row[i].Box.center.z, s));
                    Add(root, row[i], s, -1f);
                    if (pair) Add(root, row[++i], s, 1f);
                }
            }
        }

        void Add(Transform root, (Transform T, Bounds Box) d, float s, float way)
        {
            Vector3 In(Vector3 v) => d.T.parent.InverseTransformVector(root.TransformVector(v));
            leaves.Add(new Leaf { T = d.T, Shut = d.T.localPosition, Go = In(Vector3.forward * (way * (d.Box.size.z - 0.06f))), Push = In(Vector3.right * (s * Out)), Side = s });
        }

        // to 0 关 1 开；only 是只开哪一侧，0 两侧都开。刚开始滑动的那一下返回 true。
        public bool Set(float to, float only = 0f)
        {
            if (to == open && only == side) return false;
            var began = (open == 0f || open == 1f) && to > 0f && to < 1f;
            open = to;
            side = only;
            foreach (var leaf in leaves)
            {
                var k = only == 0f || leaf.Side == only ? to : 0f;
                leaf.T.localPosition = leaf.Shut + leaf.Push * Mathf.Clamp01(k * 7f) + leaf.Go * Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.1f, 1f, k));
            }
            return began;
        }

        // b 在 t 的坐标里，换到 root 的坐标里。
        public static Bounds Around(Transform root, Transform t, Bounds b)
        {
            var to = root.worldToLocalMatrix * t.localToWorldMatrix;
            var e = b.extents;
            Vector3 x = to.MultiplyVector(new Vector3(e.x, 0f, 0f)), y = to.MultiplyVector(new Vector3(0f, e.y, 0f)), z = to.MultiplyVector(new Vector3(0f, 0f, e.z));
            return new Bounds(to.MultiplyPoint3x4(b.center), 2f * new Vector3(Mathf.Abs(x.x) + Mathf.Abs(y.x) + Mathf.Abs(z.x), Mathf.Abs(x.y) + Mathf.Abs(y.y) + Mathf.Abs(z.y), Mathf.Abs(x.z) + Mathf.Abs(y.z) + Mathf.Abs(z.z)));
        }
    }

    // ---------------------------------------------------------------- 电车

    // 一列电车：两头带驾驶室，沿 z 不变的直轨开。有站的对准一扇门停稳，开门、等人、关门；没站的直接开过去。
    sealed class Train : IDisposable
    {
        const float Rail = 0.3f, Reach = 540f, Coupled = 20.2f;          // 轨面多高、从多远开进来、两节车隔多远
        const float Push = 0.75f, Ease = 0.9f, Hardest = 4.5f;            // 起步、进站、有人在轨道上
        const float Dwell = 24f, Plain = 120f;

        struct Coach
        {
            public CarBody Body;
            public float Along;                   // 离整列正中多远，朝前为正
            public bool Back;                     // 车头朝后
        }

        readonly List<Coach> coaches = new List<Coach>();
        readonly float z, dir, cruise;
        Vector3? platform;                        // 站台上上车的地方
        float stop, half;                         // 停稳时整列正中的 x；整列一半多长
        float x, speed, wait = 8f, hold, open, horn;
        bool running, served, heard, sent;        // sent 是剧情说了开，不等站在门口的人

        Train(float z, float dir, Vector3? platform)
        {
            this.z = z;
            this.dir = dir;
            this.platform = platform;
            cruise = platform.HasValue ? 16f : 20f;
        }

        public bool Waiting => running && hold > 0f && open > 0.9f;
        public float Doors => running ? open : 0f;

        // 扣在站里：到了以后开着门一直停着。
        public bool Kept;

        public float Away(Vector3 who) => platform.HasValue ? Track.Flat(who - platform.Value).magnitude : float.MaxValue;

        // now：不等它从远处开进来，当场就停在那里。
        public void Keep(bool now)
        {
            Kept = true;
            sent = false;
            if (now && !(running && served && hold > 0f)) Berth(Dwell / 2f);
            else if (running && served && hold > 0f) hold = Mathf.Max(hold, Dwell / 2f);
        }

        public void Leave()
        {
            Kept = false;
            sent = true;
            hold = Mathf.Min(hold, 2.2f);
        }

        void Berth(float stay)
        {
            if (coaches.Count == 0 || !platform.HasValue) return;
            Start(stop);
            served = true;
            speed = 0f;
            hold = stay;
            open = 1f;
        }

        public static async Awaitable<Train> Make(Streets streets, float z, float dir, Vector3? platform)
        {
            var train = new Train(z, dir, platform);
            var ids = new[] { "train_head", "train_car", "train_car", "train_head" };
            for (var i = 0; i < ids.Length; i++)
            {
                var body = await streets.Build(ids[i]);
                if (body == null) break;
                var back = i == ids.Length - 1;
                body.Root.gameObject.layer = OpenWorld.WorldLayer;       // 镜头不能钻进车厢
                body.Prop.Paint(i == 0 ? "M_tail" : "M_head", new Color(0.36f, 0.34f, 0.40f));     // 头车不亮尾灯，尾车不亮头灯
                body.Root.gameObject.SetActive(false);
                train.coaches.Add(new Coach { Body = body, Along = (1.5f - i) * Coupled, Back = back });
            }
            train.half = train.coaches.Count * Coupled / 2f;
            train.Align();
            return train;
        }

        float Heading(Coach c) => c.Back ? -dir : dir;
        // 站台在这节车的哪一侧（右 1 左 -1）。
        float Side(Coach c) => platform.HasValue ? -Mathf.Sign(platform.Value.z - z) * Heading(c) : 0f;

        // 离整列正中最近的那扇门对准上车的地方。
        void Align()
        {
            if (!platform.HasValue || coaches.Count == 0) return;
            var best = float.MaxValue;
            foreach (var c in coaches)
                foreach (var (at, side) in c.Body.Doors.Ways)
                {
                    var off = dir * c.Along + Heading(c) * at;
                    if (side == Side(c) && Mathf.Abs(off) < Mathf.Abs(best)) best = off;
                }
            if (best == float.MaxValue)
            {
                Debug.LogError("电车模型里没有 A_door_* 车门，停站时门开不了");
                best = 0f;
            }
            stop = platform.Value.x - best;
        }

        public void Step(float dt, Town town, CityLife owner, float night, Beams beams)
        {
            if (coaches.Count == 0) return;
            if (!running)
            {
                // 末班车过后到早上五点没有车。
                if (!Kept && town.Minutes >= 30 && town.Minutes < 300) return;
                wait -= dt;
                if (platform.HasValue && wait > 5f && Track.Flat(town.Hero.At - platform.Value).sqrMagnitude < 900f) wait = 5f;     // 有人在站台上等
                if (wait > 0f && !Kept) return;
                Start(-dir * Reach);
            }
            if (hold > 0f) Stand(dt, town);
            else Move(dt, town, owner);
            if (!running) return;
            // 开近了、开走了，各有一阵轰隆声。
            var near = new Vector3(Mathf.Clamp(town.Hero.At.x, x - half, x + half), 1.5f, z);
            if (!heard && speed > 1f && (near - town.Hero.At).sqrMagnitude < 3600f) { heard = true; owner.Hear("train", near); }
            if (Place(dt, town, night, beams)) owner.Hear("doors", near);
        }

        void Start(float from)
        {
            running = true;
            heard = sent = false;
            served = !platform.HasValue;
            x = from;
            speed = cruise;
            hold = open = 0f;
            foreach (var c in coaches) c.Body.Root.gameObject.SetActive(true);
        }

        void Move(float dt, Town town, CityLife owner)
        {
            var limit = cruise;
            var gap = (stop - x) * dir;
            if (!served) limit = Mathf.Min(limit, Mathf.Sqrt(2f * Ease * Mathf.Max(0f, gap)) + 0.05f);
            // 有人下到轨道上：急刹、长鸣。
            var ahead = (town.Hero.At.x - x) * dir - half;
            if (Mathf.Abs(town.Hero.At.z - z) < 1.9f && town.Hero.At.y < 1.2f && ahead > -2f * half && ahead < 90f)
            {
                limit = Mathf.Min(limit, Mathf.Sqrt(2f * 3.5f * Mathf.Max(0f, ahead - 3f)));
                if (speed > limit && (horn -= dt) <= 0f)
                {
                    horn = 2.2f;
                    owner.Honk(new Vector3(x + dir * half, 1.5f, z));
                }
            }
            speed = Mathf.MoveTowards(speed, limit, (limit < speed ? Hardest : Push) * dt);
            x += dir * speed * dt;
            if (!served && (stop - x) * dir < 0.02f)
            {
                x = stop;
                speed = 0f;
                served = true;
                hold = Dwell;
            }
            if (x * dir < Reach) return;
            running = false;
            wait = platform.HasValue ? town.Roll(40f, 70f) : town.Roll(110f, 190f);
            foreach (var c in coaches) c.Body.Root.gameObject.SetActive(false);
        }

        void Stand(float dt, Town town)
        {
            if (!Kept || hold > Dwell / 2f) hold -= dt;
            // 正站在门口，门等一等。
            if (!sent && hold < 3f && Track.Flat(town.Hero.At - platform.Value).sqrMagnitude < 6f && Mathf.Abs(town.Hero.At.y - platform.Value.y) < 1f) hold = Mathf.Max(hold, 3f);
            open = Mathf.MoveTowards(open, hold > 2.2f && hold < Dwell - 0.8f ? 1f : 0f, dt / 1.4f);
            if (hold <= 0f) { open = 0f; heard = false; }
        }

        // 车门刚开始动的那一帧返回 true。
        bool Place(float dt, Town town, float night, Beams beams)
        {
            var slid = false;
            foreach (var c in coaches)
            {
                var at = new Vector3(x + dir * c.Along, Rail, z);
                c.Body.Root.SetPositionAndRotation(at, Quaternion.Euler(0f, Heading(c) > 0f ? 90f : 270f, 0f));
                var away = Vector3.Distance(at, town.Eye.At);
                c.Body.Swap(away > Plain);
                c.Body.Solid(Track.Flat(at - town.Hero.At).sqrMagnitude < 1600f);
                slid |= c.Body.Doors.Set(open, Side(c));
                if (away < 60f && speed > 0.01f) c.Body.Spin(speed * dt);
                c.Body.Shine(beams, night, false, 0, 0f, c.Along > half - Coupled, c.Back);
            }
            return slid;
        }

        // 换了场所、跳了时间回来：人就在站台上（刚下车）时车还停着，不然另排一班。
        public void Settle(Town town)
        {
            if (coaches.Count == 0) return;
            foreach (var c in coaches) c.Body.Root.gameObject.SetActive(false);
            running = false;
            wait = platform.HasValue ? town.Roll(4f, 50f) : town.Roll(20f, 120f);
            if (!platform.HasValue || !Kept && (Track.Flat(town.Hero.At - platform.Value).sqrMagnitude > 60f || Mathf.Abs(town.Hero.At.y - platform.Value.y) > 1.5f)) return;
            Berth(12f);
        }

        public void Dispose() => coaches.Clear();      // 车厢由 Streets 收
    }

    // ---------------------------------------------------------------- 灯

    // 全街的车灯合成一张网格：灯上的亮团正对镜头，地上那摊光贴着路面（着色器 CityBeam）。
    sealed class Beams : IDisposable
    {
        const int Most = 480;

        struct Corner
        {
            public Vector3 At;
            public Color32 Tint;
            public Vector4 Uv;                             // xy 角；z 亮团多大，0 是贴地的那摊；w 那摊在这一头有多宽
        }

        static readonly VertexAttributeDescriptor[] Form =
        {
            new VertexAttributeDescriptor(VertexAttribute.Position),
            new VertexAttributeDescriptor(VertexAttribute.Color, VertexAttributeFormat.UNorm8, 4),
            new VertexAttributeDescriptor(VertexAttribute.TexCoord0, VertexAttributeFormat.Float32, 4),
        };
        const MeshUpdateFlags Quiet = MeshUpdateFlags.DontRecalculateBounds | MeshUpdateFlags.DontValidateIndices | MeshUpdateFlags.DontNotifyMeshUsers;

        readonly Corner[] corners = new Corner[Most * 4];
        readonly Mesh mesh;
        readonly Material look;
        readonly MeshRenderer renderer;
        int count;
        Vector3 eye;

        public Beams(Transform parent)
        {
            var shader = Resources.Load<Shader>("Shaders/CityBeam");
            if (shader == null)
            {
                Debug.LogError("找不到着色器 Resources/Shaders/CityBeam：车灯没有光");
                return;
            }
            look = new Material(shader) { hideFlags = HideFlags.HideAndDontSave };
            mesh = new Mesh { name = "Beams", hideFlags = HideFlags.HideAndDontSave };
            mesh.MarkDynamic();
            mesh.SetVertexBufferParams(Most * 4, Form);
            var order = new ushort[Most * 6];
            for (var i = 0; i < Most; i++)
            {
                order[i * 6] = (ushort)(i * 4);
                order[i * 6 + 1] = order[i * 6 + 3] = (ushort)(i * 4 + 2);
                order[i * 6 + 2] = order[i * 6 + 5] = (ushort)(i * 4 + 1);
                order[i * 6 + 4] = (ushort)(i * 4 + 3);
            }
            mesh.SetIndexBufferParams(order.Length, IndexFormat.UInt16);
            mesh.SetIndexBufferData(order, 0, 0, order.Length, Quiet);
            mesh.bounds = new Bounds(Vector3.zero, Vector3.one * 2000f);
            var go = new GameObject("Beams", typeof(MeshFilter), typeof(MeshRenderer));
            go.transform.SetParent(parent, false);
            go.GetComponent<MeshFilter>().sharedMesh = mesh;
            renderer = go.GetComponent<MeshRenderer>();
            renderer.sharedMaterial = look;
            renderer.shadowCastingMode = ShadowCastingMode.Off;
            renderer.receiveShadows = false;
            renderer.lightProbeUsage = LightProbeUsage.Off;
            renderer.reflectionProbeUsage = ReflectionProbeUsage.Off;
            renderer.enabled = false;
        }

        public void Begin(Vector3 from)
        {
            count = 0;
            eye = from;
        }

        // root 上 local 处的一盏灯，朝车头（way 1）或车尾（-1）亮；从背面看不见。
        public void Spark(Transform root, Vector3 local, float way, Color color, float size)
        {
            if (count >= Most) return;
            var at = root.TransformPoint(local);
            var facing = Mathf.Clamp01((Vector3.Dot((eye - at).normalized, root.forward) * way + 0.12f) * 1.4f);
            if (facing <= 0.01f) return;
            Color32 tint = color * facing;
            for (var k = 0; k < 4; k++) corners[count * 4 + k] = new Corner { At = at, Tint = tint, Uv = new Vector4((k & 1) * 2 - 1, (k & 2) - 1, size, 0f) };
            count++;
        }

        // 车头前面地上的一摊：近处和车一样宽，远处散开。
        public void Pool(Transform root, Vector3 size, Color color)
        {
            if (count >= Most) return;
            Color32 tint = color;
            Vector3 from = root.position + Vector3.up * 0.03f, ahead = Track.Flat(root.forward).normalized, right = new Vector3(ahead.z, 0f, -ahead.x);
            for (var k = 0; k < 4; k++)
            {
                float side = (k & 1) * 2 - 1, far = (k & 2) / 2, wide = size.x * 0.62f + far * 1.9f;
                corners[count * 4 + k] = new Corner { At = from + ahead * (size.z / 2f - 0.2f + far * 9.5f) + right * (side * wide), Tint = tint, Uv = new Vector4(side * wide, far, 0f, wide) };
            }
            count++;
        }

        public void End()
        {
            if (mesh == null) return;
            renderer.enabled = count > 0;
            if (count == 0) return;
            mesh.SetVertexBufferData(corners, 0, 0, count * 4, 0, Quiet);
            mesh.SetSubMesh(0, new SubMeshDescriptor(0, count * 6) { bounds = mesh.bounds, vertexCount = count * 4 }, Quiet);
        }

        public void Dispose()
        {
            if (mesh != null) Object.Destroy(mesh);
            if (look != null) Object.Destroy(look);
        }
    }

    // 红绿灯的灯面。全城的灯面和路画在一张网格里，每个路口两个方向此刻是什么灯写给着色器（CitySignal），它按灯面朝哪、
    // 有多高认出是哪一盏：朝南北的看南北向的灯，矮的是行人灯。
    sealed class SignalLights
    {
        const int Most = 8;                               // 和 CitySignal.shader 里的一样
        static readonly int AtId = Shader.PropertyToID("_SignalAt"), Which = Shader.PropertyToID("_Which");
        static readonly string[] Lamps = { "M_signal_red", "M_signal_yellow", "M_signal_green" };

        readonly List<Junction> junctions;
        readonly Vector4[] state = new Vector4[Most];

        public SignalLights(RoadNet net)
        {
            junctions = net.Junctions.FindAll(j => j.Lit);
            if (junctions.Count > Most) Debug.LogError($"有红绿灯的路口有 {junctions.Count} 个，灯面只管得了 {Most} 个");
        }

        // 道路的三份灯面材质换成会变的。
        public void Wire(WorldPiece roads)
        {
            if (roads == null) return;
            var shader = Resources.Load<Shader>("Shaders/CitySignal");
            if (shader == null)
            {
                Debug.LogError("找不到着色器 Resources/Shaders/CitySignal：红绿灯不会变");
                return;
            }
            for (var i = 0; i < Lamps.Length; i++)
            {
                var look = roads.Look(Lamps[i]);
                if (look == null) Debug.LogError($"道路的 materials.json 里没有 {Lamps[i]}：红绿灯少一种颜色");
                else if (look.shader != shader)
                {
                    look.shader = shader;
                    look.SetFloat(Which, i);
                }
            }
        }

        // 0 绿、0.5 快没了（行人灯闪）、1 黄、2 红。
        static float Code(Junction j, bool ns)
        {
            var light = j.Light(ns, out var left);
            return light == Signal.Red ? 2f : light == Signal.Yellow ? 1f : left < Junction.WalkFlash ? 0.5f : 0f;
        }

        public void Step()
        {
            for (var i = 0; i < Most; i++)
                state[i] = i < junctions.Count ? new Vector4(junctions[i].Centre.x, junctions[i].Centre.z, Code(junctions[i], true), Code(junctions[i], false)) : new Vector4(1e6f, 1e6f, 2f, 2f);
            Shader.SetGlobalVectorArray(AtId, state);
        }
    }
}
