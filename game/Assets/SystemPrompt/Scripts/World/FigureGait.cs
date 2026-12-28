using System;
using UnityEngine;

namespace SystemPrompt.World
{
    // 走路跑步的一圈。动作是在一副身子上 K 的，换了腿长，踩着的脚和地面快慢就对不上：照这副骨架重新落一遍脚，踩着的匀速往后退，
    // 腿重新解，身子和胯照原样。结果写回动作表，远处近处都用它。
    sealed class Gait
    {
        const int Steps = 6;                               // 量几档步子：0.5 到 1

        const float Straight = 0.998f;                     // 踩着地的腿最多伸到多直

        public readonly Clip Clip;
        public readonly float Mid;                         // 左脚踩在身子正下方的时刻，0–1；右脚晚半圈
        public readonly float Pace;                        // 迈满步子、照原来的快慢走，一秒多远（模型尺寸）
        internal readonly string Notes;                    // 量出来的数，查毛病时看
        readonly bool[] on;                                // 左脚每一帧在不在地上
        readonly float[] stride = new float[Steps];
        readonly Quaternion[] calm = new Quaternion[Bone.All];   // 站直的姿势；步子收小就是往它靠
        readonly Vector3 calmHips;

        readonly PersonModel model;
        readonly int n, half;
        readonly Quaternion[] local = new Quaternion[Bone.All], turn = new Quaternion[Bone.All];
        readonly Vector3[] at = new Vector3[Bone.All];

