// 积云：一圈云片围着镜头，画在天上、所有东西后面（WorldSky.Clouds 建的网格）。图集 rg 是朝镜头看的法线，b 离云底多高，
// a 覆盖；按太阳在哪现打光，亮、中、暗三段平涂，太阳在背后时云边透亮。顶点只带方向，位置在这里算。
Shader "SystemPrompt/CityCloud"
{
    Properties
    {
        _MainTex ("云片图集", 2D) = "black" {}
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent-490" "IgnoreProjector"="True" }
        Cull Off
        ZWrite Off
        Blend SrcAlpha OneMinusSrcAlpha
        Pass
        {
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #include "CityCommon.cginc"

            sampler2D _MainTex;
            float4 _CityCloudLit, _CityCloudMid, _CityCloudDark; // rgb 三段的颜色
            float4 _CityCloud;   // x 多少（0 没有 – 1 满天）；y 飘多快（弧度每秒）；z 多不透明；w 阴天：化进那一层云里

            // vertex.xy 角（-1..1）；uv 图集；place：方位角、仰角、半宽、半高（弧度）；trait：随机数、出现的先后、飘的快慢
            struct appdata { float4 vertex : POSITION; float2 uv : TEXCOORD0; float4 place : TEXCOORD1; float4 trait : TEXCOORD2; };
            struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; float3 dir : TEXCOORD1; float3 right : TEXCOORD2; float3 rise : TEXCOORD3; float4 more : TEXCOORD4; };

            v2f vert(appdata v)
            {
                v2f o;
                float az = v.place.x + _CityClock.x * _CityCloud.y * v.trait.z, el = v.place.y;
                float3 c = float3(sin(az) * cos(el), sin(el), cos(az) * cos(el));
                float3 right = float3(cos(az), 0, -sin(az)), rise = cross(c, right);
                float flip = v.trait.x > 0.5 ? -1.0 : 1.0;
                float3 at = c + right * v.vertex.x * v.place.z * flip + rise * v.vertex.y * v.place.w;
                o.dir = at;
                o.right = right * flip;
                o.rise = rise;
                o.uv = v.uv;
                float shown = saturate((_CityCloud.x - v.trait.y) * 6.0);
                // 每片云自己慢慢长大又散开
                float breath = 0.5 + 0.5 * sin(_CityClock.x * 0.02 * v.trait.z + v.trait.x * 40.0);
                o.more = float4(shown, breath, v.trait.x, v.place.w);
                o.pos = UnityWorldToClipPos(_WorldSpaceCameraPos + at * _ProjectionParams.z * 0.5);
                #if defined(UNITY_REVERSED_Z)
                    o.pos.z = o.pos.w * 1e-6;
                #else
                    o.pos.z = o.pos.w * (1.0 - 1e-6);
                #endif
                if (shown <= 0) o.pos = float4(2, 2, 2, 1);
                return o;
            }

            fixed4 frag(v2f i) : SV_Target
            {
                float4 t = tex2D(_MainTex, i.uv);
                float eat = CityNoise(i.uv * 46.0 + i.more.z * 30.0) * 0.6 + CityNoise(i.uv * 110.0) * 0.4;
                float a = saturate((t.a - (1.0 - i.more.x * (0.86 + 0.14 * i.more.y)) * (0.45 + 0.55 * eat)) * 1.15);
                float3 dir = normalize(i.dir);
                float2 xy = t.rg * 2.0 - 1.0;
                float3 n = normalize(i.right * xy.x + i.rise * xy.y - dir * sqrt(saturate(1.0 - dot(xy, xy))));
                float3 s = _CityLight.xyz;
                float d = dot(n, s) * 0.8 + (t.b - 0.5) * 0.75;
                float mid = smoothstep(-0.42, 0.02, d), top = smoothstep(0.08, 0.40, d);
                float3 col = lerp(lerp(_CityCloudDark.rgb, _CityCloudMid.rgb, mid), _CityCloudLit.rgb, top);
                // 太阳在云背后：薄的边透过来，亮一圈。
                float g = saturate(dot(dir, _CitySunAt.xyz));
                float edge = saturate(1.0 - t.a) * t.a * 4.0;
                col += _CityHalo.rgb * (pow(g, 6.0) * 0.30 + pow(g, 24.0) * (0.5 + edge)) * 0.8;
                // 越低离得越远，化进地平线的颜色里。
                float low = 1.0 - smoothstep(0.02, 0.30, dir.y);
                col = lerp(col, CityHorizonAt(dir), low * 0.34);
                float veil = _CityCloud.w;
                col = lerp(col, lerp(_CityCloudMid.rgb, _CityCloudLit.rgb, mid * 0.5), veil * 0.7);
                a *= smoothstep(-0.01, 0.05, dir.y) * _CityCloud.z * lerp(1.0, smoothstep(0.1, 1.0, t.a) * 0.34, veil);
                return fixed4(col, a);
            }
            ENDCG
        }
    }
}
