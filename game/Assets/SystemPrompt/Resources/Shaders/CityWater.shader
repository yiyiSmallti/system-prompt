// 河、海、水渠、泳池。水面上的东西从画面里取：水下的底（浅处看得见、随波纹歪一点），对岸和灯的倒影（沿反射方向在
// 深度图里走十几步，走不到就用天色）。岸边一圈泡沫，水面上一层浅色的网纹，太阳底下闪几点光，夜里灯拉成长条。
Shader "SystemPrompt/CityWater"
{
    Properties
    {
        _MainTex ("贴图（可空，只取它的平均色，波纹是这里画的）", 2D) = "white" {}
        _Color ("浅处", Color) = (0.36,0.71,0.84,1)
        _ShadeColor ("深处", Color) = (0.17,0.44,0.66,1)
        _Night ("夜里自发光", Float) = 0
        _Alpha ("不用", Float) = 1
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent-100" "IgnoreProjector"="True" }
        GrabPass { "_CityGrab" }
        Pass
        {
            Name "WATER"
            Tags { "LightMode"="ForwardBase" }
            Cull Back
            ZWrite On
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #include "CityCommon.cginc"

            sampler2D _CityGrab, _MainTex;
            float4 _Color, _ShadeColor;
            float _Night;

            struct appdata { float4 vertex : POSITION; float4 color : COLOR; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct v2f { float4 pos : SV_POSITION; float3 world : TEXCOORD0; float4 screen : TEXCOORD1; nointerpolation float3 shallow : TEXCOORD2; nointerpolation float3 deep : TEXCOORD3; };

            v2f vert(appdata v)
            {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                o.world = mul(unity_ObjectToWorld, v.vertex).xyz;
                o.pos = UnityWorldToClipPos(o.world);
                o.screen = ComputeScreenPos(o.pos);
                float3 dye = tex2Dlod(_MainTex, float4(0.5, 0.5, 0, 12)).rgb;
                o.shallow = _Color.rgb * dye;
                o.deep = _ShadeColor.rgb * dye;
                return o;
            }

            // 噪声和它的坡度。
            float3 Slope(float2 p)
            {
                float2 i = floor(p), f = frac(p), u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0), du = 30.0 * f * f * (f * (f - 2.0) + 1.0);
                float a = CityHash(i), b = CityHash(i + float2(1, 0)), c = CityHash(i + float2(0, 1)), d = CityHash(i + float2(1, 1));
                float k1 = b - a, k2 = c - a, k4 = a - b - c + d;
                return float3(du * (float2(k1, k2) + k4 * u.yx), a + k1 * u.x + k2 * u.y + k4 * u.x * u.y);
            }

            // 晃动的网：离最近两个点差不多远的地方连成线。
            float Net(float2 p, float t)
            {
                float2 cell = floor(p), f = frac(p);
                float a = 8.0, b = 8.0;
                for (int y = -1; y <= 1; y++)
                    for (int x = -1; x <= 1; x++)
                    {
                        float2 g = float2(x, y), h = CityHash2(cell + g);
                        float2 d = g + 0.5 + 0.42 * sin(t * (0.6 + h.x * 0.6) + h * 6.283) - f;
                        float r = dot(d, d);
                        if (r < a) { b = a; a = r; } else b = min(b, r);
                    }
                return sqrt(b) - sqrt(a);
            }

            // 画面里 uv 处的东西（水之前画好的那些）。
            float4 Seen(float2 uv, float level)
            {
                // 屏幕位置和抓下来的画面，只有直接画到窗口上时才上下相反（同 ComputeGrabScreenPos）。
                #if UNITY_UV_STARTS_AT_TOP
                    if (_ProjectionParams.x > 0) uv.y = 1.0 - uv.y;
                #endif
                return tex2Dlod(_CityGrab, float4(uv, 0, level));
            }

            float2 Rings(float2 p)
            {
                float2 q = p * 1.5, cell = floor(q), h = CityHash2(cell);
                float age = frac(_CityClock.x * 0.9 + h.x * 5.0);
                float2 d = frac(q) - 0.5 - (h - 0.5) * 0.4;
                float r = length(d), x = (r - age * 0.45) * 24.0;
                return d / max(r, 1e-3) * sin(x) * exp(-x * x * 0.12) * (1.0 - age) * step(h.y, _CityWet.y);
            }

            fixed4 frag(v2f i) : SV_Target
            {
                float t = _CityClock.x;
                float3 view = _WorldSpaceCameraPos - i.world;
                float away = length(view);
                view /= away;
                float2 p = i.world.xz, wind = _CityWind.xy;
                float calm = 1.0 / (1.0 + away * 0.02);

                float3 a = Slope(p * 0.42 + wind * t * 0.16), b = Slope(float2(p.x * 0.8 - p.y * 0.6, p.x * 0.6 + p.y * 0.8) * 1.15 - wind.yx * t * 0.22), c = Slope(p * 3.1 + wind * t * 0.55);
                float2 tilt = a.xy * 0.34 + b.xy * 0.42 + c.xy * 0.22 * calm;
                tilt *= 0.115 * lerp(1.0, 0.45, saturate(away / 160.0));
                [branch] if (_CityWet.y > 0.01) tilt += Rings(p) * 0.16 * calm;
                float3 n = normalize(float3(-tilt.x, 1, -tilt.y));

                // 水有多深：背后那个像素的位置和水面差多少。
                float2 uv = i.screen.xy / i.screen.w;
                float eye = i.screen.w, behind = CityEye(uv);
                float3 bed = _WorldSpaceCameraPos - view * away * (behind / eye);
                float deep = max(i.world.y - bed.y, 0.0);

                // 透过水看底，歪一点；歪到水面以上的东西上就不歪了。
                float2 bend = n.xz * saturate(deep) * 0.9 / max(eye, 1.0);
                float2 at = uv + bend;
                float there = CityEye(at);
                if (there < eye) { at = uv; there = behind; }
                float3 bed2 = _WorldSpaceCameraPos - view * away * (there / eye);
                float deep2 = max(i.world.y - bed2.y, 0.0);
                float3 floor3 = Seen(at, 0).rgb;

                float up = saturate(n.y);
                float3 lightOn = lerp(_CityShade.rgb * _CityFill.rgb, _CityLit.rgb, 0.35 + 0.45 * _CityLight.w);
                float thick = 1.0 - exp(-deep2 * 1.15);
                float swell = smoothstep(0.35, 0.75, a.z * 0.6 + b.z * 0.4);
                float3 body = lerp(i.shallow, i.deep, saturate(thick * 0.85 + 0.16 * swell)) * lightOn;
                float3 col = lerp(floor3 * lerp(1.0, i.shallow * 1.15, 0.65), body, saturate(0.30 + thick * 0.78));

                // 浅色的网纹，近处看得见，远处化开。
                float net = Net(p * 0.62 + tilt * 3.0, t);
                float w = max(fwidth(net), 0.004);
                float line1 = 1.0 - smoothstep(0.030 - w, 0.030 + w, net);
                line1 *= smoothstep(0.35, 0.7, CityNoise(p * 0.21 + wind * t * 0.05)) * saturate(1.0 - away / 55.0) * saturate(1.0 - w * 9.0);
                col += line1 * 0.20 * lightOn * (0.5 + 0.5 * _CityLight.w);

                // 倒影：天，再加对岸走得到的东西。
                float3 r = reflect(-view, normalize(float3(n.x * 0.55, 1, n.z * 0.55)));
                r.y = max(r.y, 0.02);
                float ndv = saturate(dot(n, view));
                float fresnel = 0.10 + 0.82 * pow(1.0 - ndv, 3.2);
                float3 sky = CitySky(r);
                float2 mirrored;
                float hit = CityMirror(i.world + float3(0, 0.02, 0), normalize(float3(r.x + tilt.x * 0.25, max(r.y, 0.03), r.z + tilt.y * 0.25)), 24, mirrored);
                // 倒影上下抹开一点：水面是动的。
                float smear = 0.004 + 0.010 * saturate(away / 30.0);
                float3 seen = (Seen(mirrored, 0).rgb * 2.0 + Seen(mirrored + float2(0, smear), 0).rgb + Seen(mirrored - float2(0, smear), 0).rgb) * 0.25;
                sky = lerp(sky, seen * 0.96, hit);
                col = lerp(col, sky, fresnel);

                // 太阳（夜里是月亮）碎在水面上的光点。
                float3 light = normalize(float3(_CityLight.x, max(_CityLight.y, 0.08), _CityLight.z));
                float2 grain = p * 2.6;
                float3 rs = reflect(-view, normalize(float3(n.x * 1.5, 1, n.z * 1.5)));
                float glint = pow(saturate(dot(rs, light)), 220.0) * 3.0 + pow(saturate(dot(rs, light)), 24.0) * 0.16;
                float spark = step(0.80, CityNoise(grain + t * 1.3) * 0.5 + CityNoise(grain * 1.7 - t * 1.1) * 0.5 + pow(saturate(dot(rs, light)), 14.0) * 0.36);
                float3 glare = lerp(_CityLit.rgb, _CityHalo.rgb + 0.35, 0.4) * (glint + spark * pow(saturate(dot(rs, light)), 8.0) * 0.9) * _CityLight.w;
                col += glare;

                // 灯的长条倒影。
                [branch] if (_CityClock.y > 0.01 || _CityLamps.w > 0)
                {
                    float3 rl = reflect(-view, normalize(float3(n.x * 0.8, 1, n.z * 0.8)));
                    float3 streak = CityLampStreaks(i.world, rl, 320.0) * 0.46;
                    col = col * (1.0 - 0.92 * saturate(dot(streak, 0.7))) + streak * float3(1.06, 0.96, 0.80);
                }

                // 岸边的泡沫：贴岸一条实的，外面两条跟着浪推进、断断续续。
                float wob = CityNoise(p * 1.7 + t * 0.35) * 0.5 + CityNoise(p * 4.3 - t * 0.5) * 0.25;
                float shore = deep + wob * 0.10;
                float fw = fwidth(shore) + 0.004;
                float foam = 1.0 - smoothstep(0.10 - fw, 0.10 + fw, shore);
                float wave = frac(t * 0.10 + CityNoise(p * 0.18) * 1.2);
                float ring = abs(shore - 0.12 - wave * 0.42);
                foam = max(foam, (1.0 - smoothstep(0.020, 0.020 + fw * 1.5, ring)) * (1.0 - wave) * step(0.44, CityNoise(p * 2.3 + wave * 2.0)));
                foam *= step(0.001, behind - eye) * saturate(1.0 - away / 180.0);
                float3 white = lerp(_CityShade.rgb * _CityFill.rgb, _CityLit.rgb, 0.3 + 0.7 * _CityLight.w) * float3(0.98, 1.0, 1.0);
                col = lerp(col, white, foam * 0.88);

                return fixed4(CityAir(col, i.world), 1);
            }
            ENDCG
        }
    }
}