        public Gait(string name, Clip clip, ClipBank bank)
        {
            Clip = clip;
            clip.Bake();
            model = bank.Model;
            n = clip.Frames;
            half = n / 2;
            var size = model.Data.height / 1.62f;
            var stand = bank.Get(Motions.Stand);
            if (stand != null) stand.Read(0f, calm, out calmHips, Bone.All);
            else
            {
                Array.Copy(clip.Turns, calm, Bone.All);
                calmHips = clip.Hips[0];
            }

            // 左脚在原来的动作里怎么走。
            var ball = new Vector3[n];                     // 前脚掌
            var tilt = new Vector3[n];                     // 脚的俯、转、歪
            var print = new float[n];                      // 脚印的前后位置
            var high = new float[n];                       // 脚底最低处离地
            for (var i = 0; i < n; i++)
            {
                Pose(i, 1f);
                ball[i] = at[Bone.LeftToes];
                tilt[i] = Angles(turn[Bone.LeftFoot] * Turn.Back(model.RestTurn[Bone.LeftFoot]));
                var pivot = model.Pivot(0, Euler(tilt[i]));
                print[i] = ball[i].z - pivot.z;
                high[i] = ball[i].y - pivot.y;
            }
            var sorted = (float[])high.Clone();
            Array.Sort(sorted);
            var level = 0f;
            for (var i = 0; i < n / 6; i++) level += sorted[i] / (n / 6);

            // 哪一段踩着地：贴着地，又在往后退。
            var paces = new System.Collections.Generic.List<float>();
            for (var i = 0; i < n; i++) if (high[i] < level + 0.015f * size) paces.Add(Back(i));
            paces.Sort();
            var firm = paces[paces.Count / 2];
            var touch = new bool[n];
            for (var i = 0; i < n; i++) touch[i] = high[i] < level + 0.03f * size && Back(i) > firm * 0.45f;
            var (from, count) = Longest(touch);
            // 退多快、什么时候在哪：对着这一段拟合一条直线。
            float sx = 0f, sy = 0f, sxx = 0f, sxy = 0f;
            for (var k = 0; k < count; k++) { var y = print[(from + k) % n]; sx += k; sy += y; sxx += k * k; sxy += k * y; }
            var pace = count > 2 ? -(count * sxy - sx * sy) / (count * sxx - sx * sx) : 0f;
            var start = count > 0 ? (sy + pace * sx) / count : 0f;
            if (count < 4 || pace * n < 0.3f) Debug.LogError($"动作 {clip.Name}：量不出步幅（踩地 {count} 帧，{pace * n:F2} 米），脚会打滑");
            Mid = Mathf.Repeat((from + (pace > 0f ? (start - 0.05f * size) / pace : 0f)) / n, 1f);

            for (var i = 0; i < n; i++) clip.Hips[i].y -= level;

            // 踩着地时脚该在哪。
            float side = 0f, yaw = 0f;
            for (var k = 0; k < count; k++) { side += ball[(from + k) % n].x / count; yaw += tilt[(from + k) % n].y / count; }
            var goal = new Vector3[n];
            var angle = new Vector3[n];
            void Tread(int k)
            {
                var i = (from + k + n) % n;
                angle[i] = new Vector3(tilt[i].x, yaw, 0f);
                goal[i] = new Vector3(side, 0f, start - pace * k) + model.Pivot(0, Euler(angle[i]));
            }
            for (var k = 0; k < count; k++) Tread(k);
            // 身子走到前面去、腿够不着了，脚跟就抬起来；抬到头还够不着的几帧不算踩着。
            int first = 0, last = count - 1;
            for (var k = count / 2; k < count; k++)
                while (Short((from + k) % n) > 0.0005f && tilt[(from + k) % n].x < 54f)
                {
                    tilt[(from + k) % n].x += 1f;
                    Tread(k);
                }
            var spare = 0.02f * size;                      // 差这么多以内的，后面把胯放低一点去够
            while (last - first > 6 && Short((from + last) % n) > spare) last--;
            while (last - first > 6 && Short((from + first) % n) > spare) first++;
            var need = 0f;
            for (var k = first; k <= last; k++) need = Mathf.Max(need, Short((from + k) % n));
            if (need > 0f) for (var i = 0; i < n; i++) clip.Hips[i].y -= need;

            on = new bool[n];
            for (var k = first; k <= last; k++) on[(from + k) % n] = true;
            // 抬着的一段照原来的走，两头接到新的落脚点上，速度也接上。
            int off = (from + last) % n, down = (from + first) % n, gap = n - (last - first);
            Vector3 e0 = goal[off] - Was(off), e1 = goal[down] - Was(down);
            Vector3 a0 = angle[off] - tilt[off], a1 = angle[down] - tilt[down];
            var v0 = -pace - (ball[(off + 1) % n].z - ball[off].z);
            var v1 = -pace - (ball[down].z - ball[(down + n - 1) % n].z);
            for (var k = 1; k < gap; k++)
            {
                var i = (off + k) % n;
                float t = k / (float)gap, t2 = t * t, t3 = t2 * t, s = 3f * t2 - 2f * t3;
                var fix = Vector3.Lerp(e0, e1, s);
                fix.z += (t3 - 2f * t2 + t) * gap * v0 + (t3 - t2) * gap * v1;
                goal[i] = Was(i) + fix;
                angle[i] = tilt[i] + Vector3.Lerp(a0, a1, s);
            }
            // 接上去的地方会顿一下：两头不动，中间抹平。
            for (var pass = 0; pass < 10; pass++)
            {
                Vector3 g = goal[off], a = angle[off];
                for (var k = 1; k < gap; k++)
                {
                    int i = (off + k) % n, next = (i + 1) % n;
                    Vector3 g1 = goal[i], a1b = angle[i];
                    goal[i] = g1 * 0.5f + (g + goal[next]) * 0.25f;
                    angle[i] = a1b * 0.5f + (a + angle[next]) * 0.25f;
                    g = g1;
                    a = a1b;
                }
            }
            for (var k = 1; k < gap; k++)
            {
                int i = (off + k) % n;
                var t = k / (float)gap;
                var clear = 0.014f * size * Mathf.Min(1f, Mathf.Min(t / 0.08f, (1f - t) / 0.08f));
                goal[i].y = Mathf.Max(goal[i].y, model.Pivot(0, Euler(angle[i])).y + clear);
            }

            // 前脚掌着地、脚跟抬起来时脚趾留在地上弯着，离地后慢慢放平。
            var curl = new float[n];
            for (var k = first; k <= last; k++) curl[(from + k) % n] = Mathf.Clamp(angle[(from + k) % n].x, 0f, 42f);
            for (var k = 1; k < gap; k++) curl[(off + k) % n] = curl[off] * (1f - Mathf.SmoothStep(0f, 1f, k / (gap * 0.35f)));

            for (var i = 0; i < n; i++)
            {
                Pose(i, 1f);
                for (var f = 0; f < 2; f++)
                {
                    var j = f == 0 ? i : (i + half) % n;
                    Vector3 to = goal[j], tip = angle[j];
                    if (f == 1) { to.x = -to.x; tip.y = -tip.y; tip.z = -tip.z; }
                    var d = Euler(tip);
                    int ankle = f == 0 ? Bone.LeftFoot : Bone.RightFoot, toes = ankle + 1;
                    local[toes] = Turn.Back(model.RestTurn[ankle]) * Quaternion.Euler(-curl[j], 0f, 0f) * model.RestTurn[toes];
                    Limb.Leg(model, 1f, local, turn, at, ankle - 2, to - d * model.Instep[f], d * model.RestTurn[ankle]);
                    Array.Copy(local, ankle - 2, clip.Turns, i * Bone.All + ankle - 2, 4);
                }
            }

            for (var s = 0; s < Steps; s++)
            {
                sx = sy = sxx = sxy = 0f;
                var c = last - first + 1;
                for (var k = 0; k < c; k++)
                {
                    Pose((down + k) % n, Amount(s));
                    var y = at[Bone.LeftToes].z - model.Pivot(0, turn[Bone.LeftFoot] * Turn.Back(model.RestTurn[Bone.LeftFoot])).z;
                    sx += k; sy += y; sxx += k * k; sxy += k * y;
                }
                stride[s] = -(c * sxy - sx * sy) / (c * sxx - sx * sx) * n;
            }
            Pace = stride[Steps - 1] / clip.Length;
            Notes = $"踩地 {count} 帧取 {last - first + 1}，步幅 {pace * n:F2}，胯压低 {need * 100f:F1} 厘米，地面 {level * 100f:F1}，脚印 {start:F2} 到 {start - pace * (count - 1):F2}，外八 {-yaw:F0}°";

            // 地面在原来的动作里可能高一点低一点。
            Vector3 Was(int i) => ball[i] - new Vector3(0f, level, 0f);
            float Back(int i) => (print[(i + n - 1) % n] - print[(i + 1) % n]) * 0.5f;

            // 够不着多少。
            float Short(int i)
            {
                Pose(i, 1f);
                var ankle = goal[i] - Euler(angle[i]) * model.Instep[0];
                return Vector3.Distance(at[Bone.LeftThigh], ankle) - model.Leg * Straight;
            }
        }

