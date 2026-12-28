using System;
using System.Collections.Generic;
using SystemPrompt.World;
using UnityEngine;
using UnityEngine.UIElements;

namespace SystemPrompt.UI
{
    // 道具的图。小格子里用资产带的图标（ItemDef.IconKey）；图标还没有的画它那一类的小图形，缺了哪张 Ui.Tex 会报一次。
    public static class ItemPicture
    {
        public static void Icon(ItemDef item, VisualElement parent, bool faint = false)
        {
            var tex = item == null ? null : Ui.Tex(item.IconKey);
            if (tex != null)
            {
                var img = Ui.Picture(tex, ScaleMode.ScaleToFit, "sp-itemicon", parent);
                if (faint) img.tintColor = Color.white.WithAlpha(0.45f);
                return;
            }
            var g = new GlyphIcon(GlyphOf(item), "sp-itemicon is-glyph", parent, KindColor(item).WithAlpha(faint ? 0.45f : 1f));
            g.pickingMode = PickingMode.Ignore;
        }

        public static Glyph GlyphOf(ItemDef item)
        {
            if (item == null) return Glyph.Item;
            switch (item.Kind)
            {
                case ItemKind.Consumable: return Glyph.Food;
                case ItemKind.Attack: return Glyph.Bolt;
                case ItemKind.Latent: return Glyph.Wifi;
                case ItemKind.Gift: return Glyph.Gift;
                case ItemKind.Quest: return Glyph.Quest;
                case ItemKind.Collect: return Glyph.Star;
                default:
                    var gear = Equipment.Find(item.Id);
                    return gear == null ? Glyph.Item : SlotGlyph(gear.Slot);
            }
        }

        public static Glyph SlotGlyph(GearSlot slot) => slot == GearSlot.Weapon ? Glyph.Weapon : slot == GearSlot.Outfit ? Glyph.Wear : Glyph.Plugin;

        public static Color KindColor(ItemDef item) => item == null ? Palette.Gray : item.Kind switch
        {
            ItemKind.Consumable => Palette.Green, ItemKind.Attack => Palette.Red, ItemKind.Latent => Palette.Sea, ItemKind.Gift => Palette.Hex("#F08CB0"),
            ItemKind.Gear => Palette.Hex("#E8A33D"), ItemKind.Quest => Palette.Hex("#D9B400"), _ => Palette.Hex("#8E7CC3"),
        };

        // 写在白纸上的字用这个，深一号。
        public static Color KindInk(ItemDef item) => Color.Lerp(KindColor(item), Palette.Ink, 0.48f);
    }

    // 详情里的大图：把道具的模型摆上转台，单独一台相机拍进一张图，慢慢转。没有模型的退回图标。
    // 用的是城里那套着色器，拍之前把天光换成棚里的，拍完还回去，夜里打开背包东西也是亮的。
    public sealed class ItemStage : VisualElement
    {
        const int Layer = 5;                                              // UI 层：场景里没有东西在这一层
        static readonly Vector3 Place = new Vector3(0f, -900f, 0f);       // 城底下，谁也看不见

        static readonly (string Name, Vector4 Value)[] Studio =
        {
            ("_CityLight", new Vector4(-0.45f, 0.75f, -0.48f, 1f)), ("_CityLit", Vector4.one), ("_CityShade", new Vector4(0.94f, 0.94f, 1f, 1f)),
            ("_CityFill", Vector4.one), ("_CityBounce", Vector4.one), ("_CityFog", new Vector4(0f, 1000f, 0f, 0f)), ("_CityWet", Vector4.zero),
            ("_CityMapAt", Vector4.zero), ("_CityLamps", Vector4.zero), ("_CityFocus", Vector4.zero),
        };

        readonly Image image;
        RenderTexture target, inked;                                      // 相机拍的；勾过线、摆上来看的
        Material ink;
        Camera camera;
        Transform table;
        PropObject model;
        ItemDef item;
        Vector3 middle;                                                   // 模型正中，模型自己的坐标
        float angle, tilt = 14f;
        int asked;

        public ItemStage(string classes, VisualElement parent)
        {
            Ui.AddClasses(this, "sp-stage " + classes);
            image = Ui.Picture(null, ScaleMode.ScaleToFit, "sp-stage__image", this);
            schedule.Execute(Step).Every(0);
            RegisterCallback<DetachFromPanelEvent>(_ => Shut());
            parent.Add(this);
        }

        public void Show(ItemDef what)
        {
            if (item == what) return;
            item = what;
            Load(++asked).Forget();
        }

