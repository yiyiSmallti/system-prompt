// Person.shader without the pass that shows eyes through hair: skin, hair, clothes, the far figures. A figure is some
// two dozen materials and each pass of each is a draw, so World/FigureMaterials.cs gives a material only the passes it
// needs; with no ink it turns the "Always" pass off as well. The properties are Person's.
Shader "SystemPrompt/PersonPlain"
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
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" }
        UsePass "SystemPrompt/Person/BODY"
        UsePass "SystemPrompt/Person/INK"
        UsePass "SystemPrompt/Person/SELF"
        UsePass "SystemPrompt/Person/SHADOW"
    }
}