        static Quaternion Euler(Vector3 v) => Quaternion.Euler(v.x, v.y, v.z);

        static Vector3 Angles(Quaternion q)
        {
            var e = q.eulerAngles;
            return new Vector3(Mathf.DeltaAngle(0f, e.x), Mathf.DeltaAngle(0f, e.y), Mathf.DeltaAngle(0f, e.z));
        }

        // 把第 i 帧摆出来（local、turn、at）。
        void Pose(int i, float amount)
        {
            Array.Copy(Clip.Turns, i * Bone.All, local, 0, Bone.All);
            var hips = Clip.Hips[i];
            if (amount < 1f)
            {
                for (var b = 0; b < Bone.Body; b++) local[b] = Turn.Mix(calm[b], local[b], amount);
                hips = Vector3.LerpUnclamped(calmHips, hips, amount);
            }
            Turn.Solve(model, local, hips, turn, at, Bone.Body);
        }

        // 断开一两帧的补上，取最长的一段。
        (int From, int Count) Longest(bool[] touch)
        {
            for (var i = 0; i < n; i++)
                if (!touch[i] && touch[(i + n - 1) % n] && (touch[(i + 1) % n] || touch[(i + 2) % n])) touch[i] = true;
            int best = 0, from = 0;
            for (var i = 0; i < n; i++)
            {
                if (!touch[i] || touch[(i + n - 1) % n]) continue;
                var run = 0;
                while (run < n && touch[(i + run) % n]) run++;
                if (run > best) { best = run; from = i; }
            }
            return (from, best);
        }

