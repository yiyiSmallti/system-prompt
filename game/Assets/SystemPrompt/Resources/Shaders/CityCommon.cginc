// 大世界着色器共用的部分。全局量由 World/WorldSky.cs、WorldLamps.cs、WorldFx.cs 每帧写；室内和迷宫也是这一套，数值不同。
// 光只有一盏平行光（太阳，夜里换成月亮），亮面、背光面两段平涂：亮面是贴图乘 _Color，背光面是贴图乘 _ShadeColor
// （材质表给的冷紫色，不是把亮面压暗），时间、天气只改这两边各乘多少。
#ifndef CITY_COMMON_INCLUDED
#define CITY_COMMON_INCLUDED

#include "UnityCG.cginc"

float4 _CityLight;      // xyz 指向平行光；w 它有多分明，0 是没有直射光（蓝调时刻、阴天大半）
float4 _CityLit;        // rgb 亮面乘的颜色
float4 _CityShade;      // rgb 背光面乘的颜色；a 日出日落没有直射光的那阵，朝着天边亮处的墙比背着的亮多少
float4 _CityFill;       // rgb 背光面朝上的部分再乘的天光色
float4 _CityBounce;     // rgb 背光面朝下、朝旁的部分再乘的地面反弹色
float _CityInside;      // 室内四面都在反光：背光面被照回本色多少（天花板最多），城里是 0
float4 _CityAo;         // rgb 顶点色 R 为 0 时乘到的颜色，角落压向它而不是压向黑

float4 _CitySunAt;      // xyz 真的太阳在哪（落山以后也算），天色、晚霞认它；w 太阳露出来多少
float4 _CityMoonAt;     // xyz 月亮在哪；w 露出来多少
float4 _CityTop, _CityMid;           // 天顶、半空
float4 _CityHorizon, _CityAnti;      // 朝太阳那边的地平线、背着太阳那边的
float4 _CityHalo;       // rgb 太阳周围的光晕；a 收得多紧

float4 _CityFog;        // x 每米多浓；y 从几米外开始；z 最多盖住多少；w 贴地的薄雾
float4 _CityClock;      // x 秒，风、水、闪烁都用它；y 夜 0–1；z 亮着灯的窗户占多少；w 全城的电 0–1（凌晨三点停）
float4 _CityWind;       // xy 吹向哪（世界 xz）；z 多大
float4 _CityWet;        // x 地面湿多少；y 雨多大
float4 _CityFocus;      // xyz 玩家胸口，挡在镜头和它之间的叶子让开；w 0 不让
float _CitySamples;     // 每个像素几个采样点（MSAA），叶子让开时按它淡

sampler2D _CityMap;     // 俯视的城：rgb 每盏灯落在地上的光（近处换成下面那十二盏），a 樱花瓣落得多密
float4 _CityMapAt;      // xy 左下角的世界 xz；zw 1 / 边长。全 0 是没有这张图
float _CityMapGlow;     // 图里的灯光此刻乘多少（天黑、停电）

float4 _CityWindow;         // 室内的窗：xz 朝窗外的方向，y 那面墙的坐标（x 或 z），w 1 有窗
sampler2D _CityWindowMap;   // 那面墙上哪里是玻璃，带 mip
float4 _CityWindowAt;       // 图左下角在墙上的哪（沿墙、高度），1 / 宽，1 / 高
float4 _CityWindowBeam;     // 照进来的太阳从哪来
float4 _CityWindowColor;    // 它多亮，加在原来的光上
float4 _CityOutside;        // 窗外的背景板和地面此刻乘的颜色

float4 _CityLampAt[12];     // xyz 位置，w 照多远
float4 _CityLampColor[12];  // rgb
float4 _CityLamps;          // x 几盏；yz 从离玩家多远起换成 _CityMap（全归十二盏、全归图）；w 0 城里，1 室内，2 迷宫（后两样白天也开着）

sampler2D _CityLast;        // 上一帧的画面（没调过色），带 mip，湿地照出来的东西从这里取
float4 _CityLastOn;         // x 有没有这张图

// ---------------------------------------------------------------- 散列和噪声

inline float CityHash(float2 p)
{
    float3 q = frac(float3(p.xyx) * 0.1031);
    q += dot(q, q.yzx + 33.33);
    return frac((q.x + q.y) * q.z);
}

