// 房间一块块消失以后露出来的那片深水（World/RoomErase.cs）。RoomErase（画面处理）和 RoomVoid（天空盒）用同一个函数，
// 前一段靠画面处理抹掉方块，最后把房间整个收走换成天空盒，接得上。
#ifndef ROOM_VOID_INCLUDED
#define ROOM_VOID_INCLUDED

float _VoidFall;        // 已经往下掉了几层

inline float VoidHash(float3 p)
{
    p = frac(p * float3(0.1031, 0.1030, 0.0973));
    p += dot(p, p.yzx + 33.33);
    return frac((p.x + p.y) * p.z);
}

// d 是看出去的方向，eye 是镜头。底下有一点光，一层层碎格迎面往上飘。
float3 RoomVoid(float3 d, float3 eye)
{
    float3 c = lerp(float3(0.030, 0.065, 0.165), float3(0.012, 0.018, 0.060), smoothstep(-0.7, 0.8, d.y));
    c += float3(0.025, 0.150, 0.250) * pow(saturate(-d.y), 4.0);
    float steep = max(abs(d.y), 1e-3), passed = floor(_VoidFall), slip = _VoidFall - passed;
    for (int k = 0; k < 6; k++)
    {
        float away = k + 1.0 - slip, down = away * 1.7;
        float2 p = (eye.xz + d.xz / steep * down) / 0.62;
        float2 cell = floor(p), f = frac(p);
        float3 id = float3(cell, k + passed + (d.y > 0.0 ? 91.0 : 0.0));
        float keep = step(0.74, VoidHash(id)), size = lerp(0.05, 0.15, VoidHash(id + 7.7));
        float2 at = abs(f - 0.2 - 0.6 * float2(VoidHash(id + 3.1), VoidHash(id + 5.3)));
        float soft = max(fwidth(p.x) + fwidth(p.y), 1e-4);
        float on = keep * (1.0 - smoothstep(size - soft, size + soft, max(at.x, at.y)));
        on *= smoothstep(6.0, 3.2, away) * smoothstep(0.0, 0.7, away) * smoothstep(11.0, 4.0, length(d.xz) / steep * down) * saturate(0.35 / soft);
        c += on * lerp(float3(0.10, 0.42, 0.62), float3(0.45, 0.85, 1.00), VoidHash(id + 1.9)) * 0.75;
    }
    return c;
}
#endif
