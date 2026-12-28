// The people of the open world, modelled part by part in Blender (art/characters/kit): two flat tones with a drawn
// edge, the shade a colour of its own per material, the face lit apart from the body, ink from an inverted hull as
// wide on the picture wherever the figure stands. What each material is comes from the figure's json (World/FigureMaterials.cs).
// Vertex colour: r how thick the ink; g how readily it falls into shade (0.5 neutral, above it the shadow is painted
// already and no other falls there); b how much it shines, on cut-out hair how much darker its inside is; a how open it
// lies (0 buried under other hair). Hair is painted locks cut out of their cards: both faces take the card's normal.
// The second UV is where a point lies on the cloth laid flat, in metres: the weave and the light along it follow that.
Shader "SystemPrompt/Person"
{
    Properties
    {
        _MainTex ("Albedo", 2D) = "white" {}
        _Base ("Lit", Color) = (1,1,1,1)
        _Shade ("Shade", Color) = (0.79,0.76,0.86,1)
        _Edge ("Where the shade begins (0.5 at the terminator)", Range(0,1)) = 0.5
        _Soft ("How soft that edge is", Range(0,0.3)) = 0.015
        _Ink ("Ink", Color) = (0.16,0.13,0.19,1)
        _InkWidth ("Ink width (1 is 1.15 px of a picture 900 high, 0 none)", Float) = 1
        _Gloss ("Highlight: a band round hair, a glint on leather and metal", Range(0,1)) = 0
        _Kind ("0 cloth 1 skin 2 face 3 eye 4 hair 5 leather 6 metal 7 flat", Float) = 0
        _Through ("How much shows through hair in front of it (eyes, brows)", Range(0,1)) = 0
        _InShade ("Standing in shade", Range(0,1)) = 0
        _Fade ("Thinned out before the lens", Range(0,1)) = 0
        _Cutoff ("Alpha cutoff", Range(0,1)) = 0
        _ToMask ("Cut edges smoothed by the multisampling", Float) = 0
        _Under ("Hair lying under hair (by vertex alpha)", Color) = (1,1,1,1)
        _Near ("Drawn this many metres ahead of where it is (ornaments always over the hair)", Float) = 0
        _Sheer ("Shows through thin cloth, by the paint's alpha; a 1 where the cloth is thin", Color) = (0,0,0,0)
        [NoScaleOffset] _Weave ("Weave, 64 threads a side, mid grey", 2D) = "gray" {}
        _Pitch ("How wide a tile of it is, metres", Float) = 0.05
        _Grain ("How deep the weave shows", Range(0,0.5)) = 0
        _Sheen ("Light along the threads; a how strong", Color) = (1,1,1,0)
        _SheenNarrow ("How narrow it is", Float) = 10
        _SheenAcross ("1 the threads that shine run across, 0 down", Float) = 0
        _Glow ("Gives light of its own: neither shade nor water dims it", Range(0,1)) = 0
        [Enum(UnityEngine.Rendering.CullMode)] _Cull ("Cull", Float) = 2
        [Enum(UnityEngine.Rendering.BlendMode)] _SrcBlend ("Source blend", Float) = 1
        [Enum(UnityEngine.Rendering.BlendMode)] _DstBlend ("Destination blend", Float) = 0
        _ZWrite ("Depth write", Float) = 1
    }
    CGINCLUDE
    #include "PersonCommon.cginc"

    sampler2D _MainTex, _Weave;
    float4 _MainTex_ST;
    fixed4 _Ink, _Sheer, _Sheen;
    float _InkWidth, _Gloss, _Kind, _Through, _Cutoff, _ZWrite, _ToMask, _Near, _Pitch, _Grain, _SheenNarrow, _SheenAcross, _Glow;

    // Clip space, with the depth of a point _Near metres closer to the lens.
    float4 Placed(float3 world)
    {
        float4 pos = UnityWorldToClipPos(world);
        if (_Near > 0)
        {
            float4 near = UnityWorldToClipPos(world + normalize(_WorldSpaceCameraPos - world) * _Near);
            pos.z = near.z / near.w * pos.w;
        }
        return pos;
    }

    // How much of a cut-out card's pixel is there. With several samples a pixel its edge covers as many of them as it
    // should; with one it is a hard cut. A card seen on edge (within four degrees) would be a stray thread: left out.
    float Cover(float alpha, float3 world)
    {
        if (_Cutoff <= 0) return 1;
        float3 flat = normalize(cross(ddy(world), ddx(world)));
        float on = step(0.07, abs(dot(flat, normalize(_WorldSpaceCameraPos - world))));
        return on * (_CitySamples > 1.5 ? saturate((alpha - _Cutoff) / max(fwidth(alpha), 1e-3) + 0.5) : step(_Cutoff, alpha));
    }
    ENDCG

    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" }

        Pass
        {
            Name "BODY"
            Tags { "LightMode"="ForwardBase" }
            Cull [_Cull]
            Blend [_SrcBlend] [_DstBlend]
            ZWrite [_ZWrite]
            AlphaToMask [_ToMask]
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.5
            #pragma multi_compile_instancing

            struct v2f
            {
                float4 pos : SV_POSITION;
                float4 uv : TEXCOORD0;               // zw: on the cloth laid flat
                float3 world : TEXCOORD1;
                float3 normal : TEXCOORD2;
                float4 screen : TEXCOORD3;
                float3 thread : TEXCOORD4;           // which way zw's x runs
                fixed4 tone : COLOR;
            };

            v2f vert(appdata_full v)
            {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                o.world = mul(unity_ObjectToWorld, v.vertex).xyz;
                o.pos = Placed(o.world);
                o.normal = UnityObjectToWorldNormal(v.normal);
                o.uv = float4(TRANSFORM_TEX(v.texcoord.xy, _MainTex), v.texcoord1.xy);
                o.screen = ComputeScreenPos(o.pos);
                o.thread = _Sheen.a > 0 ? UnityObjectToWorldDir(v.tangent.xyz) : 0;
                o.tone = v.color;
                return o;
            }

            fixed4 frag(v2f i, fixed facing : VFACE) : SV_Target
            {
                clip(1.0 - _Fade - CityBayer(i.pos.xy) * step(0.001, _Fade));
                fixed4 tex = tex2D(_MainTex, i.uv.xy);
                float cover = Cover(tex.a, i.world);
                clip(cover - 0.004);
                float open = _Cutoff > 0 && facing < 0 ? min(i.tone.a, 1.0 - i.tone.b) : i.tone.a;
                float3 n = normalize(i.normal) * (facing > 0 || _Cutoff > 0 ? 1 : -1);
                float3 view = normalize(_WorldSpaceCameraPos - i.world);
                // Thin cloth: seen from the side the light passes more of it and less of what is underneath.
                float3 own = _Sheer.a > 0.5 ? lerp(tex.rgb, _Sheer.rgb, pow(tex.a, 1.0 / max(abs(dot(n, view)), 0.12))) : tex.rgb;
                float3 albedo = own * _Base.rgb * lerp(_Under.rgb, 1.0, open);
                if (_Grain > 0) albedo *= 1.0 + _Grain * (tex2D(_Weave, i.uv.zw / _Pitch).r * 2.0 - 1.0);
                float3 key = KeyLight();
                bool skin = _Kind > 0.5 && _Kind < 2.5, face = _Kind > 1.5 && _Kind < 2.5, eye = _Kind > 2.5 && _Kind < 3.5;
                bool hair = _Kind > 3.5 && _Kind < 4.5, leather = _Kind > 4.5 && _Kind < 5.5, metal = _Kind > 5.5 && _Kind < 6.5, flat = _Kind > 6.5;

                // The face's normals are drawn, not measured (they lean toward a ball round the head): with the light's
                // height taken out too, the edge of the shade runs down the cheek as it is drawn.
                float3 l = key;
                if (face) l = normalize(key - _HeadUp.xyz * dot(key, _HeadUp.xyz) * 0.55 + _HeadFwd.xyz * 0.18);
                float drawn = saturate((i.tone.g - 0.5) * 2.0);
                float ndl = dot(n, l) + (min(i.tone.g, 0.5) - 0.5) * 1.5 - (_Edge - 0.5) * 2.0;
                float soft = max(_Soft, fwidth(ndl) * 0.7);
                float lit = smoothstep(-soft, soft, ndl);
                [branch] if (_SelfOn > 0.5 && !eye && !flat && !hair)
                {
                    // The face stands forward of itself for this: the fringe hangs a finger's width off the brow, and all
                    // of that gap would throw its shadow down over the eyes. It also keeps the nose off the cheek.
                    float4 at = float4(i.world + (face ? _HeadFwd.xyz * 0.011 : n * 0.0035), 1);
                    float seen = SelfSeen(face ? mul(_SelfHead, at).xyz : mul(_SelfBody, at).xyz), e = clamp(fwidth(seen) * 0.8, 0.10, 0.5);
                    lit = min(lit, max(smoothstep(0.5 - e, 0.5 + e, seen), drawn));
                }

                float3 sky = PersonSky(n), bright = PersonBright(sky), tint = PersonTint(albedo, skin ? 1.06 : 1.16);
                float3 col = PersonTones(albedo, tint, sky, bright, lit);
                if (skin) col *= 1.0 + float3(0.07, -0.035, -0.07) * lit * (1.0 - lit) * 4.0 * _CityLight.w;   // the warm line along skin's shade
                if (eye || flat) col = lerp(albedo, tint, eye ? 0.0 : 0.62 * _InShade) * lerp(bright, sky, eye ? 0.2 : 0.0);

                [branch] if (_Sheen.a > 0)
                {
                    // Light caught along the threads (satin, stockings): it runs square to them and moves with the lens.
                    float3 t = normalize(i.thread - n * dot(i.thread, n)), h = normalize(view * 2.0 + key);
                    if (_SheenAcross < 0.5) t = cross(n, t);
                    float line1 = pow(saturate(1.0 - pow(dot(t, h), 2.0)), _SheenNarrow) * smoothstep(0.35, 0.95, dot(n, h));
                    col += _Sheen.rgb * bright * _Sheen.a * line1 * i.tone.b * (0.4 + 0.6 * lit);
                }
                if (hair && _Gloss > 0)
                {
                    float turn = dot(n, normalize(view + float3(0, 1.2, 0)));
                    float band = smoothstep(0.80, 0.86, turn) * (1.0 - smoothstep(0.90, 0.95, turn));
                    col += albedo * bright * band * lit * _Gloss * i.tone.b * 1.4;
                }
                if ((leather || metal) && _Gloss > 0)
                {
                    float h = saturate(dot(n, normalize(l + view)));
                    float glint = smoothstep(0.965, 0.975, h) + (metal ? smoothstep(0.80, 0.84, h) * 0.35 : 0.0);
                    col += bright * glint * _Gloss * i.tone.b * (metal ? albedo * 1.2 : 0.35);
                }
                // 彩色的灯照在人身上淡一些，脸上还看得出肤色；暖的灯少淡一点。
                float3 lamps = CityLampsAt(i.world, n);
                float grey = dot(lamps, float3(0.35, 0.45, 0.2)), warm = saturate((lamps.r - lamps.g) * 4.0 / max(lamps.r, 1e-3));
                col += CityLampsOver(lerp(grey.xxx, lamps, lerp(0.45, 0.85, warm))) * albedo * (skin ? 0.75 : 0.9);

                [branch] if (_PersonDepth > 0.5 && !eye && !flat)
                {
                    col += PersonRim(i.screen, i.world, n, albedo, bright, face ? 2.0 : 3.0) * (face ? 0.5 : 1.0);
                }
                col = PersonAir(saturate(col), i.world);
                if (_Glow > 0) col = lerp(col, lerp(PersonAir(albedo, i.world), albedo, 0.6), _Glow);
                return fixed4(col, _ZWrite > 0.5 ? cover : tex.a * _Base.a);
            }
            ENDCG
        }

        // Eyes, lashes and brows drawn once more, faint, over the lock of hair that hides them.
        Pass
        {
            Name "THROUGH"
            Tags { "LightMode"="Always" }
            Cull [_Cull]
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            ZTest Greater
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.5

            struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; float4 screen : TEXCOORD1; float3 world : TEXCOORD2; float faced : TEXCOORD3; };

            v2f vert(appdata_base v)
            {
                v2f o;
                o.world = mul(unity_ObjectToWorld, v.vertex).xyz;
                o.pos = UnityWorldToClipPos(o.world);
                o.screen = ComputeScreenPos(o.pos);
                o.uv = TRANSFORM_TEX(v.texcoord.xy, _MainTex);
                o.faced = smoothstep(0.35, 0.65, dot(normalize(_WorldSpaceCameraPos - o.world), _HeadFwd.xyz));
                if (_Through <= 0 || _PersonDepth < 0.5) o.pos = float4(2, 2, 2, 1);
                return o;
            }

            fixed4 frag(v2f i) : SV_Target
            {
                fixed4 tex = tex2D(_MainTex, i.uv);
                float over = -mul(UNITY_MATRIX_V, float4(i.world, 1)).z - EyeDepth(i.screen.xy / i.screen.w);
                float near = smoothstep(0.075, 0.055, over);
                float3 col = tex.rgb * _Base.rgb * lerp(_CityLit.rgb, _CityShade.rgb * _CityFill.rgb, _InShade);
                return fixed4(PersonAir(col, i.world), tex.a * _Through * near * i.faced * (1.0 - _Fade));
            }
            ENDCG
        }

        Pass
        {
            Name "INK"
            Tags { "LightMode"="Always" }
            Cull Front
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma target 3.5
            #pragma multi_compile_instancing

            struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; float3 world : TEXCOORD1; float thick : TEXCOORD2; };

            v2f vert(appdata_full v)
            {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                float3 world = mul(unity_ObjectToWorld, v.vertex).xyz;
                float3 n = UnityObjectToWorldNormal(v.normal);
                o.uv = TRANSFORM_TEX(v.texcoord.xy, _MainTex);
                o.world = world;
                // By how deep it is in the view; held between a hair's width and a few millimetres in the world, so a
                // close-up's line is a little heavier and a far figure's does not swallow its hands.
                float deep = UnityWorldToClipPos(world).w;
                float wide = clamp(1.15 * deep * 2.0 / (abs(UNITY_MATRIX_P[1][1]) * 900.0), 0.0005, 0.0045) * _InkWidth * v.color.r;
                o.pos = UnityWorldToClipPos(world + n * wide);
                // Set back a little, so the line stays at the outline and does not cut across shallow folds.
                float4 behind = UnityWorldToClipPos(world + n * wide + normalize(world - _WorldSpaceCameraPos) * (0.0025 - _Near));
                o.pos.z = behind.z / behind.w * o.pos.w;
                // Off the screen only as a whole: one corner sent away would drag its triangle across the picture.
                if (_InkWidth <= 0) o.pos = float4(2, 2, 2, 1);
                o.thick = v.color.r;
                return o;
            }

            fixed4 frag(v2f i) : SV_Target
            {
                clip(i.thick - 0.02);
                clip(1.0 - _Fade - CityBayer(i.pos.xy) * step(0.001, _Fade));
                fixed4 tex = tex2D(_MainTex, i.uv);
                clip(Cover(tex.a, i.world) - 0.5);
                float3 own = tex.rgb * _Base.rgb;
                float3 ink = lerp(own * own * 0.42 + own * 0.05, _Ink.rgb, _Kind > 0.5 && _Kind < 2.5 ? 0.75 : 0.45);
                ink *= lerp(_CityLit.rgb, _CityShade.rgb * _CityFill.rgb, max(_InShade, 0.35));
                return fixed4(PersonAir(ink, i.world), 1);
            }
            ENDCG
        }

        // Drawn only by World/FigureShadow.cs, from the key light.
        Pass
        {
            Name "SELF"
            Tags { "LightMode"="PersonSelf" }
            Cull Off
            ZWrite On
            ZTest LEqual
            ColorMask 0
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag

            struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; };

            v2f vert(appdata_base v)
            {
                v2f o;
                o.pos = mul(UNITY_MATRIX_VP, mul(unity_ObjectToWorld, float4(v.vertex.xyz, 1)));
                o.uv = TRANSFORM_TEX(v.texcoord.xy, _MainTex);
                if (_ZWrite < 0.5 || (_Kind > 2.5 && _Kind < 3.5)) o.pos = float4(2, 2, 2, 1);      // see-through layers and eyes throw nothing
                return o;
            }

            fixed4 frag(v2f i) : SV_Target
            {
                clip(tex2D(_MainTex, i.uv).a - _Cutoff);
                return 0;
            }
            ENDCG
        }

        Pass
        {
            Name "SHADOW"
            Tags { "LightMode"="ShadowCaster" }
            Cull [_Cull]
            ZWrite On
            ZTest LEqual
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_shadowcaster
            #pragma multi_compile_instancing

            struct v2f { V2F_SHADOW_CASTER; float2 uv : TEXCOORD1; };

            v2f vert(appdata_base v)
            {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                TRANSFER_SHADOW_CASTER_NORMALOFFSET(o)
                o.uv = TRANSFORM_TEX(v.texcoord.xy, _MainTex);
                return o;
            }

            fixed4 frag(v2f i) : SV_Target
            {
                clip(_ZWrite - 0.5);
                clip(tex2D(_MainTex, i.uv).a - _Cutoff);
                clip(1.0 - _Fade - CityBayer(i.pos.xy) * step(0.001, _Fade));
                SHADOW_CASTER_FRAGMENT(i)
            }
            ENDCG
        }
    }
}
