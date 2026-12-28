using System;
using System.Collections.Generic;
using SystemPrompt.World;
using UnityEngine;
using UnityEngine.UIElements;

namespace SystemPrompt.UI
{
    // 画面里能对上焦的东西：有名字的人、猫、能看的物件、风景点，还有委托要拍的。由 Guide.Subjects 列出来。
    public sealed class PhotoSubject
    {
        public string Id = "", Name = "";     // Id 就是 WorldEvent.Target
        public Vector3 At;                    // 对焦框的中心
        public float Size = 1f;               // 大概多高，米：决定框多大、离多远还认得出
        public bool Wanted;                   // 正在做的委托要拍它
        public float? Facing;                 // 风景点：站在 At 附近、朝着这个方向拍的就是它
    }

    // 拍照：第一人称的取景框，滚轮变焦，对着东西会自己框住、写出是什么；Tab 换成自拍，主角和同伴看镜头，能换动作和表情。
    // 按快门存一张 PNG 到存档目录的 photos 里，委托要的对象拍到了就报给世界。开着的时候街上照常走（OpenWorld 看 Lens.Held）。
    public sealed class PhotoMode : Modal
    {
        const float Fov = 50f, MostZoom = 6f, SelfieMost = 2.2f;
        const float MouseTurn = 0.085f, StickTurn = 120f;
        const float LeastShare = 0.06f, FarSight = 60f;      // 占画面高度这么多、离得这么近才认得出；委托要拍的不管远近
        const int Width = 1920, Height = 1080;

        static readonly (string Id, string Name)[] Looks =
        {
            ("smile", "微笑"), ("grin", "咧嘴笑"), ("laugh", "大笑"), ("shy", "害羞"), ("surprised", "吃惊"), ("pout", "嘟嘴"), ("sleepy", "犯困"), ("think", "思考"), ("neutral", "平常"),
        };

        readonly WorldScreen screen;
        readonly AlbumModal album;
        readonly Nav nav = new Nav();
        readonly VisualElement finder, thirds, focus, bars, info, dial, dialFill, pose, print, flash, last, modes;
        readonly Label where, when, zoomText, focusName, focusTag, focusFar, poseName, lookName, printText, count;
        readonly Image printImage, lastImage;
        readonly List<PhotoSubject> subjects = new List<PhotoSubject>();
        readonly List<PhotoSubject> inFrame = new List<PhotoSubject>();

        PhotoSubject aim, shown;
        float yaw, pitch, zoom = 1f, zoomNow = 1f;
        float around, above;                   // 自拍：绕着主角转多少
        Vector3 eye;
        bool selfie, busy;
        int poseAt, lookAt, printed;
        float look, posing, focused;
        Texture2D kept;

        // 正在取景：光标锁着转镜头。翻相册时放开。
        public bool WantsMouse => IsOpen && !album.IsOpen && !Game.Confirm.IsOpen && Application.isFocused;