inline float2 CityHash2(float2 p)
{
    float3 q = frac(float3(p.xyx) * float3(0.1031, 0.1030, 0.0973));
    q += dot(q, q.yzx + 33.33);
    return frac((q.xx + q.yz) * q.zy);
}

float CityNoise(float2 p)
{
    float2 i = floor(p), f = frac(p);
    f = f * f * (3.0 - 2.0 * f);
    return lerp(lerp(CityHash(i), CityHash(i + float2(1, 0)), f.x), lerp(CityHash(i + float2(0, 1)), CityHash(i + float2(1, 1)), f.x), f.y);
}

// 顶点色 B 是 b 的那盏灯、那块招牌此刻有没有电。停电从 1 掉到 0 的几秒里各处先后灭；1 一定全亮，0 一定全灭（很多灯的 B 就是 0）。
inline float CityPower(float b) { return step(frac(b * 3.7) * 0.998 + 0.001, _CityClock.w); }

// 不变的 4 x 4 抖动，按像素取舍；随时间变会闪。
inline float CityBayer(float2 pixel)
{
    static const float m[16] = { 0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5 };
    int2 p = int2(fmod(pixel, 4.0));
    return (m[p.y * 4 + p.x] + 0.5) / 16.0;
}

// ---------------------------------------------------------------- 天和雾

// 地平线上那一圈的颜色：朝太阳的一边和背着的一边不同，日出日落时差得最多。
inline float3 CityHorizonAt(float3 dir)
{
    float2 f = dir.xz / max(length(dir.xz), 1e-3), s = _CitySunAt.xz / max(length(_CitySunAt.xz), 1e-3);
    float side = saturate(dot(f, s) * 0.5 + 0.5);
    return lerp(_CityAnti.rgb, _CityHorizon.rgb, side * side * (3.0 - 2.0 * side));
}

// 没有云的天。天空、水面、窗玻璃、雾都从这里取色，所以远处的楼化进去的正是它背后的天。
float3 CitySky(float3 dir)
{
    float up = saturate(dir.y);
    float3 col = lerp(CityHorizonAt(dir), _CityMid.rgb, smoothstep(0.0, 0.3, up));
    col = lerp(col, _CityTop.rgb, smoothstep(0.14, 0.85, up));
    float g = saturate(dot(dir, _CitySunAt.xyz));
    return col + _CityHalo.rgb * (pow(g, 4.0) * 0.22 + pow(g, _CityHalo.a) * 0.5) * (1.0 - 0.5 * up);
}

// 从这一点到镜头隔着多少空气，0 近 – 1 全是雾。
inline float CityHaze(float3 world)
{
    float d = distance(world, _WorldSpaceCameraPos);
    float thick = 1.0 + _CityFog.w * exp(-max(world.y, 0.0) * 0.16);
    return (1.0 - exp(-pow(max(d - _CityFog.y, 0.0) * _CityFog.x * thick, 1.25))) * _CityFog.z;
}

// 远处变淡变蓝：先染上半空的蓝，再化进地平线。
float3 CityAir(float3 col, float3 world)
{
    float k = CityHaze(world);
    float3 dir = normalize(world - _WorldSpaceCameraPos);
    float3 low = CityHorizonAt(dir);
    float g = saturate(dot(dir, _CitySunAt.xyz));
    low += _CityHalo.rgb * pow(g, 4.0) * 0.22;
    return lerp(col, lerp(lerp(low, _CityMid.rgb, 0.62), low, k * k), k);
}

// 自己发光的东西隔着空气看，比它照亮的东西透得远。
inline float3 CityAirGlow(float3 glow, float3 world)
{
    return glow * (1.0 - CityHaze(world) * 0.65);
}

// ---------------------------------------------------------------- 风

// 顶点色 G 是摆动量，1 是枝头、布角。整棵一起慢慢晃，叶子自己再抖一点；影子那遍也走这里，两边对得上。
float3 CitySway(float3 world, float amount)
{
    if (amount <= 0.002) return world;
    float t = _CityClock.x;
    float along = dot(world.xz, _CityWind.xy);
    float gust = 0.5 + 0.5 * sin(t * 0.8 - along * 0.16 + 1.7 * sin(t * 0.23 + world.x * 0.03));
    float slow = sin(t * 1.55 - along * 0.35 + world.y * 0.25);
    float k = amount * _CityWind.z;
    world.xz += _CityWind.xy * (gust * 0.16 + slow * 0.06) * k;
    float3 leaf = sin(t * float3(5.1, 6.3, 5.7) + dot(world, float3(2.7, 3.9, 3.1)) * float3(1.0, 1.3, 0.8));
    return world + leaf * float3(0.018, 0.022, 0.018) * k * (0.4 + gust);
}

