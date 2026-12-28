// 房间像被删掉的文件一样一块块消失（World/RoomErase.cs）：按深度算出每个像素在房间的哪里，归到 0.34 米的方块里，
// 离主角 _Erase.w 米以外的方块先亮一圈边，再往里缩没了，露出后面的深水。在 CityLens 的光晕、调色之前跑。
Shader "Hidden/SystemPrompt/RoomErase"
{
    Properties { _MainTex ("画面", 2D) = "black" {} }
    SubShader
    {
        Cull Off
        ZWrite Off
        ZTest Always
        Pass
        {
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"
            #include "RoomVoid.cginc"

            sampler2D _MainTex;
            UNITY_DECLARE_DEPTH_TEXTURE(_CameraDepthTexture);
            float4 _Erase;                                  // xyz 主角在哪；w 还留着几米
            float4 _RayBL, _RayBR, _RayTL, _RayTR;          // 从镜头到远裁剪面四个角

            static const float Cell = 0.34;

            struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; };

            v2f vert(appdata_img v)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(v.vertex);
                o.uv = v.texcoord;
                return o;
            }

            half4 frag(v2f i) : SV_Target
            {
                float3 seen = tex2D(_MainTex, i.uv).rgb;
                float z = Linear01Depth(SAMPLE_DEPTH_TEXTURE(_CameraDepthTexture, i.uv));
                float3 ray = lerp(lerp(_RayBL.xyz, _RayBR.xyz, i.uv.x), lerp(_RayTL.xyz, _RayTR.xyz, i.uv.x), i.uv.y);
                float3 d = normalize(ray), p = _WorldSpaceCameraPos + ray * z;
                float3 across = ddx(p), along = ddy(p), n = cross(across, along);
                n = dot(n, n) > 1e-14 ? normalize(n) : -d;
                n = dot(n, d) > 0.0 ? -n : n;

                // 往面里挪一点再归方块，墙面正好压在方块的边上时不会一闪一闪。
                float3 q = (p - n * 0.05) / Cell + float3(0.37, 0.21, 0.63), id = floor(q), f = abs(frac(q) - 0.5);
                float3 mid = (id + 0.5 - float3(0.37, 0.21, 0.63)) * Cell;
                float away = length(mid - _Erase.xyz) + (VoidHash(id + 11.0) - 0.5) * 1.3;
                float gone = saturate((away - _Erase.w) / 0.6);

                // 只看贴着面的那两个方向，方块在墙上就是一格格的方。
                float3 flat3 = f * step(abs(n), 0.72);
                float side = max(flat3.x, max(flat3.y, flat3.z)), left = 0.5 * (1.0 - smoothstep(0.3, 1.0, gone));
                float keep = gone < 1.0 ? step(side, left) : 0.0;
                float edge = smoothstep(0.0, 0.25, gone) * smoothstep(left - 0.09, left - 0.02, side);
                seen = lerp(seen, float3(0.42, 0.92, 1.10), edge * 0.85) + float3(0.10, 0.30, 0.38) * smoothstep(0.0, 0.3, gone);
                return half4(lerp(RoomVoid(d, _WorldSpaceCameraPos), seen, keep), 1);
            }
            ENDCG
        }
    }
}
