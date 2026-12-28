// 道具详情里那张会转的大图（UI/World/ItemPicture.cs 的 ItemStage）：轮廓外面勾一圈墨线，和格子里的图标一样。
Shader "Hidden/SystemPrompt/ItemInk"
{
    Properties
    {
        _MainTex ("", 2D) = "black" {}
        _Ink ("墨", Color) = (0.204, 0.188, 0.306, 1)
        _Width ("线宽，像素", Float) = 6
    }
    SubShader
    {
        Pass
        {
            Cull Off ZWrite Off ZTest Always
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex vert_img
            #pragma fragment frag
            #include "UnityCG.cginc"

            sampler2D _MainTex;
            float4 _MainTex_TexelSize, _Ink;
            float _Width;

            float4 frag(v2f_img i) : SV_Target
            {
                float4 c = tex2Dlod(_MainTex, float4(i.uv, 0, 0));
                float ring = c.a;
                [loop] for (int k = 0; k < 24; k++)
                {
                    float s, t;
                    sincos((k + (k < 12 ? 0.0 : 0.5)) * 0.5235988, s, t);
                    float2 at = i.uv + float2(t, s) * (k < 12 ? _Width : _Width * 0.55) * _MainTex_TexelSize.xy;
                    ring = max(ring, tex2Dlod(_MainTex, float4(at, 0, 0)).a);
                }
                // 边上的像素已经乘过盖住了多少，剩下的那份填墨。
                return float4(c.rgb + _Ink.rgb * (1.0 - c.a), ring);
            }
            ENDCG
        }
    }
}
