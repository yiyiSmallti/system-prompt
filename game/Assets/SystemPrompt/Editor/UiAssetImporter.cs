using UnityEditor;
using UnityEngine;

namespace SystemPrompt.EditorTools
{
    // Import settings for the 2D UI art and music, so nobody has to set them by hand per file.
    class UiAssetImporter : AssetPostprocessor
    {
        const string ArtRoot = "Assets/SystemPrompt/Resources/Art/";
        const string BgmRoot = "Assets/SystemPrompt/Resources/Audio/BGM/";
        const string AmbienceRoot = "Assets/SystemPrompt/Resources/Audio/Ambience/";
        const string VoiceRoot = "Assets/SystemPrompt/Resources/Audio/Voice/";
        const string TransitionRoot = ArtRoot + "Transitions/";

        void OnPreprocessTexture()
        {
            if (!assetPath.StartsWith(ArtRoot)) return;
            var importer = (TextureImporter)assetImporter;
            importer.textureType = TextureImporterType.Default;
            importer.alphaIsTransparency = true; // portraits are cut out; avoids dark fringes when scaled
            importer.mipmapEnabled = false;
            importer.npotScale = TextureImporterNPOTScale.None;
            importer.wrapMode = TextureWrapMode.Clamp;
            importer.maxTextureSize = 2048;
            importer.textureCompression = TextureImporterCompression.CompressedHQ;
            if (!assetPath.StartsWith(TransitionRoot)) return;
            // The transition textures scroll and tile in Shaders/ScreenFx.shader. The circuit board isn't
            // seamless, so it mirrors; the noise holds data in its channels and is read raw.
            importer.alphaIsTransparency = false;
            importer.wrapMode = assetPath.Contains("circuit") ? TextureWrapMode.Mirror : TextureWrapMode.Repeat;
            if (assetPath.Contains("noise"))
            {
                importer.sRGBTexture = false;
                importer.textureCompression = TextureImporterCompression.Uncompressed;
            }
        }

        void OnPreprocessAudio()
        {
            if (assetPath.StartsWith(VoiceRoot))
            {
                // Voiced lines (Tools/voice_lines.py): short and loaded one at a time as their line comes up,
                // so they are decompressed on load and play the moment the line does. 解压放在后台线程
                // （loadInBackground）：AudioService.VoiceFor 一拿到台词就开始解码，不在 Play 时卡主线程。
                var voice = (AudioImporter)assetImporter;
                voice.loadInBackground = true;
                var vs = voice.defaultSampleSettings;
                vs.loadType = AudioClipLoadType.DecompressOnLoad;
                vs.compressionFormat = AudioCompressionFormat.Vorbis;
                vs.quality = 0.5f;
                voice.defaultSampleSettings = vs;
                voice.forceToMono = true;
                return;
            }
            if (assetPath.StartsWith(AmbienceRoot))
            {
                // 大世界的环境声：几段叠着放、随时淡入淡出，压缩着放在内存里，后台读进来，走到新街区时不卡。
                var bed = (AudioImporter)assetImporter;
                bed.loadInBackground = true;
                var bs = bed.defaultSampleSettings;
                bs.loadType = AudioClipLoadType.CompressedInMemory;
                bs.compressionFormat = AudioCompressionFormat.Vorbis;
                bs.quality = 0.5f;
                bed.defaultSampleSettings = bs;
                return;
            }
            if (!assetPath.StartsWith(BgmRoot)) return;
            var importer = (AudioImporter)assetImporter;
            var settings = importer.defaultSampleSettings;
            settings.loadType = AudioClipLoadType.Streaming;
            settings.compressionFormat = AudioCompressionFormat.Vorbis;
            settings.quality = 0.6f;
            importer.defaultSampleSettings = settings;
        }
    }
}
