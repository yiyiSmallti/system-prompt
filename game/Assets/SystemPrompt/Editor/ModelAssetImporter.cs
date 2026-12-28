using System;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace SystemPrompt.EditorTools
{
    // Import settings for the still things and the noise bodies' shapes (Resources/Models: plain meshes, no imported
    // materials) and the areas' scenery modelled in Blender (Resources/Scenes). The people are not here: they come
    // from Resources/World/People (Scripts/World/PersonModel.cs) and move by Resources/Models/Motions/People.
    class ModelAssetImporter : AssetPostprocessor
    {
        const string ModelRoot = "Assets/SystemPrompt/Resources/Models/";
        const string PropRoot = ModelRoot + "Props/"; // still things (Dungeon/SeaModels.cs): plain meshes
        const string NoiseRoot = ModelRoot + "Noise/"; // the noise bodies' shapes (Dungeon/SeaActors.cs NoiseLook): plain meshes
        const string SceneRoot = "Assets/SystemPrompt/Resources/Scenes/"; // Dungeon/SeaScene.cs

        void OnPreprocessModel()
        {
            if (assetPath.StartsWith(SceneRoot))
            {
                // Plain meshes. Their materials come in only for their names, which SeaScene turns into the sea's
                // cel shading, and the meshes stay readable so it can batch them.
                var scene = (ModelImporter)assetImporter;
                scene.animationType = ModelImporterAnimationType.None;
                scene.importAnimation = false;
                scene.importCameras = false;
                scene.importLights = false;
                scene.importBlendShapes = false;
                scene.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;
                scene.isReadable = true;
                scene.indexFormat = ModelImporterIndexFormat.Auto;
                return;
            }
            if (!assetPath.StartsWith(ModelRoot)) return;
            var importer = (ModelImporter)assetImporter;
            importer.materialImportMode = ModelImporterMaterialImportMode.None;
            importer.importCameras = false;
            importer.importLights = false;
            importer.importBlendShapes = false;
            importer.indexFormat = ModelImporterIndexFormat.Auto;
            importer.animationType = ModelImporterAnimationType.None;
            importer.importAnimation = false;
            // NoiseLook copies the noise bodies' meshes into its own at run time, which needs them readable.
            if (assetPath.StartsWith(NoiseRoot)) importer.isReadable = true;
        }

        // Bump when the import below changes, so the models and textures already in the library are redone.
        public override uint GetVersion() => 18;

        void OnPreprocessTexture()
        {
            if (!assetPath.StartsWith(PropRoot)) return;
            var importer = (TextureImporter)assetImporter;
            importer.textureType = TextureImporterType.Default;
            importer.sRGBTexture = true;
            importer.alphaSource = TextureImporterAlphaSource.None;
            importer.mipmapEnabled = true;
            importer.maxTextureSize = 1024;
            importer.textureCompression = TextureImporterCompression.CompressedHQ;
        }

        // The lounge tops are VRoid's hoodie with its hood and strings rubbed out and the rest filled one grey. What
        // was left of the hoodie's own dark paint shows on the figures as flaws: a wedge at each corner of the collar
        // (the hood's root), a dark line down each sleeve's seam, a notch by each armhole, and the hem's ribbing, drawn
        // as a row of near-black teeth, which under a lifted thigh read as the shorts coming through the cloth. Every
        // texel much darker than the top's one colour is given that colour (Plain); its alpha, which cuts the cloth's
        // outline, is left as it is.
        static readonly string[] PlainTops =
        {
            "Assets/SystemPrompt/Characters/PlayerFemaleLounge/N00_005_01_Tops_01_CLOTH.png",
            "Assets/SystemPrompt/Characters/PlayerMaleLounge/N00_005_01_Tops_01_CLOTH.png",
        };

        static void Plain(Texture2D texture, string path)
        {
            var pixels = texture.GetPixels32();
            // The one colour: the commonest among the opaque texels, to 5 bits a channel.
            var seen = new Dictionary<int, int>();
            foreach (var p in pixels)
            {
                if (p.a < 250) continue;
                var key = (p.r >> 3) << 10 | (p.g >> 3) << 5 | p.b >> 3;
                seen[key] = seen.TryGetValue(key, out var n) ? n + 1 : 1;
            }
            if (seen.Count == 0) return;
            var most = seen.OrderByDescending(kv => kv.Value).First().Key;
            long r = 0, g = 0, b = 0, count = 0;
            foreach (var p in pixels)
            {
                if (p.a < 250 || ((p.r >> 3) << 10 | (p.g >> 3) << 5 | p.b >> 3) != most) continue;
                r += p.r; g += p.g; b += p.b; count++;
            }
            var plain = new Color32((byte)(r / count), (byte)(g / count), (byte)(b / count), 255);
            var level = 0.75f * (plain.r + plain.g + plain.b);
            var changed = 0;
            for (var i = 0; i < pixels.Length; i++)
            {
                var p = pixels[i];
                if (p.r + p.g + p.b >= level) continue; // the clear texels too: the cut edge is filtered across them
                pixels[i] = new Color32(plain.r, plain.g, plain.b, p.a);
                changed++;
            }
            Knit(pixels, texture.width, texture.height);
            texture.SetPixels32(pixels);
            texture.Apply(true);
            Debug.Log($"{path}：{changed} 个深色像素填成上衣的颜色 #{ColorUtility.ToHtmlStringRGB(plain)}，再画成炭灰色的针织面料");
        }

        // The plain top painted as the design has it (assets/characters/protagonist-*-outfits.jpg, the lounge clothes):
        // charcoal, not the mid grey it was filled with; the weave as a fine grain and long soft folds down it; ribbing
        // (a darker band with fine upright lines, a seam where it is sewn on) along the hem, the cuffs and round the
        // neck. Places are those of VRoid's hoodie layout on a texture 2048 across, rows counted from the top: the body
        // across the lower half with its hem band from row 1956, a sleeve in each upper corner with its cuff from row
        // 880, the neck a notch in the body's top edge between columns 820 and 1230.
        static readonly Color32 Charcoal = new Color32(58, 59, 67, 255);

        static void Knit(Color32[] pixels, int width, int height)
        {
            var unit = width / 2048f;
            int At(int x, int row) => (height - 1 - row) * width + x;
            // How far each texel of the neck's surround is from the cloth's edge there, in texels (up to the collar's width).
            int collar = Mathf.RoundToInt(30 * unit), x0 = Mathf.RoundToInt(780 * unit), x1 = Mathf.RoundToInt(1270 * unit),
                r0 = Mathf.RoundToInt(900 * unit), r1 = Mathf.RoundToInt(1140 * unit);
            var edge = new int[(x1 - x0) * (r1 - r0)];
            for (var i = 0; i < edge.Length; i++) edge[i] = pixels[At(x0 + i % (x1 - x0), r0 + i / (x1 - x0))].a < 128 ? 0 : int.MaxValue;
            for (var step = 1; step <= collar + 5; step++)
                for (var i = 0; i < edge.Length; i++)
                {
                    if (edge[i] != int.MaxValue) continue;
                    int x = i % (x1 - x0), r = i / (x1 - x0);
                    if ((x > 0 && edge[i - 1] == step - 1) || (x + 1 < x1 - x0 && edge[i + 1] == step - 1)
                        || (r > 0 && edge[i - (x1 - x0)] == step - 1) || (r + 1 < r1 - r0 && edge[i + (x1 - x0)] == step - 1)) edge[i] = step;
                }
            int hem = Mathf.RoundToInt(1956 * unit), cuff = Mathf.RoundToInt(880 * unit), cuffEnd = Mathf.RoundToInt(1012 * unit),
                sleeveLeft = Mathf.RoundToInt(640 * unit), sleeveRight = Mathf.RoundToInt(1410 * unit), seam = Mathf.Max(2, Mathf.RoundToInt(5 * unit)),
                rib = Mathf.Max(3, Mathf.RoundToInt(7 * unit));
            for (var row = 0; row < height; row++)
                for (var x = 0; x < width; x++)
                {
                    var i = At(x, row);
                    // The weave: a grain texel by texel, and folds a hand wide running down the cloth.
                    var grain = Mathf.Repeat(Mathf.Sin(x * 12.9898f + row * 78.233f) * 43758.5453f, 1f) - 0.5f;
                    var fold = Mathf.Sin(x / (41f * unit) + 1.7f * Mathf.Sin(row / (330f * unit))) * Mathf.Sin(x / (97f * unit) + row / (610f * unit));
                    var shade = 1f + 0.05f * grain + 0.06f * fold;
                    var ribbed = false;
                    var sewn = false;
                    if (row >= hem) { ribbed = true; sewn = row < hem + seam; }
                    else if ((x < sleeveLeft || x > sleeveRight) && row >= cuff && row < cuffEnd) { ribbed = true; sewn = row < cuff + seam; }
                    else if (x >= x0 && x < x1 && row >= r0 && row < r1)
                    {
                        var d = edge[(row - r0) * (x1 - x0) + (x - x0)];
                        ribbed = d <= collar;
                        sewn = d > collar && d <= collar + seam;
                    }
                    if (ribbed) shade *= x / rib % 2 == 0 ? 0.8f : 0.9f;
                    if (sewn) shade *= 0.62f;
                    pixels[i] = new Color32((byte)Mathf.Clamp(Charcoal.r * shade, 0f, 255f), (byte)Mathf.Clamp(Charcoal.g * shade, 0f, 255f),
                        (byte)Mathf.Clamp(Charcoal.b * shade, 0f, 255f), pixels[i].a);
                }
        }

        // The girl's lounge shorts have white piping round each leg in the design; the texture (VRoid's shorts, black)
        // has none. A band of rows at each leg's hem, as fractions of the texture's height from the top, is painted
        // off-white where the cloth is.
        static readonly Dictionary<string, Vector2> Piped = new Dictionary<string, Vector2>
        {
            ["Assets/SystemPrompt/Characters/PlayerFemaleLounge/N00_001_01_Bottoms_01_CLOTH.png"] = new Vector2(0.316f, 0.3275f),
        };

        static void Pipe(Texture2D texture, Vector2 rows)
        {
            var pixels = texture.GetPixels32();
            int from = Mathf.RoundToInt(rows.x * texture.height), to = Mathf.RoundToInt(rows.y * texture.height);
            for (var row = from; row < to; row++)
                for (var x = 0; x < texture.width; x++)
                {
                    var i = (texture.height - 1 - row) * texture.width + x;
                    if (pixels[i].a >= 128) pixels[i] = new Color32(232, 234, 240, pixels[i].a);
                }
            texture.SetPixels32(pixels);
            texture.Apply(true);
        }

        void OnPostprocessTexture(Texture2D texture)
        {
            if (Array.IndexOf(PlainTops, assetPath) >= 0)
            {
                Plain(texture, assetPath);
                return;
            }
            if (Piped.TryGetValue(assetPath, out var piping)) Pipe(texture, piping);
        }
    }
}
