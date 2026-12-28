// 街区、室内、迷宫和道具的实体表面，一个着色器管六种（World/WorldSky.cs 的 CityLook.Make 按 materials.json 的 kind 填）：
// _Kind 0 opaque，1 ground 地面（花瓣、积水、雨），2 window 窗（白天映天，夜里按顶点色 B 亮灯），3 sign 招牌，4 lamp 灯，
// 5 cutout 镂空（叶子、花、铁丝网，另开关键字 CITY_CUTOUT；实体不带 clip，保住提前深度测试），6 backdrop 室内窗外的背景板。
// 顶点色：R 环境光遮蔽，G 随风摆（大于 0 的镂空当叶子画：透光、影子淡），B 每扇窗每块招牌一个随机数。
Shader "SystemPrompt/City"
{
    Properties
    {
        _MainTex ("贴图", 2D) = "white" {}
        _Color ("亮面，乘到贴图上", Color) = (1,1,1,1)
        _ShadeColor ("背光面，乘到贴图上", Color) = (0.7,0.65,0.78,1)
        _Night ("夜里自发光", Float) = 0
        _Kind ("种类", Float) = 0
        _Cutoff ("镂空阈值", Float) = 0.5
        _AlphaToMask ("镂空边交给 MSAA", Float) = 0
        [Enum(UnityEngine.Rendering.CullMode)] _Cull ("剔除", Float) = 2
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" }

        Pass
        {
            Name "CITY"
            Tags { "LightMode"="ForwardBase" }
            Cull [_Cull]
            AlphaToMask [_AlphaToMask]
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ SHADOWS_SCREEN
            #pragma multi_compile_local _ CITY_CUTOUT
            #pragma multi_compile_instancing
            #include "CityCommon.cginc"

            sampler2D _MainTex;
            float4 _MainTex_ST, _MainTex_TexelSize, _Color, _ShadeColor;
            float _Night, _Kind, _Cutoff;

            struct appdata { float4 vertex : POSITION; float3 normal : NORMAL; float2 uv : TEXCOORD0; float4 color : COLOR; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; float3 world : TEXCOORD1; float3 normal : TEXCOORD2; float4 screen : TEXCOORD3; float4 color : COLOR; };

            v2f vert(appdata v)
            {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                o.world = CitySway(mul(unity_ObjectToWorld, v.vertex).xyz, v.color.g);
                o.normal = UnityObjectToWorldNormal(v.normal);
                o.pos = UnityWorldToClipPos(o.world);
                o.screen = ComputeScreenPos(o.pos);
                o.uv = TRANSFORM_TEX(v.uv, _MainTex);
                o.color = v.color;
                // 同一个道具摆了很多份，随机数按摆的位置再错开。
                float2 at = float2(unity_ObjectToWorld._m03, unity_ObjectToWorld._m23);
                o.color.b = frac(v.color.b + CityHash(floor(at * 4.0)) * step(0.01, dot(abs(at), 1)));
                return o;
            }

            // 地上的一层花瓣：每格至多一片，大小、朝向、深浅各不同。远到看不清单片时换成平均的一层粉。
            float4 Petals(float2 p, float density)
            {
                float2 cell = floor(p), h = CityHash2(cell);
                float w = max(fwidth(p.x), fwidth(p.y));
                float a = h.x * 43.7, c = cos(a), s = sin(a);
                float2 d = frac(p) - (0.24 + 0.52 * CityHash2(cell + 7.7));
                d = float2(d.x * c + d.y * s, d.y * c - d.x * s) / (float2(0.2, 0.135) * (0.75 + 0.4 * h.y));
                float r = length(d) + 0.4 * smoothstep(0.45, 1.0, d.x) * (1.0 - smoothstep(0.0, 0.4, abs(d.y)));
                float soft = w * 7.0;
                float one = saturate((1.0 - r) / max(soft, 0.02) + 0.5) * step(CityHash(cell + 3.1), density);
                float cover = lerp(one, density * 0.085, smoothstep(0.16, 0.45, w));
                return float4(lerp(float3(1.0, 0.75, 0.84), float3(1.0, 0.88, 0.93), h.y), cover);
            }

            // 雨点砸出来的一圈圈水纹，返回法线往哪歪。
            float2 Rings(float2 p)
            {
                float2 sum = 0;
                [unroll] for (int k = 0; k < 2; k++)
                {
                    float2 q = p * (k ? 1.9 : 1.3) + k * 7.31, cell = floor(q);
                    float2 h = CityHash2(cell);
                    float age = frac(_CityClock.x * 0.9 + h.x * 5.0);
                    float2 d = frac(q) - 0.5 - (h - 0.5) * 0.4;
                    float r = length(d), x = (r - age * 0.45) * 26.0;
                    sum += d / max(r, 1e-3) * sin(x) * exp(-x * x * 0.12) * (1.0 - age) * step(h.y, _CityWet.y);
                }
                return sum;
            }

            float3 Ground(float3 col, inout float3 paint, v2f i, float3 n, float3 view, float lit)
            {
                float flat = smoothstep(0.86, 0.97, n.y);
                float turf = saturate((paint.g - max(paint.r, paint.b)) * 8.0);     // 绿的是草地
                // 大片地面缓缓的深浅，免得一整块是死色。
                col *= lerp(0.93, 1.0, CityNoise(i.world.xz * 0.11));
                float petals = CityMapAt(i.world).a;
                [branch] if (petals > 0.004 && flat > 0)
                {
                    // 花瓣被风赶成一绺一绺，墙根和缝里多。
                    float2 p = i.world.xz;
                    float drift = CityNoise(p * 0.55) * 0.65 + CityNoise(p * 1.9 + 3.0) * 0.35;
                    float d = saturate(petals * smoothstep(0.72 - petals * 0.55, 0.95, drift + (1.0 - i.color.r) * 0.5) * 1.5 + petals * 0.06);
                    float4 a = Petals(p * 9.0, d), b = Petals(float2(p.x * 0.8 - p.y * 0.6, p.x * 0.6 + p.y * 0.8) * 7.3 + 11.0, d);
                    float3 tint = lerp(float3(0.90, 0.82, 0.88) * _CityShade.rgb, _CityLit.rgb, lerp(0.5, lit, _CityLight.w));
                    col = lerp(lerp(col, a.rgb * tint, a.a * flat), b.rgb * tint, b.a * flat);
                    paint = lerp(lerp(paint, a.rgb, a.a * flat), b.rgb, b.a * flat);     // 灯照上去也要是花瓣的颜色
                }
                [branch] if (_CityWet.x > 0.01)
                {
                    // 湿了的地颜色变深变浓；平地低洼处积成水洼，边上有一圈水的厚度。草地渗得快，水洼少，也不反光。
                    float2 p = i.world.xz;
                    float low = CityNoise(p * 0.30) * 0.66 + CityNoise(p * 1.05 + 5.0) * 0.26 + CityNoise(p * 3.7) * 0.08;
                    float level = lerp(0.30, 0.47, smoothstep(0.3, 1.0, _CityWet.x)) - turf * 0.10, w = max(fwidth(low), 0.002), still = smoothstep(0.985, 0.998, n.y);
                    float pool = (1.0 - smoothstep(level - 0.012 - w, level + 0.012 + w, low)) * still;
                    float rim = (1.0 - smoothstep(0.0, 0.016 + w, abs(low - level - 0.004))) * still;
                    float3 luma = dot(col, float3(0.3, 0.59, 0.11));
                    float3 soaked = max(lerp(luma, col, 1.18), 0);
                    col = lerp(col, soaked * lerp(0.80, 0.64, pool), _CityWet.x * saturate(flat + 0.4));
                    float away = distance(i.world, _WorldSpaceCameraPos);
                    float2 tilt = Rings(p) * 0.10 * _CityWet.y * lerp(0.35, 1.0, pool) * saturate(1.5 - away / 11.0)
                        + (float2(CityNoise(p * 6.0 + _CityClock.x * 0.6), CityNoise(p * 6.0 + 31.0 - _CityClock.x * 0.6)) - 0.5) * lerp(0.05, 0.014, pool) / (1.0 + away * 0.08);
                    float3 wn = normalize(float3(tilt.x, 1, tilt.y)), r = reflect(-view, wn);
                    r = normalize(float3(r.x, max(abs(r.y), 0.02), r.z));
                    float slant = pow(1.0 - saturate(dot(wn, view)), 2.6);
                    float shine = lerp((0.08 + 0.42 * slant) * (1.0 - 0.65 * turf), 0.34 + 0.58 * slant, pool) * _CityWet.x * flat;
                    float3 mirror = CitySky(r);
                    [branch] if (_CityLastOn.x > 0.5 && shine > 0.03)
                    {
                        float2 at;
                        float hit = CityMirror(i.world + float3(0, 0.03, 0), r, 18, at);
                        mirror = lerp(mirror, tex2Dlod(_CityLast, float4(at, 0, lerp(3.4, 0.6, pool))).rgb, hit);
                    }
                    col = lerp(col, mirror, shine) + rim * 0.10 * mirror * _CityWet.x;
                    [branch] if (_CityClock.y > 0.01)
                        {
                        float3 streak = CityLampStreaks(i.world, r, lerp(60.0, 260.0, pool)) * lerp(0.12, 0.38, pool) * _CityWet.x * flat;
                        col = col * (1.0 - 0.6 * saturate(dot(streak, 0.5))) + streak;
                    }
                }
                return col;
            }

            // 窗：白天映着那个方向的天，玻璃上两道斜的反光；天黑后亮着的窗透出屋里的灯，各家颜色、高低不同。
            float3 Window(float3 col, float3 paint, v2f i, float3 n, float3 view, float lit, inout float3 glow)
            {
                float b = i.color.b;
                float3 r = reflect(-view, n);
                float fresnel = 0.30 + 0.62 * pow(1.0 - saturate(dot(n, view)), 3.0);
                float3 across = float3(n.z, 0, -n.x);
                float run = dot(i.world, across + float3(0, 0.75, 0)) * 0.42 + dot(view, across) * 0.9 + b * 5.0;
                float f = frac(run), w = fwidth(run);
                float sheen = smoothstep(0.50, 0.50 + w + 0.02, f) * (1.0 - smoothstep(0.68, 0.68 + w + 0.02, f)) + 0.6 * smoothstep(0.74, 0.74 + w + 0.02, f) * (1.0 - smoothstep(0.79, 0.79 + w + 0.02, f));
                float3 sky = CitySky(float3(r.x, abs(r.y) * 0.8 + 0.12, r.z));
                float gleam = sheen * smoothstep(0.6, 0.25, w) * (1.0 - _CityClock.y);
                float3 day = lerp(col, sky * lerp(0.86, 1.0, lit), fresnel) + gleam * (0.07 + 0.08 * lit) * (0.5 + 0.5 * sky);
                [branch] if (_Night > 0 && _CityClock.y > 0.001)
                {
                    float h = frac(b * 17.31), on = step(frac(b * 7.93) * 0.998 + 0.001, _CityClock.z) * CityPower(b);
                    float3 warm = h < 0.62 ? float3(1.0, 0.80, 0.50) : h < 0.86 ? float3(1.0, 0.92, 0.74) : float3(0.74, 0.88, 1.0);
                    float rise = smoothstep(0.02, 0.3, _CityClock.y + frac(b * 5.1) * 0.25 - 0.2);
                    // 屋里的灯在上面，窗的下半截暗一些；个别人家拉着帘子。
                    float level = lerp(0.72, 1.08, frac(b * 29.7)) * (0.86 + 0.14 * saturate(view.y * 2.0 + 0.5));
                    float3 inside = warm * paint * level * _Night * on * rise;
                    day = lerp(day, day * 0.35, on * rise);
                    glow += inside * 0.62;
                }
                return day;
            }

            fixed4 frag(v2f i, fixed facing : VFACE) : SV_Target
            {
                float4 tex = tex2D(_MainTex, i.uv);
                float cover = 1.0;
                #if defined(CITY_CUTOUT)
                    // 缩小时叶子的覆盖率会掉，按层级补回来；边锐化到一个像素宽，交给 MSAA。
                    float2 dx = ddx(i.uv * _MainTex_TexelSize.zw), dy = ddy(i.uv * _MainTex_TexelSize.zw);
                    float level = max(0.0, 0.5 * log2(max(dot(dx, dx), dot(dy, dy))));
                    float a = tex.a * _Color.a * (1.0 + level * 0.22);
                    cover = saturate((a - _Cutoff) / max(fwidth(a), 1e-4) + 0.5);
                #endif
                float3 view = normalize(_WorldSpaceCameraPos - i.world);
                float leaf = 0.0;
                #if defined(CITY_CUTOUT)
                    leaf = step(0.004, i.color.g);
                    // 叶簇的面片几乎侧对着镜头时是一道拉长的刺，让它淡掉。
                    float slab = abs(dot(normalize(cross(ddx(i.world), ddy(i.world))), view));
                    cover *= lerp(1.0, smoothstep(0.06, 0.26, slab), leaf);
                    cover = min(cover, CityFaded(CityKeep(i.world), i.pos.xy));
                    clip(cover - 0.02);
                #endif
                float3 n = normalize(i.normal);
                // 叶簇的法线是照着树冠给的，两面一样；其余的背面翻过来。
                n *= lerp(facing > 0 ? 1.0 : -1.0, 1.0, leaf);
                float ndl = dot(n, _CityLight.xyz);
                float shadow = CityShadow(i.screen, i.world);
                float lit = CityLitAt(ndl, shadow, 0.05);
                float3 paint = tex.rgb * _Color.rgb, dark = tex.rgb * _ShadeColor.rgb;
                [branch] if (_Kind > 5.5) return fixed4(paint * _CityOutside.rgb, 1);
                // 从窗里看见的外面那点地和墙，跟着外面的天色走，不吃屋里的灯。
                [branch] if (_CityWindow.w > 0.5 && CityBeyond(i.world) > 0.25) return fixed4(lerp(dark, paint, 0.6 + 0.4 * saturate(n.y)) * _CityOutside.rgb * lerp(0.7, 1.0, i.color.r), cover);

                [branch] if (leaf > 0)
                {
                    // 叶子和花：交界宽一些，自己的影子只算一半（一片片全算就花了），对着太阳看透出亮色。
                    lit = min(smoothstep(-0.38, 0.42, ndl), lerp(1.0, shadow, 0.62));
                    float through = pow(saturate(dot(-view, _CityLight.xyz)), 3.0) * _CityLight.w * lerp(0.35, 1.0, shadow);
                    dark = lerp(dark, paint * float3(1.06, 1.0, 0.98), through * 0.85);
                    paint *= 1.0 + through * 0.18;
                }

                float3 lamps = 0;
                [branch] if (_CityClock.y > 0.001 || _CityLamps.w > 0)
                {
                    lamps = CityLampsAt(i.world, leaf > 0 ? normalize(n + float3(0, -0.4, 0)) : n);
                    // 灯照亮的地方看不出月亮的影子。
                    lit = lerp(lit, 0.35, saturate(dot(lamps, 0.55)) * saturate(_CityClock.y * 2.0 - _CityLamps.w));
                }

                float3 col = CityToon(paint, dark, n, leaf > 0 ? 0.7 : ndl, lit, i.color.r);
                float3 glow = 0;
                [branch] if (_Kind > 0.5 && _Kind < 1.5) col = Ground(col, paint, i, n, view, lit);
                else if (_Kind > 1.5 && _Kind < 2.5) col = Window(col, paint, i, n, view, lit, glow);

                [branch] if (_CityWindow.w > 0.5) col += paint * CityWindowLight(i.world, n);

                [branch] if (_CityClock.y > 0.001 || _CityLamps.w > 0)
                {
                    // 灯照着的树冠别烧成一团白。
                    col = max(col + lerp(paint, dark, 0.2) * CityLampsOver(lamps * (leaf > 0 ? 0.75 : 1.0)) * lerp(0.7, 1.0, i.color.r), 0);
                    // 招牌、灯，还有别的种类里写了 night 的：天黑到一半开始亮，凌晨三点跟着全城一起灭。
                    if (_Night > 0 && (_Kind < 1.5 || _Kind > 2.5))
                    {
                        float on = max(smoothstep(0.12, 0.42, _CityClock.y + i.color.b * 0.12), saturate(_CityLamps.w)) * CityPower(i.color.b);
                        // 偶尔有一块招牌接触不良。
                        if (_Kind > 2.5 && _Kind < 3.5 && i.color.b > 0.955) on *= step(0.12, frac(sin(floor(_CityClock.x * 9.0) * 12.9898 + i.color.b * 78.2) * 43758.5)) * 0.35 + 0.65;
                        // 灯罩本身是暖白的，光晕要偏黄。
                        float3 warm = lerp(1.0, float3(1.0, 0.84, 0.58), saturate((paint.r - paint.b) * 4.0) * (_Kind > 3.5 && _Kind < 4.5));
                        glow += paint * warm * _Night * on * (_Kind > 3.5 && _Kind < 4.5 ? 0.8 : 0.62);
                        col *= lerp(1.0, 0.45, on * saturate(_Night));
                    }
                }
                col = CityAir(saturate(col), i.world) + CityAirGlow(glow, i.world);
                return fixed4(col, cover);
            }
            ENDCG
        }

        // 影子和相机深度。镂空照样镂空，叶子跟着风走。
        Pass
        {
            Name "CITYSHADOW"
            Tags { "LightMode"="ShadowCaster" }
            Cull [_Cull]
            ZWrite On
            ZTest LEqual
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_local _ CITY_CUTOUT
            #pragma multi_compile_instancing
            #include "CityCommon.cginc"

            sampler2D _MainTex;
            float4 _MainTex_ST, _Color;
            float _Cutoff;

            struct appdata { float4 vertex : POSITION; float3 normal : NORMAL; float2 uv : TEXCOORD0; float4 color : COLOR; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; float3 world : TEXCOORD1; };

            v2f vert(appdata v)
            {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                float3 world = CitySway(mul(unity_ObjectToWorld, v.vertex).xyz, v.color.g);
                o.world = world;
                // 法线偏移和 UnityClipSpaceShadowCasterPos 一样；相机深度那遍 unity_LightShadowBias 是 0，原样不动。
                if (unity_LightShadowBias.z != 0.0)
                {
                    float3 n = UnityObjectToWorldNormal(v.normal);
                    float c = dot(n, normalize(UnityWorldSpaceLightDir(world)));
                    world -= n * unity_LightShadowBias.z * sqrt(saturate(1.0 - c * c));
                }
                o.pos = UnityApplyLinearShadowBias(UnityWorldToClipPos(world));
                o.uv = TRANSFORM_TEX(v.uv, _MainTex);
                return o;
            }

            fixed4 frag(v2f i) : SV_Target
            {
                #if defined(CITY_CUTOUT)
                    clip(tex2D(_MainTex, i.uv).a * _Color.a - _Cutoff);
                #endif
                return 0;
            }
            ENDCG
        }
    }
}
