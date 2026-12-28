// The hairs and the stitches on a figure (art/characters/kit/splat.py, yarn.py): some hundred thousand short stretched
// Gaussians, each growing on a triangle of the painted mesh underneath and moving with it. PersonStrands.compute has
// picked, placed and lit the ones to be seen from here; each is one quad turned to the lens, thickest in the middle,
// laid over the others from the skin outward. The opaque mesh writes the depth and hides what lies behind.
// Drawn by World/FigureStrands.cs only; on machines without compute the painted mesh stands alone.
Shader "SystemPrompt/PersonStrands"
{
    Properties
    {
        _Base ("Lit", Color) = (1,1,1,1)
        _Shade ("Shade", Color) = (0.79,0.76,0.86,1)
        _Under ("Hair lying under hair", Color) = (1,1,1,1)
        _Edge ("Where the shade begins (0.5 at the terminator)", Range(0,1)) = 0.5
        _Soft ("How soft that edge is", Range(0,1)) = 0.16
        _Relief ("Yarn: how round a stitch is shaded", Range(0,1)) = 0
        _Yarn ("1 yarn, 0 hair", Float) = 0
        _Two ("Seen from both sides", Float) = 1
        _Wide ("The thickest, metres", Float) = 0.0005
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent" }
        Pass
        {
            Tags { "LightMode"="Always" }
            Cull Off
            ZWrite Off
            ZTest LEqual
            Blend SrcAlpha OneMinusSrcAlpha
            ColorMask RGB
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 4.5
            #include "PersonCommon.cginc"

            struct Drawn { float3 at, along; float wide; uint col, rim, way; };     // as in PersonStrands.compute
            StructuredBuffer<Drawn> _Drawn;

            struct v2f
            {
                float4 pos : SV_POSITION;
                float2 r : TEXCOORD0;
                nointerpolation fixed4 col : COLOR;
            };

            static const float Reach = 2.2;         // the quad ends this many sigma out: (1 - r^2)^2 there falls to nothing and is as wide at half height as the Gaussian

            float4 Bytes(uint four) { return float4(four & 255, (four >> 8) & 255, (four >> 16) & 255, four >> 24) / 255.0; }

            v2f vert(uint id : SV_VertexID)
            {
                v2f o;
                Drawn d = _Drawn[id >> 2];
                uint corner = id & 3;
                o.r = float2(corner == 1 || corner == 2 ? 1 : -1, corner > 1 ? 1 : -1);
                float2 far = o.r * Reach;
                float3 across = cross(d.along, _WorldSpaceCameraPos - d.at);
                o.pos = UnityWorldToClipPos(d.at + d.along * far.x + across / max(length(across), 1e-12) * d.wide * far.y);
                o.col = Bytes(d.col);
                if (d.rim != 0)
                {
                    float4 screen = ComputeScreenPos(UnityWorldToClipPos(d.at));
                    o.col.rgb += Bytes(d.rim).rgb * RimBand(screen.xy / screen.w, f16tof32(uint2(d.way & 0xffff, d.way >> 16)), -mul(UNITY_MATRIX_V, float4(d.at, 1)).z);
                }
                return o;
            }

            fixed4 frag(v2f i) : SV_Target
            {
                float in2 = saturate(1.0 - dot(i.r, i.r));
                return fixed4(i.col.rgb, i.col.a * in2 * in2);
            }
            ENDCG
        }
    }
}
