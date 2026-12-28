// 车灯的光：灯上一小团亮，和车头前面地上的一摊。全街的车合成一张网格（World/Traffic.cs 的 Beams），顶点已经是世界坐标，加在画面上。
Shader "SystemPrompt/CityBeam"
{
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent+10" "IgnoreProjector"="True" }
        Pass
        {
            Cull Off
            ZWrite Off
            Blend One One
            Offset -1, -1
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #include "CityCommon.cginc"

            struct appdata { float4 vertex : POSITION; float4 color : COLOR; float4 uv : TEXCOORD0; };
            struct v2f { float4 pos : SV_POSITION; float4 color : COLOR; float4 uv : TEXCOORD0; float3 world : TEXCOORD1; };

            v2f vert(appdata v)
            {
                v2f o;
                float3 at = v.vertex.xyz;
                // uv.z 大于 0 是灯上的亮团，正对镜头；往镜头这边挪一点，不给灯罩自己挡住。再远也有几个像素大。
                if (v.uv.z > 0)
                {
                    float3 to = _WorldSpaceCameraPos - at;
                    float away = max(length(to), 0.01);
                    float size = max(v.uv.z, away / (_ScreenParams.y * abs(UNITY_MATRIX_P[1][1]) * 0.5) * 3.0);
                    at += to / away * min(0.35, away * 0.3) + (UNITY_MATRIX_V[0].xyz * v.uv.x + UNITY_MATRIX_V[1].xyz * v.uv.y) * size;
                }
                o.world = at;
                o.pos = UnityWorldToClipPos(at);
                o.color = v.color;
                o.uv = v.uv;
                return o;
            }

            fixed4 frag(v2f i) : SV_Target
            {
                float a;
                if (i.uv.z > 0)
                {
                    float r = length(i.uv.xy);
                    a = smoothstep(0.30, 0.08, r) * 0.9 + pow(saturate(1.0 - r), 2.6) * 0.5;
                }
                else
                {
                    // 梯形的一块，x 按宽窄还原；两盏灯两道，远处合成一片。
                    float x = i.uv.x / max(i.uv.w, 1e-3), y = i.uv.y;
                    float two = exp(-9.0 * (x - 0.36) * (x - 0.36)) + exp(-9.0 * (x + 0.36) * (x + 0.36));
                    a = two * smoothstep(0.0, 0.12, y) * pow(saturate(1.0 - y), 1.5) * smoothstep(1.0, 0.6, abs(x));
                }
                return fixed4(CityAirGlow(i.color.rgb * a, i.world), 0);
            }
            ENDCG
        }
    }
}
