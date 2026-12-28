using System;
using System.IO;
using UnityEditor;
using UnityEditor.AssetImporters;
using UnityEngine;

namespace SystemPrompt.EditorTools
{
    // 大世界的人（Resources/World/People/<look>/，由 art/characters/kit/person.py 导出）的导入规则：骨头、法线和形态键
    // 照原样，贴图颜色一点不改。材质只留名字，进游戏时按 json 做（World/FigureMaterials.cs）。衣料的织纹（Resources/World/Weave/）也归这里。
    class PeopleImporter : AssetPostprocessor
    {
        const string Root = "Assets/SystemPrompt/Resources/World/People/", Weaves = "Assets/SystemPrompt/Resources/World/Weave/";

        bool Mine => assetPath.StartsWith(Root);

        // 规则改了就加一，库里已有的会重导。
        public override uint GetVersion() => 5;

        void OnPreprocessModel()
        {
            if (!Mine) return;
            var importer = (ModelImporter)assetImporter;
            importer.importAnimation = false;
            importer.importCameras = false;
            importer.importLights = false;
            importer.importVisibility = false;
            importer.importConstraints = false;
            importer.importBlendShapes = true;
            importer.importNormals = ModelImporterNormals.Import;                // 法线是按着色画的（脸向球面靠），不能重算
            importer.importBlendShapeNormals = ModelImporterNormals.None;
            importer.importTangents = ModelImporterTangents.None;
            importer.meshCompression = ModelImporterMeshCompression.Off;
            importer.indexFormat = ModelImporterIndexFormat.Auto;
            importer.skinWeights = ModelImporterSkinWeights.Standard;
            importer.optimizeGameObjects = false;
            importer.isReadable = false;
            importer.addCollider = false;
            importer.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;
            importer.animationType = ModelImporterAnimationType.Generic;         // 要留着骨头；动作是自己摆的（World/FigureMotor.cs），不要 Avatar
            importer.avatarSetup = ModelImporterAvatarSetup.NoAvatar;
        }

        // 材质只认名字：不用标准着色器，免得它的一堆变体跟进包里。
        void OnPreprocessMaterialDescription(MaterialDescription description, Material material, AnimationClip[] clips)
        {
            if (Mine) material.shader = Shader.Find("Unlit/Color");
        }

        void OnPostprocessModel(GameObject root)
        {
            if (!Mine) return;
            foreach (var skin in root.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                var mesh = skin.sharedMesh;
                if (mesh == null) continue;
                // 苹果虚拟机的显卡会把缺的顶点流读成乱数（issue #1），颜色和 uv 一定要有。
                if (mesh.colors32.Length == 0)
                {
                    var colors = new Color32[mesh.vertexCount];
                    for (var i = 0; i < colors.Length; i++) colors[i] = new Color32(255, 128, 255, 255);
                    mesh.colors32 = colors;
                }
                if (mesh.uv.Length == 0) mesh.uv = new Vector2[mesh.vertexCount];
                if (mesh.uv2.Length > 0) Threads(mesh);
                // Blender 导出时每个形态键都停在 1，不归零就是闭着眼张着嘴。
                for (var i = 0; i < mesh.blendShapeCount; i++) skin.SetBlendShapeWeight(i, 0f);
            }
        }

        // 第二套 UV 是衣料摊平以后的位置（米）。横向的纱在每个顶点朝哪边记在切线里：缎子、丝袜的反光顺着它走，蒙皮时跟着转。
        static void Threads(Mesh mesh)
        {
            var at = mesh.vertices;
            var normals = mesh.normals;
            var cloth = mesh.uv2;
            var across = new Vector3[at.Length];
            for (var s = 0; s < mesh.subMeshCount; s++)
            {
                var t = mesh.GetTriangles(s);
                for (var i = 0; i < t.Length; i += 3)
                {
                    int a = t[i], b = t[i + 1], c = t[i + 2];
                    Vector3 e = at[b] - at[a], f = at[c] - at[a];
                    Vector2 p = cloth[b] - cloth[a], q = cloth[c] - cloth[a];
                    var area = p.x * q.y - p.y * q.x;
                    if (Mathf.Abs(area) < 1e-12f) continue;                  // 没有布坐标的部件全是 0
                    var way = (e * q.y - f * p.y).normalized * (Mathf.Sign(area) * Vector3.Cross(e, f).magnitude);
                    across[a] += way;
                    across[b] += way;
                    across[c] += way;
                }
            }
            var tangents = new Vector4[at.Length];
            for (var i = 0; i < at.Length; i++)
            {
                var way = Vector3.ProjectOnPlane(across[i], normals[i]).normalized;
                tangents[i] = new Vector4(way.x, way.y, way.z, 1f);
            }
            mesh.tangents = tangents;
        }

