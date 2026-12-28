using System.Collections.Generic;
using SystemPrompt.UI;
using UnityEngine;

namespace SystemPrompt.Dungeon
{
    // 海底裂开的一道缝，主线里灯塔照着的出口：中间黑得看不见底，两边的断口被光照亮，往外淡下去。沿自己的 z 轴躺着，
    // Open 从中间往两头裂开。
    sealed class SeaCrack
    {
        const float Length = 11f, Widest = 0.75f;           // 多长；最宽处离中线多远
        const int Steps = 26;
        const float OpenSeconds = 1.1f;

        public readonly Transform Root;
        readonly Transform gash;
        readonly Material look;
        float openedAt = -100f;

        public SeaCrack(Transform parent, Color light)
        {
            Root = Parts.Node("Crack", parent);
            look = SeaArt.Glow(SeaArt.White, Color.white);
            look.SetFloat("_DstBlend", (float)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);     // 盖住海底，不是往上加光
            gash = Parts.Shape("Gash", Root, Shape(light), look, new Vector3(0f, 0.04f, 0f)).transform;
        }

        public void Open(float time)
        {
            openedAt = time;
            Root.gameObject.SetActive(true);
            Animate(time);
        }

        public void Animate(float time)
        {
            var u = Mathf.Clamp01((time - openedAt) / OpenSeconds);
            gash.localScale = new Vector3(Mathf.Max(0.02f, Ease.OutBack(u)), 1f, Mathf.Lerp(0.25f, 1f, Ease.OutCubic(u)));
            look.SetColor("_Color", Color.white * (1f + 0.12f * Mathf.Sin(time * 1.7f)));
        }

        // 缝里还有光照不到的深处，冒出来的泡从这里来：at 0 到 1 是从一头到另一头。
        public Vector3 Along(float at) => Root.TransformPoint(Middle(at), 0.1f, (at - 0.5f) * Length);

        static float Middle(float at) => 0.55f * Mathf.Sin(at * 9f + 0.6f) * Mathf.Sin(at * Mathf.PI) + 0.22f * Mathf.Sin(at * 31f);

        static Mesh Shape(Color light)
        {
            var points = new List<Vector3>();
            var colours = new List<Color>();
            var corners = new List<int>();
            // 从一边到另一边：外面的光晕淡到没有，断口最亮，一进去就暗，中间全黑。
            var rim = (light * 2.6f).WithAlpha(0.55f);
            var glow = (light * 1.1f).WithAlpha(0.28f);
            var wall = (light * 0.16f).WithAlpha(0.97f);
            var pit = new Color(0f, 0f, 0f, 1f);
            const int across = 9;
            for (var i = 0; i <= Steps; i++)
            {
                var at = (float)i / Steps;
                var z = (at - 0.5f) * Length;
                var middle = Middle(at);
                var open = Widest * Mathf.Pow(Mathf.Max(0f, Mathf.Sin(at * Mathf.PI)), 0.7f);      // 末端的正弦会差一点点变成负的，开方就坏了
                float Edge(int salt) => open * (0.62f + 0.38f * DungeonWorld.Hash(i, salt));    // 两边各裂各的
                float left = Edge(3), right = Edge(11), shine = 0.9f * Mathf.Sin(at * Mathf.PI);
                void Point(float x, Color c)
                {
                    points.Add(new Vector3(x, 0f, z));
                    colours.Add(c);
                }
                Point(middle - left - shine - 0.05f, glow.WithAlpha(0f));
                Point(middle - left - 0.07f, glow);
                Point(middle - left, rim);
                Point(middle - left * 0.86f, wall);
                Point(middle, pit);
                Point(middle + right * 0.86f, wall);
                Point(middle + right, rim);
                Point(middle + right + 0.07f, glow);
                Point(middle + right + shine + 0.05f, glow.WithAlpha(0f));
                if (i == Steps) break;
                for (var k = 0; k < across - 1; k++)
                {
                    int a = i * across + k, b = a + across;
                    corners.AddRange(new[] { a, b, a + 1, a + 1, b, b + 1 });
                }
            }
            var mesh = new Mesh { name = "Crack" };
            mesh.SetVertices(points);
            mesh.SetColors(colours);
            mesh.SetUVs(0, points.ConvertAll(_ => new Vector2(0.5f, 0.5f)));
            mesh.SetTriangles(corners, 0);
            return mesh;
        }
    }
}