// ---------------------------------------------------------------- 影子

#if defined(SHADOWS_SCREEN)
sampler2D _ShadowMapTexture;
#endif
UNITY_DECLARE_DEPTH_TEXTURE(_CameraDepthTexture);

// Unity 的级联阴影先按相机深度收进一张屏幕大小的图。那张图一个像素只有一个深度，开着 MSAA 时物体边上的像素会取到
// 背后那一面的影子，暗处的轮廓镶一圈亮边；所以深度对不上时在四邻里挑最接近自己的那个像素。
float CityShadow(float4 screen, float3 world)
{
#if defined(SHADOWS_SCREEN)
    float2 uv = screen.xy / screen.w, px = _ScreenParams.zw - 1.0;
    float own = screen.w;
    float gap = abs(LinearEyeDepth(SAMPLE_DEPTH_TEXTURE_LOD(_CameraDepthTexture, float4(uv, 0, 0))) - own);
    [branch] if (gap > 0.02 + own * 0.004)
    {
        float2 best = uv;
        for (int k = 0; k < 8; k++)
        {
            static const float2 step8[8] = { float2(1, 0), float2(-1, 0), float2(0, 1), float2(0, -1), float2(1, 1), float2(-1, 1), float2(1, -1), float2(-1, -1) };
            float2 at = uv + step8[k] * px;
            float g = abs(LinearEyeDepth(SAMPLE_DEPTH_TEXTURE_LOD(_CameraDepthTexture, float4(at, 0, 0))) - own);
            if (g < gap) { gap = g; best = at; }
        }
        uv = best;
    }
    float s = tex2Dlod(_ShadowMapTexture, float4(uv, 0, 0)).r;
    // 过滤出来的半影收窄一些：边干净，又不是一格一格的。
    s = smoothstep(0.18, 0.82, s);
    float fade = saturate(distance(world, unity_ShadowFadeCenterAndType.xyz) * _LightShadowData.z + _LightShadowData.w);
    return lerp(s, 1.0, fade);
#else
    return 1.0;
#endif
}

// ---------------------------------------------------------------- 灯

// 俯视图里这一点的灯光；没有图是 0。
inline float4 CityMapAt(float3 world)
{
    if (_CityMapAt.z <= 0) return 0;
    float2 uv = (world.xz - _CityMapAt.xy) * _CityMapAt.zw;
    float2 edge = min(uv, 1.0 - uv);
    return tex2Dlod(_CityMap, float4(uv, 0, 0)) * step(0, min(edge.x, edge.y));
}

// 夜里的灯照在朝 n 的面上：玩家近处是最近的十二盏，一盏一盏算；远处用俯视图里算好的一片。
float3 CityLampsAt(float3 world, float3 n)
{
    float3 near = 0;
    [loop] for (int k = 0; k < (int)_CityLamps.x; k++)
    {
        float3 to = _CityLampAt[k].xyz - world, c = _CityLampColor[k].rgb;
        float d2 = dot(to, to), r = _CityLampAt[k].w;
        float a = saturate(1.0 - d2 / (r * r));
        // 一摊光中间亮，边上颜色更浓，不是越往外越灰。
        near += c * lerp(saturate(c), 1.0, saturate(a * 1.4)) * a * a * a * saturate(dot(n, to) * rsqrt(max(d2, 1e-4)) * 0.8 + 0.2);
    }
    float away = distance(world, _CityFocus.xyz);
    float far = smoothstep(_CityLamps.y, _CityLamps.z, away);
    // 墙上只到灯那么高；往外探一点取，墙根下的灯才照得到墙。
    float3 pool = far > 0 ? CityMapAt(world + float3(n.x, 0, n.z) * 1.2).rgb * _CityMapGlow * lerp(0.55, 1.0, saturate(n.y)) * saturate(1.0 - (world.y - 3.0) / 6.0) : 0;
    // 几盏挨着时叠得慢一点，地上是一摊摊暖光，不是一片白。
    float3 sum = lerp(near, pool, far);
    return sum / (1.0 + 0.35 * dot(sum, 0.333));
}