        [Serializable] class Paints { public Paint[] materials; }
        [Serializable] class Paint { public string tex, blend; }

        // 这张贴图是不是剪出来的发片用的，看同一个人的 json。
        bool CutOut(string name)
        {
            var folder = Path.GetDirectoryName(Path.GetDirectoryName(assetPath)).Replace('\\', '/');
            var json = $"{folder}/{Path.GetFileName(folder)}.json";
            context.DependsOnSourceAsset(json);
            if (!File.Exists(json)) return false;
            return Array.Exists(JsonUtility.FromJson<Paints>(File.ReadAllText(json)).materials, m => m.tex == name && m.blend == "cutout");
        }

        void OnPreprocessTexture()
        {
            var importer = (TextureImporter)assetImporter;
            if (assetPath.StartsWith(Weaves))
            {
                // 织纹是深浅，不是颜色：中灰不变，越远越平。
                importer.textureType = TextureImporterType.Default;
                importer.sRGBTexture = false;
                importer.alphaSource = TextureImporterAlphaSource.None;
                importer.maxTextureSize = 1024;
                importer.mipmapEnabled = true;
                importer.filterMode = FilterMode.Trilinear;
                importer.anisoLevel = 8;
                importer.wrapMode = TextureWrapMode.Repeat;
                importer.textureCompression = TextureImporterCompression.CompressedHQ;
                return;
            }
            if (!Mine) return;
            var name = Path.GetFileNameWithoutExtension(assetPath);
            importer.textureType = TextureImporterType.Default;
            importer.sRGBTexture = true;
            importer.alphaSource = TextureImporterAlphaSource.FromInput;
            importer.alphaIsTransparency = false;                                // 开着会把透明处的颜色改掉
            if (name == "flat")
            {
                // 远景网格的色卡：一格一个颜色，不能糊到隔壁；配色变体要读出来重涂。
                importer.isReadable = true;
                importer.mipmapEnabled = false;
                importer.filterMode = FilterMode.Point;
                importer.wrapMode = TextureWrapMode.Clamp;
                importer.textureCompression = TextureImporterCompression.Uncompressed;
                return;
            }
            importer.isReadable = false;
            // 主角和三位同伴常在镜头跟前，留 2048；其他人除了脸都减半，不然几十个人各带四十来兆贴图，全城走一圈要两个多 G。
            var close = name.StartsWith("face_", StringComparison.Ordinal) || Array.Exists(new[] { "player_", "chatgpt", "claude", "deepseek" }, who => assetPath.Contains("/People/" + who));
            // 发片一张图集装一整头，剪出来的边远了也要留住原来的宽窄。
            var cut = CutOut(name);
            importer.maxTextureSize = (close ? 2048 : 1024) * (cut ? 2 : 1);
            importer.mipmapEnabled = true;
            importer.mipMapsPreserveCoverage = cut;
            importer.alphaTestReferenceValue = 0.5f;
            importer.mipmapFilter = TextureImporterMipFilter.KaiserFilter;
            importer.filterMode = FilterMode.Trilinear;
            importer.anisoLevel = 4;
            importer.wrapMode = name.StartsWith("face_", StringComparison.Ordinal) ? TextureWrapMode.Clamp : TextureWrapMode.Repeat;
            importer.textureCompression = TextureImporterCompression.CompressedHQ;
        }
    }
}
