using System;
using System.Collections.Generic;
using SystemPrompt.World;
using UnityEngine;
using UnityEngine.UIElements;

namespace SystemPrompt.UI
{
    // 地图上的一个标记。
    public struct MapPin
    {
        public Vector3 At;
        public Glyph Icon;
        public Color Color;
        public float Size;          // 像素
        public bool Badge;          // 垫一块墨色斜片，图标用颜色；否则只画图标本身
        public bool Edge;           // 出了边就贴在边上，指个方向（追踪的委托）
        public bool On;             // 选中、追踪中：外面多一圈
        public float Alpha;
    }

    // 从上往下看的地图，北在上。小地图、全屏地图、房间平面图都用它：底图是 MapArt 烘出来的俯视图，
    // 没有底图的地方（迷宫）照布局的路网画走道。
    public sealed class MapView : VisualElement
    {
        static readonly Color Way = Palette.Hex("#5B6272");
        static readonly Color WayEdge = Palette.Hex("#0C0C10");

        public Vector2 Centre;                                   // 正中间是世界的哪一点（x、z）
        public float Scale = 1.6f;                               // 一米几个像素
        public Func<Rect, Vector2[]> Outline = Shape.Box();      // 裁成什么形状，要凸的
        public Color Ground = Palette.Hex("#1B1D25");            // 底图以外
        public MapArt Art;
        public bool Dark = true;                                 // 用底图的哪一套颜色
        public bool Framed;                                      // 底图是桌上的一张纸：四周一道墨边、一片影子
        public readonly List<MapPin> Pins = new List<MapPin>();

        // 玩家：没有就不画。
        public Vector3? Me;
        public float MyYaw, LookYaw;
        public float MySize = 11f;
        public bool Cone = true;

        // 照路网画：迷宫。只画看见过的节点之间的走道。
        public Layout Ways;
        public Func<int, bool> Seen;

        // 画在标记下面、底图上面。
        public Action<Painter2D, MapView> Under;

        Vector2 middle => contentRect.center;

        public MapView(string classes, VisualElement parent)
        {
            Ui.AddClasses(this, classes);
            pickingMode = PickingMode.Ignore;
            generateVisualContent += Draw;
            parent?.Add(this);
        }

        public Vector2 ToLocal(Vector3 world) => middle + new Vector2(world.x - Centre.x, Centre.y - world.z) * Scale;
        public Vector2 ToLocal(Vector2 world) => middle + new Vector2(world.x - Centre.x, Centre.y - world.y) * Scale;
        public Vector2 ToWorld(Vector2 local) => Centre + new Vector2(local.x - middle.x, middle.y - local.y) / Scale;

        public void Refresh() => MarkDirtyRepaint();

        void Draw(MeshGenerationContext mgc)
        {
            var r = contentRect;
            if (r.width <= 0 || r.height <= 0) return;
            var edge = Outline(r);
            var p = mgc.painter2D;
            p.fillColor = Art != null && !Framed ? MapArt.Blank(Dark) : Ground;
            Trace(p, edge);
            p.Fill();

            var picture = Art?.Picture(Dark);
            var paper = Art != null ? new Rect(ToLocal(new Vector2(Art.Area.xMin, Art.Area.yMax)), Art.Area.size * Scale) : default;
            if (Framed && picture != null)
            {
                p.fillColor = Palette.Ink.WithAlpha(0.28f);
                Trace(p, Shape.Box()(new Rect(paper.position + new Vector2(14f, 16f), paper.size)));
                p.Fill();
            }
            if (picture != null) Paint(mgc, edge, picture);
            if (Framed && picture != null)
            {
                p.strokeColor = Palette.Ink;
                p.lineWidth = 6f;
                p.lineJoin = LineJoin.Miter;
                Trace(p, Shape.Box()(paper));
                p.Stroke();
            }
            if (Ways != null) Paths(p, r);
            Under?.Invoke(p, this);
            foreach (var pin in Pins) Pin(p, pin, edge);
            if (Me.HasValue) Player(p, edge);
        }

