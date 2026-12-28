using System;
using System.Collections.Generic;
using System.IO;
using SystemPrompt.World;
using UnityEditor;
using UnityEditor.AssetImporters;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

namespace SystemPrompt.EditorTools
{
    // 大世界资产（Resources/World/**，格式见 art/world/SPEC.md）的导入规则。人物（World/People/）归 PeopleImporter。
    // 模型只要网格：材质只留名字，进游戏时按 materials.json 换掉（World/WorldAssets.cs）。
    class WorldImporter : AssetPostprocessor
    {
        const string WorldRoot = "Assets/SystemPrompt/Resources/World/";
        const string PeopleRoot = WorldRoot + "People/";
        const string AnimalRoot = WorldRoot + "animals/";   // 带骨架和动作

        bool Mine => assetPath.StartsWith(WorldRoot) && !assetPath.StartsWith(PeopleRoot);
        bool Animal => assetPath.StartsWith(AnimalRoot);
        bool Collision => assetPath.EndsWith("_col.fbx", StringComparison.OrdinalIgnoreCase);

        // 规则改了就加一，库里已有的会重导。
        public override uint GetVersion() => 4;

        void OnPreprocessModel()
        {
            if (!Mine) return;
            var importer = (ModelImporter)assetImporter;
            importer.importCameras = false;
            importer.importLights = false;
            importer.importVisibility = false;
            importer.importBlendShapes = false;
            importer.importConstraints = false;
            importer.importTangents = ModelImporterTangents.None;       // 不用法线贴图
            importer.indexFormat = ModelImporterIndexFormat.Auto;
            importer.meshCompression = ModelImporterMeshCompression.Off;
            importer.addCollider = false;
            importer.isReadable = false;
            importer.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;
            if (Animal)
            {
                importer.animationType = ModelImporterAnimationType.Generic;
                importer.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel;
                importer.importAnimation = true;
                return;
            }
            importer.animationType = ModelImporterAnimationType.None;
            importer.importAnimation = false;
            if (!Collision) return;
            // 碰撞体在后台线程烘焙（Physics.BakeMesh），要能读；只留位置，焊成一张连着的网。
            importer.isReadable = true;
            importer.materialImportMode = ModelImporterMaterialImportMode.None;
            importer.importNormals = ModelImporterNormals.None;
        }

        // Blender 导出的动作名带骨架前缀（Armature|walk），只留最后一段。循环不循环照 catalog.json 的 clips。
        void OnPreprocessAnimation()
        {
            if (!Mine || !Animal) return;
            var importer = (ModelImporter)assetImporter;
            var clips = importer.defaultClipAnimations;
            if (clips.Length == 0) return;               // _far 不带动作
            var path = AnimalRoot + "catalog.json";
            context.DependsOnSourceAsset(path);
            var listed = File.Exists(path) ? Json.Parse(File.ReadAllText(path), path)[Path.GetFileNameWithoutExtension(assetPath)]["clips"] : default;
            foreach (var clip in clips)
            {
                clip.name = clip.name.Substring(clip.name.LastIndexOf('|') + 1);
                if (!listed[clip.name].Exists) Debug.LogError($"{assetPath} 的动作 {clip.name} 不在 {path} 的 clips 里，当成循环的");
                clip.loopTime = listed[clip.name]["loop"].Bool(true);
                clip.loopPose = false;
            }
            importer.clipAnimations = clips;
        }

        // 材质只认名字：不用标准着色器，免得它的一堆变体跟进包里。
        void OnPreprocessMaterialDescription(MaterialDescription description, Material material, AnimationClip[] clips)
        {
            if (!Mine) return;
            material.shader = Shader.Find("Unlit/Color");
        }

