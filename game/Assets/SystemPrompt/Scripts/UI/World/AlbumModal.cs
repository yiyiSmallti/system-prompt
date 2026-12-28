using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.UIElements;

namespace SystemPrompt.UI
{
    // 相册：拍过的照片，新的在前。原图是存档目录 photos/ 下的 PNG，旁边一张小图给这里的格子用；album.json 记着每张在哪拍的、
    // 拍到了什么。照片不跟存档走，换个档也还在。
    public sealed class AlbumModal : Modal
    {
        public override bool OwnStick => true;

        [Serializable]
        public sealed class Photo
        {
            public string file;                 // 不带扩展名
            public string place, when, what;
        }

        [Serializable]
        sealed class Index { public List<Photo> photos = new List<Photo>(); }

        const int ThumbWidth = 480, ThumbHeight = 270, Columns = 4;

        static Index index;
        static string Folder => Path.Combine(Application.persistentDataPath, "photos");
        static string PathOf(Photo p) => Path.Combine(Folder, p.file + ".png");
        static string ThumbOf(Photo p) => Path.Combine(Folder, "small", p.file + ".jpg");
        static string IndexPath => Path.Combine(Folder, "album.json");

        // 从旧到新。文件被人从外面删了的不列。
        public static List<Photo> Photos
        {
            get
            {
                if (index != null) return index.photos;
                index = File.Exists(IndexPath) ? JsonUtility.FromJson<Index>(File.ReadAllText(IndexPath)) : new Index();
                index.photos.RemoveAll(p => !File.Exists(PathOf(p)));
                return index.photos;
            }
        }

        // 存一张。压 PNG 要一百多毫秒，放到后台线程做。
        public static async Awaitable Keep(Photo photo, Texture2D tex)
        {
            var known = Photos;
            int w = tex.width, h = tex.height;
            var format = tex.graphicsFormat;
            var raw = tex.GetRawTextureData();
            var small = Shrink(tex);
            var smallFormat = small.graphicsFormat;
            var smallRaw = small.GetRawTextureData();
            UnityEngine.Object.Destroy(small);
            string full = PathOf(photo), thumb = ThumbOf(photo);
            Exception failed = null;
            await Awaitable.BackgroundThreadAsync();
            try
            {
                Directory.CreateDirectory(Path.GetDirectoryName(thumb));
                File.WriteAllBytes(full, ImageConversion.EncodeArrayToPNG(raw, format, (uint)w, (uint)h));
                File.WriteAllBytes(thumb, ImageConversion.EncodeArrayToJPG(smallRaw, smallFormat, ThumbWidth, ThumbHeight, 0, 88));
            }
            catch (Exception e)
            {
                failed = e;
            }
            await Awaitable.MainThreadAsync();
            if (failed != null)
            {
                Debug.LogError($"照片没存上：{failed.Message}");
                GameRoot.Instance.Notice("照片没存上，看看磁盘是不是满了");
                return;
            }
            known.Add(photo);
            File.WriteAllText(IndexPath, JsonUtility.ToJson(index, true));
        }

        static Texture2D Shrink(Texture2D tex)
        {
            var half = RenderTexture.GetTemporary(ThumbWidth * 2, ThumbHeight * 2, 0);
            var rt = RenderTexture.GetTemporary(ThumbWidth, ThumbHeight, 0);
            Graphics.Blit(tex, half);
            Graphics.Blit(half, rt);
            var before = RenderTexture.active;
            RenderTexture.active = rt;
            var small = new Texture2D(ThumbWidth, ThumbHeight, TextureFormat.RGB24, false);
            small.ReadPixels(new Rect(0, 0, ThumbWidth, ThumbHeight), 0, 0, false);
            small.Apply(false);
            RenderTexture.active = before;
            RenderTexture.ReleaseTemporary(half);
            RenderTexture.ReleaseTemporary(rt);
            return small;
        }

        public static Texture2D Thumb(Photo p) => Read(File.Exists(ThumbOf(p)) ? ThumbOf(p) : PathOf(p));

        static Texture2D Read(string path)
        {
            if (!File.Exists(path)) return null;
            var t = new Texture2D(2, 2, TextureFormat.RGB24, false) { wrapMode = TextureWrapMode.Clamp };
            t.LoadImage(File.ReadAllBytes(path), true);
            return t;
        }

        // ------------------------------------------------------------------ 界面

        readonly MenuList menu = new MenuList { Styler = Style, Columns = Columns };
        readonly Nav nav = new Nav();
        readonly ScrollView scroll;
        readonly VisualElement grid, empty, big;
        readonly Image bigImage;
        readonly Label bigWhat, bigWhere, bigWhen, bigAt, total;
        readonly List<Photo> shown = new List<Photo>();
        readonly List<Texture2D> loaded = new List<Texture2D>();
        int filling;
        bool viewing;

