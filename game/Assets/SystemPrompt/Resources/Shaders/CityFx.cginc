// 花瓣、雨、萤光、热气共用：跟着玩家平铺的方块、玩家周围地面的高低、花瓣的形状。
#ifndef CITY_FX_INCLUDED
#define CITY_FX_INCLUDED

sampler2D_float _CityGround;   // 玩家周围的地面多高，平铺着更新（WorldFx.Survey）；-1000 是没有地
float4 _CityGroundAt;          // x 1 / 边长（米）

// p 在边长 box 的方格里；挪整数格，挪到离 focus 最近的那个。
inline float2 CityWrap(float2 p, float2 focus, float box)
{
    return p + floor((focus - p) / box + 0.5) * box;
}

inline float CityGroundAt(float2 at)
{
    return tex2Dlod(_CityGround, float4(at * _CityGroundAt.x, 0, 0)).r;
}

// 一片花瓣：根部尖、前端宽，中间一个缺口。里面是负的。
inline float CityPetalShape(float2 p)
{
    p.x = p.x * 0.92;
    float wide = lerp(0.30, 0.62, smoothstep(-0.9, 0.35, p.x));
    float body = length(float2(p.x * 1.02, p.y / wide * 0.95)) - 0.94;
    float notch = 0.16 - abs(p.y) * 1.1 - (0.92 - p.x) * 0.9;
    return max(body, notch);
}

#endif