        public PhotoMode(GameRoot game, WorldScreen screen) : base(game, "sp-photo", decorated: false)
        {
            this.screen = screen;
            album = new AlbumModal(game);
            thirds = Layer("sp-photo__thirds", Thirds);
            finder = Layer("sp-photo__finder", Frame);
            focus = Ui.El("sp-photo__focus", Root);
            focus.generateVisualContent += Brackets;
            var tag = Ui.El("sp-photo__focus-tag", focus);
            Shape.Backdrop(tag, Shape.Slant(8), Palette.Ink.WithAlpha(0.88f));
            focusTag = Ui.Text("委托", "sp-photo__focus-want", tag, FontKind.Black);
            focusName = Ui.Text("", "sp-photo__focus-name", tag, FontKind.Black);
            focusFar = Ui.Text("", "sp-photo__focus-far", tag, FontKind.MonoBold);

            info = Ui.El("sp-photo__info", Root);
            Shape.Backdrop(info, Shape.Slant(14), Palette.Ink.WithAlpha(0.8f));
            new GlyphIcon(Glyph.Camera, "sp-photo__info-icon", info, Palette.Green);
            where = Ui.Text("", "sp-photo__where", info, FontKind.Black);
            when = Ui.Text("", "sp-photo__when", info, FontKind.MonoBold);

            modes = Ui.El("sp-photo__modes", Root);
            new KeyCap("Tab", "Y", "sp-photo__modes-key", modes);
            foreach (var name in new[] { "取景", "自拍" })
            {
                var m = Ui.El("sp-photo__mode", modes);
                Shape.Backdrop(m, Shape.Slant(9), Palette.Ink.WithAlpha(0.8f));
                Ui.Text(name, "sp-photo__mode-text", m, FontKind.Black);
            }

            dial = Ui.El("sp-photo__dial", Root);
            Shape.Backdrop(dial, Shape.Slant(10), Palette.Ink.WithAlpha(0.8f));
            zoomText = Ui.Text("", "sp-photo__zoom", dial, FontKind.MonoBold);
            bars = Ui.El("sp-photo__track", dial);
            dialFill = Ui.El("sp-photo__track-fill", bars);

            pose = Ui.El("sp-photo__pose", Root);
            Shape.Backdrop(pose, Shape.Slant(12), Palette.Ink.WithAlpha(0.8f));
            poseName = Picker("←→", "←→", "动作");
            lookName = Picker("Q E", "LB RB", "表情");

            last = Ui.El("sp-photo__last", Root);
            Shape.Backdrop(last, Shape.Crooked(5), Palette.Paper).Shadow(new Vector2(5, 5), Palette.Ink.WithAlpha(0.6f));
            lastImage = Ui.Picture(null, ScaleMode.ScaleAndCrop, "sp-photo__last-image", last);
            new KeyCap("L", "X", "sp-photo__last-key is-small", last);
            count = Ui.Text("", "sp-photo__count", last, FontKind.MonoBold);
            var foot = Ui.El("sp-photo__foot", Root);
            Shape.Backdrop(foot, Shape.Slant(14), Palette.Ink.WithAlpha(0.72f));
            WorldUi.Hints(foot, "鼠标 取景　滚轮 变焦　左键／Enter 快门　H 三分线　L 相册　C 收起相机", "右摇杆 取景　左摇杆 变焦　A 快门　↑ 三分线　X 相册　B 收起相机");

            print = Ui.El("sp-photo__print", Root);
            Shape.Backdrop(print, Shape.Box(), Palette.Paper).Shadow(new Vector2(10, 12), Palette.Ink.WithAlpha(0.55f));
            printImage = Ui.Picture(null, ScaleMode.ScaleAndCrop, "sp-photo__print-image", print);
            printText = Ui.Text("", "sp-photo__print-text", print, FontKind.Bold);
            Ui.Show(print, false);
            flash = Ui.El("sp-photo__flash", Root);
            Ui.Show(flash, false);
            foreach (var e in Root.Children()) Still(e);
            Root.schedule.Execute(Tick).Every(0);
        }

        static void Still(VisualElement e)
        {
            e.pickingMode = PickingMode.Ignore;
            foreach (var c in e.Children()) Still(c);
        }

        VisualElement Layer(string classes, Action<MeshGenerationContext> draw)
        {
            var e = Ui.El(classes, Root);
            Ui.Fill(e);
            e.generateVisualContent += draw;
            return e;
        }

        Label Picker(string key, string pad, string label)
        {
            var row = Ui.El("sp-photo__pick", pose);
            Ui.Text(label, "sp-photo__pick-label", row, FontKind.Bold);
            var value = Ui.Text("", "sp-photo__pick-value", row, FontKind.Black);
            new KeyCap(key, pad, "is-small", row);
            return value;
        }

        protected override bool OwnEntrance => true;
        protected override float OwnExit => 0.18f;
        public override bool CoversScreen => false;
        public override bool OwnStick => true;

        OpenWorld World => screen.World;

        // ------------------------------------------------------------------ 开、关

        protected override void OnOpen()
        {
            var w = World;
            nav.Reset();
            w.Lens.Held = true;
            yaw = w.Lens.Yaw;
            pitch = Mathf.Clamp(w.Lens.Pitch - 8f, -20f, 20f);
            zoom = zoomNow = 1f;
            selfie = false;
            around = 18f;
            above = 4f;
            aim = shown = null;
            look = posing = 0f;
            focused = 0f;
            eye = w.Player.Figure.Eyes;
            Mode();
            Count();
            Enter().Forget();
        }