        // 底图裁成外框的形状：外框的每个角在图上取一点颜色坐标。
        void Paint(MeshGenerationContext mgc, Vector2[] edge, Texture picture)
        {
            var area = Art.Area;
            // 外框和图的范围相交的部分，免得边上拉出条纹。
            var shape = Clip(edge, new Rect(ToLocal(new Vector2(area.xMin, area.yMax)), area.size * Scale));
            if (shape.Count < 3) return;
            var mesh = mgc.Allocate(shape.Count, (shape.Count - 2) * 3, picture);
            foreach (var at in shape)
            {
                var w = ToWorld(at);
                var u = new Vector2((w.x - area.xMin) / area.width, (w.y - area.yMin) / area.height);
                mesh.SetNextVertex(new Vertex
                {
                    position = new Vector3(at.x, at.y, Vertex.nearZ),
                    tint = Color.white,
                    uv = u,
                });
            }
            for (var i = 1; i + 1 < shape.Count; i++)
            {
                mesh.SetNextIndex(0);
                mesh.SetNextIndex((ushort)i);
                mesh.SetNextIndex((ushort)(i + 1));
            }
        }

        static List<Vector2> Clip(Vector2[] shape, Rect to)
        {
            var list = new List<Vector2>(shape);
            for (var side = 0; side < 4; side++)
            {
                float Out(Vector2 v) => side switch { 0 => to.xMin - v.x, 1 => v.x - to.xMax, 2 => to.yMin - v.y, _ => v.y - to.yMax };
                var next = new List<Vector2>();
                for (var i = 0; i < list.Count; i++)
                {
                    Vector2 a = list[i], b = list[(i + 1) % list.Count];
                    float da = Out(a), db = Out(b);
                    if (da <= 0f) next.Add(a);
                    if (da < 0f && db > 0f || da > 0f && db < 0f) next.Add(Vector2.Lerp(a, b, da / (da - db)));
                }
                list = next;
                if (list.Count == 0) break;
            }
            return list;
        }

        void Paths(Painter2D p, Rect view)
        {
            var near = new Rect(view.x - 60f, view.y - 60f, view.width + 120f, view.height + 120f);
            p.lineCap = LineCap.Round;
            for (var pass = 0; pass < 2; pass++)
            {
                p.strokeColor = pass == 0 ? WayEdge : Way;
                foreach (var (a, b, width) in Ways.Edges)
                {
                    if (Seen != null && !(Seen(a) && Seen(b))) continue;
                    Vector2 from = ToLocal(Ways.Nodes[a]), to = ToLocal(Ways.Nodes[b]);
                    if (!near.Contains(from) && !near.Contains(to)) continue;
                    p.lineWidth = Mathf.Max(3f, width * Scale) + (pass == 0 ? 5f : 0f);
                    p.BeginPath();
                    p.MoveTo(from);
                    p.LineTo(to);
                    p.Stroke();
                }
            }
        }

        void Pin(Painter2D p, MapPin pin, Vector2[] edge)
        {
            var at = ToLocal(pin.At);
            var held = false;
            if (!Within(edge, at, pin.Edge ? pin.Size * 0.62f : pin.Size * 0.2f))
            {
                if (!pin.Edge) return;
                at = Pull(edge, middle, at, pin.Size * 0.62f);
                held = true;
            }
            var a = pin.Alpha <= 0f ? 1f : pin.Alpha;
            var half = pin.Size * 0.5f;
            if (pin.On)
            {
                p.strokeColor = pin.Color.WithAlpha(a);
                p.lineWidth = 2.5f;
                p.BeginPath();
                p.Arc(at, half + 6f, Angle.Degrees(0f), Angle.Degrees(360f));
                p.Stroke();
            }
            if (pin.Badge)
            {
                var k = half * 0.28f;
                Fill(p, Palette.Ink.WithAlpha(0.35f * a), at + new Vector2(-half + k, -half) + new Vector2(2.5f, 2.5f), at + new Vector2(half, -half) + new Vector2(2.5f, 2.5f),
                    at + new Vector2(half - k, half) + new Vector2(2.5f, 2.5f), at + new Vector2(-half, half) + new Vector2(2.5f, 2.5f));
                Fill(p, pin.Color.WithAlpha(a), at + new Vector2(-half + k, -half), at + new Vector2(half, -half), at + new Vector2(half - k, half), at + new Vector2(-half, half));
                Glyphs.Draw(p, pin.Icon, at, pin.Size * 0.68f, Palette.Ink.WithAlpha(a), 2.6f);
                return;
            }
            if (pin.Icon == Glyph.Target)
            {
                // 委托的菱形：墨边、绿心；贴在边上时旁边不再画别的，方向就看它在哪边。
                Glyphs.Draw(p, Glyph.Target, at, pin.Size + 6f, Palette.Ink.WithAlpha(a));
                Glyphs.Draw(p, Glyph.Target, at, pin.Size, pin.Color.WithAlpha(a));
                Glyphs.Draw(p, Glyph.Target, at, pin.Size * (held ? 0.36f : 0.42f), Palette.Ink.WithAlpha(a));
                return;
            }
            Glyphs.Draw(p, pin.Icon, at, pin.Size, Palette.Ink.WithAlpha(0.9f * a), 6f);
            Glyphs.Draw(p, pin.Icon, at, pin.Size, pin.Color.WithAlpha(a), 2.6f);
        }