        public AlbumModal(GameRoot game) : base(game, "sp-wpage sp-album")
        {
            WorldUi.Heading(Root, "相册", "ALBUM");
            total = Ui.Text("", "sp-album__total", Root, FontKind.Bold);
            scroll = WorldUi.Scroll(Root, "sp-album__scroll");
            grid = Ui.El("sp-album__grid", scroll.contentContainer);
            empty = Ui.El("sp-quests__empty", Root);
            new GlyphIcon(Glyph.Camera, "sp-quests__empty-icon", empty, Palette.Gray);
            Ui.Text("还没有照片。", "sp-quests__empty-text", empty, FontKind.Bold);

            big = Ui.El("sp-album__big", Root);
            var paper = Ui.El("sp-album__paper", big);
            Shape.Backdrop(paper, Shape.Box(), Palette.Paper).Shadow(new Vector2(16, 18), Palette.Ink.WithAlpha(0.6f));
            bigImage = Ui.Picture(null, ScaleMode.ScaleToFit, "sp-album__big-image", paper);
            var line = Ui.El("sp-album__line", paper);
            bigWhat = Ui.Text("", "sp-album__what", line, FontKind.Black);
            bigWhere = Ui.Text("", "sp-album__where", line, FontKind.Bold);
            bigWhen = Ui.Text("", "sp-album__when", line, FontKind.MonoBold);
            bigAt = Ui.Text("", "sp-album__at", line, FontKind.MonoBold);
            big.RegisterCallback<ClickEvent>(e =>
            {
                e.StopPropagation();
                View(false);
            });
            WorldUi.Hints(Root, "↑↓←→ 选择　Enter 看大图　Delete 删掉　Esc 返回", "↑↓←→ 选择　A 看大图　Select 删掉　B 返回");
        }

        protected override IEnumerable<VisualElement> Cascade => grid.Children();

        protected override void OnOpen()
        {
            nav.Reset();
            View(false);
            Fill(0).Forget();
        }

        protected override void OnClose()
        {
            filling++;
            View(false);
            Unload();
        }

        void Unload()
        {
            foreach (var t in loaded)
                if (t != null) UnityEngine.Object.Destroy(t);
            loaded.Clear();
        }

        async Awaitable Fill(int select)
        {
            var id = ++filling;
            shown.Clear();
            shown.AddRange(Photos);
            shown.Reverse();
            menu.Clear();
            grid.Clear();
            Unload();
            Ui.Show(empty, shown.Count == 0);
            total.text = shown.Count > 0 ? $"{shown.Count} 张" : "";
            var images = new List<Image>();
            foreach (var p in shown)
            {
                var card = Ui.El("sp-album__shot", grid);
                Shape.Backdrop(card, Shape.Crooked(5), Palette.Paper);
                images.Add(Ui.Picture(null, ScaleMode.ScaleAndCrop, "sp-album__shot-image", card));
                Ui.Text(string.IsNullOrEmpty(p.what) ? p.place : p.what, "sp-album__shot-text", card, FontKind.Bold);
                menu.Add(card, () => View(true));
            }
            menu.SelectionChanged -= Reveal;
            menu.SelectionChanged += Reveal;
            if (shown.Count > 0) menu.Select(Mathf.Clamp(select, 0, shown.Count - 1), false);
            // 小图一张张读，不卡开场。
            for (var i = 0; i < shown.Count; i++)
            {
                if (id != filling) return;
                var t = Thumb(shown[i]);
                loaded.Add(t);
                images[i].image = t;
                if (i % 3 == 2) await Awaitable.NextFrameAsync();
            }
        }

        void Reveal(int i)
        {
            WorldUi.Reveal(scroll, menu[i], 40f);
            if (viewing) View(true);
        }

        static void Style(VisualElement item, bool on)
        {
            item.Q<Shape>().Fill(on ? Color.white : Palette.Hex("#D9DAD2")).Shadow(on ? new Vector2(9, 9) : Vector2.zero, Palette.Green);
            Ui.Zoom(item, on ? 1.05f : 1f);
        }

        void View(bool on)
        {
            viewing = on && menu.Index >= 0;
            Ui.Show(big, viewing);
            if (bigImage.image != null) UnityEngine.Object.Destroy(bigImage.image);
            bigImage.image = null;
            if (!viewing) return;
            var p = shown[menu.Index];
            bigImage.image = Read(PathOf(p));
            bigWhat.text = p.what;
            Ui.Show(bigWhat, !string.IsNullOrEmpty(p.what));
            bigWhere.text = p.place;
            bigWhen.text = p.when;
            bigAt.text = $"{menu.Index + 1}/{shown.Count}";
        }

        void Drop()
        {
            if (menu.Index < 0) return;
            var p = shown[menu.Index];
            Game.Confirm.Ask("删掉这张照片？存档目录里的文件也会一起删掉。", () =>
            {
                File.Delete(PathOf(p));
                File.Delete(ThumbOf(p));
                Photos.Remove(p);
                File.WriteAllText(IndexPath, JsonUtility.ToJson(index, true));
                Game.Audio.Sfx("crack", 0.6f);
                var at = menu.Index;
                View(false);
                Fill(at).Forget();
            }, null, "删掉", "留着");
        }

        public override void HandleInput()
        {
            if (GameInput.Consume(Btn.Cancel) || !viewing && WorldUi.Again(Btn.Log))
            {
                if (viewing) { Game.Audio.Sfx("cursor"); View(false); }
                else Close();
                return;
            }
            if (GameInput.Consume(Btn.Delete)) { Drop(); return; }
            if (viewing)
            {
                var step = nav.Step();
                var by = GameInput.Consume(Btn.Left) || GameInput.Consume(Btn.Up) || step.x < 0 || GameInput.ScrollY > 0f ? -1
                    : GameInput.Consume(Btn.Right) || GameInput.Consume(Btn.Down) || step.x > 0 || GameInput.ScrollY < 0f ? 1 : 0;
                if (by != 0) menu.Move(by);
                else if (GameInput.Consume(Btn.Confirm)) View(false);
                return;
            }
            if (GameInput.ScrollY != 0f) { menu.Move(GameInput.ScrollY > 0f ? -Columns : Columns); return; }
            if (Nav.Move(menu, nav.Step())) return;
            menu.HandleInput();
        }
    }
}
