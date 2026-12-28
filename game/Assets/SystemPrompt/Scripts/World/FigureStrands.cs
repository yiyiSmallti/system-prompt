using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace SystemPrompt.World
{
    // json 里 strands 的一行：同一种材质上的一组丝（头发、毛线），由 art/characters/kit/strands.py 写出。
    [Serializable]
    sealed class PersonStrand
    {
        public string name, material;
        public int verts, count;                                // 长丝的网格几个顶点，几节丝
        public float wide, soft, relief;                        // 最粗的一节（米）、明暗交界多宽、毛线一针有多圆
        public bool yarn, two;                                  // 毛线；两面都看得见（发片）
        public string[] bones;
    }

    // 一个外观的一组丝，数据放在显卡上，长成这样的人共用。
    sealed class StrandSet
    {
        public const string Folder = "World/Strands/";
        const int Corner = 28, Stretch = 32;                    // 一个顶点、一节丝几个字节，排法见 strands.py
        public const int Batch = 64, Most = 64 * Batch * Batch; // 计算着色器里一批几节；一组最多几节

        public readonly PersonStrand Data;
        public readonly GraphicsBuffer Rest, Strands;
        public readonly int[] Nodes;                            // 用到的骨头在 GetComponentsInChildren 的次序里排第几
        public readonly Matrix4x4[] ToBone;                     // T 姿的模型坐标 -> 骨头自己的坐标

        // 数据对不上就报错，返回 null。
        public static StrandSet Make(string look, PersonStrand data, TextAsset file, GameObject prefab)
        {
            var size = data.verts * Corner + data.count * Stretch;
            if (file == null || file.dataSize != size)
            {
                Debug.LogError($"人物 {look} 的丝 Resources/{Folder}{look}/{data.name}.bytes {(file == null ? "没有" : $"大小不对：{file.dataSize}，json 里是 {size}")}");
                return null;
            }
            if (data.count > Most) Debug.LogError($"人物 {look} 的丝 {data.name} 有 {data.count} 节，只画得了 {Most} 节");
            return new StrandSet(data, file, prefab);
        }

        StrandSet(PersonStrand data, TextAsset file, GameObject prefab)
        {
            Data = data;
            var bytes = file.GetData<byte>();
            var corners = data.verts * Corner;
            Rest = new GraphicsBuffer(GraphicsBuffer.Target.Structured, data.verts, Corner);
            Rest.SetData(bytes.GetSubArray(0, corners));
            Strands = new GraphicsBuffer(GraphicsBuffer.Target.Structured, data.count * 2, Stretch / 2);
            Strands.SetData(bytes.GetSubArray(corners, data.count * Stretch));

            var nodes = prefab.GetComponentsInChildren<Transform>(true);
            var root = prefab.transform.localToWorldMatrix;
            Nodes = Array.ConvertAll(data.bones, b => Array.FindIndex(nodes, n => n.name == b));
            ToBone = Array.ConvertAll(Nodes, i => i < 0 ? throw new InvalidOperationException($"丝 {data.name} 用的骨头模型里没有") : nodes[i].worldToLocalMatrix * root);
            Application.quitting += Free;
        }

        public void Free()
        {
            Application.quitting -= Free;
            Rest.Dispose();
            Strands.Dispose();
        }
    }

    // 画近处几个人身上的丝。FigureShadow 每帧出图前把人一个个交过来，PersonStrands.compute 当场摆好顶点、挑出看得见的
    // 几节、上好颜色；画的那一下排在天空之后、半透明的东西之前。
    sealed class StrandPainter : IDisposable
    {
        static class Id
        {
            public static readonly int Rest = P("_Rest"), Bones = P("_Bones"), Held = P("_Held"), Corners = P("_Corners"), Strands = P("_Strands"), Marks = P("_Marks"), Starts = P("_Starts"), Drawn = P("_Drawn"), Args = P("_Args"),
                Count = P("_Count"), Few = P("_Few"), Total = P("_Total"), Groups = P("_Groups"), Keep = P("_Keep"), Inner = P("_Inner"), Swell = P("_Swell"), Size = P("_Size"), Body = P("_SelfBody"),
                Lens = P("_LensAt"), Right = P("_LensRight"), Up = P("_LensUp"), Ahead = P("_LensAhead"), Sides = P("_LensSides"), Eye = P("_WorldSpaceCameraPos"), Shadow = P("_SelfMap"), City = P("_CityMap");
            public static readonly int[] Colors = { P("_Base"), P("_Shade"), P("_Under") }, Numbers = { P("_Edge"), P("_Soft"), P("_Relief"), P("_Yarn"), P("_Two"), P("_Wide") };

            static int P(string name) => Shader.PropertyToID(name);
        }

        const int Skin = 0, Mark = 1, Sum = 2, Paint = 3;       // PersonStrands.compute 里的次序
        const float Thin = 0.45f;                               // 丝最细画成几个像素（σ），和着色器里一致
        const float Usual = 0.6f;                               // 大多数丝是最粗那节的几成
        const float Over = 1f;                                // 走远以后还留的丝叠起来盖住几层
        // 屏幕上一个像素在人身上有多大（米）：到前一个数开始淡，到后一个数不画，底下手绘的头发、印着针脚的布接着看。
        // 丝细过半个像素就看不出一根一根了，几万片叠在巴掌大的一块上，多重采样时比整个人还贵。
        static readonly Vector2 HairGone = new Vector2(0.0017f, 0.0027f), YarnGone = new Vector2(0.0013f, 0.0021f), InnerGone = new Vector2(0.0009f, 0.0018f);      // 最后一个是发片朝里的那面

        // 一帧里一个人的一组丝占一张。
        sealed class Desk : IDisposable
        {
            public GraphicsBuffer Bones, Held, Marks, Starts, Drawn;
            public readonly GraphicsBuffer Args = new GraphicsBuffer(GraphicsBuffer.Target.IndirectArguments, 5, sizeof(uint));

            public void Fit(PersonStrand data)
            {
                Room(ref Bones, data.bones.Length * 3, 16);
                Room(ref Held, data.verts, 32);
                Room(ref Marks, Groups(data), 8);
                Room(ref Starts, Groups(data), 4);
                Room(ref Drawn, data.count, 40);
            }

            static void Room(ref GraphicsBuffer buffer, int count, int stride)
            {
                if (buffer != null && buffer.count >= count) return;
                buffer?.Dispose();
                buffer = new GraphicsBuffer(GraphicsBuffer.Target.Structured, count, stride);
            }

            public void Dispose()
            {
                foreach (var b in new[] { Bones, Held, Marks, Starts, Drawn, Args }) b?.Dispose();
            }
        }

        static ComputeShader maker;
        static GraphicsBuffer quads;                            // 一节两个三角形，大家共用
        static int quadsFor;

        readonly Camera view;
        readonly CommandBuffer make = new CommandBuffer { name = "Strand Making" }, draw = new CommandBuffer { name = "Strands" };
        readonly MaterialPropertyBlock block = new MaterialPropertyBlock();
        readonly List<Desk> desks = new List<Desk>();
        readonly Plane[] frustum = new Plane[6];
        readonly Vector4[] sides = new Vector4[4];
        Vector4[] rows = new Vector4[0];
        int used;

        static int Groups(PersonStrand data) => (Mathf.Min(data.count, StrandSet.Most) + StrandSet.Batch - 1) / StrandSet.Batch;

        public static bool Able => SystemInfo.supportsComputeShaders && SystemInfo.supportsIndirectArgumentsBuffer && SystemInfo.maxComputeBufferInputsVertex >= 1 && SystemInfo.maxComputeBufferInputsCompute >= 5;

        public StrandPainter(Camera view)
        {
            this.view = view;
            if (maker == null) maker = Resources.Load<ComputeShader>("Shaders/PersonStrands");
            if (maker == null) Debug.LogError("找不到 Resources/Shaders/PersonStrands.compute");
            view.AddCommandBuffer(CameraEvent.BeforeForwardAlpha, draw);
        }

        // shadow 是人身上影子的图。
        public void Begin(Texture shadow = null)
        {
            make.Clear();
            draw.Clear();
            used = 0;
            if (maker == null || shadow == null) return;
            GeometryUtility.CalculateFrustumPlanes(view, frustum);
            for (var i = 0; i < 4; i++) sides[i] = new Vector4(frustum[i].normal.x, frustum[i].normal.y, frustum[i].normal.z, frustum[i].distance);
            var lens = view.transform;
            var at = lens.position;
            make.SetComputeVectorArrayParam(maker, Id.Sides, sides);
            make.SetComputeVectorParam(maker, Id.Lens, new Vector4(at.x, at.y, at.z, Pixel(1f)));
            make.SetComputeVectorParam(maker, Id.Eye, at);
            make.SetComputeVectorParam(maker, Id.Right, lens.right);
            make.SetComputeVectorParam(maker, Id.Up, lens.up);
            make.SetComputeVectorParam(maker, Id.Ahead, lens.forward);
            make.SetComputeIntParam(maker, Id.Few, Mathf.Min(4, QualitySettings.skinWeights == SkinWeights.Unlimited ? 4 : (int)QualitySettings.skinWeights));      // 和底下的网格用一样多的骨头
            make.SetComputeTextureParam(maker, Paint, Id.Shadow, shadow);
            make.SetComputeTextureParam(maker, Paint, Id.City, Shader.GetGlobalTexture(Id.City) ?? Texture2D.blackTexture);
        }

        // 离镜头这么远，一个像素多宽（米）。
        float Pixel(float away) => 2f * away * Mathf.Tan(view.fieldOfView * 0.5f * Mathf.Deg2Rad) / view.pixelHeight;

        // 一个人。away 离镜头多远；self 是自己身上的影子图里全身那张的矩阵。
        public void Add(PersonBody body, float away, in Matrix4x4 self)
        {
            var sets = body.Model.Strands;
            if (maker == null || sets.Length == 0 || body.Level != 0) return;
            var root = body.Object.transform;
            float size = root.lossyScale.y, high = body.Model.Data.height * size;
            if (!GeometryUtility.TestPlanesAABB(frustum, new Bounds(root.position + root.up * (high * 0.5f), Vector3.one * (high * 1.3f)))) return;
            var pixel = Pixel(away);
            foreach (var set in sets)
            {
                var data = set.Data;
                var gone = data.yarn ? YarnGone : HairGone;
                var fade = Mathf.InverseLerp(gone.y, gone.x, pixel);
                if (fade <= 0f) continue;
                var paint = body.Strand(set);
                if (paint == null) continue;
                // 细过一个像素的丝只能画成一个像素宽、淡一些，不如少画几根，剩下的粗一点补上；毛线缺一针就是个洞，不收。
                var keep = data.yarn ? 1f : Mathf.Clamp(Over * data.wide * Usual * size / (Thin * pixel), 0.08f, 1f);

                if (used == desks.Count) desks.Add(new Desk());
                var desk = desks[used++];
                desk.Fit(data);
                foreach (var id in Id.Colors) make.SetComputeVectorParam(maker, id, paint.GetColor(id));
                foreach (var id in Id.Numbers) make.SetComputeFloatParam(maker, id, paint.GetFloat(id));
                body.Paint(make, maker, fade);
                make.SetComputeFloatParam(maker, Id.Keep, keep);
                make.SetComputeFloatParam(maker, Id.Inner, Mathf.InverseLerp(InnerGone.y, InnerGone.x, pixel));
                make.SetComputeFloatParam(maker, Id.Swell, 1f / Covered(keep));
                make.SetComputeFloatParam(maker, Id.Size, size);
                make.SetComputeMatrixParam(maker, Id.Body, self);
                Hold(body, set, desk);
                Make(set, desk);
                block.SetBuffer(Id.Drawn, desk.Drawn);
                draw.DrawProceduralIndirect(Quads(data.count), Matrix4x4.identity, paint, 0, MeshTopology.Triangles, desk.Args, 0, block);
            }
        }

        // 排在镜头开画之前算完，不打断它那一遍。
        public void End()
        {
            if (used > 0) Graphics.ExecuteCommandBuffer(make);
        }

        // 只留 keep 成的丝时总共还剩几成：排在边上的那些是半淡的（计算着色器里的 keep）。
        static float Covered(float keep)
        {
            if (keep * 1.3f <= 1f) return keep * 1.15f;
            return keep + (1.3f * keep * (1f - keep) - (1f - keep * keep) * 0.5f) / (0.3f * keep);
        }

        // 骨头此刻在哪。
        void Hold(PersonBody body, StrandSet set, Desk desk)
        {
            if (rows.Length < set.Nodes.Length * 3) rows = new Vector4[set.Nodes.Length * 3];
            for (var i = 0; i < set.Nodes.Length; i++)
            {
                var m = body.Nodes[set.Nodes[i]].localToWorldMatrix * set.ToBone[i];
                rows[i * 3] = m.GetRow(0);
                rows[i * 3 + 1] = m.GetRow(1);
                rows[i * 3 + 2] = m.GetRow(2);
            }
            desk.Bones.SetData(rows, 0, 0, set.Nodes.Length * 3);
        }

        void Make(StrandSet set, Desk desk)
        {
            var groups = Groups(set.Data);
            make.SetComputeIntParam(maker, Id.Count, set.Data.verts);
            make.SetComputeIntParam(maker, Id.Total, Mathf.Min(set.Data.count, StrandSet.Most));
            make.SetComputeIntParam(maker, Id.Groups, groups);

            make.SetComputeBufferParam(maker, Skin, Id.Rest, set.Rest);
            make.SetComputeBufferParam(maker, Skin, Id.Bones, desk.Bones);
            make.SetComputeBufferParam(maker, Skin, Id.Held, desk.Held);
            make.DispatchCompute(maker, Skin, (set.Data.verts + 63) / 64, 1, 1);

            foreach (var kernel in new[] { Mark, Paint })
            {
                make.SetComputeBufferParam(maker, kernel, Id.Corners, desk.Held);
                make.SetComputeBufferParam(maker, kernel, Id.Strands, set.Strands);
            }
            foreach (var kernel in new[] { Mark, Sum, Paint }) make.SetComputeBufferParam(maker, kernel, Id.Marks, desk.Marks);
            foreach (var kernel in new[] { Sum, Paint }) make.SetComputeBufferParam(maker, kernel, Id.Starts, desk.Starts);
            make.SetComputeBufferParam(maker, Sum, Id.Args, desk.Args);
            make.SetComputeBufferParam(maker, Paint, Id.Drawn, desk.Drawn);
            make.DispatchCompute(maker, Mark, groups, 1, 1);
            make.DispatchCompute(maker, Sum, 1, 1, 1);
            make.DispatchCompute(maker, Paint, groups, 1, 1);
        }

        static GraphicsBuffer Quads(int count)
        {
            if (quads != null && quads.IsValid() && quadsFor >= count) return quads;
            if (quads == null) Application.quitting += () => quads?.Dispose();
            quads?.Dispose();
            quadsFor = Mathf.NextPowerOfTwo(count);
            var index = new uint[quadsFor * 6];
            for (uint q = 0, i = 0; q < quadsFor; q++)
                foreach (var corner in new uint[] { 0, 1, 2, 0, 2, 3 }) index[i++] = q * 4 + corner;
            quads = new GraphicsBuffer(GraphicsBuffer.Target.Index, index.Length, sizeof(uint));
            quads.SetData(index);
            return quads;
        }

        public void Dispose()
        {
            if (view != null) view.RemoveCommandBuffer(CameraEvent.BeforeForwardAlpha, draw);
            make.Release();
            draw.Release();
            foreach (var desk in desks) desk.Dispose();
            desks.Clear();
        }
    }
}
