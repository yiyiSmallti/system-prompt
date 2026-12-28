// 掉进潜空间那一段的天空盒：房间收走以后，主角四周只有这片深水（World/RoomErase.cs）。
Shader "Hidden/SystemPrompt/RoomVoid"
{
    SubShader
    {
        Tags { "Queue"="Background" "RenderType"="Background" "PreviewType"="Skybox" }
        Cull Off
        ZWrite Off
        Pass
        {
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"
            #include "RoomVoid.cginc"

            struct v2f { float4 pos : SV_POSITION; float3 way : TEXCOORD0; };

            v2f vert(float4 vertex : POSITION)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(vertex);
                o.way = vertex.xyz;
                return o;
            }

            fixed4 frag(v2f i) : SV_Target { return fixed4(RoomVoid(normalize(i.way), _WorldSpaceCameraPos), 1); }
            ENDCG
        }
    }
}
