// 空气里的东西（World/WorldFx.cs），预乘透明度，一个着色器管六样，_What：0 雨丝，1 雨点溅起来的水花，2 萤火，
// 3 光里的浮尘，4 热气，5 飞鸟的剪影，6 飘到镜头跟前的花瓣。位置都在顶点着色器里由时间和随机数算。
Shader "SystemPrompt/CityFx"
{
    Properties
    {
        _What ("哪一样", Float) = 0
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent+20" "IgnoreProjector"="True" }
        Pass
        {
            Cull Off
            ZWrite Off
            Blend One OneMinusSrcAlpha
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #include "CityCommon.cginc"
            #include "CityFx.cginc"

            float _What;
            float4 _CityMotes;       // x 萤火多少；y 浮尘多少；z 镜头跟前的花瓣多少
            float4 _CityMoteColor;
            float4 _CitySteamAt[8];  // xyz 哪里冒热气；w 多浓
            float4 _CityFlockAt;     // xyz 这群鸟在哪；w 多明显
            float4 _CityFlockGo;     // xyz 往哪飞

            struct appdata { float4 vertex : POSITION; float4 seed : TEXCOORD0; float4 extra : TEXCOORD1; };
            struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; float3 world : TEXCOORD1; float4 more : TEXCOORD2; };

            float Pixel(float away) { return away / (_ScreenParams.y * abs(UNITY_MATRIX_P[1][1]) * 0.5); }

            v2f vert(appdata v)
            {
                v2f o;
                UNITY_INITIALIZE_OUTPUT(v2f, o);
                o.pos = float4(2, 2, 2, 1);
                float t = _CityClock.x;
                float3 cam = _WorldSpaceCameraPos, right = UNITY_MATRIX_V[0].xyz, rise = UNITY_MATRIX_V[1].xyz, fwd = -UNITY_MATRIX_V[2].xyz;
                o.uv = v.vertex.xy;

                if (_What < 0.5)
                {
                    if (v.seed.w > _CityWet.y) return o;
                    // 雨丝：绕着镜头平铺的一块，风吹得一起斜。
                    float box = 20.0, high = 13.0;
                    float2 p = CityWrap(v.seed.xy * box, cam.xz + fwd.xz * 6.0, box);
                    float drop = frac(v.seed.z + t * lerp(1.05, 1.35, v.seed.w));
                    float3 at = float3(p.x, cam.y - 5.0 + (1.0 - drop) * high, p.y);
                    float3 down = normalize(float3(_CityWind.x * 0.16, -1.0, _CityWind.y * 0.16));
                    at.xz += down.xz * (cam.y - at.y);
                    float ground = CityGroundAt(at.xz);
                    if (at.y < ground + 0.1) return o;
                    float away = distance(at, cam);
                    float3 side = normalize(cross(down, at - cam));
                    float wide = max(0.0035, Pixel(away) * 0.6);
                    o.world = at + down * v.vertex.y * lerp(0.28, 0.5, v.seed.w) + side * v.vertex.x * wide;
                    o.more = float4(saturate((away - 0.8) / 1.5) * saturate(1.6 - away / 10.0) * 0.0035 / wide, 0, 0, 0);
                }
                else if (_What < 1.5)
                {
                    if (v.seed.w > _CityWet.y) return o;
                    float box = 16.0, beat = t * 2.6 + v.seed.z * 9.0, age = frac(beat);
                    float2 h = CityHash2(v.seed.xy * 91.0 + floor(beat) * 0.73);
                    float2 p = CityWrap(h * box, cam.xz + fwd.xz * 5.0, box);
                    float ground = CityGroundAt(p);
                    if (ground < -500.0) return o;
                    float3 at = float3(p.x, ground + 0.004, p.y);
                    float away = distance(at, cam), wide = 0.075;
                    o.world = at + right * v.vertex.x * wide + float3(0, 1, 0) * (v.vertex.y * 0.5 + 0.5) * wide * 1.5;
                    // 最小也有一个像素多，不然看不见又闪
                    o.more = float4(saturate(1.5 - away / 9.0), age, v.seed.x, max(0.085, Pixel(away) * 0.9 / wide));
                }
                else if (_What < 2.5)
                {
                    if (v.seed.w > _CityMotes.x) return o;
                    // 萤火：在草木和水边慢慢画圈，一明一灭。
                    float box = 34.0;
                    float2 p = CityWrap(v.seed.xy * box, _CityFocus.xz, box);
                    float w1 = t * lerp(0.22, 0.42, v.seed.z) + v.seed.x * 50.0;
                    p += float2(sin(w1) + 0.4 * sin(w1 * 2.7), cos(w1 * 0.8) + 0.4 * cos(w1 * 2.1)) * 1.1;
                    float ground = CityGroundAt(p);
                    if (ground < -500.0) ground = _CityFocus.y - 1.6;
                    float3 at = float3(p.x, ground + 0.35 + 1.9 * v.seed.z * v.seed.z + 0.3 * sin(w1 * 1.9), p.y);
                    float glow = smoothstep(-0.2, 0.9, sin(t * lerp(0.7, 1.3, v.seed.y) + v.seed.z * 40.0));
                    float size = max(0.11, Pixel(distance(at, cam)) * 5.0);
                    float edge = 1.0 - smoothstep(0.40, 0.5, max(abs(p.x - _CityFocus.x), abs(p.y - _CityFocus.z)) / box);
                    o.world = at + (right * v.vertex.x + rise * v.vertex.y) * size;
                    o.more = float4(glow * edge * saturate((distance(at, cam) - 0.6) / 0.8), 0, 0, 0);
                }
                else if (_What < 3.5)
                {
                    if (v.seed.w > _CityMotes.y) return o;
                    float3 box = float3(9.0, 3.2, 9.0);
                    float3 p = v.seed.xyz * box + float3(sin(t * 0.21 + v.seed.y * 30.0), sin(t * 0.17 + v.seed.x * 30.0) * 0.5, cos(t * 0.19 + v.seed.z * 30.0)) * 0.4 + float3(0.05, -0.02, 0.03) * t;
                    float3 c = _CityFocus.xyz + float3(0, 0.3, 0);
                    p += floor((c - p) / box + 0.5) * box;
                    float away = distance(p, cam), size = max(0.006 + 0.007 * v.seed.w, Pixel(away) * 0.9);
                    float3 q = abs(p - c) / box;
                    float edge = 1.0 - smoothstep(0.38, 0.5, max(q.x, max(q.y, q.z)));
                    o.world = p + (right * v.vertex.x + rise * v.vertex.y) * size;
                    o.more = float4((0.35 + 0.65 * pow(0.5 + 0.5 * sin(t * 0.8 + v.seed.x * 60.0), 3.0)) * edge * saturate((away - 0.5) / 0.7), 0, 0, 0);
                }
                else if (_What < 4.5)
                {
                    float4 from = _CitySteamAt[(int)v.extra.x];
                    if (from.w <= 0) return o;
                    float age = frac(t * lerp(0.26, 0.36, v.seed.z) + v.seed.x);
                    float3 at = from.xyz + float3((v.seed.y - 0.5) * 0.5, 0, (v.seed.z - 0.5) * 0.5) * 0.7;
                    at.y += age * 1.7;
                    at.xz += _CityWind.xy * age * age * 0.5 + float2(sin(t * 0.9 + v.seed.w * 20.0), cos(t * 0.7 + v.seed.y * 20.0)) * 0.12 * age;
                    float size = lerp(0.13, 0.56, sqrt(age)), a = v.seed.w * 6.283 + t * 0.15 * (v.seed.x - 0.5);
                    float2 c = float2(v.vertex.x * cos(a) - v.vertex.y * sin(a), v.vertex.x * sin(a) + v.vertex.y * cos(a));
                    o.world = at + (right * c.x + rise * c.y) * size;
                    o.more = float4(smoothstep(0.0, 0.15, age) * (1.0 - age) * (1.0 - age) * from.w * saturate((distance(at, cam) - 0.7) / 1.0), v.seed.w, 0, 0);
                }
                else if (_What < 5.5)
                {
                    if (_CityFlockAt.w <= 0) return o;
                    // vertex.x 翅膀往外伸到哪（-1..1），vertex.y 前后；seed.xyz 在鸟群里的位置，w 扇翅的快慢
                    float3 go = normalize(_CityFlockGo.xyz), out1 = normalize(cross(float3(0, 1, 0), go));
                    float3 at = _CityFlockAt.xyz + (out1 * v.seed.x + float3(0, 1, 0) * v.seed.y + go * v.seed.z) * 1.4;
                    float w1 = t * lerp(7.5, 10.0, v.seed.w) + v.seed.w * 50.0;
                    at.y += sin(t * 0.9 + v.seed.w * 20.0) * 0.5;
                    // 扇几下，滑一段。
                    float beat = sin(w1) * smoothstep(-0.3, 0.3, sin(t * 0.45 + v.seed.w * 30.0));
                    float s = abs(v.vertex.x);
                    at += (out1 * v.vertex.x * 0.62 * (1.0 - 0.25 * abs(beat) * s) + go * (v.vertex.y - s * s * 0.18) + float3(0, 1, 0) * (beat * s * (0.35 + 0.25 * s) + 0.06 * s)) * 1.6;
                    o.world = at;
                    o.more = float4(_CityFlockAt.w, 0, 0, 0);
                }
                else
                {
                    if (v.seed.w > _CityMotes.z) return o;
                    // 镜头跟前的花瓣：跟着镜头平铺的一小块，被风带着横穿过去。
                    float3 box = float3(3.4, 2.4, 3.4);
                    float3 p = v.seed.xyz * box + float3(_CityWind.x * 0.8, -0.42, _CityWind.y * 0.8) * t * lerp(0.7, 1.2, v.seed.w);
                    p += float3(sin(t * 1.3 + v.seed.x * 20.0), sin(t * 1.7 + v.seed.z * 20.0) * 0.4, cos(t * 1.1 + v.seed.y * 20.0)) * 0.12;
                    p += floor((cam - p) / box + 0.5) * box;
                    float ahead = dot(p - cam, fwd);
                    float a = t * lerp(0.6, 1.4, v.seed.y) + v.seed.x * 40.0, sq = 0.45 + 0.55 * abs(sin(a * 0.9));
                    float2 c = float2(v.vertex.x * cos(a) - v.vertex.y * sin(a) * sq, v.vertex.x * sin(a) + v.vertex.y * cos(a) * sq);
                    o.world = p + (right * c.x + rise * c.y) * 0.030;
                    float3 q = abs(p - cam) / box;
                    float edge = 1.0 - smoothstep(0.38, 0.5, max(q.x, max(q.y, q.z)));
                    o.more = float4(smoothstep(0.22, 0.42, ahead) * edge, saturate(1.0 - ahead / 1.5), v.seed.y, 0);
                }
                o.pos = UnityWorldToClipPos(o.world);
                return o;
            }

            fixed4 frag(v2f i) : SV_Target
            {
                float r = length(i.uv);
                float3 soft = lerp(CityHorizonAt(normalize(i.world - _WorldSpaceCameraPos)), 1.0, 0.45);
                if (_What < 0.5)
                {
                    float a = i.more.x * (1.0 - abs(i.uv.x)) * smoothstep(1.0, 0.2, abs(i.uv.y)) * 0.55;
                    return fixed4(soft * a, a * 0.7);
                }
                if (_What < 1.5)
                {
                    // 砸下去溅起三粒水珠，各走各的抛物线。
                    float age = i.more.y, a = 0;
                    float2 at = float2(i.uv.x, (i.uv.y * 0.5 + 0.5) * 1.5);
                    [unroll] for (int k = 0; k < 3; k++)
                    {
                        float h = frac(i.more.z * 7.3 + k * 0.381), side = (k - 1) * 0.62 + (h - 0.5) * 0.5;
                        float2 drop = float2(side * age, 4.0 * age * (1.0 - age) * (0.45 + 0.9 * h));
                        a = max(a, smoothstep(i.more.w * 1.25, i.more.w * 0.55, length(at - drop)));
                    }
                    a *= i.more.x * smoothstep(1.0, 0.7, age) * 0.75;
                    return fixed4(soft * a, a * 0.6);
                }
                if (_What < 2.5)
                {
                    float core = smoothstep(0.24, 0.10, r), halo = pow(saturate(1.0 - r), 2.5);
                    float3 c = float3(0.93, 1.0, 0.62) * core * 1.2 + float3(0.62, 0.95, 0.36) * halo * 0.55;
                    return fixed4(c * i.more.x, 0);
                }
                if (_What < 3.5)
                {
                    float a = smoothstep(1.0, 0.3, r) * i.more.x * 0.5;
                    return fixed4(_CityMoteColor.rgb * a * _CityMoteColor.a, 0);
                }
                if (_What < 4.5)
                {
                    float2 p = i.uv * 1.4 + i.more.y * 17.0;
                    float puff = CityNoise(p + float2(0, -_CityClock.x * 0.5)) * 0.65 + CityNoise(p * 2.3 + 4.0) * 0.35;
                    float a = smoothstep(0.95, 0.35, r + (puff - 0.5) * 1.1) * i.more.x * 0.60;
                    float3 c = lerp(_CityShade.rgb * _CityFill.rgb, _CityLit.rgb, 0.6);
                    c = saturate(lerp(c, 1.0, 0.25) + CityLampLight(i.world, float3(0, 1, 0)) * 0.45);
                    return fixed4(c * a, a);
                }
                if (_What < 5.5)
                {
                    float3 c = lerp(_CityShade.rgb * float3(0.22, 0.25, 0.38), CityHorizonAt(normalize(i.world - _WorldSpaceCameraPos)), 0.18 + 0.4 * CityHaze(i.world));
                    return fixed4(c * i.more.x, i.more.x);
                }
                // 越近糊得越开。
                float blur = lerp(0.10, 0.55, i.more.y);
                float d = CityPetalShape(i.uv * (1.0 + blur * 0.6));
                float a = smoothstep(blur, -blur, d) * i.more.x * lerp(0.95, 0.55, i.more.y);
                float3 paint = lerp(float3(1.0, 0.74, 0.84), float3(1.0, 0.90, 0.95), i.more.z);
                float3 c = paint * lerp(_CityShade.rgb * _CityFill.rgb, _CityLit.rgb, 0.45 + 0.4 * _CityLight.w);
                return fixed4(saturate(c) * a, a);
            }
            ENDCG
        }
    }
}
