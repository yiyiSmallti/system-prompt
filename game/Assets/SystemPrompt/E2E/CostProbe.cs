#if UNITY_EDITOR || SP_E2E
using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using SystemPrompt.World;
using Unity.Profiling;
using Unity.Profiling.LowLevel;
using Unity.Profiling.LowLevel.Unsafe;
using UnityEngine;

namespace SystemPrompt.E2E
{
    // 一帧的时间花在哪：画面停着不换，先量整帧、主线程、渲染线程、显卡各多少毫秒，再一样一样关掉看省下多少；
    // 开发版（BuildTools.BuildE2E -development）里另把引擎自己的计时标记排个名。StageRun 的 -cost 每一场量一次，写进 cost.txt。
    static class CostProbe
    {
        const int Warm = 25, Frames = 90, Listed = 55;

        public static IEnumerator Run(string title, Camera lens, StringBuilder log)
        {
            log.AppendLine($"\n== {title}　{Screen.width}×{Screen.height}");
            yield return Take("全部都画", log, null, null);
            yield return Counts(log);
            var mask = lens.cullingMask;
            yield return Take("不画人", log, () => lens.cullingMask = mask & ~(1 << 9 | 1 << 10), () => lens.cullingMask = mask);
            yield return Take("不画街和屋子", log, () => lens.cullingMask = mask & ~(1 << 8), () => lens.cullingMask = mask);
            var shadows = QualitySettings.shadows;
            yield return Take("不要太阳的影子", log, () => QualitySettings.shadows = ShadowQuality.Disable, () => QualitySettings.shadows = shadows);
            foreach (var extra in lens.GetComponents<MonoBehaviour>().Where(m => m.enabled).ToList())
                yield return Take($"关掉 {extra.GetType().Name}", log, () => extra.enabled = false, () => extra.enabled = true);
            int wide = Screen.width, high = Screen.height;
            yield return Take("画面缩到一半", log, () => Screen.SetResolution(wide / 2, high / 2, false), () => Screen.SetResolution(wide, high, false));
            yield return Markers(log);
        }

        static IEnumerator Take(string what, StringBuilder log, Action off, Action on)
        {
            off?.Invoke();
            for (var i = 0; i < Warm; i++) yield return null;
            var got = new FrameTiming[1];
            double frame = 0, main = 0, wait = 0, draw = 0, gpu = 0;
            var n = 0;
            for (var i = 0; i < Frames; i++)
            {
                FrameTimingManager.CaptureFrameTimings();
                yield return null;
                frame += Time.unscaledDeltaTime * 1000.0;
                if (FrameTimingManager.GetLatestTimings(1, got) == 0) continue;
                n++;
                main += got[0].cpuMainThreadFrameTime;
                wait += got[0].cpuMainThreadPresentWaitTime;
                draw += got[0].cpuRenderThreadFrameTime;
                gpu += got[0].gpuFrameTime;
            }
            on?.Invoke();
            n = Mathf.Max(n, 1);
            log.AppendLine($"{what,-14}\t整帧 {frame / Frames:0.0}\t主线程 {main / n:0.0}（等画面 {wait / n:0.0}）\t渲染线程 {draw / n:0.0}\t显卡 {gpu / n:0.0}");
        }

        static IEnumerator Counts(StringBuilder log)
        {
            var names = new[] { "SetPass Calls Count", "Draw Calls Count", "Batches Count", "Triangles Count", "Vertices Count", "Shadow Casters Count", "Visible Skinned Meshes Count" };
            var all = names.Select(n => ProfilerRecorder.StartNew(ProfilerCategory.Render, n)).ToList();
            for (var i = 0; i < 5; i++) yield return null;
            log.AppendLine("数量\t" + string.Join("\t", names.Select((n, i) => $"{n.Replace(" Count", "")} {(all[i].Valid ? all[i].LastValue : -1)}")));
            foreach (var r in all) r.Dispose();
        }

        // 正式版里读不到这些标记，列出来是空的。
        static IEnumerator Markers(StringBuilder log)
        {
            var handles = new List<ProfilerRecorderHandle>();
            ProfilerRecorderHandle.GetAvailable(handles);
            var all = new List<(string Name, ProfilerRecorder Rec)>();
            foreach (var h in handles)
            {
                var d = ProfilerRecorderHandle.GetDescription(h);
                if (d.UnitType != ProfilerMarkerDataUnit.TimeNanoseconds) continue;
                all.Add((d.Name, new ProfilerRecorder(h, 1, ProfilerRecorderOptions.Default | ProfilerRecorderOptions.StartImmediately)));
            }
            var sums = new double[all.Count];
            for (var i = 0; i < Warm; i++) yield return null;
            for (var i = 0; i < Frames; i++)
            {
                yield return null;
                for (var k = 0; k < all.Count; k++)
                    if (all[k].Rec.Valid) sums[k] += all[k].Rec.LastValue / 1e6;
            }
            foreach (var k in Enumerable.Range(0, all.Count).OrderByDescending(k => sums[k]).Take(Listed))
                if (sums[k] / Frames > 0.05) log.AppendLine($"    {sums[k] / Frames,7:0.00}\t{all[k].Name}");
            foreach (var a in all) a.Rec.Dispose();
        }
    }
}
#endif
