// 大世界的噪声体（World/NoiseBodies.cs）：Blender 做的身体和 A_ 部件，街上、迷宫、战斗里共用一套。两段平涂加墨线；身上
// 总有几格方块在跳（警觉、挨打时多），发光线条有光点沿着跑，字块隔行错位，幻觉型的壳半透明、越往边越亮。
// _InSea 1 吃潜空间的光和雾（SeaCommon，战斗），0 吃大世界的（CityCommon，城市和迷宫）。
// _Clock _Alert _Hit _Tint _Loose _Dim _Calm _Burst _Frost 和 Glitch.shader 同名同义，由 NoiseLook 每帧写。
Shader "SystemPrompt/NoiseBody"
{
    Properties
    {
        _MainTex ("贴图", 2D) = "white" {}
        _Color ("亮面乘的颜色；发光线条是它的光", Color) = (1,1,1,1)
        _ShadeColor ("背光面乘的颜色", Color) = (0.6,0.55,0.75,1)
        _ColorA ("主色", Color) = (0.6,0.65,0.8,1)
        _ColorB ("辅色", Color) = (0.4,0.9,0.7,1)
        _Dark ("坏掉的格子", Color) = (0.05,0.05,0.09,1)
        _Kind ("0 身体 1 发光线条 2 字块 3 半透明壳", Float) = 0
        _InSea ("在战斗里", Float) = 0
        _Alpha ("壳正对着看时多实", Range(0,1)) = 0.3
        _Block ("一格多大（米）", Float) = 0.11
        _Unit ("网格的一单位是几米", Float) = 1
        _InkColor ("墨线", Color) = (0.05,0.045,0.09,1)
        _InkWidth ("墨线多粗（画面高 900 时的像素，0 没有）", Float) = 2
        _Root ("身体中心（xyz）和放大多少（w）", Vector) = (0,0,0,1)
        _Right ("身体的右边", Vector) = (1,0,0,0)
        _Clock ("Clock", Float) = 0
        _Seed ("Seed", Float) = 0
        _Alert ("Alert", Range(0,1)) = 0
        _Jitter ("Jitter", Float) = 0.04
        _Hit ("Hit flash (rgb, a amount)", Color) = (1.6,1.6,1.6,0)
        _Tint ("Tint (rgb, a weight)", Color) = (1,1,1,0)
        _Loose ("Loose", Float) = 0
        _Dim ("Dim", Float) = 1
        _Calm ("Reduce flashing", Float) = 0
        _Burst ("Burst", Float) = 0
        _Frost ("Frozen", Range(0,1)) = 0
        [Enum(UnityEngine.Rendering.CullMode)] _Cull ("Cull", Float) = 2
        [Enum(UnityEngine.Rendering.BlendMode)] _SrcBlend ("Source blend", Float) = 1
        [Enum(UnityEngine.Rendering.BlendMode)] _DstBlend ("Destination blend", Float) = 0
        _ZWrite ("Depth write", Float) = 1
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" }

        CGINCLUDE
        #include "SeaCommon.cginc"
        #include "CityCommon.cginc"

        sampler2D _MainTex;
        float4 _MainTex_ST;
        float4 _Color, _ShadeColor, _ColorA, _ColorB, _Dark, _InkColor, _Root, _Right, _Hit, _Tint;
        float _Kind, _InSea, _Alpha, _Block, _Unit, _InkWidth, _Clock, _Seed, _Alert, _Jitter, _Loose, _Dim, _Calm, _Burst, _Frost;

        // 减少闪烁时跳得慢。
        float Rate() { return 1.0 - 0.75 * _Calm; }
        float Alert() { return _Alert * (1.0 - _Frost); }

        // 横着一条条错开；按离身体中心多高分条，几个部件错得一致。
        float3 Jump(float3 world)
        {
            float band = floor((world.y - _Root.y) * 6.0 / max(_Root.w, 0.01));
            float h = SeaHash(float2(band + _Seed * 7.3, floor(_Clock * 9.0 * Rate())));
            return _Right.xyz * ((h - 0.5) * 2.0 * _Jitter * (1.0 - 0.5 * _Calm) * (1.0 - _Frost) * step(0.82, h));
        }

        // 顶点此刻在哪；消散时往外鼓。
        float3 Placed(float3 vertex, float3 n)
        {
            float3 world = mul(unity_ObjectToWorld, float4(vertex, 1)).xyz;
            world += n * (_Burst * 0.3 * _Root.w);
            return world + Jump(world);
        }

        float2 Cell(float3 obj)
        {
            float3 c = floor(obj / _Block + 0.013);
            return c.xy + c.z * 7.1 + _Seed * 1.37;
        }

        // 消散：一格一格地没掉。返回这一格还剩多久，负的就是没了。
        float Left(float2 cell) { return SeaHash(cell + 2.9) - saturate(_Burst * 1.6); }

        // 贴到镜头上时抖动着让开，不糊一整屏。
        float Near(float3 world) { return _InSea > 0.5 ? 1.0 : saturate((distance(world, _WorldSpaceCameraPos) - 0.45) / 0.75); }
        ENDCG

        Pass
        {
            Name "INK"
            Tags { "LightMode"="Always" }
            Cull Front
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.5

            struct v2f { float4 pos : SV_POSITION; float3 obj : TEXCOORD0; float3 world : TEXCOORD1; };

            v2f vert(appdata_base v)
            {
                v2f o;
                float3 n = UnityObjectToWorldNormal(v.normal);
                float3 world = Placed(v.vertex.xyz, n);
                float deep = UnityWorldToClipPos(world).w;
                float wide = clamp(_InkWidth * deep * 2.0 / (abs(UNITY_MATRIX_P[1][1]) * 900.0), 0.001, 0.035);
                o.obj = v.vertex.xyz * _Unit;
                o.world = world;
                o.pos = UnityWorldToClipPos(world + n * wide);
                // 发光线条和半透明的壳不描边。
                if (_InkWidth <= 0 || (_Kind > 0.5 && _Kind < 1.5) || _Kind > 2.5) o.pos = float4(2, 2, 2, 1);
                return o;
            }

            fixed4 frag(v2f i) : SV_Target
            {
                clip(Left(Cell(i.obj)));
                clip(Near(i.world) - CityBayer(i.pos.xy));
                float3 ink = lerp(_InkColor.rgb, float3(0.32, 0.02, 0.05), Alert() * 0.6);
                ink = lerp(ink, _Hit.rgb * 0.6, _Hit.a * 0.5 * (1.0 - 0.75 * _Calm));
                ink = lerp(ink, float3(0.16, 0.26, 0.36), _Frost * 0.8);
                return fixed4(_InSea > 0.5 ? SeaFog(ink, i.world, SeaReach(0.7)) : CityAir(ink, i.world), 1);
            }
            ENDCG
        }

        Pass
        {
            Name "BODY"
            Tags { "LightMode"="ForwardBase" }
            Cull [_Cull]
            Blend [_SrcBlend] [_DstBlend]
            ZWrite [_ZWrite]
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.5
            #pragma multi_compile _ SHADOWS_SCREEN

            struct v2f
            {
                float4 pos : SV_POSITION;
                float2 uv : TEXCOORD0;
                float3 obj : TEXCOORD1;
                float3 world : TEXCOORD2;
                float3 normal : TEXCOORD3;
                float4 screen : TEXCOORD4;
                fixed4 tone : COLOR;
            };

            v2f vert(appdata_full v)
            {
                v2f o;
                o.normal = UnityObjectToWorldNormal(v.normal);
                o.world = Placed(v.vertex.xyz, o.normal);
                o.pos = UnityWorldToClipPos(o.world);
                o.screen = ComputeScreenPos(o.pos);
                o.obj = v.vertex.xyz * _Unit;
                o.uv = TRANSFORM_TEX(v.texcoord.xy, _MainTex);
                o.tone = v.color;
                return o;
            }

            // 潜空间里的两段平涂：水面的光拉向镜头一些，正对着我们的脸总是亮的。
            float3 InSea(float3 albedo, float3 dark, float3 n, float3 world, float ao)
            {
                float3 key = normalize(normalize(_SeaLightDir.xyz + float3(0, 0.001, 0)) + UNITY_MATRIX_V[2].xyz * 0.6 + UNITY_MATRIX_V[0].xyz * 0.25);
                float ndl = dot(n, key) - 0.12;
                float lit = smoothstep(-max(0.03, fwidth(ndl) * 0.7), max(0.03, fwidth(ndl) * 0.7), ndl) * lerp(0.6, 1.0, ao);
                float3 dim = dark * lerp(float3(0.52, 0.6, 0.86), float3(0.72, 0.84, 1.0), saturate(n.y * 0.5 + 0.5)) + _SeaGroundColor.rgb * saturate(-n.y) * 0.3;
                float3 col = lerp(dim, albedo, lit) * lerp(0.72, 1.0, ao);
                return col + (albedo * 0.6 + 0.1) * SeaFlash(world, n);
            }

            float3 InCity(float3 albedo, float3 dark, float3 n, float3 world, float4 screen, float ao)
            {
                float ndl = dot(n, _CityLight.xyz);
                float lit = CityLitAt(ndl, CityShadow(screen, world), 0.05);
                return CityToon(albedo, dark, n, ndl, lit, ao) + CityLampLight(world, n) * albedo * 0.9;
            }

            fixed4 frag(v2f i) : SV_Target
            {
                float2 cell = Cell(i.obj);
                float left = Left(cell);
                clip(left);
                clip(Near(i.world) - CityBayer(i.pos.xy));

                bool glow = _Kind > 0.5 && _Kind < 1.5, page = _Kind > 1.5 && _Kind < 2.5, shell = _Kind > 2.5;
                float alert = Alert(), stir = saturate(alert + _Loose);
                float3 n = normalize(i.normal), view = normalize(_WorldSpaceCameraPos - i.world);
                float edge = 1.0 - saturate(abs(dot(n, view)));

                float2 uv = i.uv;
                if (page)
                {
                    float r = SeaHash(float2(floor(uv.y * 40.0), floor(_Clock * 11.0 * Rate()) + _Seed));
                    uv.x += (r - 0.5) * 0.08 * step(0.93 - 0.35 * stir, r) * (1.0 - _Frost);
                }
                fixed4 tex = tex2D(_MainTex, uv);
                float3 albedo = tex.rgb * _Color.rgb, dark = tex.rgb * _ShadeColor.rgb;

                // 坏掉的格子：每格自己的拍子，平时零星几格，警觉时一片。
                float tick = floor(_Clock * 6.0 * Rate() + SeaHash(cell.yx + 3.7) * 6.0);
                float h = SeaHash(cell + tick * 0.37);
                float broken = step(lerp(0.978, 0.86, stir), h);
                float pick = frac(h * 97.3);
                float3 loud = pick < 0.34 ? _Dark.rgb : pick < 0.67 ? _ColorA.rgb : _ColorB.rgb;
                loud = lerp(loud, (_ColorA.rgb + _ColorB.rgb + _Dark.rgb) / 3.0, 0.5 * _Calm);
                float3 angry = float3(1.0, 0.14, 0.17);

                float3 col;
                float alpha = 1.0;
                if (shell)
                {
                    float turn = 0.5 + 0.5 * sin(dot(n, float3(2.1, 3.3, 1.7)) * 2.2 + _Clock * 1.1 + _Seed);
                    float3 hue = lerp(_ColorA.rgb, _ColorB.rgb, turn);
                    hue = lerp(hue, angry, alert * 0.55);
                    float rim = smoothstep(0.5, 0.66, edge);
                    float glint = smoothstep(0.965, 0.98, dot(n, normalize(view + float3(0.35, 0.8, 0.1))));
                    col = tex.rgb * hue * (0.72 + 0.5 * rim) + glint * 0.55;
                    alpha = saturate(lerp(_Alpha, 0.92, rim) + broken * 0.35 + glint * 0.5) * tex.a;
                }
                else if (glow)
                {
                    float along = dot(i.world - _Root.xyz, float3(0.35, 1.0, 0.25)) / max(_Root.w, 0.01);
                    float run = 1.0 - abs(frac(along * 0.8 - _Clock * (0.35 + alert)) - 0.5) * 2.0;
                    float3 shine = lerp(albedo, angry, alert * 0.7);
                    col = shine * (0.86 + 0.6 * smoothstep(0.72, 1.0, run) + 0.3 * alert) * lerp(1.0, 0.25, saturate(broken * (0.4 + stir)));
                }
                else
                {
                    float ao = i.tone.r;
                    [branch] if (_InSea > 0.5) col = InSea(albedo, dark, n, i.world, ao);
                    else col = InCity(albedo, dark, n, i.world, i.screen, ao);
                    if (page) col = lerp(col, albedo, 0.65) * (0.94 + 0.06 * step(0.5, frac(i.obj.y * 38.0 - _Clock * 0.6)));
                    else col = lerp(col, loud, broken);
                    col = lerp(col, col * float3(1.12, 0.6, 0.62) + float3(0.09, 0.0, 0.01), alert * 0.4);
                    float3 rim = lerp(_ColorB.rgb, angry, alert);
                    col += rim * smoothstep(0.62, 0.74, edge) * (page ? 0.12 : 0.34);
                }

                // 打它的那一下的颜色一格一格地占上去，再一格一格还回来。
                col = lerp(col, _Tint.rgb * (0.55 + 0.6 * h), step(SeaHash(cell + 5.3), _Tint.a * 0.75) * step(0.001, _Tint.a));
                // 快要没掉的格子先亮一下。
                col = lerp(col, _ColorB.rgb * 1.3, step(left, 0.14) * step(0.001, _Burst));
                col *= _Dim;
                col = lerp(col, _Hit.rgb, _Hit.a * (1.0 - 0.75 * _Calm));
                float grey = dot(col, float3(0.3, 0.59, 0.11));
                col = lerp(col, grey * float3(0.5, 0.75, 0.95) + float3(0.08, 0.14, 0.2), _Frost * 0.8);

                [branch] if (_InSea > 0.5) return fixed4(SeaFog(col, i.world, SeaReach(0.7)), alpha);
                // 自己发光的隔着雾透得远一点。
                return fixed4(lerp(CityAir(col, i.world), col, glow ? 0.4 : 0.0), alpha);
            }
            ENDCG
        }

        // 太阳的影子，也写进相机的深度图。
        Pass
        {
            Name "SHADOW"
            Tags { "LightMode"="ShadowCaster" }
            Cull Off
            ZWrite On
            ZTest LEqual
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.5
            #pragma multi_compile_shadowcaster

            struct v2f { V2F_SHADOW_CASTER; float3 obj : TEXCOORD1; };

            v2f vert(appdata_base v)
            {
                v2f o;
                o.obj = v.vertex.xyz * _Unit;
                TRANSFER_SHADOW_CASTER_NORMALOFFSET(o)
                return o;
            }

            fixed4 frag(v2f i) : SV_Target
            {
                clip(Left(Cell(i.obj)));
                SHADOW_CASTER_FRAGMENT(i)
            }
            ENDCG
        }

        // 战斗里海底的影子（Dungeon/SeaShade.cs 按名字找这一遍，别的相机不画它）。
        Pass
        {
            Name "SEADEPTH"
            Tags { "LightMode"="SeaDepth" }
            Cull Off
            ZWrite On
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.5

            struct v2f { float4 pos : SV_POSITION; float depth : TEXCOORD0; float3 obj : TEXCOORD1; };

            v2f vert(appdata_base v)
            {
                v2f o;
                float3 world = Placed(v.vertex.xyz, UnityObjectToWorldNormal(v.normal));
                o.obj = v.vertex.xyz * _Unit;
                o.pos = UnityWorldToClipPos(world);
                o.depth = -mul(UNITY_MATRIX_V, float4(world, 1)).z;
                return o;
            }

            float4 frag(v2f i) : SV_Target
            {
                clip(Left(Cell(i.obj)));
                return i.depth;
            }
            ENDCG
        }
    }
}