        async Awaitable Enter()
        {
            var calm = Game.Settings.reduceFlash;
            await PlayMotion(0.3f, time =>
            {
                var t = time / 0.3f;
                var k = Ease.OutCubic(t);
                Ui.Zoom(finder, Mathf.Lerp(calm ? 1f : 1.12f, 1f, k));
                foreach (var e in Root.Children())
                    if (e != flash && e != print && e != focus) e.style.opacity = k;
            });
        }

        async Awaitable Exit()
        {
            await PlayMotion(0.18f, time =>
            {
                foreach (var e in Root.Children())
                    if (e != flash) e.style.opacity = 1f - time / 0.18f;
            });
        }

        // 站在好看的角度（photo 点）按下互动：朝着那边直接举起相机。
        public void OpenAt(Spot spot)
        {
            Open();
            yaw = spot.Yaw;
            pitch = 0f;
        }

        protected override void OnClose()
        {
            var w = World;
            Away();
            Ui.Show(focus, false);
            printImage.image = lastImage.image = null;
            if (kept != null) UnityEngine.Object.Destroy(kept);
            kept = null;
            Exit().Forget();
            if (w == null || w.Gone) return;
            var me = w.Player.Figure;
            me.Shown = true;
            me.LookAt(null);
            me.Face(null);
            if (w.Companion != null)
            {
                w.Companion.Attention = null;
                w.Companion.Figure.Face(null);
            }
            if (!selfie)
            {
                w.Lens.Yaw = yaw;
                w.Lens.Pitch = pitch;
            }
            w.Lens.Held = false;
        }

        void Mode()
        {
            var me = World.Player.Figure;
            me.Shown = selfie;
            var i = 0;
            foreach (var m in modes.Children())
            {
                if (!m.ClassListContains("sp-photo__mode")) continue;
                var on = i++ == 1 == selfie;
                m.Q<Shape>().Fill(on ? Palette.Green : Palette.Ink.WithAlpha(0.8f));
                m.EnableInClassList("is-on", on);
            }
            Ui.Show(pose, selfie);
            if (!selfie)
            {
                me.LookAt(null);
                if (World.Companion != null) World.Companion.Attention = null;
                return;
            }
            zoom = Mathf.Min(zoom, SelfieMost);
            Express();
            Name();
        }

        void Name()
        {
            poseName.text = Guide.Poses[poseAt].Name;
            lookName.text = Looks[lookAt].Name;
        }

        void Express()
        {
            World.Player.Figure.Face(Looks[lookAt].Id);
            World.Companion?.Figure.Face(Looks[lookAt].Id);
        }

        // 动作放完隔一会儿再来一遍，按快门不用掐时间。
        void Act()
        {
            var (id, _) = Guide.Poses[poseAt];
            posing = 0f;
            if (id == null) return;
            var mine = World.Player.Figure.Play(id);
            var hers = World.Companion != null ? World.Companion.Figure.Play(id) : 0f;
            posing = Mathf.Max(mine, hers) + 0.4f;
        }

        void Count()
        {
            var photos = AlbumModal.Photos;
            Ui.Show(last, photos.Count > 0);
            if (photos.Count == 0) return;
            count.text = photos.Count.ToString();
            if (kept == null) lastImage.image = kept = AlbumModal.Thumb(photos[photos.Count - 1]);
        }

        // ------------------------------------------------------------------ 每帧：相机、对焦