        void OnPostprocessModel(GameObject root)
        {
            if (!Mine) return;
            if (!Animal) Level(root.transform);
            if (Collision)
            {
                foreach (var r in root.GetComponentsInChildren<MeshRenderer>(true)) Object.DestroyImmediate(r);
                foreach (var f in root.GetComponentsInChildren<MeshFilter>(true))
                {
                    if (f.sharedMesh == null) continue;
                    f.sharedMesh.uv = null;
                    f.sharedMesh.colors32 = null;
                }
                return;
            }
            // 没有顶点色 Unity 当全白，着色器会以为整栋楼都在随风摆。
            foreach (var f in root.GetComponentsInChildren<MeshFilter>(true)) Coloured(f.sharedMesh);
            foreach (var r in root.GetComponentsInChildren<SkinnedMeshRenderer>(true)) Coloured(r.sharedMesh);
            if (!Animal) Pools(root);
        }

        // 水面在哪、多高：materials.json 里 kind 是 water 的，平着的面按高低分开，各量一个盒子；瀑布、斜着流的不算。
        // 网格进了游戏就读不了，趁现在量。
        void Pools(GameObject root)
        {
            var path = Path.GetDirectoryName(assetPath).Replace('\\', '/') + "/materials.json";
            if (!File.Exists(path)) return;
            context.DependsOnSourceAsset(path);
            var looks = Json.Parse(File.ReadAllText(path), path);
            var levels = new Dictionary<int, Bounds>();
            foreach (var r in root.GetComponentsInChildren<MeshRenderer>(true))
            {
                var mesh = r.TryGetComponent<MeshFilter>(out var f) ? f.sharedMesh : null;
                var mats = r.sharedMaterials;
                Vector3[] points = null;
                for (var i = 0; mesh != null && i < mats.Length && i < mesh.subMeshCount; i++)
                {
                    if (mats[i] == null || looks[mats[i].name]["kind"].String() != "water") continue;
                    points ??= Array.ConvertAll(mesh.vertices, r.transform.TransformPoint);
                    var faces = mesh.GetTriangles(i);
                    for (var n = 0; n < faces.Length; n += 3)
                    {
                        Vector3 a = points[faces[n]], b = points[faces[n + 1]], c = points[faces[n + 2]];
                        if (Mathf.Abs(Vector3.Cross(b - a, c - a).normalized.y) < 0.98f) continue;
                        var level = Mathf.RoundToInt((a.y + b.y + c.y) / 3f * 5f);
                        var box = levels.TryGetValue(level, out var had) ? had : new Bounds(a, Vector3.zero);
                        box.Encapsulate(a);
                        box.Encapsulate(b);
                        box.Encapsulate(c);
                        levels[level] = box;
                    }
                }
            }
            if (levels.Count > 0) root.AddComponent<WaterBoxes>().Boxes = new List<Bounds>(levels.Values).ToArray();
        }

        void Coloured(Mesh mesh)
        {
            if (mesh == null || mesh.vertexCount == 0 || mesh.colors32.Length > 0) return;
            Debug.LogError($"{assetPath} 的网格 {mesh.name} 没有顶点色 Col，按不遮蔽、不摆动补上");
            var still = new Color32[mesh.vertexCount];
            for (var i = 0; i < still.Length; i++) still[i] = new Color32(255, 0, 128, 255);
            mesh.colors32 = still;
        }

        // 有的导出把坐标轴和单位的换算留在根节点上（转 90 度、放大 100 倍）。挪到下面一层：根永远是原样，用的人直接摆它。
        static void Level(Transform root)
        {
            if (root.localPosition == Vector3.zero && root.localRotation == Quaternion.identity && root.localScale == Vector3.one) return;
            Vector3 at = root.localPosition, size = root.localScale;
            var turn = root.localRotation;
            var under = new List<Transform>();
            foreach (Transform child in root) under.Add(child);
            if (root.TryGetComponent<MeshFilter>(out var filter))
            {
                var body = new GameObject(root.name).transform;
                body.gameObject.AddComponent<MeshFilter>().sharedMesh = filter.sharedMesh;
                if (root.TryGetComponent<MeshRenderer>(out var look))
                {
                    body.gameObject.AddComponent<MeshRenderer>().sharedMaterials = look.sharedMaterials;
                    Object.DestroyImmediate(look);
                }
                Object.DestroyImmediate(filter);
                body.SetParent(root, false);
                under.Add(body);
            }
            root.SetLocalPositionAndRotation(Vector3.zero, Quaternion.identity);
            root.localScale = Vector3.one;
            foreach (var child in under)
            {
                child.localPosition = at + turn * Vector3.Scale(size, child.localPosition);
                child.localRotation = turn * child.localRotation;
                child.localScale = Vector3.Scale(size, child.localScale);
            }
        }

