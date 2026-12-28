using SystemPrompt.World;
using UnityEngine;

namespace SystemPrompt.Dungeon
{
    // 新人物的着色器认的是大世界的光（_City*、FigureLight）。潜空间的相机画之前换成海里的光，画完换回去。
    // 要加在 FigureShadow 前面：它画前读 _CityLight。
    [RequireComponent(typeof(Camera))]
    sealed class SeaPersonLight : MonoBehaviour
    {
        const int Lamps = 12;                           // CityCommon.cginc 里那两个数组的长度
        static readonly Vector3 ToSun = new Vector3(0.35f, 1f, 0.25f).normalized;   // DungeonWorld.ApplySea 的 _SeaLightDir
        static readonly Vector3 Current = new Vector3(0.22f, 0.05f, 0.1f);          // 水流带着头发、衣摆慢慢漂

        static readonly string[] Vectors = { "_CityLight", "_CityLit", "_CityShade", "_CityFill", "_CityBounce", "_CityAo", "_CityFog", "_CityClock", "_CityWind", "_CityWet",
            "_CityHorizon", "_CityAnti", "_CityMid", "_CityHalo", "_CitySunAt", "_CityFocus", "_CityMapAt", "_CityWindow", "_CityLamps" };
        static readonly string[] Floats = { "_CityInside", "_CitySamples", "_PersonDepth" };

        readonly Vector4[] vectors = new Vector4[19];
        readonly float[] floats = new float[3];
        readonly Vector4[] lampAt = new Vector4[Lamps], lampColour = new Vector4[Lamps], wasAt = new Vector4[Lamps], wasColour = new Vector4[Lamps];
        Camera eye;
        bool depth;

        // FigureLight 全场只有一份，迷宫和压在它上面的战斗场会同时拿着，也不一定后来的先收：头一个接手时记下原样，
        // 最后一个收掉时才放回去。
        static int users;
        static Camera wasView;
        static Vector3 wasSun, wasWind;
        static bool wasIndoors;
        bool taken;

        // 自身阴影和发丝每台相机都有。depth 是它的深度图能不能用：镜子的近裁剪面是斜的，深度读出来不是远近，
        // 描边的光、透过头发的眉眼就不画。
        public static SeaPersonLight Fit(Camera camera, bool depth)
        {
            var light = camera.gameObject.AddComponent<SeaPersonLight>();
            light.eye = camera;
            light.depth = depth;
            FigureShadow.On(camera);
            if (!depth) camera.depthTextureMode = DepthTextureMode.None;
            return light;
        }

        // 动人之前每帧调：远近分级、背光、头发的风按这台相机来。
        public void Use()
        {
            if (!taken)
            {
                taken = true;
                if (users++ == 0) (wasView, wasSun, wasWind, wasIndoors) = (FigureLight.View, FigureLight.ToSun, FigureLight.Wind, FigureLight.Indoors);
            }
            FigureLight.View = eye;
            FigureLight.ToSun = ToSun;
            FigureLight.Wind = Current;
            FigureLight.Indoors = true;                 // 海里没有挡太阳的东西
        }

        // 场子收掉时调。FigureShadow 关掉时会把全局的 _PersonDepth 清零，大世界的相机还要用，放回原样。
        public void Close()
        {
            var depth = Shader.GetGlobalFloat("_PersonDepth");
            if (TryGetComponent<FigureShadow>(out var shade)) DestroyImmediate(shade);
            Shader.SetGlobalFloat("_PersonDepth", depth);
            if (!taken) return;
            taken = false;
            if (--users == 0) (FigureLight.View, FigureLight.ToSun, FigureLight.Wind, FigureLight.Indoors) = (wasView, wasSun, wasWind, wasIndoors);
        }