// 灯光该往「已经打过底光的颜色」上加多少（乘上贴图色）。颜色都在 Gamma 空间，蓝的月光和暖的灯光直接相加会发白，
// 所以按平方和开方叠，灯底下月光还让开一些：暖光底下蓝的那一路会是负的，加完要压到 0 以上。
float3 CityLampsOver(float3 sum)
{
    float3 under = lerp(_CityShade.rgb, _CityLit.rgb, 0.3);
    float give = _CityLamps.w > 0.5 && _CityLamps.w < 1.5 ? 0.0 : 0.7;      // 室内的底光本来就是灯光，不用让
    return sqrt(under * under * (1.0 - give * saturate(dot(sum, 0.4))) + sum * sum) - under;
}

float3 CityLampLight(float3 world, float3 n) { return CityLampsOver(CityLampsAt(world, n)); }

// 这一点在窗外多远（室内才有意义），屋里是负的。
inline float CityBeyond(float3 world) { return dot(world.xz - _CityWindow.y, _CityWindow.xz); }

// 太阳从窗洞斜照进屋的那几块：从这一点沿光线倒推回窗那面墙，落在玻璃上就晒得到，窗棂的影子也在里面。不管家具遮挡。
float3 CityWindowLight(float3 world, float3 n)
{
    float3 s = _CityWindowBeam.xyz;
    bool alongX = abs(_CityWindow.x) > 0.5;
    float t = (_CityWindow.y - (alongX ? world.x : world.z)) / (alongX ? s.x : s.z);
    if (t < 0.02) return 0;
    float3 q = world + s * t;
    float2 uv = (float2(alongX ? q.z : q.x, q.y) - _CityWindowAt.xy) * _CityWindowAt.zw;
    if (any(uv < 0.0) || any(uv > 1.0)) return 0;
    // 离窗越远边越虚。
    float soft = 0.012 + 0.009 * t, level = log2(max(soft * _CityWindowAt.z * 512.0, 1.0));
    float2 d = soft * _CityWindowAt.zw * 0.5;
    float sum = 0.25 * (tex2Dlod(_CityWindowMap, float4(uv + d, 0, level)).r + tex2Dlod(_CityWindowMap, float4(uv - d, 0, level)).r
        + tex2Dlod(_CityWindowMap, float4(uv + float2(d.x, -d.y), 0, level)).r + tex2Dlod(_CityWindowMap, float4(uv + float2(-d.x, d.y), 0, level)).r);
    return _CityWindowColor.rgb * smoothstep(0.2, 0.8, sum) * smoothstep(0.0, 0.25, dot(n, s));
}

// 灯在水面、湿地上拉长的倒影：反射方向在水平上对着灯就亮，上下拖得很长。
float3 CityLampStreaks(float3 world, float3 r, float narrow)
{
    float3 sum = 0;
    float2 rh = r.xz / max(length(r.xz), 1e-3);
    [loop] for (int k = 0; k < (int)_CityLamps.x; k++)
    {
        float3 to = _CityLampAt[k].xyz - world;
        float flat = max(length(to.xz), 1e-3);
        float side = (rh.x * to.z - rh.y * to.x) / flat, ahead = saturate(dot(rh, to.xz) / flat);
        float rise = r.y / max(length(r.xz), 1e-3) - to.y / flat;
        float a = exp(-side * side * narrow) * exp(-rise * rise * 5.0) * ahead;
        sum += _CityLampColor[k].rgb * a * saturate(1.0 - flat / (_CityLampAt[k].w * 5.0));
    }
    return sum;
}

// ---------------------------------------------------------------- 倒影

inline float CityEye(float2 uv) { return LinearEyeDepth(SAMPLE_DEPTH_TEXTURE_LOD(_CameraDepthTexture, float4(uv, 0, 0))); }

inline float3 CityOnScreen(float3 world)
{
    float4 clip = mul(UNITY_MATRIX_VP, float4(world, 1)), s = ComputeScreenPos(clip);
    return float3(s.xy / max(s.w, 1e-4), clip.w);
}