        void Tick()
        {
            if (!IsOpen) return;
            var w = World;
            if (w == null || w.Gone || w.Camera == null || w.Talking) { Close(); return; }
            var dt = Mathf.Min(Time.unscaledDeltaTime, 0.05f);
            zoomNow = Mathf.Lerp(zoomNow, zoom, 1f - Mathf.Exp(-12f * dt));
            var cam = w.Camera;
            cam.fieldOfView = 2f * Mathf.Rad2Deg * Mathf.Atan(Mathf.Tan(Fov * 0.5f * Mathf.Deg2Rad) / (selfie ? 1f : zoomNow));
            if (selfie) Selfie(cam, dt);
            else
            {
                // 跟着眼睛走，但不跟着呼吸晃；手会微微动，拉得越近晃得越明显，角度上是一样的。
                eye = Vector3.Lerp(eye, w.Player.Figure.Eyes, 1f - Mathf.Exp(-10f * dt));
                var hand = Game.Settings.screenShake && !busy ? 0.16f : 0f;
                var t = Time.unscaledTime;
                var sway = new Vector2(Mathf.PerlinNoise(t * 0.5f, 3.1f) - 0.5f, Mathf.PerlinNoise(7.7f, t * 0.45f) - 0.5f) * hand;
                var turn = Quaternion.Euler(pitch + sway.x, yaw + sway.y, 0f);
                cam.transform.SetPositionAndRotation(eye + Quaternion.Euler(0f, yaw, 0f) * Vector3.forward * 0.05f, turn);
            }

            zoomText.text = $"{zoomNow:0.0}×";
            dialFill.style.width = Length.Percent(100f * Mathf.InverseLerp(0f, Mathf.Log(selfie ? SelfieMost : MostZoom), Mathf.Log(Mathf.Max(1f, zoomNow))));
            var place = w.Place.Kind == PlaceKind.City ? Guide.PlaceName(w.District) : w.Place.Name;
            var zone = Guide.ZoneAt(w, w.Player.Position);
            var here = zone != "" && zone != place ? $"{place}・{zone}" : place;
            if (where.text != here) where.text = here;
            var now = $"{Game.State.DateLabel}　{WorldClock.Label(w.Clock.Minutes)}";
            if (when.text != now) when.text = now;

            look -= dt;
            if (look <= 0f)
            {
                look = 0.12f;
                Guide.Subjects(w, subjects);
                Search(cam);
            }
            Focus(cam, dt);
        }

        // 自拍：相机举在主角前面，两个人看镜头。后面有墙就近一点。
        void Selfie(Camera cam, float dt)
        {
            var w = World;
            var me = w.Player;
            var mid = me.Position + Vector3.up * me.Figure.Height * 0.84f;
            var friend = w.Companion;
            var far = 2.15f / zoomNow;
            if (friend != null && Vector3.Distance(friend.Position, me.Position) < 2.6f)
            {
                var to = friend.Position + Vector3.up * friend.Figure.Height * 0.84f;
                mid = Vector3.Lerp(mid, to, 0.42f);
                far += Vector3.Distance(friend.Position, me.Position) * 0.55f;
            }
            var back = Quaternion.Euler(-above, me.Yaw + around, 0f) * Vector3.forward;
            if (Physics.SphereCast(mid, 0.14f, back, out var hit, far, 1 << OpenWorld.WorldLayer, QueryTriggerInteraction.Ignore)) far = Mathf.Max(0.5f, hit.distance - 0.05f);
            var at = mid + back * far;
            cam.transform.SetPositionAndRotation(at, Quaternion.LookRotation(mid - at + Vector3.up * 0.02f));
            me.Figure.LookAt(at);
            if (friend != null) friend.Attention = at;
            if (Guide.Poses[poseAt].Id == null) return;
            posing -= dt;
            if (posing <= 0f) Act();
        }

        // 画面里认得出来的有哪些，准星最近的那个对上焦。
        void Search(Camera cam)
        {
            inFrame.Clear();
            PhotoSubject best = null;
            var score = float.MaxValue;
            var tan = Mathf.Tan(cam.fieldOfView * 0.5f * Mathf.Deg2Rad);
            var from = cam.transform.position;
            foreach (var s in subjects)
            {
                float off;
                if (s.Facing.HasValue)
                {
                    var away = s.At - from;
                    away.y = 0f;
                    if (away.magnitude > 4.5f || Mathf.Abs(Mathf.DeltaAngle(cam.transform.eulerAngles.y, s.Facing.Value)) > 32f) continue;
                    off = 0.34f;     // 框得住具体的东西就先说那个
                }
                else
                {
                    var v = cam.WorldToViewportPoint(s.At);
                    if (v.z < 0.3f || v.x < 0.06f || v.x > 0.94f || v.y < 0.06f || v.y > 0.94f) continue;
                    if (s.Size / (2f * v.z * tan) < LeastShare || !s.Wanted && v.z > FarSight) continue;
                    if (Physics.Linecast(from, s.At, out var hit, 1 << OpenWorld.WorldLayer, QueryTriggerInteraction.Ignore)
                        && (hit.point - s.At).magnitude > Mathf.Max(1.3f, s.Size * 0.75f)) continue;
                    off = new Vector2((v.x - 0.5f) * cam.aspect, v.y - 0.5f).magnitude;
                }
                inFrame.Add(s);
                if (s.Wanted) off -= 0.2f;
                if (aim != null && s.Id == aim.Id) off -= 0.05f;                         // 别在两个中间来回跳
                if (off >= score) continue;
                score = off;
                best = s;
            }
            if (best == null || aim == null || best.Id != aim.Id)
            {
                if (best != null) Game.Audio.Sfx("cursor", 0.3f);
                focused = 0f;
            }
            aim = best;
        }

