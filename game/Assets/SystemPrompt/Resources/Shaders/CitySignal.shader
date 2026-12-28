// 红绿灯和行人灯的灯面，替掉道路 materials.json 里 M_signal_red / yellow / green 那三份材质（World/Traffic.cs 的 SignalLights）。
// 全城的灯面和路画在一张网格里，所以亮哪一盏在这里认：最近的路口、灯面朝南北还是朝东西、高的是车看的矮的是人看的。
// 灭着的是一块暗玻璃，亮着的白天也看得清；凌晨三点跟着全城一起灭。
Shader "SystemPrompt/CitySignal"
{
    Properties
    {
        _MainTex ("贴图", 2D) = "white" {}
        _Color ("灯亮时的颜色，乘到贴图上", Color) = (1,1,1,1)
        _ShadeColor ("背光面", Color) = (0.7,0.65,0.78,1)
        _Night ("夜里自发光", Float) = 2
        _Which ("0 红，1 黄，2 绿", Float) = 0
        _Cutoff ("镂空阈值，影子那遍要用", Float) = 0.5
        [Enum(UnityEngine.Rendering.CullMode)] _Cull ("剔除", Float) = 2
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" }

        Pass
        {
            Tags { "LightMode"="ForwardBase" }
            Cull [_Cull]
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ SHADOWS_SCREEN
            #pragma multi_compile_instancing
            #include "CityCommon.cginc"

            sampler2D _MainTex;
            float4 _MainTex_ST, _Color, _ShadeColor;
            float _Night, _Which;
            float4 _SignalAt[8];    // xy 路口在哪（世界 xz）；z 南北向、w 东西向此刻的灯：0 绿、0.5 绿的快没了、1 黄、2 红

            struct appdata { float4 vertex : POSITION; float3 normal : NORMAL; float2 uv : TEXCOORD0; float4 color : COLOR; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; float3 world : TEXCOORD1; float3 normal : TEXCOORD2; float4 screen : TEXCOORD3; float4 color : COLOR; };

            v2f vert(appdata v)
            {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                o.world = mul(unity_ObjectToWorld, v.vertex).xyz;
                o.normal = UnityObjectToWorldNormal(v.normal);
                o.pos = UnityWorldToClipPos(o.world);
                o.screen = ComputeScreenPos(o.pos);
                o.uv = TRANSFORM_TEX(v.uv, _MainTex);
                o.color = v.color;
                return o;
            }

            float Lit(float3 world, float3 n)
            {
                float near = 1e12;
                float2 both = 2;
                [unroll] for (int k = 0; k < 8; k++)
                {
                    float2 d = world.xz - _SignalAt[k].xy;
                    float d2 = dot(d, d);
                    if (d2 < near) { near = d2; both = _SignalAt[k].zw; }
                }
                float state = abs(n.z) > abs(n.x) ? both.x : both.y;
                bool people = world.y < 3.4;
                if (_Which < 0.5) return step(people ? 0.75 : 1.5, state);
                if (_Which < 1.5) return people ? 0 : step(0.75, state) * step(state, 1.5);
                // 人行灯快没了的时候闪。
                float blink = state > 0.25 && people ? step(0.45, frac(_CityClock.x * 1.7)) : 1;
                return step(state, 0.75) * blink;
            }

            fixed4 frag(v2f i) : SV_Target
            {
                float3 n = normalize(i.normal), tex = tex2D(_MainTex, i.uv).rgb;
                float3 paint = tex * _Color.rgb;
                float ndl = dot(n, _CityLight.xyz), sun = CityLitAt(ndl, CityShadow(i.screen, i.world), 0.05);
                float on = Lit(i.world, n) * step(0.5, _CityClock.w);
                float3 glass = CityToon(paint * 0.26, tex * _ShadeColor.rgb * 0.22, n, ndl, sun, i.color.r);
                float3 col = lerp(glass, paint * 0.72, on);
                float3 glow = paint * on * lerp(0.42, 0.24 * _Night, _CityClock.y);
                return fixed4(CityAir(saturate(col), i.world) + CityAirGlow(glow, i.world), 1);
            }
            ENDCG
        }

        UsePass "SystemPrompt/City/CITYSHADOW"
    }
}
