// 能看穿的玻璃：橱窗、玻璃门、护栏、雨棚。映着那个方向的天，越斜越实；斜着两道反光。
// _Night 大于 0 的是店面、亭子的玻璃：天黑以后先把它后面的东西按屋里的灯照亮（LIT 那遍，直接乘在画面上），再画玻璃自己；
// 颜色浓的（水晶、瓶子、碎片）后面没有屋子，是它自己发光。
// _Film 1 是热气、光柱那种软贴片，材质表里也写成 glass（CityLook.KindOf 按名字认）：只有贴图的颜色和虚实，不反光；night 写 -1 的是太阳光柱，天黑就没有。
Shader "SystemPrompt/CityGlass"
{
    Properties
    {
        _MainTex ("贴图，a 是哪里有玻璃", 2D) = "white" {}
        _Color ("玻璃的颜色", Color) = (0.81,0.9,0.95,1)
        _ShadeColor ("背光面", Color) = (0.54,0.65,0.8,1)
        _Night ("夜里屋里多亮", Float) = 0
        _Alpha ("正对着看时多实", Range(0,1)) = 0.3
        _Film ("1 软贴片，2 光屏", Float) = 0
        [Enum(UnityEngine.Rendering.CullMode)] _Cull ("剔除", Float) = 2
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent" "IgnoreProjector"="True" }

        CGINCLUDE
        #include "CityCommon.cginc"

        sampler2D _MainTex;
        float4 _MainTex_ST, _Color, _ShadeColor;
        float _Night, _Alpha, _Film;

        struct appdata { float4 vertex : POSITION; float3 normal : NORMAL; float2 uv : TEXCOORD0; float4 color : COLOR; UNITY_VERTEX_INPUT_INSTANCE_ID };
        struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; float3 world : TEXCOORD1; float3 normal : TEXCOORD2; float4 color : COLOR; };

        v2f vert(appdata v)
        {
            v2f o;
            UNITY_SETUP_INSTANCE_ID(v);
            o.world = CitySway(mul(unity_ObjectToWorld, v.vertex).xyz, v.color.g);
            o.pos = UnityWorldToClipPos(o.world);
            o.normal = UnityObjectToWorldNormal(v.normal);
            o.uv = TRANSFORM_TEX(v.uv, _MainTex);
            o.color = v.color;
            return o;
        }

        inline float Gem()
        {
            float hi = max(_Color.r, max(_Color.g, _Color.b)), lo = min(_Color.r, min(_Color.g, _Color.b));
            return smoothstep(0.2, 0.28, (hi - lo) / max(hi, 1e-3)) * step(1e-3, _Night);
        }

        // 这块玻璃后面的店此刻亮到几成。只算城里竖着的玻璃：雨棚不算，室内和迷宫里的东西本来就亮着。
        inline float Open(float3 n, float b)
        {
            return saturate(_Night * 2.5) * (1.0 - Gem()) * smoothstep(0.02, 0.3, _CityClock.y) * CityPower(b) * (1.0 - smoothstep(0.3, 0.6, abs(n.y))) * step(_CityLamps.w, 0.5);
        }
        ENDCG

        Pass
        {
            Name "LIT"
            Tags { "LightMode"="ForwardBase" }
            Cull [_Cull]
            ZWrite Off
            Blend DstColor SrcColor
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex lit
            #pragma fragment frag
            #pragma multi_compile_instancing

            v2f lit(appdata v)
            {
                v2f o = vert(v);
                // 白天、不发光的玻璃整块挪到画面外，这一遍不花钱。
                if (_Night <= 0 || _Film > 0.5 || _CityClock.y < 0.02 || _CityLamps.w > 0.5 || Gem() > 0.99) o.pos = float4(2, 2, 2, 1);
                return o;
            }

            fixed4 frag(v2f i) : SV_Target
            {
                float k = Open(i.normal, i.color.b) * tex2D(_MainTex, i.uv).a * (1.0 - CityHaze(i.world) * 0.7);
                return fixed4(0.5 * lerp(1.0, float3(2.0, 1.72, 1.06), k), 1);
            }
            ENDCG
        }

        Pass
        {
            Name "GLASS"
            Tags { "LightMode"="ForwardBase" }
            Cull [_Cull]
            ZWrite Off
            Blend One OneMinusSrcAlpha
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing

            fixed4 frag(v2f i, fixed facing : VFACE) : SV_Target
            {
                float4 tex = tex2D(_MainTex, i.uv);
                float3 n = normalize(i.normal) * (facing > 0 ? 1.0 : -1.0);
                float3 view = normalize(_WorldSpaceCameraPos - i.world);
                float solid = saturate(_Alpha * _Color.a * tex.a);

                [branch] if (_Film > 0.5)
                {
                    // 贴片侧过来时看得出是一张纸，让它淡掉。
                    solid *= smoothstep(0.04, 0.4, abs(dot(n, view)));
                    // 光屏自己亮着，不看周围的光；细细的扫描线往下走，透出后面的东西。
                    if (_Film > 1.5) return fixed4(tex.rgb * _Color.rgb * solid * (0.94 + 0.10 * sin(i.uv.y * 190.0 + _CityClock.x * 5.0)), solid * 0.62);
                    // _Night 小于 0 的是窗外斜进来的太阳光柱：外面有多少太阳它就有多实，阴天和夜里没有。
                    float sunIn = saturate(max(_CityWindowColor.r, max(_CityWindowColor.g, _CityWindowColor.b)) * 3.2);
                    solid *= lerp(1.0, sunIn, saturate(-_Night));
                    float3 soft = tex.rgb * _Color.rgb * (lerp(_CityShade.rgb, _CityLit.rgb, 0.65) + CityLampLight(i.world, float3(0, 1, 0)));
                    return fixed4(CityAir(max(soft, 0), i.world) * solid, solid);
                }

                float3 r = reflect(-view, n);
                float slant = pow(1.0 - saturate(dot(n, view)), 3.0);
                float night = _CityClock.y, open = Open(n, i.color.b);

                float3 lightOn = lerp(_CityShade.rgb, _CityLit.rgb, saturate(dot(n, _CityLight.xyz) * 2.0) * _CityLight.w);
                float3 tint = tex.rgb * _Color.rgb * lightOn;
                // 屋里的玻璃照的是屋里，城里的照天。
                float room = saturate(_CityInside * 1.25 - 0.25);
                float3 sky = lerp(CitySky(float3(r.x, abs(r.y) * 0.8 + 0.08, r.z)), lerp(_CityShade.rgb, _CityLit.rgb, 0.5) * 0.95, room * 0.7);

                // 两道斜的反光，走动时在玻璃上滑。
                float3 across = float3(n.z, 0, -n.x);
                float run = dot(i.world, across + float3(0, 0.7, 0)) * 0.36 + dot(view, across) * 0.9 + i.color.b * 3.0;
                float f = frac(run), w = fwidth(run) + 0.004;
                float band = smoothstep(0.40, 0.40 + w, f) * (1.0 - smoothstep(0.60, 0.60 + w, f)) + 0.6 * smoothstep(0.67, 0.67 + w, f) * (1.0 - smoothstep(0.71, 0.71 + w, f));
                band *= smoothstep(0.6, 0.2, w) * (1.0 - night * 0.8) * step(abs(n.y), 0.5) * tex.a;

                // 站在玻璃顶（商店街的拱廊、候车亭）底下往上看，它照的是地，不是天；照样越斜越实的话，上面的楼会整片化进天里。
                float under = smoothstep(0.1, 0.5, -n.y);
                solid *= 1.0 - 0.5 * under;
                // 店里亮着时，玻璃上几乎看不见外面的倒影。
                float mirror = lerp(0.16, 0.85, slant) * (1.0 - 0.85 * under) * (1.0 - 0.45 * room) * (1.0 - 0.75 * open) * tex.a;
                float a = saturate(solid + mirror * 0.75);
                float3 col = tint * solid + sky * mirror * 0.75;
                float add = band * 0.13;
                col += lerp(sky, 1.0, 0.5) * add;
                a = saturate(a + add * 0.5);
                float3 glow = tex.rgb * _Color.rgb * float3(1.0, 0.80, 0.50) * open * 0.20 * tex.a;
                float gem = Gem() * max(smoothstep(0.12, 0.42, night + i.color.b * 0.12), saturate(_CityLamps.w));
                glow += tex.rgb * _Color.rgb * _Night * gem * lerp(0.35, 0.8, slant) * tex.a;

                return fixed4(CityAir(col / max(a, 1e-3), i.world) * a + CityAirGlow(glow, i.world), a);
            }
            ENDCG
        }
    }
}