        void Player(Painter2D p, Vector2[] edge)
        {
            var at = ToLocal(Me.Value);
            if (!Within(edge, at, 4f)) return;
            if (Cone)
            {
                // 镜头看着的方向：一片淡淡的扇形。
                p.fillColor = Palette.Paper.WithAlpha(0.16f);
                p.BeginPath();
                p.MoveTo(at);
                p.Arc(at, MySize * 4.2f, Angle.Degrees(LookYaw - 90f - 32f), Angle.Degrees(LookYaw - 90f + 32f));
                p.ClosePath();
                p.Fill();
            }
            var a = MyYaw * Mathf.Deg2Rad;
            var f = new Vector2(Mathf.Sin(a), -Mathf.Cos(a));
            var s = new Vector2(-f.y, f.x);
            p.BeginPath();
            p.MoveTo(at + f * MySize);
            p.LineTo(at - f * MySize * 0.75f + s * MySize * 0.72f);
            p.LineTo(at - f * MySize * 0.32f);
            p.LineTo(at - f * MySize * 0.75f - s * MySize * 0.72f);
            p.ClosePath();
            p.fillColor = Palette.Green;
            p.strokeColor = Palette.Ink;
            p.lineWidth = 5f;
            p.lineJoin = LineJoin.Round;
            p.Stroke();
            p.Fill();
        }

        static void Trace(Painter2D p, Vector2[] pts)
        {
            p.BeginPath();
            p.MoveTo(pts[0]);
            for (var i = 1; i < pts.Length; i++) p.LineTo(pts[i]);
            p.ClosePath();
        }

        static void Fill(Painter2D p, Color color, Vector2 a, Vector2 b, Vector2 c, Vector2 d)
        {
            p.fillColor = color;
            p.BeginPath();
            p.MoveTo(a);
            p.LineTo(b);
            p.LineTo(c);
            p.LineTo(d);
            p.ClosePath();
            p.Fill();
        }

        // 在凸多边形里，离每条边至少 margin。
        static bool Within(Vector2[] pts, Vector2 at, float margin)
        {
            for (var i = 0; i < pts.Length; i++)
            {
                Vector2 a = pts[i], e = pts[(i + 1) % pts.Length] - a;
                if ((e.x * (at.y - a.y) - e.y * (at.x - a.x)) / e.magnitude < margin) return false;
            }
            return true;
        }

        // 从中间往外的方向上，框里最远的那一点。
        static Vector2 Pull(Vector2[] pts, Vector2 from, Vector2 to, float margin)
        {
            float lo = 0f, hi = 1f;
            for (var i = 0; i < 18; i++)
            {
                var k = (lo + hi) * 0.5f;
                if (Within(pts, Vector2.Lerp(from, to, k), margin)) lo = k;
                else hi = k;
            }
            return Vector2.Lerp(from, to, lo);
        }
    }
}