        async Awaitable Load(int id)
        {
            Unload();
            if (item == null) return;
            // 模型读进来之前先看图标，切得快时也不会空着。
            var icon = Ui.Tex(item.IconKey);
            image.image = icon;
            this.Q(null, "sp-itemicon")?.RemoveFromHierarchy();
            if (icon == null) ItemPicture.Icon(item, this);
            if (Catalog.Find(item.Id) == null) return;
            Build();
            var made = await PropObject.MakeAsync(item.Id, table, Vector3.zero, 0f);
            if (id != asked)
            {
                made?.Dispose();
                return;
            }
            if (made == null) return;
            model = made;
            this.Q(null, "sp-itemicon")?.RemoveFromHierarchy();
            foreach (var t in made.Root.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = Layer;
            // 拿在手里的东西原点在握的地方，不一定在底下：照网格真正占的地方摆。
            var body = Measure(made.Root);
            middle = body.center;
            var size = body.size;
            var span = Mathf.Max(0.02f, new Vector2(size.x, size.z).magnitude * 0.85f, size.y);
            camera.transform.localPosition = Quaternion.Euler(tilt, 0f, 0f) * new Vector3(0f, 0f, -span * 3.1f);
            camera.transform.localRotation = Quaternion.Euler(tilt, 0f, 0f);
            camera.nearClipPlane = span * 0.5f;
            camera.farClipPlane = span * 8f;
            angle = 152f;      // 先看正面
            Step();
            image.image = inked;
        }

        static Bounds Measure(Transform root)
        {
            var all = new Bounds();
            var any = false;
            foreach (var f in root.GetComponentsInChildren<MeshFilter>())
            {
                if (f.sharedMesh == null) continue;
                var b = f.sharedMesh.bounds;
                var to = root.worldToLocalMatrix * f.transform.localToWorldMatrix;
                for (var i = 0; i < 8; i++)
                {
                    var p = to.MultiplyPoint3x4(b.center + Vector3.Scale(b.extents, new Vector3((i & 1) * 2 - 1, (i & 2) - 1, (i & 4) / 2 - 1)));
                    if (any) all.Encapsulate(p);
                    else all = new Bounds(p, Vector3.zero);
                    any = true;
                }
            }
            return all;
        }

        void Build()
        {
            if (camera != null) return;
            table = new GameObject("Item Stage").transform;
            table.position = Place;
            var go = new GameObject("Item Camera");
            go.transform.SetParent(table, false);
            camera = go.AddComponent<Camera>();
            camera.enabled = false;
            camera.fieldOfView = 24f;
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = Color.clear;
            camera.cullingMask = 1 << Layer;
            camera.renderingPath = RenderingPath.Forward;
            target = new RenderTexture(768, 768, 24, RenderTextureFormat.ARGB32) { antiAliasing = 4, name = "Item Stage" };
            camera.targetTexture = target;
            inked = new RenderTexture(target.width, target.height, 0, RenderTextureFormat.ARGB32) { name = "Item Stage Ink" };
            var shader = Resources.Load<Shader>("Shaders/ItemInk");
            if (shader == null) Debug.LogError("找不到着色器 Resources/Shaders/ItemInk，道具大图没有轮廓线");
            else ink = new Material(shader) { hideFlags = HideFlags.HideAndDontSave };
        }

        void Step()
        {
            if (model == null || camera == null || resolvedStyle.display == DisplayStyle.None) return;
            angle += Mathf.Min(Time.unscaledDeltaTime, 0.05f) * 26f;
            var turn = Quaternion.Euler(0f, angle, 0f);
            model.Root.localRotation = turn;
            model.Root.localPosition = -(turn * Vector3.Scale(model.Root.localScale, middle));
            var kept = new Vector4[Studio.Length];
            for (var i = 0; i < Studio.Length; i++)
            {
                kept[i] = Shader.GetGlobalVector(Studio[i].Name);
                Shader.SetGlobalVector(Studio[i].Name, Studio[i].Value);
            }
            var clock = Shader.GetGlobalVector("_CityClock");
            Shader.SetGlobalVector("_CityClock", new Vector4(clock.x, 0f, 0f, clock.w));
            camera.Render();
            if (ink != null) Graphics.Blit(target, inked, ink);
            else Graphics.Blit(target, inked);
            for (var i = 0; i < Studio.Length; i++) Shader.SetGlobalVector(Studio[i].Name, kept[i]);
            Shader.SetGlobalVector("_CityClock", clock);
            image.MarkDirtyRepaint();
        }

        void Unload()
        {
            model?.Dispose();
            model = null;
            image.image = null;
        }

        // 界面关掉时：模型、相机、图都不留。
        public void Shut()
        {
            asked++;
            item = null;
            Unload();
            if (table != null) UnityEngine.Object.Destroy(table.gameObject);
            table = null;
            camera = null;
            foreach (var t in new[] { target, inked })
                if (t != null)
                {
                    t.Release();
                    UnityEngine.Object.Destroy(t);
                }
            target = inked = null;
            if (ink != null) UnityEngine.Object.Destroy(ink);
            ink = null;
        }
    }
}
