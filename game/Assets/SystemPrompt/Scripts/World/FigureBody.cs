using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace SystemPrompt.World
{
    // 站在场景里的一个模型：骨头、几档网格、每人自己的着色参数。
    sealed class PersonBody
    {
        static readonly int InShade = Shader.PropertyToID("_InShade"), Fade = Shader.PropertyToID("_Fade"),
            HeadPos = Shader.PropertyToID("_HeadPos"), HeadFwd = Shader.PropertyToID("_HeadFwd"), HeadUp = Shader.PropertyToID("_HeadUp");

        public readonly PersonModel Model;
        public readonly GameObject Object;
        public readonly Transform[] Nodes;                       // 全部节点，次序和预制体一样
        public readonly Transform[] Bones = new Transform[Bone.All];
        public readonly SkinnedMeshRenderer Face;
        public readonly Renderer[] Full;                         // 全模那几张
        public int Level { get; private set; } = -1;             // 0 全模，1 减面的，2 并成一张的，3 不画
        readonly List<(SkinnedMeshRenderer Skin, SkinnedMeshRenderer Origin, int Levels)> parts = new List<(SkinnedMeshRenderer, SkinnedMeshRenderer, int)>();
        readonly MaterialPropertyBlock block = new MaterialPropertyBlock();
        PersonSkin skin;
        bool shown = true, casting = true, coarse;
        (float Shade, float Fade) lit;

        public PersonBody(PersonModel model, Transform parent, string variant)
        {
            Model = model;
            Object = UnityEngine.Object.Instantiate(model.Prefab, parent, false);
            Object.name = model.Data.look;
            Object.transform.localPosition = Vector3.zero;
            Object.transform.localRotation = Quaternion.identity;
            var animator = Object.GetComponent<Animator>();
            if (animator != null) animator.enabled = false;      // 动作由 FigureMotor 写
            Nodes = Object.GetComponentsInChildren<Transform>(true);
            for (var b = 0; b < Bone.All; b++) Bones[b] = model.Index[b] < 0 ? null : Nodes[model.Index[b]];
            var origins = model.Prefab.GetComponentsInChildren<SkinnedMeshRenderer>(true);
            var skins = Object.GetComponentsInChildren<SkinnedMeshRenderer>(true);
            var levels = 0;
            for (var i = 0; i < skins.Length; i++)
            {
                var name = skins[i].name;
                var on = name == "Body_L2" ? 1 << 2 : name == "Body_L1" ? 1 << 1 : name == "Body" ? 1 : 3;
                levels |= on;
                parts.Add((skins[i], origins[i], on));
                if (name == "Face") Face = skins[i];
                if (name == "Body_L2") far = skins[i];
                Set(skins[i]);
            }
            if ((levels & 4) == 0) Debug.LogError($"人物 {model.Data.look} 没有远景网格 Body_L2，远处会一直画全模");
            has = levels;
            Full = parts.FindAll(p => (p.Levels & 1) != 0).ConvertAll(p => (Renderer)p.Skin).ToArray();
            Wear(variant);
            model.Come();
        }

        bool gone;

        // 这个人不在了；没人穿的外观 PersonModel 会收走。
        public void Dispose()
        {
            if (gone) return;
            gone = true;
            Model.Go();
        }

        readonly int has;
        readonly SkinnedMeshRenderer far;                        // 并成一张的那个，近处也用它投影：一次绘制顶二十几次，地上看不出差别

        void Set(SkinnedMeshRenderer skin)
        {
            skin.updateWhenOffscreen = false;
            skin.skinnedMotionVectors = false;
            skin.lightProbeUsage = LightProbeUsage.Off;
            skin.reflectionProbeUsage = ReflectionProbeUsage.Off;
            skin.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
            // 包围盒挂在胯上，躺倒、伸手都装得下。
            skin.rootBone = Bones[Bone.Hips];
            skin.localBounds = new Bounds(Vector3.zero, Vector3.one * (Model.Data.height * 1.5f / Model.BaseScale));
        }

        public void Wear(string variant)
        {
            skin = Model.Skin(variant);
            coarse = false;
            foreach (var (part, origin, _) in parts) part.sharedMaterials = skin.For(origin);
            Refresh();
        }

        // 换一档网格。缺的档用更细的顶上。
        public void Show(int level)
        {
            if (level == 2 && (has & 4) == 0) level = 1;
            if (level == 1 && (has & 2) == 0) level = 0;
            if (level == Level) return;
            Level = level;
            Refresh();
        }

        public bool Shown { set { if (shown != value) { shown = value; Refresh(); } } }

        void Refresh()
        {
            if (Level < 0) return;
            foreach (var (part, _, levels) in parts)
            {
                var draws = Level < 3 && (levels & 1 << Level) != 0;
                var on = shown && (draws || part == far && Level < 3 && casting);
                if (part.gameObject.activeSelf != on) part.gameObject.SetActive(on);
                var mode = !casting || far != null && part != far ? ShadowCastingMode.Off : draws ? ShadowCastingMode.On : ShadowCastingMode.ShadowsOnly;
                if (part.shadowCastingMode != mode) part.shadowCastingMode = mode;
            }
            if (Face == null || coarse == (Level == 1)) return;
            coarse = Level == 1;
            foreach (var (part, origin, _) in parts)
                if (part == Face) part.sharedMaterials = coarse ? skin.Coarse(origin) : skin.For(origin);
        }

        public void Shadows(bool on)
        {
            if (casting == on) return;
            casting = on;
            Refresh();
        }

        public bool Visible
        {
            get
            {
                foreach (var (part, _, levels) in parts)
                    if (Level >= 0 && (levels & 1 << Level) != 0 && part.isVisible) return true;
                return false;
            }
        }

        // 每帧（远的隔几帧）：在影子里多少、淡出多少、头在哪朝哪。
        public void Light(float shade, float fade, Vector3 head, Quaternion turn)
        {
            lit = (shade, fade);
            block.SetFloat(InShade, shade);
            block.SetFloat(Fade, fade);
            block.SetVector(HeadPos, head);
            block.SetVector(HeadFwd, turn * Vector3.forward);
            block.SetVector(HeadUp, turn * Vector3.up);
            foreach (var (part, _, levels) in parts)
                if ((levels & 1 << Level) != 0) part.SetPropertyBlock(block);
        }

        // 丝在 PersonStrands.compute 里上色，要其中两样；solid 再整个淡掉几成（走远了的）。
        public void Paint(CommandBuffer on, ComputeShader into, float solid)
        {
            on.SetComputeFloatParam(into, InShade, lit.Shade);
            on.SetComputeFloatParam(into, Fade, 1f - (1f - lit.Fade) * solid);
        }

        public Material Strand(StrandSet set) => skin.Strand(set);

        public void Destroy() => UnityEngine.Object.Destroy(Object);
    }

    // 在不在影子里：从胸口朝太阳打一条线，隔一会儿看一次，慢慢过渡。
    struct Shaded
    {
        float now, to, next;
        bool known;

        public float Now => now;

        public float Step(float dt, Vector3 chest, float every)
        {
            next -= dt;
            if (next <= 0f)
            {
                // 错开，别所有人同一帧打线。
                next = every * (known ? 1f : UnityEngine.Random.value);
                to = !FigureLight.Indoors && Physics.Raycast(chest, FigureLight.ToSun, 220f, FigureMotor.Solid, QueryTriggerInteraction.Ignore) ? 1f : 0f;
                if (!known) now = to;
                known = true;
            }
            return now = Mathf.MoveTowards(now, to, dt * 4.5f);
        }

        public void Reset() => this = default;
    }
}
