// 画在空气里和地上的光：噪声体的视野、它听见的动静、信标的圈、引路的线、宝箱的光柱（World/MazeEnemies.cs、MazeParts.cs、
// MazeRun.cs）。云端回廊的地是白的，纯加亮在那里什么也看不见，所以是盖一层颜色再加一点光，加多少由 _Glow 定。
Shader "SystemPrompt/MazeLight"
{
    Properties
    {
        _Color ("颜色", Color) = (1,1,1,1)
        _Style ("0 视野 1 圈 2 光柱 3 引路线 4 照顶点色", Float) = 4
        _Glow ("加亮多少", Range(0,1)) = 0.5
        _Level ("视野：疑心涨到哪；圈：扩到多大；引路线：亮到第几米", Float) = 0
        _Clock ("自己的钟", Float) = 0
        [Enum(UnityEngine.Rendering.CullMode)] _Cull ("剔除", Float) = 0
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent" "IgnoreProjector"="True" }
        Blend One OneMinusSrcAlpha
        ZWrite Off
        Offset -1, -1
        Cull [_Cull]
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.5
            #include "UnityCG.cginc"
            #include "CityCommon.cginc"

            float4 _Color;
            float _Style, _Glow, _Level, _Clock;

            struct appdata { float4 vertex : POSITION; float3 normal : NORMAL; float2 uv : TEXCOORD0; float4 color : COLOR; };
            struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; float4 color : COLOR; float3 world : TEXCOORD1; float3 n : TEXCOORD2; };

            v2f vert(appdata v)
            {
                v2f o;
                o.world = mul(unity_ObjectToWorld, v.vertex).xyz;
                o.pos = UnityWorldToClipPos(o.world);
                o.uv = v.uv;
                o.color = v.color;
                o.n = UnityObjectToWorldNormal(v.normal);
                return o;
            }

            // uv：x 从左边 -1 到右边 1，y 离它多远（1 是视距）；顶点色 r 是这一条看到多远就被挡住了。
            float Sight(v2f i)
            {
                float r = i.uv.y, end = max(i.color.r, 0.02), side = abs(i.uv.x);
                float px = fwidth(r) + 1e-4, sx = fwidth(side) + 1e-4;
                float body = lerp(0.30, 0.10, r);
                // 往外扫的一道道弧。
                float wave = frac(r * 2.5 - _Clock * 0.55);
                body += 0.16 * wave * wave * wave * wave * (1.0 - r);
                // 疑心从脚下往外涨，涨到底就认出来了。
                body += 0.26 * (1.0 - smoothstep(_Level - px, _Level + px, r)) * step(0.001, _Level);
                float rim = smoothstep(end - 0.022 - px, end - 0.012, r) * 0.75;
                float edge = smoothstep(0.965 - sx, 0.985, side) * 0.45;
                return max(body, max(rim, edge)) * smoothstep(0.03, 0.09, r);
            }

            float RingAt(v2f i)
            {
                float d = length(i.uv * 2.0 - 1.0);
                float w = fwidth(d) + 0.012;
                float line1 = 1.0 - smoothstep(0.0, w * 1.6, abs(d - _Level * 0.97));
                float wake = saturate(1.0 - (_Level - d) * 3.2) * step(d, _Level) * 0.35;
                return max(line1, wake) * step(d, 1.0);
            }

            // 一格一格的噪声，横着数满 n 格回到第一格，绕圆筒一圈没有接缝。
            float Loop(float2 p, float n)
            {
                float2 i = floor(p), f = frac(p);
                f = f * f * (3.0 - 2.0 * f);
                float a = fmod(i.x, n), b = fmod(i.x + 1.0, n);
                return lerp(lerp(CityHash(float2(a, i.y)), CityHash(float2(b, i.y)), f.x), lerp(CityHash(float2(a, i.y + 1.0)), CityHash(float2(b, i.y + 1.0)), f.x), f.y);
            }

            // uv.y 从底到顶；竖着的光丝慢慢往上走。圆筒当成一束光看：中间厚，两边薄到没有；镜头贴近、钻进去它就散开，不糊一屏。
            float Column(v2f i)
            {
                float2 axis = float2(unity_ObjectToWorld._m03, unity_ObjectToWorld._m23);
                float2 out_ = i.world.xz - axis, eye = _WorldSpaceCameraPos.xz - i.world.xz;
                float wide = max(length(out_), 1e-3);
                float face = dot(out_ / wide, eye / max(length(eye), 1e-3));
                float up = 1.0 - i.uv.y;
                float body = face * face * face * face * up * up * smoothstep(0.0, 0.07, i.uv.y);
                float near = smoothstep(1.2, 4.0, distance(_WorldSpaceCameraPos.xz, axis) / wide);
                return body * near * (0.35 + 0.65 * Loop(float2(i.uv.x * 22.0, i.uv.y * 3.0 - _Clock * 0.9), 22.0));
            }

            // uv.x 横着 0–1，uv.y 从起点走了多少米：往前赶的箭头。
            float Guide(v2f i)
            {
                float across = abs(i.uv.x * 2.0 - 1.0);
                float step1 = frac(i.uv.y * 0.8 - _Clock * 1.1 + across * 0.45);
                float arrow = smoothstep(0.52, 0.6, step1) * (1.0 - smoothstep(0.86, 0.94, step1));
                float lit = 1.0 - smoothstep(_Level - 0.35, _Level, i.uv.y);
                return (0.16 + 0.84 * arrow) * (1.0 - smoothstep(0.78, 1.0, across)) * lit;
            }

            fixed4 frag(v2f i) : SV_Target
            {
                float a;
                if (_Style < 0.5) a = Sight(i);
                else if (_Style < 1.5) a = RingAt(i);
                else if (_Style < 2.5) a = Column(i);
                else if (_Style < 3.5) a = Guide(i);
                else a = 1.0;
                a *= i.color.a * _Color.a * (1.0 - CityHaze(i.world) * 0.85);
                float3 col = _Color.rgb * (_Style > 3.5 ? i.color.rgb : 1.0);     // 别的样式里顶点色是数据
                return fixed4(col * a, a * (1.0 - _Glow));
            }
            ENDCG
        }
    }
}