        void OnPreprocessTexture()
        {
            if (!Mine) return;
            var importer = (TextureImporter)assetImporter;
            importer.textureType = TextureImporterType.Default;
            importer.sRGBTexture = true;
            importer.maxTextureSize = 2048;
            importer.textureCompression = TextureImporterCompression.CompressedHQ;
            importer.alphaSource = TextureImporterAlphaSource.FromInput;
            importer.npotScale = TextureImporterNPOTScale.None;                  // 黑板那种长条贴图不缩成 2 的幂，字会糊
            if (assetPath.Contains("/icons/"))
            {
                // 背包和商店里的图标，和 Resources/Art 的界面图一样导入
                importer.alphaIsTransparency = true;
                importer.mipmapEnabled = false;
                importer.wrapMode = TextureWrapMode.Clamp;
                return;
            }
            var kinds = Kinds();
            var cut = kinds.Contains("cutout");
            importer.wrapMode = TextureWrapMode.Repeat;
            importer.filterMode = FilterMode.Trilinear;
            importer.mipmapEnabled = true;
            importer.mipmapFilter = TextureImporterMipFilter.KaiserFilter;
            importer.alphaIsTransparency = cut || kinds.Contains("glass");
            // 叶子和铁丝网缩小后按 0.5 裁切会越来越秃，让每级 mip 的覆盖率不变
            importer.mipMapsPreserveCoverage = cut;
            importer.alphaTestReferenceValue = 0.5f;
            importer.anisoLevel = kinds.Contains("ground") ? 8 : 4;
        }

        // 用到这张贴图的材质种类（同一件的 materials.json）；它改了，贴图跟着重导。
        HashSet<string> Kinds()
        {
            var kinds = new HashSet<string>();
            var rest = assetPath.Substring(WorldRoot.Length);
            var slash = rest.IndexOf('/');
            if (slash < 0) return kinds;
            var path = WorldRoot + rest.Substring(0, slash) + "/materials.json";
            if (!File.Exists(path)) return kinds;
            context.DependsOnSourceAsset(path);
            var name = Path.GetFileName(assetPath);
            foreach (var m in Json.Parse(File.ReadAllText(path), path))
                if (Path.GetFileName(m["tex"].String()) == name) kinds.Add(m["kind"].String("opaque"));
            return kinds;
        }
    }

    // 树、路灯、长椅用 GPU instancing 一批批画（World/PropPool.cs），材质都是运行时造的。打包默认只给「有材质资产勾了 instancing」的
    // 着色器留这种变体，结果编辑器里好好的，打出来的包里它们一件都没有。所以进包前保证 Instancing Variants 是 Keep All。
    class InstancingVariants : IPreprocessBuildWithReport
    {
        const int KeepAll = 2;

        public int callbackOrder => 0;

        public void OnPreprocessBuild(BuildReport report)
        {
            var settings = new SerializedObject(GraphicsSettings.GetGraphicsSettings());
            var strip = settings.FindProperty("m_InstancingStripping");
            if (strip.intValue == KeepAll) return;
            strip.intValue = KeepAll;
            settings.ApplyModifiedPropertiesWithoutUndo();
            Debug.Log("Graphics Settings 的 Instancing Variants 改成 Keep All：大世界成片的道具要用");
        }
    }
}
