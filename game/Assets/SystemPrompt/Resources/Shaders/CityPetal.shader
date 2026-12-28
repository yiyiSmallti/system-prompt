// 樱花瓣（World/WorldFx.cs）。每片的一辈子由时间和随机数算出来，不用每帧在 CPU 上挪：从落点往回倒推，斜着飘下来，
// 落在 _CityGround 量好的地面上躺一会儿，再换个地方重来。镜头跟前另有几片，近得糊成一团。
Shader "SystemPrompt/CityPetal"
{
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="AlphaTest+20" "IgnoreProjector"="True" }
        Pass
        {
            Name "PETAL"
            Tags { "LightMode"="ForwardBase" }
            Cull Off
            AlphaToMask On
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ SHADOWS_SCREEN
            #include "CityCommon.cginc"
            #include "CityFx.cginc"

            float4 _CityPetals;   // x 多密；y 方块边长；z 从多高落下来；w 一片多大

            // vertex.xy 角；seed 四个随机数
            struct appdata { float4 vertex : POSITION; float4 seed : TEXCOORD0; };
            struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; float3 world : TEXCOORD1; float3 normal : TEXCOORD2; float4 screen : TEXCOORD3; float4 more : TEXCOORD4; };

            v2f vert(appdata v)
            {
                v2f o;
                UNITY_INITIALIZE_OUTPUT(v2f, o);
                o.pos = float4(2, 2, 2, 1);
                float t = _CityClock.x, box = _CityPetals.y;
                float speed = lerp(0.55, 0.95, v.seed.z), fall = _CityPetals.z / speed, rest = lerp(3.0, 11.0, v.seed.w);
                float turn = t / (fall + rest) + v.seed.x * 17.0, age = frac(turn) * (fall + rest);
                float2 h = CityHash2(v.seed.xy * 173.0 + floor(turn) * 1.37);
                float2 land = CityWrap(h * box, _CityFocus.xz, box);
                float ground = CityGroundAt(land);
                float dense = _CityPetals.x * CityMapAt(float3(land.x, 0, land.y)).a;
                if (ground < -500.0 || CityHash(v.seed.zw * 311.0) > dense) return o;

                float left = fall - age, up = max(left, 0.0);
                float still = 1.0 - smoothstep(0.0, 0.35, left);
                float3 at = float3(land.x, ground + 0.012, land.y);
                at.y += up * speed;
                at.xz -= _CityWind.xy * up * 0.45;
                float w1 = t * lerp(1.1, 2.0, v.seed.y) + v.seed.x * 40.0;
                float loose = smoothstep(0.0, 1.2, up);
                at.xz += float2(sin(w1), cos(w1 * 0.83)) * 0.22 * loose;
                at.y += sin(w1 * 1.7) * 0.05 * loose;

                // 翻着跟头落，着地就躺平。
                float a1 = w1 * 1.9, a2 = w1 * 1.3 + 2.0, yaw = v.seed.w * 6.283;
                float3 fu = float3(cos(a1), sin(a1) * 0.8, sin(a2) * 0.6), fw = float3(-sin(a2) * 0.6, cos(a1) * 0.7, cos(a2));
                float3 u = normalize(lerp(fu, float3(cos(yaw), 0, sin(yaw)), still));
                float3 q = lerp(fw, float3(-sin(yaw), 0.04, cos(yaw)), still);
                q = normalize(q - u * dot(u, q));

                float away = distance(at, _WorldSpaceCameraPos);
                float edge = 1.0 - smoothstep(0.40, 0.5, max(abs(at.x - _CityFocus.x), abs(at.z - _CityFocus.z)) / box);
                float life = smoothstep(0.0, 0.6, age) * smoothstep(fall + rest, fall + rest - 0.8, age);
                // 远处至少占一个多像素，再小就闪。
                float size = max(_CityPetals.w * lerp(0.75, 1.25, v.seed.y), away * 1.3 / (_ScreenParams.y * abs(UNITY_MATRIX_P[1][1]) * 0.5)) * edge * life;
                o.world = at + (u * v.vertex.x + q * v.vertex.y * 0.72) * size;
                o.normal = cross(u, q);
                o.pos = UnityWorldToClipPos(o.world);
                o.screen = ComputeScreenPos(o.pos);
                o.uv = v.vertex.xy;
                o.more = float4(still, v.seed.y, away, smoothstep(0.5, 1.0, away));
                return o;
            }

            fixed4 frag(v2f i) : SV_Target
            {
                float d = CityPetalShape(i.uv);
                float a = saturate(-d / max(fwidth(d), 1e-4) + 0.5) * i.more.w;
                clip(a - 0.02);
                float3 paint = lerp(float3(1.0, 0.76, 0.85), float3(1.0, 0.90, 0.94), saturate(i.uv.x * 0.45 + 0.35 + i.more.y * 0.3));
                float3 view = normalize(_WorldSpaceCameraPos - i.world), n = normalize(i.normal);
                n *= dot(n, view) < 0 ? -1.0 : 1.0;
                float shadow = lerp(1.0, CityShadow(i.screen, i.world), i.more.x);
                // 薄得透光：背着光的那面也亮。
                float lit = min(0.55 + 0.45 * smoothstep(-0.1, 0.3, abs(dot(n, _CityLight.xyz))), lerp(0.25, 1.0, shadow));
                float3 col = paint * lerp(_CityShade.rgb * _CityFill.rgb * float3(0.86, 0.76, 0.94), _CityLit.rgb, lerp(0.5, lit, _CityLight.w));
                [branch] if (_CityClock.y > 0.001) col += paint * CityLampLight(i.world, float3(0, 1, 0));
                return fixed4(CityAir(col, i.world), a);
            }
            ENDCG
        }
    }
}