        static float Amount(int step) => 0.5f + 0.5f * step / (Steps - 1);

        // 步子收到 amount（0.5–1，可以略大于 1）时一圈走多远，米（模型尺寸）。
        public float Stride(float amount)
        {
            var s = (amount - 0.5f) * 2f * (Steps - 1);
            var i = Mathf.Clamp((int)s, 0, Steps - 2);
            return Mathf.Max(0.1f, Mathf.LerpUnclamped(stride[i], stride[i + 1], s - i));
        }

        // phase 0 是左脚踩在身子正下方。
        public bool Down(int foot, float phase) => on[Mathf.Min((int)(Mathf.Repeat(phase + Mid + foot * 0.5f, 1f) * n), n - 1)];

        // amount 小于 1 时往站姿靠，步子就小了。
        public void Read(float phase, float amount, Quaternion[] into, out Vector3 hips, int bones)
        {
            Clip.Read(phase + Mid, into, out hips, bones);
            if (Mathf.Abs(amount - 1f) < 0.005f) return;
            hips = Vector3.LerpUnclamped(calmHips, hips, amount);
            for (var b = 0; b < bones; b++) into[b] = Turn.Mix(calm[b], into[b], amount);
        }
    }

    static class Limb
    {
        const float Longest = 0.9985f;

        // 两节的腿：脚踝放到 to，脚转成 foot。
        public static void Leg(PersonModel model, float scale, Quaternion[] pose, Quaternion[] turns, Vector3[] at, int thigh, Vector3 to, Quaternion foot)
        {
            int ankle = thigh + 2, toes = thigh + 3;
            turns[ankle] = foot;
            Bend(model, pose, turns, at, thigh, to);
            turns[toes] = foot * pose[toes];
            at[toes] = at[ankle] + foot * (model.Offset[toes] * (model.BaseScale * scale));
        }

        // 胳膊、腿：肘、膝留在动作里的那一面，末端（手腕、脚踝）放到 to，末端那块骨头朝哪不变。全是 Root 坐标。
        public static void Bend(PersonModel model, Quaternion[] pose, Quaternion[] turns, Vector3[] at, int upper, Vector3 to)
        {
            int lower = upper + 1, tip = upper + 2;
            Vector3 hip = at[upper], knee = at[lower], end = at[tip];
            float a = (knee - hip).magnitude, b = (end - knee).magnitude, full = a + b;
            var way = to - hip;
            var d = way.magnitude;
            // 快伸直时放软，膝盖不会啪地弹直。
            var soft = full * 0.99f;
            if (d > soft) d = soft + (full * Longest - soft) * (1f - Mathf.Exp(-(d - soft) / (full * Longest - soft)));
            d = Mathf.Max(d, Mathf.Abs(a - b) + 0.01f);
            var dir = way.normalized;
            var bend = knee - hip;
            bend -= dir * Vector3.Dot(bend, dir);
            if (bend.sqrMagnitude < 1e-7f) bend = turns[0] * Turn.Back(model.RestTurn[0]) * Vector3.forward;
            bend.Normalize();
            var along = (a * a + d * d - b * b) / (2f * d);
            var bent = hip + dir * along + bend * Mathf.Sqrt(Mathf.Max(0f, a * a - along * along));
            var first = Quaternion.FromToRotation(knee - hip, bent - hip);
            turns[upper] = first * turns[upper];
            var second = Quaternion.FromToRotation(first * (end - knee), hip + dir * d - bent);
            turns[lower] = second * first * turns[lower];
            pose[upper] = Turn.Back(turns[Bone.Parent[upper]]) * turns[upper];
            pose[lower] = Turn.Back(turns[upper]) * turns[lower];
            pose[tip] = Turn.Back(turns[lower]) * turns[tip];
            at[lower] = bent;
            at[tip] = hip + dir * d;
        }
    }
}
