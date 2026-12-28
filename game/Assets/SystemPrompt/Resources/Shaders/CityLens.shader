// 大世界的镜头（World/WorldSky.cs 的 CityLens）：过亮的光晕开一点，加一层很薄的柔光，曝光和调色，迎着太阳时的光束，
// 最后压住高光、抖掉色带。底色本来就是平涂好的，这里只轻轻带一下，不做大反差的胶片曲线。
Shader "Hidden/SystemPrompt/CityLens"
{
    Properties
    {
        _MainTex ("画面", 2D) = "black" {}
        _BaseTex ("大一级", 2D) = "black" {}
        _BloomTex ("光晕", 2D) = "black" {}
        _SoftTex ("柔光", 2D) = "black" {}
        _RayTex ("光束", 2D) = "black" {}
    }
    CGINCLUDE
    #include "UnityCG.cginc"

    sampler2D _MainTex, _BaseTex, _BloomTex, _SoftTex, _RayTex;
    float4 _MainTex_TexelSize;
    UNITY_DECLARE_DEPTH_TEXTURE(_CameraDepthTexture);
    float4 _Curve;      // 阈值 - 膝，膝 * 2，0.25 / 膝，阈值
    float4 _Glow;       // x 光晕多强；y 柔光多强；z 光束多强；w 暗角
    float4 _Grade;      // x 曝光；y 对比；z 饱和；w 高光从哪开始收
    float4 _Tint;       // rgb 整体色偏
    float4 _Low, _High; // rgb 暗部、亮部往哪偏；a 偏多少
    float4 _SunView;    // xy 太阳在画面的哪；z 光束多长；w 宽高比
    float4 _RayColor;

    struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; };

    v2f vert(appdata_img v)
    {
        v2f o;
        o.pos = UnityObjectToClipPos(v.vertex);
        o.uv = v.texcoord;
        return o;
    }

    half3 Box(float2 uv)
    {
        float4 d = _MainTex_TexelSize.xyxy * float4(-1, -1, 1, 1);
        return (tex2D(_MainTex, uv + d.xy).rgb + tex2D(_MainTex, uv + d.zy).rgb + tex2D(_MainTex, uv + d.xw).rgb + tex2D(_MainTex, uv + d.zw).rgb) * 0.25;
    }

    half3 Tent(float2 uv)
    {
        float4 d = _MainTex_TexelSize.xyxy * float4(1, 1, -1, 0);
        half3 s = tex2D(_MainTex, uv - d.xy).rgb + tex2D(_MainTex, uv - d.wy).rgb * 2 + tex2D(_MainTex, uv - d.zy).rgb;
        s += tex2D(_MainTex, uv + d.zw).rgb * 2 + tex2D(_MainTex, uv).rgb * 4 + tex2D(_MainTex, uv + d.xw).rgb * 2;
        s += tex2D(_MainTex, uv + d.zy).rgb + tex2D(_MainTex, uv + d.wy).rgb * 2 + tex2D(_MainTex, uv + d.xy).rgb;
        return s * (1.0 / 16);
    }

    half3 Over(half3 c)
    {
        half bright = max(c.r, max(c.g, c.b));
        half soft = clamp(bright - _Curve.x, 0, _Curve.y);
        soft = _Curve.z * soft * soft;
        return c * max(soft, bright - _Curve.w) / max(bright, 1e-4);
    }

    half4 FragOver(v2f i) : SV_Target { return half4(Over(min(Box(i.uv), 12)), 1); }
    half4 FragDown(v2f i) : SV_Target { return half4(min(Box(i.uv), 12), 1); }
    half4 FragUp(v2f i) : SV_Target { return half4(tex2D(_BaseTex, i.uv).rgb + Tent(i.uv), 1); }
    half4 FragSoft(v2f i) : SV_Target { return half4(Tent(i.uv), 1); }

    // 露着天的地方多亮：光束从这里拉出来。
    half4 FragOpen(v2f i) : SV_Target
    {
        float z = Linear01Depth(SAMPLE_DEPTH_TEXTURE(_CameraDepthTexture, i.uv));
        half3 c = tex2D(_MainTex, i.uv).rgb;
        float2 d = (i.uv - _SunView.xy) * float2(_SunView.w, 1);
        half near = saturate(1.0 - length(d) * 0.9);
        return half4(min(c, 1.5) * step(0.999, z) * near * near, 1);
    }

    half4 FragRay(v2f i) : SV_Target
    {
        float2 pace = (_SunView.xy - i.uv) * _SunView.z / 12.0;
        half3 sum = 0;
        half weight = 1, total = 0;
        float2 at = i.uv;
        for (int k = 0; k < 12; k++)
        {
            sum += tex2D(_MainTex, at).rgb * weight;
            total += weight;
            weight *= 0.92;
            at += pace;
        }
        return half4(sum / total, 1);
    }

    float Hash(float2 p)
    {
        p = frac(p * float2(123.34, 456.21));
        p += dot(p, p + 45.32);
        return frac(p.x * p.y);
    }

    half4 FragCombine(v2f i) : SV_Target
    {
        half4 src = tex2D(_MainTex, i.uv);
        half3 c = src.rgb;
        // 柔光：糊掉的画面按滤色叠上去，亮处透气，暗处几乎不动。
        half3 soft = saturate(tex2D(_SoftTex, i.uv).rgb);
        half3 lit = saturate(c);
        c += (lit + soft - lit * soft - lit) * soft * _Glow.y;
        c += tex2D(_BloomTex, i.uv).rgb * _Glow.x;
        c += tex2D(_RayTex, i.uv).rgb * _RayColor.rgb * _Glow.z;
        c *= _Grade.x * _Tint.rgb;
        half luma = dot(c, half3(0.299, 0.587, 0.114));
        c = max(lerp(luma.xxx, c, _Grade.z), 0);
        c = lerp(c, c * c * (3.0 - 2.0 * c), _Grade.y * step(c, 1.0));
        c = lerp(c, _Low.rgb, _Low.a * (1.0 - smoothstep(0.0, 0.45, luma)));
        c *= lerp(1.0, _High.rgb, _High.a * smoothstep(0.45, 1.0, luma));
        float2 d = (i.uv - 0.5) * float2(_ScreenParams.x / _ScreenParams.y, 1);
        c *= 1.0 - _Glow.w * smoothstep(0.55, 1.15, length(d));
        // 高光收着走，亮色不变白、不剪平。
        half m = max(c.r, max(c.g, c.b)), k = _Grade.w;
        half held = m <= k ? m : k + (1.0 - k) * (1.0 - exp(-(m - k) / (1.0 - k)));
        half3 hue = c * (held / max(m, 1e-4));
        half white = saturate((m - 1.0) * 0.45);
        c = lerp(hue, held.xxx, white * 0.6);
        float2 p = i.uv * _ScreenParams.xy;
        c += (Hash(p) + Hash(p + 17.31) - 1.0) / 255.0;
        return half4(c, src.a);
    }
    ENDCG

    SubShader
    {
        ZTest Always Cull Off ZWrite Off
        Pass { CGPROGRAM
            #pragma vertex vert
            #pragma fragment FragOver
            ENDCG }
        Pass { CGPROGRAM
            #pragma vertex vert
            #pragma fragment FragDown
            ENDCG }
        Pass { CGPROGRAM
            #pragma vertex vert
            #pragma fragment FragUp
            ENDCG }
        Pass { CGPROGRAM
            #pragma vertex vert
            #pragma fragment FragSoft
            ENDCG }
        Pass { CGPROGRAM
            #pragma vertex vert
            #pragma fragment FragOpen
            ENDCG }
        Pass { CGPROGRAM
            #pragma vertex vert
            #pragma fragment FragRay
            ENDCG }
        Pass { CGPROGRAM
            #pragma vertex vert
            #pragma fragment FragCombine
            ENDCG }
    }
}