        // 对焦框：滑到对象上，收紧到它的大小；什么都没有时停在正中。
        void Focus(Camera cam, float dt)
        {
            var size = new Vector2(190f, 150f);
            var layer = Root.layout.size;
            if (float.IsNaN(layer.x) || layer.x <= 0f) return;
            var at = layer * 0.5f;
            if (aim != null && !aim.Facing.HasValue && WorldUi.Project(Root, cam, aim.At, out var on))
            {
                var tall = Mathf.Clamp(layer.y * aim.Size / (2f * Vector3.Distance(cam.transform.position, aim.At) * Mathf.Tan(cam.fieldOfView * 0.5f * Mathf.Deg2Rad)), 84f, 520f);
                at = on;
                size = new Vector2(Mathf.Max(tall * 0.82f, 96f), tall);
            }
            else if (aim != null) size = new Vector2(720f, 420f);
            focused = Mathf.MoveTowards(focused, 1f, dt * 5f);
            var k = shown == null ? 1f : 1f - Mathf.Exp(-16f * dt);
            var was = focus.layout;
            if (float.IsNaN(was.width) || shown == null && aim != null) was = new Rect(at - size, size * 2f);
            var box = new Rect(Vector2.Lerp(was.center, at, k) - Vector2.Lerp(was.size, size, k) * 0.5f, Vector2.Lerp(was.size, size, k));
            focus.style.left = box.x;
            focus.style.top = box.y;
            focus.style.width = box.width;
            focus.style.height = box.height;
            // 名字写在框下面；框太靠下就写到上面，靠边时往里收，不压着按键说明。
            var tag = focusName.parent;
            var wide = float.IsNaN(tag.layout.width) ? 0f : tag.layout.width * 0.5f + 48f;
            focus.EnableInClassList("is-low", box.yMax > layer.y - 200f);
            tag.style.left = Mathf.Clamp(box.center.x, wide, layer.x - wide) - box.x;
            Ui.Show(focus, true);
            focus.style.opacity = 1f;
            if (shown != aim || shown != null && focusName.text != shown.Name)
            {
                shown = aim;
                focus.EnableInClassList("is-on", aim != null);
                focus.EnableInClassList("is-wanted", aim != null && aim.Wanted);
                focusName.text = aim?.Name ?? "";
                Ui.Show(focusTag, aim != null && aim.Wanted);
                Ui.Show(focusName.parent, aim != null);
                focus.MarkDirtyRepaint();
            }
            if (aim == null) return;
            var far = aim.Facing.HasValue ? "" : $"{Vector3.Distance(cam.transform.position, aim.At):0} m";
            if (focusFar.text != far) focusFar.text = far;
        }

        // ------------------------------------------------------------------ 画

        static void Thirds(MeshGenerationContext mgc)
        {
            var r = mgc.visualElement.contentRect;
            var p = mgc.painter2D;
            p.lineWidth = 2f;
            for (var pass = 0; pass < 2; pass++)
            {
                p.strokeColor = pass == 0 ? Color.black.WithAlpha(0.18f) : Color.white.WithAlpha(0.38f);
                var by = pass == 0 ? 2f : 0f;
                p.BeginPath();
                for (var i = 1; i < 3; i++)
                {
                    p.MoveTo(new Vector2(r.width * i / 3f + by, 0f));
                    p.LineTo(new Vector2(r.width * i / 3f + by, r.height));
                    p.MoveTo(new Vector2(0f, r.height * i / 3f + by));
                    p.LineTo(new Vector2(r.width, r.height * i / 3f + by));
                }
                p.Stroke();
            }
        }

        static void Frame(MeshGenerationContext mgc)
        {
            var r = mgc.visualElement.contentRect;
            Corners(mgc.painter2D, new Rect(r.x + 40f, r.y + 36f, r.width - 80f, r.height - 72f), 58f, 5f, Palette.Paper);
        }

