// 小地图和全屏地图的底图（UI/World/MapArt.cs）：从正上方把场所的网格画一遍，颜色一张、种类和高度一张（第 0 遍），
// 再照种类收成平涂的图：墨线勾出高低差，高的东西往一边投一块硬影子（第 1 遍），看着像一叠剪纸。
Shader "Hidden/SystemPrompt/MapBake"
{
    Properties
    {
        _MainTex ("", 2D) = "white" {}
        _Color ("", Color) = (1,1,1,1)
        _Class ("", Float) = 5
        _Holes ("", Float) = 0
    }
    SubShader
    {
        Pass
        {
            Cull Off ZWrite On ZTest LEqual
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"

            sampler2D _MainTex;
            float4 _MainTex_ST, _Color;
            float _Class, _Holes, _MapCut;

            struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; float3 world : TEXCOORD1; float up : TEXCOORD2; };
            struct target { float4 color : SV_Target0; float4 info : SV_Target1; };

            v2f vert(appdata_full v)
            {
                v2f o;
                o.world = mul(unity_ObjectToWorld, v.vertex).xyz;
                o.pos = UnityWorldToClipPos(o.world);
                o.uv = TRANSFORM_TEX(v.texcoord, _MainTex);
                o.up = UnityObjectToWorldNormal(v.normal).y;
                return o;
            }

            target frag(v2f i)
            {
                // 房间和迷宫在这个高度剖开，天花板和上面的墙不画。
                clip(_MapCut - i.world.y);
                float4 t = tex2D(_MainTex, i.uv);
                clip(lerp(1.0, t.a - 0.4, _Holes));
                target o;
                o.color = float4(t.rgb * _Color.rgb, 1);
                // 剖开的墙从上面看见的是里侧，整块当成墙。
                o.info = float4(i.up < -0.2 ? 9 : _Class, i.world.y, saturate(i.up), 1);
                return o;
            }
            ENDCG
        }

        Pass
        {
            Cull Off ZWrite Off ZTest Always
            CGPROGRAM
            #pragma target 3.5
            #pragma vertex vert_img
            #pragma fragment frag
            #include "UnityCG.cginc"

            sampler2D _MainTex, _MapInfo;
            float4 _MainTex_TexelSize;
            float4 _MapTone[12];    // 每一种的底色；a 留多少自己的颜色
            float4 _MapInk;         // 线；a 多浓
            float4 _MapShadow;      // 影子乘的颜色
            float4 _MapBare;        // 没有东西的地方
            float _MapStep;         // 一个像素几米
            float4 _MapRelief;      // 影子一步几米、挡得住要高出多少；高低差多少开始有线、多少是实线

            float4 Info(float2 uv) { return tex2Dlod(_MapInfo, float4(uv, 0, 0)); }

            float4 frag(v2f_img i) : SV_Target
            {
                float2 px = _MainTex_TexelSize.xy;
                float4 info = Info(i.uv);
                if (info.a < 0.5) return float4(_MapBare.rgb, 1);
                int kind = (int)(info.r + 0.5);
                float h = info.g;
                float3 own = tex2Dlod(_MainTex, float4(i.uv, 0, 0)).rgb;
                float4 tone = _MapTone[kind];
                float light = dot(own, float3(0.3, 0.59, 0.11));
                float3 col = lerp(tone.rgb * lerp(0.90, 1.06, light), own, tone.a);

                // 坡屋顶、台阶：朝左上的面亮一点。
                float2 slope = float2(Info(i.uv + float2(px.x, 0)).g - Info(i.uv - float2(px.x, 0)).g,
                                      Info(i.uv + float2(0, px.y)).g - Info(i.uv - float2(0, px.y)).g) / (2.0 * _MapStep);
                float tilt = clamp(dot(slope, normalize(float2(1, -1))), -1.2, 1.2);
                col *= 1.0 + tilt * 0.10;

                // 影子：太阳在左上，往那边一步步看有没有挡着的，看 18 步。
                float shade = 0;
                [loop] for (int k = 1; k <= 18; k++)
                {
                    float far = k * _MapRelief.x;
                    float2 at = i.uv + float2(-0.7071, 0.7071) * far / _MapStep * px;
                    float4 other = Info(at);
                    if (other.a > 0.5 && other.g > h + far * 1.15 + _MapRelief.y) { shade = 1; break; }
                }
                col = lerp(col, col * _MapShadow.rgb, shade);

                // 墨线：和四邻差得多。
                float drop = 0;
                drop = max(drop, abs(Info(i.uv + float2(px.x, 0)).g - h));
                drop = max(drop, abs(Info(i.uv - float2(px.x, 0)).g - h));
                drop = max(drop, abs(Info(i.uv + float2(0, px.y)).g - h));
                drop = max(drop, abs(Info(i.uv - float2(0, px.y)).g - h));
                float rim = smoothstep(_MapRelief.z, _MapRelief.w, drop);
                // 水边、路边：种类变了也勾一条淡的。
                float4 e = Info(i.uv + float2(px.x, 0)), n = Info(i.uv + float2(0, px.y));
                float seam = max(abs(e.r - info.r), abs(n.r - info.r)) > 0.5 ? 0.35 : 0.0;
                col = lerp(col, _MapInk.rgb, saturate(max(rim, seam)) * _MapInk.a);
                return float4(col, 1);
            }
            ENDCG
        }
    }
}
