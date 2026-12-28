// 大世界的天：渐变、太阳、月亮、星空和银河、高处的几丝卷云。积云是单独的云片（CityCloud.shader）。
// 当相机的天空盒用（World/WorldSky.cs），方向就是网格的顶点。
Shader "SystemPrompt/CitySky"
{
    SubShader
    {
        Tags { "RenderType"="Background" "Queue"="Background" "PreviewType"="Skybox" }
        Cull Off
        ZWrite Off
        Pass
        {
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #include "CityCommon.cginc"

            float4 _CitySunColor;   // rgb 日面；a 多大（弧度）
            float4 _CityMoonColor;  // rgb 月面；a 多大
            float4 _CityStars;      // x 星星多亮；y 银河多亮；z 卷云多少；w 卷云受光
            float4 _CityWisp;       // rgb 卷云的颜色
            float4 _CityCloud;      // w 阴天的一层云多厚
            float4 _CityCloudLit, _CityCloudDark;

            struct v2f { float4 pos : SV_POSITION; float3 dir : TEXCOORD0; };

            v2f vert(float4 vertex : POSITION)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(vertex);
                o.dir = vertex.xyz;
                return o;
            }

            float Fbm(float2 p)
            {
                float sum = 0, a = 0.5;
                [unroll] for (int k = 0; k < 4; k++)
                {
                    sum += CityNoise(p) * a;
                    p = float2(p.x * 1.6 + p.y * 1.2, p.y * 1.6 - p.x * 1.2) + 3.7;
                    a *= 0.5;
                }
                return sum;
            }

            // 一层星：空间分格，每格至多一颗，画成屏幕上一两个像素的光点，转镜头时不闪。
            float3 Stars(float3 dir, float scale, float share, float pixel)
            {
                float3 p = dir * scale, cell = floor(p);
                float h = CityHash(cell.xy + cell.z * 17.13);
                if (h > share) return 0;
                float3 at = cell + 0.3 + 0.4 * float3(CityHash2(cell.xy * 1.7 + cell.z * 5.1), CityHash(cell.zx + 9.2));
                float d = length(cross(dir, normalize(at))) / pixel;
                float size = lerp(0.75, 1.5, pow(h / share, 6.0));
                float twinkle = 0.75 + 0.25 * sin(_CityClock.x * (1.0 + 3.0 * h / share) + h * 900.0);
                float3 tint = lerp(float3(0.72, 0.84, 1.0), float3(1.0, 0.88, 0.76), CityHash(cell.yz + 2.6));
                return tint * exp(-d * d / (size * size)) * twinkle * lerp(0.35, 1.3, pow(h / share, 8.0));
            }

            fixed4 frag(v2f i) : SV_Target
            {
                float3 dir = normalize(i.dir);
                float up = dir.y;
                float3 col = CitySky(dir);
                float pixel = max(length(fwidth(dir)) * 0.7, 1e-4);

                [branch] if (_CityStars.x > 0.003 && up > 0)
                {
                    float clear = smoothstep(0.0, 0.25, up) * _CityStars.x;
                    // 斜跨天顶的一条银河：宽而淡的一道雾，当中一条细碎的亮带，被暗云割成两股。
                    float3 axis = normalize(float3(0.62, 0.34, -0.71)), u = normalize(cross(axis, float3(0, 1, 0))), v = cross(u, axis);
                    float2 q = float2(atan2(dot(dir, u), dot(dir, v)), dot(dir, axis)) * 6.0;
                    float warp = Fbm(q * 0.7 + 7.0) - 0.47, cloud = Fbm(q * 1.9 + warp * 3.0), grain = Fbm(q * 6.5 + 3.0);
                    float bend = q.y / 6.0 + warp * 0.14;
                    float dust = smoothstep(0.36, 0.58, Fbm(q * float2(1.1, 2.4) + float2(3.0, 11.0) + warp * 2.0)) * exp(-pow(bend * 13.0 - 0.15, 2.0));
                    float band = exp(-bend * bend * 14.0) * 0.34 + exp(-bend * bend * 70.0) * lerp(0.45, 1.0, smoothstep(0.32, 0.62, cloud));
                    band *= lerp(0.55, 1.35, smoothstep(0.25, 0.68, grain)) * (1.0 - 0.7 * dust);
                    float3 milk = lerp(float3(0.17, 0.26, 0.56), float3(0.50, 0.54, 0.76), smoothstep(0.3, 1.1, band)) * band;
                    col += milk * _CityStars.y * clear * 0.40;
                    float3 stars = Stars(dir, 46.0, 0.16, pixel) + Stars(dir.zxy, 88.0, 0.12 + 0.30 * saturate(band * _CityStars.y), pixel) * 0.6;
                    col += stars * clear;
                }

                [branch] if (_CityStars.z > 0.003 && up > 0.03)
                {
                    // 高空拉长的卷云，几绺，边是散的。
                    float2 p = dir.xz / (up + 0.18);
                    p = float2(p.x * 0.82 + p.y * 0.57, p.y * 0.82 - p.x * 0.57);
                    p.x += _CityClock.x * 0.002;
                    float bend = Fbm(p * 0.9 + 2.0);
                    float streak = Fbm(float2(p.x * 0.55 + bend * 0.9, p.y * 3.4 + bend * 2.6));
                    float where = smoothstep(0.42, 0.68, Fbm(p * 0.42 + 7.0));
                    float a = smoothstep(0.46, 0.80, streak) * where * smoothstep(0.03, 0.3, up) * _CityStars.z;
                    float g = saturate(dot(dir, _CitySunAt.xyz));
                    col = lerp(col, _CityWisp.rgb * (1.0 + 0.4 * pow(g, 8.0) * _CityStars.w), a * 0.7);
                }

                [branch] if (_CityCloud.w > 0.003 && up > 0.0)
                {
                    // 阴天压下来的一层云：大片柔和的深浅，近地平线处并成一片。
                    float2 p = dir.xz / (up + 0.24) + _CityWind.xy * _CityClock.x * 0.008;
                    float h = Fbm(p * 0.62 + Fbm(p * 0.5 + 3.0) * 1.1) * 0.8 + CityNoise(p * 2.6 + 9.0) * 0.12;
                    float3 lid = lerp(_CityCloudDark.rgb, _CityCloudLit.rgb, smoothstep(0.26, 0.60, h));
                    col = lerp(col, lid, _CityCloud.w * smoothstep(0.02, 0.30, up) * 0.85);
                }

                [branch] if (_CityMoonAt.w > 0.003)
                {
                    float3 m = _CityMoonAt.xyz;
                    float c = dot(dir, m), off = length(cross(dir, m)) * (c > 0 ? 1.0 : 1e3);
                    float r = off / _CityMoonColor.a;
                    float disc = saturate((1.0 - r) * _CityMoonColor.a / pixel + 0.5);
                    float3 side = normalize(cross(float3(0, 1, 0), m)), rise = cross(m, side);
                    float2 uv = float2(dot(dir, side), dot(dir, rise)) / _CityMoonColor.a;
                    float seas = smoothstep(0.42, 0.62, Fbm(uv * 1.5 + 4.3)) * 0.20 + smoothstep(0.55, 0.7, CityNoise(uv * 4.6 + 1.0)) * 0.06;
                    float3 face = _CityMoonColor.rgb * (1.0 - seas) * (0.92 + 0.08 * sqrt(saturate(1.0 - r * r)));
                    col += _CityMoonColor.rgb * (exp(-r * 0.55) * 0.20 + exp(-r * 0.09) * 0.05) * _CityMoonAt.w;
                    col = lerp(col, face * 1.15, disc * _CityMoonAt.w);
                }

                [branch] if (_CitySunAt.w > 0.003)
                {
                    float3 s = _CitySunAt.xyz;
                    float c = dot(dir, s), off = length(cross(dir, s)) * (c > 0 ? 1.0 : 1e3);
                    float r = off / _CitySunColor.a;
                    float disc = saturate((1.0 - r) * _CitySunColor.a / pixel + 0.5);
                    col += _CitySunColor.rgb * (disc * 1.6 + exp(-r * 0.9) * 0.55) * _CitySunAt.w;
                }
                return fixed4(col, 1);
            }
            ENDCG
        }
    }
}
