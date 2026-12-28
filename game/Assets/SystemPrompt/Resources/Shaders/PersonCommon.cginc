// What the modelled figure (Person.shader) and the hairs and stitches that grow on it (PersonStrands.shader) share: a
// material's colours, where the figures' light stands, the two tones, the shadow a figure throws on itself, the line
// of light along its outline.
#ifndef PERSON_COMMON_INCLUDED
#define PERSON_COMMON_INCLUDED

#include "CityCommon.cginc"

fixed4 _Base, _Shade, _Under;
float _Edge, _Soft, _InShade, _Fade;
float4 _HeadPos, _HeadFwd, _HeadUp;
float4 _CameraDepthTexture_TexelSize;
float _PersonDepth;          // 1 while the camera keeps a depth texture
float4 _PersonKey;           // the figures' key light this frame (World/FigureShadow.cs); w 0: work it out here

// Where the figures' key light stands: the sun held off the zenith (a face lit from straight above is a mask of
// shadows) and drawn a little toward the lens, so whichever way the walk turns there is a lit side to see.
float3 KeyLight()
{
    if (_PersonKey.w > 0.5) return _PersonKey.xyz;
    float3 sun = _CityLight.xyz;
    sun.y = clamp(sun.y, 0.18, 0.62);
    return normalize(normalize(sun) + UNITY_MATRIX_V[2].xyz * 0.32 + UNITY_MATRIX_V[0].xyz * 0.06);
}

float EyeDepth(float2 uv) { return LinearEyeDepth(SAMPLE_DEPTH_TEXTURE_LOD(_CameraDepthTexture, float4(uv, 0, 0))); }

// Under an open sky the lit side takes the sun's colour and the shade the sky's. Standing in shade both take the sky's
// and the step between them shrinks; with no direct light at all (overcast, the blue hour) it shrinks too: still a
// drawing, no longer sunlit.
float3 PersonSky(float3 n) { return _CityShade.rgb * lerp(_CityBounce.rgb, _CityFill.rgb, saturate(n.y * 0.5 + 0.55)); }
float3 PersonBright(float3 sky) { return lerp(_CityLit.rgb, sky, _InShade); }

// A drawn shade is purer, not just darker.
float3 PersonTint(float3 albedo, float pure)
{
    float3 tint = albedo * _Shade.rgb;
    float grey = dot(tint, float3(0.3, 0.59, 0.11));
    return max(0, lerp(grey.xxx, tint, pure));
}

float3 PersonTones(float3 albedo, float3 tint, float3 sky, float3 bright, float lit)
{
    float3 dark = tint * sky * lerp(1.0, 0.94, _InShade);
    float3 light = lerp(albedo, lerp(tint, albedo, 0.62), _InShade) * bright;
    return lerp(dark, light, lerp(lerp(0.28, 0.74, lit), lit, _CityLight.w));
}

// What the figure's own parts throw on it (the fringe on the brow, the chin on the neck, a hem on the legs), from
// the two maps World/FigureShadow.cs draws of it: one of the whole body, one close round the head for the face.
#ifdef SHADER_STAGE_COMPUTE
Texture2D _SelfMap;
SamplerComparisonState s_linear_clamp_compare_sampler;
#define SELF_AT(p) _SelfMap.SampleCmpLevelZero(s_linear_clamp_compare_sampler, (p).xy, (p).z)
#else
UNITY_DECLARE_SHADOWMAP(_SelfMap);
#define SELF_AT(p) UNITY_SAMPLE_SHADOW(_SelfMap, p)
#endif
float4 _SelfMap_TexelSize;
float4x4 _SelfBody, _SelfHead;
float _SelfOn;

float SelfSeen(float3 p)
{
    float2 t = _SelfMap_TexelSize.xy * 1.15;
    float s = 0;
    [unroll] for (int y = -1; y <= 1; y++)
        [unroll] for (int x = -1; x <= 1; x++)
            s += SELF_AT(float3(p.xy + float2(x, y) * t, p.z)) * (2 - abs(x)) * (2 - abs(y));
    return s / 16.0;
}

// A band of even width along the outline where what lies behind is well behind: how wide it is this far from the lens
// (in pixels of a screen 900 high), how much of a point is in it when the outline is that way, and the light it adds.
float RimWide(float eye, float px) { return px * clamp(2.2 / eye, 0.35, 1.6); }

float RimBand(float2 uv, float2 way, float eye)
{
    way *= _CameraDepthTexture_TexelSize.xy * (_ScreenParams.y / 900.0);
    float3 behind = float3(EyeDepth(uv + way * 0.7), EyeDepth(uv + way), EyeDepth(uv + way * 1.3)) - eye;
    return dot(saturate((behind - 0.25) * 4.0), 1.0 / 3.0);
}

float3 RimColor(float3 n, float3 albedo, float3 bright)
{
    float toward = saturate(dot(n, normalize(_CityLight.xyz * float3(1, 0.5, 1))) * 0.9 + 0.25);
    return toward * bright * (0.10 + albedo * 0.42) * lerp(0.35, 1.0, _CityLight.w * (1.0 - 0.6 * _InShade));
}

float3 PersonRim(float4 screen, float3 world, float3 n, float3 albedo, float3 bright, float px)
{
    float2 nv = mul((float3x3)UNITY_MATRIX_V, n).xy;
    float eye = -mul(UNITY_MATRIX_V, float4(world, 1)).z;
    return RimBand(screen.xy / screen.w, nv / max(length(nv), 1e-3) * RimWide(eye, px), eye) * RimColor(n, albedo, bright);
}

// What every one of their pixels goes through last: the air, and over it the paper the 集成 turns the party to
// (SeaCommon.cginc SeaInk, role 1). Outside that moment of a battle _SeaInk is 0 and this is CityAir.
float _SeaInk;

float3 PersonAir(float3 col, float3 world)
{
    col = CityAir(col, world);
    [branch] if (_SeaInk > 0) col = lerp(col, float3(0.93, 0.93, 0.9), _SeaInk);
    return col;
}

#endif