// 从 from 沿反射方向 r 在相机深度图里走，碰到东西就把它在画面里的位置写进 at，返回多可信（0 没碰到：用天色）。
// 步子越走越大，碰到以后对半找回准确的地方。
float CityMirror(float3 from, float3 r, int steps, out float2 at)
{
    at = 0;
    float pace = 0.22 + 0.03 * distance(from, _WorldSpaceCameraPos), reach = pace, last = 0;
    [loop] for (int k = 0; k < steps; k++)
    {
        float3 p = CityOnScreen(from + r * reach);
        if (p.z <= 0.05 || any(p.xy < 0.0) || any(p.xy > 1.0)) return 0;
        float gap = p.z - CityEye(p.xy);
        if (gap > 0.0 && gap < pace * 1.6 + 0.5)
        {
            float lo = last, hi = reach;
            for (int j = 0; j < 5; j++)
            {
                float mid = (lo + hi) * 0.5;
                float3 m = CityOnScreen(from + r * mid);
                if (m.z - CityEye(m.xy) > 0.0) hi = mid; else lo = mid;
            }
            at = CityOnScreen(from + r * hi).xy;
            float2 edge = min(at, 1.0 - at);
            return smoothstep(0.0, 0.08, min(edge.x, edge.y));
        }
        last = reach;
        pace *= 1.22;
        reach += pace;
    }
    return 0;
}

// ---------------------------------------------------------------- 平涂

// 这一面受多少直射光：明暗交界收成一条窄边，再和影子取小的。wide 是交界多宽。
inline float CityLitAt(float ndl, float shadow, float wide)
{
    float edge = max(wide, fwidth(ndl) * 0.7);
    return min(smoothstep(-edge * 0.2, edge * 1.8, ndl), shadow);
}

// 两段平涂合起来。albedo、dark 是贴图各乘亮面色、背光色；ao 是顶点色 R。
float3 CityToon(float3 albedo, float3 dark, float3 n, float ndl, float lit, float ao)
{
    // 同在亮处，斜着受光的面略暗，体块才分得开。
    float3 bright = albedo * _CityLit.rgb * lerp(0.9, 1.0, saturate(ndl * 1.4));
    float up = n.y * 0.5 + 0.5;
    // 材质表给的背光色有的偏得很紫，往「本色压暗」收一点，满街都在影子里时才不会一片紫。
    dark = lerp(dark, albedo * float3(0.69, 0.735, 0.81), 0.42);
    float3 dim = lerp(dark, albedo * 0.94, _CityInside * lerp(0.78, 1.0, saturate(-n.y))) * _CityShade.rgb * lerp(_CityBounce.rgb, _CityFill.rgb, up);
    // 没有直射光时（蓝调时刻、阴天）两段并成一片，只剩朝上朝下的天光；太阳刚落的那阵，朝着晚霞的墙还暖着，背着的先蓝下来。
    float dusk = dot(n.xz, _CitySunAt.xz / max(length(_CitySunAt.xz), 1e-3)) * _CityShade.a;
    float even = lerp(saturate(0.35 + 0.3 * up + dusk), lit, _CityLight.w);
    float3 col = lerp(dim, bright, even);
    // 影子边上一圈颜色更暖更浓，画画时压在交界上的那一笔。
    col *= 1.0 + float3(0.09, 0.0, -0.05) * (lit * (1.0 - lit) * 4.0 * _CityLight.w);
    return col * lerp(lerp(_CityAo.rgb, 1.0, ao), 1.0, even * 0.35);
}

// 挡在镜头前和玩家身前的叶子让开多少，1 全留。
float CityKeep(float3 world)
{
    if (_CityFocus.w <= 0) return 1.0;
    float near = saturate((distance(world, _WorldSpaceCameraPos) - 0.7) / 1.2);
    float3 a = _WorldSpaceCameraPos, ab = _CityFocus.xyz - a;
    float t = saturate(dot(world - a, ab) / max(dot(ab, ab), 1e-4));
    float off = length(world - (a + ab * t));
    float between = smoothstep(0.02, 0.08, t) * (1.0 - smoothstep(0.82, 0.95, t));
    return min(near, lerp(1.0, smoothstep(0.35, 1.1, off) * 0.85 + 0.15, between * _CityFocus.w));
}

// 让到 keep 的叶子这个像素盖住几成：采样点一个个地撤，两档之间才抖，看不出网点。交给 AlphaToMask。
inline float CityFaded(float keep, float2 pixel)
{
    float one = 1.0 / max(_CitySamples, 1.0);
    return saturate(keep * (1.0 + one) - one + CityBayer(pixel) * one);
}

#endif
