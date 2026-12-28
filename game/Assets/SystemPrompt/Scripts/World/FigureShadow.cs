using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace SystemPrompt.World
{
    // 近处几个人自己身上的影子：给每人单独画两张深度图（全身一张从主光来，脸一张从脸前来），下巴落在脖子、裙摆落在腿上、刘海落在额头。
    // 城里的级联阴影一格好几毫米，拿来照脸全是锯齿；远处的人不画，着色器里只剩明暗交界。
    // 用法：FigureShadow.On(世界相机) 一次；造出一个完整的人时 Add，扔掉时 Remove。每帧的属性写在各 Renderer 的 MaterialPropertyBlock 里，
    // 只加自己的几项，别人写过的留着。这几个人身上的发丝、毛线也从这里画（StrandPainter）：要的是同一批人、同一张影子图。
    [RequireComponent(typeof(Camera))]
    public sealed class FigureShadow : MonoBehaviour
    {
        const int Tile = 1024, Across = 4, Down = 2, Most = Across * Down / 2;
        const float Reach = 14f;            // 离镜头多远以内的人才画

        public sealed class Caster
        {
            public Transform Root, Head;
            public Renderer[] Renderers;
            public float Height = 1.62f;
            internal PersonBody Body;
            internal float Away;
            internal bool On;
            internal (Renderer R, Material[] Mats)[] Draws;
        }

        static readonly List<Caster> all = new List<Caster>();
        static readonly int MapId = Shader.PropertyToID("_SelfMap"), BodyId = Shader.PropertyToID("_SelfBody"), HeadId = Shader.PropertyToID("_SelfHead"),
            OnId = Shader.PropertyToID("_SelfOn"), KeyId = Shader.PropertyToID("_PersonKey"), LightId = Shader.PropertyToID("_CityLight"), DepthId = Shader.PropertyToID("_PersonDepth");

        Camera view;
        RenderTexture map;
        CommandBuffer draw;
        MaterialPropertyBlock block;
        StrandPainter strands;
        readonly List<Caster> near = new List<Caster>();
        readonly Matrix4x4[] bodies = new Matrix4x4[Most];

        public static FigureShadow On(Camera camera)
        {
            camera.depthTextureMode |= DepthTextureMode.Depth;
            return camera.TryGetComponent<FigureShadow>(out var had) ? had : camera.gameObject.AddComponent<FigureShadow>();
        }

        internal static Caster Add(Transform root, float height, PersonBody body)
        {
            var c = new Caster { Root = root, Head = body.Bones[Bone.Head], Height = height, Renderers = body.Full, Body = body };
            c.Draws = System.Array.ConvertAll(c.Renderers, r => (r, r.sharedMaterials));
            all.Add(c);
            return c;
        }

        public static void Remove(Caster c) => all.Remove(c);

        // 换过材质（配色变体）以后叫一次。
        public static void Redress(Caster c) => c.Draws = System.Array.ConvertAll(c.Renderers, r => (r, r.sharedMaterials));

        // 主光：太阳压低到不会在脸上罩一层影子，再往镜头这边拉一点，走到哪边都看得见受光面。着色器和影子图用同一个方向。
        public static Vector3 KeyFor(Vector3 sun, Transform lens)
        {
            sun.y = Mathf.Clamp(sun.y, 0.18f, 0.62f);
            return (sun.normalized - lens.forward * 0.32f + lens.right * 0.06f).normalized;
        }

        void Awake()
        {
            view = GetComponent<Camera>();
            map = new RenderTexture(Tile * Across, Tile * Down, 24, RenderTextureFormat.Shadowmap) { name = "Figure Shadows", filterMode = FilterMode.Bilinear, wrapMode = TextureWrapMode.Clamp };
            map.Create();
            draw = new CommandBuffer { name = "Figure Shadows" };
            block = new MaterialPropertyBlock();
            if (StrandPainter.Able) strands = new StrandPainter(view);
        }

        void OnEnable() => Shader.SetGlobalFloat(DepthId, 1f);

        void OnDisable()
        {
            Shader.SetGlobalFloat(DepthId, 0f);
            Shader.SetGlobalVector(KeyId, Vector4.zero);
            strands?.Begin();
            foreach (var c in all) Switch(c, false);
        }

        void OnDestroy()
        {
            draw?.Release();
            strands?.Dispose();
            if (map != null) Destroy(map);
        }

        void OnPreRender()
        {
            var sun = (Vector3)Shader.GetGlobalVector(LightId);
            if (sun.sqrMagnitude < 0.01f) sun = new Vector3(-0.5f, 0.6f, 0.6f);
            var key = KeyFor(sun, transform);
            Shader.SetGlobalVector(KeyId, new Vector4(key.x, key.y, key.z, 1f));

            near.Clear();
            foreach (var c in all)
            {
                // 这台相机不画的层上的人不算（潜空间镜子里的分身）：丝是命令直接画的，不像身子会自己按层挑。
                var seen = c.Root != null && c.Root.gameObject.activeInHierarchy && (view.cullingMask & 1 << c.Root.gameObject.layer) != 0;
                c.Away = seen ? Vector3.Distance(c.Root.position + Vector3.up, transform.position) : float.MaxValue;
                if (c.Away < Reach) near.Add(c);
                else if (c.On) Switch(c, false);
            }
            near.Sort((a, b) => a.Away.CompareTo(b.Away));
            for (var i = near.Count - 1; i >= Most; i--)
            {
                if (near[i].On) Switch(near[i], false);
                near.RemoveAt(i);
            }
            strands?.Begin(map);
            if (near.Count == 0) return;

            draw.Clear();
            draw.SetRenderTarget(map);
            draw.ClearRenderTarget(true, false, Color.clear);
            draw.SetGlobalDepthBias(1.2f, 2.2f);
            // 身上的影子从高处来：下巴、裙摆的影子往下落，不往旁边拉。
            var toLight = (key + Vector3.up * 0.4f).normalized;
            for (var i = 0; i < near.Count; i++)
            {
                var c = near[i];
                var up = c.Root.up;
                var body = bodies[i] = Render(c, i * 2, c.Root.position + up * (c.Height * 0.5f), c.Height * 0.56f + 0.06f, toLight);
                var head = Render(c, i * 2 + 1, c.Head.position + up * 0.05f, c.Height * 0.13f, FaceLight(key, c.Root));
                foreach (var r in c.Renderers)
                {
                    if (r == null) continue;
                    r.GetPropertyBlock(block);
                    block.SetMatrix(BodyId, body);
                    block.SetMatrix(HeadId, head);
                    block.SetFloat(OnId, 1f);
                    r.SetPropertyBlock(block);
                }
                c.On = true;
            }
            draw.SetGlobalDepthBias(0f, 0f);
            draw.SetViewProjectionMatrices(view.worldToCameraMatrix, view.projectionMatrix);
            Graphics.ExecuteCommandBuffer(draw);
            Shader.SetGlobalTexture(MapId, map);
            if (strands == null) return;
            for (var i = near.Count - 1; i >= 0; i--) strands.Add(near[i].Body, near[i].Away, bodies[i]);      // 远的先画
            strands.End();
        }

        // 脸上的影子另有一盏偏平、偏正的光：刘海离额头有两三厘米，照实打下来整双眼睛都在影子里；画的时候只在发梢下面留窄窄一条。
        static Vector3 FaceLight(Vector3 key, Transform root)
        {
            var side = Mathf.Clamp(Vector3.Dot(key, root.right), -0.55f, 0.55f);
            return (root.forward + root.right * side + root.up * 0.26f).normalized;
        }

        // 画一格，返回世界坐标到图集坐标的矩阵。
        Matrix4x4 Render(Caster c, int tile, Vector3 centre, float radius, Vector3 toLight)
        {
            var back = radius + 0.6f;
            var world = Matrix4x4.TRS(centre + toLight * back, Quaternion.LookRotation(-toLight, Vector3.up), new Vector3(1f, 1f, -1f)).inverse;
            var proj = Matrix4x4.Ortho(-radius, radius, -radius, radius, 0.02f, back + radius);
            int x = tile % Across, y = tile / Across;
            draw.SetViewport(new Rect(x * Tile, y * Tile, Tile, Tile));
            draw.SetViewProjectionMatrices(world, proj);
            foreach (var (r, mats) in c.Draws)
            {
                if (r == null || !r.enabled || !r.gameObject.activeInHierarchy) continue;
                for (var s = 0; s < mats.Length; s++)
                {
                    var pass = mats[s] != null ? mats[s].FindPass("SELF") : -1;
                    if (pass >= 0) draw.DrawRenderer(r, mats[s], s, pass);
                }
            }
            if (SystemInfo.usesReversedZBuffer)
            {
                proj.m20 = -proj.m20;
                proj.m21 = -proj.m21;
                proj.m22 = -proj.m22;
                proj.m23 = -proj.m23;
            }
            var place = Matrix4x4.identity;
            place.m00 = 0.5f / Across;
            place.m11 = 0.5f / Down;
            place.m22 = 0.5f;
            place.m03 = (x + 0.5f) / Across;
            place.m13 = (y + 0.5f) / Down;
            place.m23 = 0.5f;
            return place * proj * world;
        }

        void Switch(Caster c, bool on)
        {
            c.On = on;
            foreach (var r in c.Renderers)
            {
                if (r == null) continue;
                r.GetPropertyBlock(block);
                block.SetFloat(OnId, on ? 1f : 0f);
                r.SetPropertyBlock(block);
            }
        }
    }
}