        void OnPreRender()
        {
            for (var i = 0; i < Vectors.Length; i++) vectors[i] = Shader.GetGlobalVector(Vectors[i]);
            for (var i = 0; i < Floats.Length; i++) floats[i] = Shader.GetGlobalFloat(Floats[i]);
            var at = Shader.GetGlobalVectorArray("_CityLampAt");
            var colour = Shader.GetGlobalVectorArray("_CityLampColor");
            for (var i = 0; i < Lamps; i++)
            {
                wasAt[i] = at != null && i < at.Length ? at[i] : default;
                wasColour[i] = colour != null && i < colour.Length ? colour[i] : default;
            }

            var surface = Shader.GetGlobalColor("_SeaSurfaceColor");
            var ground = Shader.GetGlobalColor("_SeaGroundColor");
            var fog = Shader.GetGlobalColor("_SeaFogColor");        // 雾的颜色、浓淡读场子写好的这两个：停电变黑只改它们
            // 主光跟着镜头，在右上方（同旧人物的 Toon.shader）：定死在世界里的话，从队伍背后拍正好拍到暗的一面。
            var t = transform;
            var key = (t.right * 0.8f - t.forward * 0.35f + Vector3.up * 0.9f).normalized;
            Set("_CityLight", new Vector4(key.x, key.y, key.z, 1f));
            // 海水的颜色只染一点，染多了皮肤发灰。
            Set("_CityLit", Color.Lerp(Color.white, surface, 0.05f));
            Set("_CityShade", Color.Lerp(Color.white, surface, 0.15f) * new Color(1f, 1f, 1f, 0f));
            Set("_CityFill", Color.Lerp(Color.white, surface, 0.1f));
            Set("_CityBounce", Color.Lerp(Color.white, ground, 0.15f));
            Set("_CityAo", new Vector4(0.62f, 0.56f, 0.74f, 1f));
            Set("_CityFog", new Vector4(Shader.GetGlobalFloat("_SeaFogDensity"), 4f, 0.96f, 0f));
            Set("_CityClock", new Vector4(Time.time, 0f, 0f, 1f));
            Set("_CityWind", Vector4.zero);
            Set("_CityWet", Vector4.zero);
            Set("_CityHorizon", fog);
            Set("_CityAnti", fog);
            Set("_CityMid", fog);
            Set("_CityHalo", Vector4.zero);
            Set("_CitySunAt", new Vector4(ToSun.x, ToSun.y, ToSun.z, 0f));
            Set("_CityFocus", Vector4.zero);
            Set("_CityMapAt", Vector4.zero);
            Set("_CityWindow", Vector4.zero);
            Shader.SetGlobalFloat("_CityInside", 0.2f);
            Shader.SetGlobalFloat("_CitySamples", Mathf.Max(1, QualitySettings.antiAliasing));
            Shader.SetGlobalFloat("_PersonDepth", depth ? 1f : 0f);

            // 海里的点光（SeaLights，最多四盏）和特效的闪光照到人身上，乘的数让它们和照在噪声体上差不多亮。
            var sea = Shader.GetGlobalVectorArray("_SeaPointPos");
            var seaColour = Shader.GetGlobalVectorArray("_SeaPointColor");
            var lit = (int)Shader.GetGlobalFloat("_SeaPoints");
            for (var i = 0; i < lit; i++)
            {
                lampAt[i] = sea[i];
                lampColour[i] = seaColour[i] * 1.2f;
            }
            var flash = Shader.GetGlobalColor("_SeaFlashColor");
            if (flash.r + flash.g + flash.b > 0.01f)
            {
                lampAt[lit] = Shader.GetGlobalVector("_SeaFlashPos");
                lampColour[lit++] = flash * 2.3f;
            }
            Shader.SetGlobalVectorArray("_CityLampAt", lampAt);
            Shader.SetGlobalVectorArray("_CityLampColor", lampColour);
            Set("_CityLamps", new Vector4(lit, 1e4f, 1e4f + 1f, 1f));   // w 1 是灯直接加上去；海里底光本来就亮，照城里那样先让开底光，人反而变暗
        }

        void OnPostRender()
        {
            for (var i = 0; i < Vectors.Length; i++) Set(Vectors[i], vectors[i]);
            for (var i = 0; i < Floats.Length; i++) Shader.SetGlobalFloat(Floats[i], floats[i]);
            Shader.SetGlobalVectorArray("_CityLampAt", wasAt);
            Shader.SetGlobalVectorArray("_CityLampColor", wasColour);
        }

        static void Set(string name, Vector4 value) => Shader.SetGlobalVector(name, value);
    }
}
