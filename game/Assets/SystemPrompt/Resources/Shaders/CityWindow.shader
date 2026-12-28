// 找窗洞用的（WorldSky.FindWindows）：站在屋外正对着一面墙把整间屋子画一遍，最先看见的是玻璃就写 1。r 是不是玻璃，gb 它离屋子最外沿多远。
Shader "SystemPrompt/CityWindow"
{
    Properties
    {
        _Glass ("是玻璃", Float) = 0
    }
    SubShader
    {
        Pass
        {
            Cull Off
            ZWrite On
            ZTest LEqual
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"

            float4 _CityRoomSide;   // xz 这面墙朝哪边
            float4 _CityRoomFrom;   // x 沿墙的起点，y 地面，z 最外沿（沿 side 量）
            float4 _CityRoomSize;   // 沿墙多宽、多高、多深
            float _Glass;

            struct v2f { float4 pos : SV_POSITION; float deep : TEXCOORD0; };

            v2f vert(float4 vertex : POSITION)
            {
                v2f o;
                float3 world = mul(unity_ObjectToWorld, vertex).xyz;
                float along = abs(_CityRoomSide.x) > 0.5 ? world.z : world.x;
                o.deep = (_CityRoomFrom.z - dot(world.xz, _CityRoomSide.xz)) / _CityRoomSize.z;
                float2 at = (float2(along, world.y) - _CityRoomFrom.xy) / _CityRoomSize.xy * 2.0 - 1.0;
                #if UNITY_UV_STARTS_AT_TOP
                    at.y = -at.y;
                #endif
                #if defined(UNITY_REVERSED_Z)
                    o.pos = float4(at, 1.0 - o.deep, 1);
                #else
                    o.pos = float4(at, o.deep * 2.0 - 1.0, 1);
                #endif
                return o;
            }

            fixed4 frag(v2f i) : SV_Target
            {
                return fixed4(_Glass, EncodeFloatRG(clamp(i.deep, 0.0, 0.999)), 1);
            }
            ENDCG
        }
    }
}