        void Brackets(MeshGenerationContext mgc)
        {
            var r = mgc.visualElement.contentRect;
            var color = aim == null ? Palette.Paper.WithAlpha(0.7f) : aim.Wanted ? Palette.Green : Palette.Hex("#FFD23F");
            Corners(mgc.painter2D, r, Mathf.Min(30f, r.width * 0.24f), aim == null ? 3f : 5f, color);
            if (aim != null) return;
            var c = r.center;
            var p = mgc.painter2D;
            p.fillColor = color;
            p.BeginPath();
            p.Arc(c, 3f, Angle.Degrees(0f), Angle.Degrees(360f));
            p.Fill();
        }

        static void Corners(Painter2D p, Rect r, float arm, float line, Color color)
        {
            p.lineJoin = LineJoin.Miter;
            p.lineCap = LineCap.Butt;
            for (var pass = 0; pass < 2; pass++)
            {
                p.strokeColor = pass == 0 ? Color.black.WithAlpha(0.4f) : color;
                p.lineWidth = pass == 0 ? line + 3f : line;
                for (var i = 0; i < 4; i++)
                {
                    var at = new Vector2(i % 2 == 0 ? r.xMin : r.xMax, i < 2 ? r.yMin : r.yMax);
                    var x = new Vector2(i % 2 == 0 ? arm : -arm, 0f);
                    var y = new Vector2(0f, i < 2 ? arm : -arm);
                    p.BeginPath();
                    p.MoveTo(at + x);
                    p.LineTo(at);
                    p.LineTo(at + y);
                    p.Stroke();
                }
            }
        }

        // ------------------------------------------------------------------ 快门

        async Awaitable Shoot()
        {
            if (busy) return;
            busy = true;
            var w = World;
            Search(w.Camera);
            Game.Audio.Sfx("shutter");
            var got = new List<PhotoSubject>();
            if (aim != null) got.Add(aim);
            foreach (var s in inFrame)
                if (s.Wanted && s != aim) got.Add(s);

            var taken = Take(w.Camera);
            var entry = new AlbumModal.Photo
            {
                file = $"{DateTime.Now:yyyyMMdd_HHmmss_fff}", place = where.text, when = when.text,
                what = aim != null ? aim.Name : "",
            };
            var saving = AlbumModal.Keep(entry, taken);      // 先交出去存：马上收起相机，这张图就没了
            Print(taken, entry).Forget();
            foreach (var s in got) w.Report(new WorldEvent(Happen.Photo, s.Id));

            // 白一下；关了闪光的只暗一下。
            Ui.Show(flash, true);
            Ui.Bg(flash, Game.Settings.reduceFlash ? Color.black : Color.white);
            var from = Game.Settings.reduceFlash ? 0.35f : 0.9f;
            await Anim.Tween(0.26f, t => flash.style.opacity = from * (1f - t), Ease.OutCubic);
            Ui.Show(flash, false);
            await saving;
            busy = false;
            if (IsOpen) Count();
            else if (taken != null && taken != kept) UnityEngine.Object.Destroy(taken);
        }

        // 只拍 3D 画面，取景框不会进照片。
        static Texture2D Take(Camera cam)
        {
            var rt = RenderTexture.GetTemporary(Width, Height, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.Default, Mathf.Max(1, QualitySettings.antiAliasing));
            var was = cam.targetTexture;
            cam.targetTexture = rt;
            cam.Render();
            cam.targetTexture = was;
            var before = RenderTexture.active;
            RenderTexture.active = rt;
            var tex = new Texture2D(Width, Height, TextureFormat.RGB24, false) { name = "Photo", wrapMode = TextureWrapMode.Clamp };
            tex.ReadPixels(new Rect(0, 0, Width, Height), 0, 0, false);
            tex.Apply(false);
            RenderTexture.active = before;
            RenderTexture.ReleaseTemporary(rt);
            return tex;
        }

        // 一张相纸从下面弹上来，写着在哪拍的、拍到了什么，过一会儿收到右下角的相册里。
        async Awaitable Print(Texture2D tex, AlbumModal.Photo entry)
        {
            var id = ++printed;
            bool Gone() => id != printed;
            var old = kept;
            kept = tex;
            printImage.image = tex;
            printText.text = entry.what != "" ? $"{entry.what}　{entry.place}" : entry.place;
            Ui.Show(print, true);
            last.style.visibility = Visibility.Hidden;      // 相纸盖在右下角上，先让开
            await Anim.Tween(0.3f, t =>
            {
                if (Gone()) return;
                print.style.opacity = Mathf.Clamp01(t * 2f);
                Ui.Offset(print, 0f, (1f - t) * 260f);
                Ui.Turn(print, Mathf.LerpUnclamped(9f, 3f, t));
                Ui.Zoom(print, 1f);
            }, Ease.OutBack, Gone);
            await Anim.Wait(1.7f, Gone);
            if (!Gone())
            {
                lastImage.image = tex;
                last.style.visibility = StyleKeyword.Null;
            }
            if (old != null) UnityEngine.Object.Destroy(old);
            await Anim.Tween(0.24f, t =>
            {
                if (Gone()) return;
                print.style.opacity = 1f - t;
                Ui.Offset(print, 60f * t, 190f * t);
                Ui.Zoom(print, 1f - 0.55f * t);
            }, Ease.InCubic, Gone);
            if (!Gone()) Ui.Show(print, false);
        }

        // ------------------------------------------------------------------ 输入

        public override void HandleInput()
        {
            if (GameInput.Consume(Btn.Cancel) || WorldUi.Again(Btn.Snap)) { Close(); return; }
            var dt = Mathf.Min(Time.unscaledDeltaTime, 0.05f);
            var pad = GameInput.OnPad;
            // 拉近了就转得慢。
            var fine = selfie ? 1f : 1f / Mathf.Sqrt(zoomNow);
            var turn = GameInput.Look * (MouseTurn * (selfie ? 1f : 1f / zoomNow)) + GameInput.LookStick * (StickTurn * fine * dt);
            if (selfie)
            {
                around = Mathf.Clamp(around + turn.x, -75f, 75f);
                above = Mathf.Clamp(above + turn.y, -14f, 42f);
            }
            else
            {
                yaw += turn.x;
                pitch = Mathf.Clamp(pitch - turn.y, -72f, 70f);
            }
            var most = selfie ? SelfieMost : MostZoom;
            if (GameInput.ScrollY != 0f) zoom *= GameInput.ScrollY > 0f ? 1.18f : 1f / 1.18f;
            if (Mathf.Abs(GameInput.Move.y) > 0.25f) zoom *= Mathf.Exp(GameInput.Move.y * 1.5f * dt);
            zoom = Mathf.Clamp(zoom, 1f, most);

            if (GameInput.Consume(Btn.Interact) | GameInput.Consume(Btn.Confirm)) { Shoot().Forget(); return; }
            if (GameInput.Consume(Btn.Phone))
            {
                selfie = !selfie;
                Game.Audio.Sfx("whoosh", 0.4f);
                aim = null;
                zoom = 1f;
                Mode();
                return;
            }
            if (GameInput.Consume(Btn.Hide) || pad && GameInput.Consume(Btn.Up))
            {
                Ui.Show(thirds, thirds.resolvedStyle.display == DisplayStyle.None);
                Game.Audio.Sfx("cursor", 0.5f);
                return;
            }
            if (selfie)
            {
                var by = GameInput.Consume(Btn.Left) ? -1 : GameInput.Consume(Btn.Right) ? 1 : 0;
                if (by != 0)
                {
                    poseAt = (poseAt + by + Guide.Poses.Length) % Guide.Poses.Length;
                    Game.Audio.Sfx("cursor");
                    Name();
                    Act();
                    return;
                }
                var face = nav.Page();
                if (face != 0)
                {
                    lookAt = (lookAt + face + Looks.Length) % Looks.Length;
                    Game.Audio.Sfx("cursor");
                    Name();
                    Express();
                    return;
                }
            }
            if (!pad && GameInput.Consume(Btn.Log) || pad && GameInput.Consume(Btn.Auto)) album.Open();
        }

        protected override void OnRegain()
        {
            nav.Reset();
            // 相册里可能删掉了最近这张。
            lastImage.image = null;
            if (kept != null) UnityEngine.Object.Destroy(kept);
            kept = null;
            Away();
            Count();
        }

        // 相纸收掉，不等它演完。
        void Away()
        {
            printed++;
            Ui.Show(print, false);
            last.style.visibility = StyleKeyword.Null;
        }
    }
}
