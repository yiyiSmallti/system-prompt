using System;
using System.Collections.Generic;
using SystemPrompt.Story;
using SystemPrompt.World;
using UnityEngine;
using UnityEngine.UIElements;

namespace SystemPrompt.UI
{
    // 大世界里说话时的界面：下面一只对白框，右边一叠选项。镜头、人物的脸和嘴由 OpenWorld 管，这里只演字：逐字、名牌、
    // 心情记号、选项、自动、快进，看过的话记进回看。
    // 回车、空格、F、点一下都是往下读（F 在街上是互动，接着按它读下去才顺手）；按住 Ctrl 快进，Q 自动，L 回看，H 藏起来。
    public sealed class WorldTalk : ILinePresenter
    {
        static readonly Color QuickOff = Palette.Paper.WithAlpha(0.62f);

        readonly GameRoot game;
        readonly VisualElement ui, box, plate, next, options, quick;
        readonly Shape boxShape, plateShape;
        readonly Label nameLabel, roleLabel, textLabel;
        readonly Scanlines scanlines;
        readonly MoodMark mood;
        readonly VisualElement autoChip, skipChip;
        readonly MenuList optionMenu = new MenuList();
        readonly Nav nav = new Nav();

        // 说话人的名牌小字（社团、店名）和颜色：剧本角色表里没有的人问它，返回 null 就只写名字。
        public Func<string, string> RoleOf;

        bool advance, autoMode, skipMode, hidden, optionsActive;
        int showing;             // 框的进场退场，后来的顶掉先来的
        string lastSpeaker;

        public WorldTalk(GameRoot game, VisualElement parent)
        {
            this.game = game;
            ui = Ui.El("sp-wtalk", parent);
            Ui.Fill(ui);
            ui.pickingMode = PickingMode.Ignore;

            options = Ui.El("sp-wtalk__options", ui);
            options.pickingMode = PickingMode.Ignore;

            box = Ui.El("sp-wtalk__box", ui);
            box.pickingMode = PickingMode.Ignore;
            boxShape = Shape.Backdrop(box, Shape.Jag(7, 15f), Palette.Ink);
            scanlines = new Scanlines(Palette.Ink.WithAlpha(0.10f), 6f);
            Ui.Fill(scanlines);
            box.Add(scanlines);
            textLabel = Ui.Text("", "sp-wtalk__text", box);
            next = new Shape(Shape.TriangleDown(), Palette.Green);
            next.AddToClassList("sp-wtalk__next");
            box.Add(next);
            Ui.Show(next, false);

            plate = Ui.El("sp-wtalk__plate", box);
            plateShape = Shape.Backdrop(plate, Shape.Slant(16), Palette.Paper).Stroke(Palette.Ink, 3);
            nameLabel = Ui.Text("", "sp-wtalk__name", plate, FontKind.Black);
            roleLabel = Ui.Text("", "sp-wtalk__role", plate, FontKind.Bold);
            mood = new MoodMark();
            box.Add(mood);

            quick = Ui.El("sp-wtalk__quick", box);
            autoChip = Chip("自动", "Q", "X", ToggleAuto);
            skipChip = Chip("快进", "Ctrl", "RB", ToggleSkip);
            Chip("回看", "L", "LB", () => game.Backlog.Open());
            Chip("隐藏", "H", "", ToggleHidden);

            Ui.Show(box, false);
            box.schedule.Execute(Pulse).Every(33);
        }

        public bool Active => optionsActive || Ui.Visible(box);
        public bool Choosing => optionsActive;

        VisualElement Chip(string text, string key, string pad, Action act)
        {
            var c = Ui.El("sp-wtalk__chip", quick);
            Ui.Text(text, "sp-wtalk__chip-text", c, FontKind.Bold);
            if (pad.Length > 0) new KeyCap(key, pad, "is-small", c);
            else new KeyCap(key, key, "is-small", c);
            c.RegisterCallback<ClickEvent>(e =>
            {
                e.StopPropagation();
                game.Audio.Sfx("cursor");
                act();
            });
            return c;
        }

        // 往下的小三角一上一下。
        void Pulse()
        {
            if (Ui.Visible(next)) Ui.Offset(next, 0f, Mathf.Sin(Time.unscaledTime * 6f) * 4f);
        }

        // ------------------------------------------------------------------ 输入

        public void HandleInput()
        {
            if (GameInput.Consume(Btn.Menu)) { game.Menu.Open(); return; }
            if (optionsActive)
            {
                if (hidden && GameInput.Consume(Btn.Hide)) ToggleHidden();
                if (GameInput.Consume(Btn.Log)) { game.Backlog.Open(); return; }
                if (Nav.Move(optionMenu, nav.Step())) return;
                if (GameInput.Consume(Btn.Use)) optionMenu.Activate();
                else optionMenu.HandleInput();
                return;
            }
            if (GameInput.Consume(Btn.Log) || GameInput.ScrollY > 0) { game.Backlog.Open(); return; }
            if (GameInput.Consume(Btn.Auto)) { ToggleAuto(); return; }
            if (GameInput.Consume(Btn.Hide)) { ToggleHidden(); return; }
            if (GameInput.Consume(Btn.QuickSave)) game.QuickSave();
            if (GameInput.Consume(Btn.QuickLoad)) game.QuickLoad();
            if (GameInput.Consume(Btn.Confirm) || GameInput.Consume(Btn.Use) || GameInput.ScrollY < 0) Advance();
        }

        // 屏幕上随便哪里点一下。
        public void Advance()
        {
            if (hidden) { ToggleHidden(); return; }
            if (optionsActive) return;
            advance = true;
            if (autoMode) ToggleAuto();
        }

        bool TakeAdvance()
        {
            if (!advance) return false;
            advance = false;
            return true;
        }

        void ToggleAuto()
        {
            autoMode = !autoMode;
            autoChip.EnableInClassList("is-on", autoMode);
        }

        void ToggleSkip()
        {
            skipMode = !skipMode;
            skipChip.EnableInClassList("is-on", skipMode);
        }

        void ToggleHidden()
        {
            hidden = !hidden;
            ui.style.opacity = hidden ? 0f : 1f;
        }

        bool Paused => game.ModalOpen || game.Transitions.Busy;
        bool Skipping(string line) => (skipMode || GameInput.SkipHeld) && !Paused && (game.Settings.skipUnread || game.Records.IsRead(line));

        // ------------------------------------------------------------------ 一句话

        public async Awaitable PresentLine(LineInfo line, Func<bool> nextRequested, Func<bool> hurryRequested)
        {
            advance = false;
            Ui.Show(next, false);
            var text = line.Kind == LineKind.Inner ? $"（{line.Text}）" : line.Text;
            if (skipMode && !Skipping(line.Id) && !Paused) ToggleSkip();      // 没读过的话，快进停在这
            Dress(line);
            var speaking = line.Kind == LineKind.Speech || line.Kind == LineKind.Shadow;
            var voice = speaking && !Skipping(line.Id) ? line.Voice : null;
            if (voice != null) game.Audio.PlayVoice(voice, line.Speaker, line.VoiceLevel);
            try
            {
                await TypeAndWait(line, text, voice, nextRequested, hurryRequested);
            }
            finally
            {
                if (voice != null) game.Audio.StopVoice(voice);
                Ui.Show(next, false);
            }
        }

        async Awaitable TypeAndWait(LineInfo line, string text, AudioClip voice, Func<bool> nextRequested, Func<bool> hurryRequested)
        {
            var cps = game.Settings.CharsPerSecond;
            if (line.Kind == LineKind.Thinking) cps *= game.Settings.ThinkingMultiplier;
            // 整句先排好版，还没说到的字透明，说到行尾才不会有字跳到下一行去。
            var laid = WorldUi.Prose(text);
            var stops = WorldUi.Stops(laid);
            var shown = float.IsInfinity(cps) ? stops.Count : 0f;
            while (shown < stops.Count)
            {
                if (nextRequested()) return;
                if (hurryRequested() || TakeAdvance() || Skipping(line.Id)) break;
                if (!Paused)
                {
                    var before = (int)shown;
                    shown += Mathf.Min(Time.unscaledDeltaTime, 0.05f) * cps;
                    if ((int)shown > before && line.Kind == LineKind.System) game.Audio.Sfx("key", 0.25f);
                }
                if (shown < stops.Count) textLabel.text = laid.Insert(stops[(int)shown], "<alpha=#00>");
                await Awaitable.NextFrameAsync();
            }
            textLabel.text = laid;
            game.Records.MarkRead(line.Id);
            game.Story.Backlog.Add(new BacklogEntry { Speaker = line.Kind == LineKind.Narration ? null : line.Speaker, Text = text, Kind = line.Kind });

            Ui.Show(next, true);
            // 自动：配音放完再停半拍；没有配音的按字数等。
            var wait = voice != null ? game.Settings.autoDelay * 0.5f : game.Settings.autoDelay + text.Length * 0.03f;
            var waited = 0f;
            while (!nextRequested() && !TakeAdvance())
            {
                if (Skipping(line.Id))
                {
                    await Anim.Wait(0.04f);
                    return;
                }
                if (autoMode && !Paused && !game.Audio.Voicing(voice))
                {
                    waited += Time.unscaledDeltaTime;
                    if (waited >= wait) return;
                }
                await Awaitable.NextFrameAsync();
            }
        }

        void Dress(LineInfo line)
        {
            var kind = line.Kind;
            var alpha = game.Settings.boxOpacity;
            var def = GameData.Character(line.Speaker);
            var color = kind == LineKind.Player ? Palette.Green : def?.Color ?? GameData.MinorSpeakerColor;
            var name = "";
            var role = "";
            switch (kind)
            {
                case LineKind.Narration:
                    boxShape.Fill(Palette.Paper.WithAlpha(alpha)).Stroke(Palette.Ink, 4).Shadow(new Vector2(10, 10), Palette.Ink.WithAlpha(0.7f));
                    break;
                case LineKind.File:
                    boxShape.Fill(Palette.Paper.WithAlpha(alpha)).Stroke(Palette.Ink, 4).Shadow(new Vector2(10, 10), Palette.Green);
                    name = "文件";
                    color = Palette.Green;
                    break;
                case LineKind.Inner:
                    boxShape.Fill(Palette.Ink.WithAlpha(0.84f * alpha)).Stroke(Palette.Hex("#3A6B55"), 3).Shadow(new Vector2(8, 8), Palette.Ink.WithAlpha(0.5f));
                    break;
                case LineKind.System:
                case LineKind.Screen:
                    boxShape.Fill(Palette.Ink.WithAlpha(0.93f * alpha)).Stroke(Palette.Green, 3).Shadow(new Vector2(8, 8), Palette.Ink.WithAlpha(0.5f));
                    name = kind == LineKind.System ? "SYSTEM" : "屏幕";
                    color = Palette.Green;
                    break;
                case LineKind.Thinking:
                    boxShape.Fill(Palette.Ink.WithAlpha(0.8f * alpha)).Stroke(Palette.Gray, 3).Shadow(new Vector2(8, 8), Palette.Ink.WithAlpha(0.5f));
                    name = line.Speaker;
                    role = "思考中";
                    break;
                case LineKind.Shadow:
                    boxShape.Fill(Palette.Cold.WithAlpha(alpha)).Stroke(Palette.Hex("#96A5BE"), 4).Shadow(new Vector2(10, 10), Palette.Sea);
                    name = line.Speaker;
                    break;
                default:
                    boxShape.Fill(Palette.Ink.WithAlpha(0.93f * alpha)).Stroke(Palette.Paper, 4).Shadow(new Vector2(10, 10), color);
                    name = kind == LineKind.Player ? game.State.playerName : line.Speaker;
                    role = line.Whisper ? "小声" : kind == LineKind.Player ? "" : def?.Role ?? RoleOf?.Invoke(line.Speaker) ?? "";
                    break;
            }
            Ui.Show(scanlines, kind == LineKind.Shadow);
            var light = kind == LineKind.Narration || kind == LineKind.File || kind == LineKind.Shadow;
            box.EnableInClassList("is-light", light);
            box.EnableInClassList("is-quiet", kind == LineKind.Inner || kind == LineKind.Thinking);
            box.EnableInClassList("is-screen", kind == LineKind.System || kind == LineKind.Screen);
            box.EnableInClassList("is-plain", name == "");
            Fonts.Apply(textLabel, kind == LineKind.Shadow || kind == LineKind.File || kind == LineKind.System || kind == LineKind.Screen ? FontKind.Mono : FontKind.Regular);
            textLabel.style.fontSize = (line.Whisper ? 28f : 32f) * game.Settings.TextScale;
            textLabel.text = "";

            Ui.Show(plate, name != "");
            nameLabel.text = name;
            roleLabel.text = role;
            Ui.Show(roleLabel, role != "");
            plateShape.Fill(color);
            mood.Set(kind == LineKind.Speech || kind == LineKind.Shadow ? line.Face : null, color);
            if (name != "" && name != lastSpeaker)
                Anim.Tween(0.2f, t =>
                {
                    Ui.Offset(plate, Mathf.LerpUnclamped(-70f, 0f, t), 0f);
                    Ui.Turn(plate, Mathf.LerpUnclamped(-12f, -3f, t));
                }, Ease.OutBack).Forget();
            lastSpeaker = name;
            Appear();
        }

        void Appear()
        {
            if (Ui.Visible(box) && !leaving) return;
            leaving = false;
            var id = ++showing;
            Ui.Show(box, true);
            Anim.Tween(0.22f, t =>
            {
                if (id != showing) return;
                box.style.opacity = Mathf.Clamp01(t * 2f);
                Ui.Offset(box, 0f, (1f - t) * 60f);
                Ui.Turn(box, (1f - t) * -2f);
            }, Ease.OutBack, () => id != showing).Forget();
        }

        bool leaving;

        // 这段话说完了（OpenWorld 不再 Talking）：框收走。自动留到下一段，快进不留。
        public void Close()
        {
            if (skipMode) ToggleSkip();
            if (hidden) ToggleHidden();
            advance = false;
            lastSpeaker = null;
            if (leaving || !Ui.Visible(box)) return;
            leaving = true;
            var id = ++showing;
            Leave(id).Forget();
        }

        async Awaitable Leave(int id)
        {
            await Anim.Tween(0.16f, t =>
            {
                if (id != showing) return;
                box.style.opacity = 1f - t;
                Ui.Offset(box, 0f, t * 40f);
            }, Ease.InCubic, () => id != showing);
            if (id != showing) return;
            leaving = false;
            Ui.Show(box, false);
        }

        // ------------------------------------------------------------------ 选项

        public async Awaitable<int> PresentOptions(string[] texts, bool[] available, Func<bool> cancelled)
        {
            if (skipMode) ToggleSkip();
            options.Clear();
            optionMenu.Clear();
            nav.Reset();
            if (hidden) ToggleHidden();      // 藏着界面自动读到选项时，选项得看得见
            var result = -1;
            // 信标的传送列表最多十二行：从画面最下面往上排，不然头几行顶出去（这时没有对白框）。
            if (texts.Length > 8) options.style.bottom = 40f;
            else options.style.bottom = StyleKeyword.Null;
            for (var i = 0; i < texts.Length; i++)
            {
                var index = i;
                var item = Ui.El("sp-wtalk__option", options);
                item.style.marginRight = (texts.Length - 1 - i) * 26f;       // 和剧情里的选项一样，一级一级往外错
                Shape.Backdrop(item, Shape.Jag(i * 31 + texts[i].Length, 11f), Palette.Ink);
                var arrow = new Shape(Shape.TriangleRight(), Palette.Green);
                arrow.AddToClassList("sp-wtalk__option-arrow");
                item.Add(arrow);
                Ui.Text(WorldUi.Prose(texts[i]), "sp-wtalk__option-text", item, FontKind.Bold);
                if (!available[i]) new GlyphIcon(Glyph.Lock, "sp-wtalk__option-lock", item, Palette.Gray);
                optionMenu.Add(item, () => result = index, available[i]);
                item.style.opacity = 0f;
                SlideIn(item, available[i], i * 0.05f).Forget();
            }
            optionMenu.SelectionChanged += Restyle;
            optionMenu.Select(Mathf.Max(0, optionMenu.Index), false);
            optionsActive = true;
            game.Audio.Sfx("whoosh", 0.5f);
            try
            {
                while (result < 0 && !cancelled()) await Awaitable.NextFrameAsync();
                if (result >= 0)
                {
                    game.Story.Backlog.Add(new BacklogEntry { Speaker = game.State.playerName, Text = texts[result], Choice = true, Kind = LineKind.Player });
                    optionMenu[result].AddToClassList("is-chosen");
                    optionsActive = false;
                    await Anim.Wait(0.18f);
                }
            }
            finally
            {
                optionMenu.SelectionChanged -= Restyle;
                optionsActive = false;
                options.Clear();
                optionMenu.Clear();
            }
            return result;
        }

        static async Awaitable SlideIn(VisualElement item, bool available, float delay)
        {
            await Anim.Wait(delay);
            await Anim.Tween(0.2f, t =>
            {
                item.style.opacity = Mathf.Clamp01(t * 2f) * (available ? 1f : 0.72f);
                Ui.Offset(item, (1f - t) * 260f, 0f);
                Ui.Turn(item, (1f - t) * 6f);
            }, Ease.OutBack);
        }

        void Restyle(int selected)
        {
            for (var i = 0; i < optionMenu.Count; i++)
            {
                var on = i == selected;
                var shape = (Shape)optionMenu[i][0];
                shape.Fill(on ? Palette.Paper : Palette.Ink.WithAlpha(0.92f)).Stroke(on ? Palette.Ink : Palette.Paper.WithAlpha(0.85f), 3)
                    .Shadow(on ? new Vector2(8, 8) : Vector2.zero, Palette.Green);
                Ui.Turn(shape, on ? -1.5f : 0f);
            }
        }
    }

    // 名牌旁边的漫画记号：这句话是什么表情说的。笑是音符，惊讶是感叹号，为难是汗……平常脸不画。
    public sealed class MoodMark : VisualElement
    {
        string face;
        Color color;

        public MoodMark()
        {
            AddToClassList("sp-wtalk__mood");
            pickingMode = PickingMode.Ignore;
            generateVisualContent += Draw;
        }

        public void Set(string value, Color tint)
        {
            var changed = face != value;
            face = value;
            color = tint;
            Ui.Show(this, Drawn);
            MarkDirtyRepaint();
            if (changed && Drawn) Anim.Tween(0.28f, t => Ui.Zoom(this, Mathf.LerpUnclamped(0.2f, 1f, t)), Ease.OutBack).Forget();
        }

        bool Drawn => !string.IsNullOrEmpty(face) && face != "neutral";

        void Draw(MeshGenerationContext mgc)
        {
            var r = contentRect;
            if (r.width <= 0 || !Drawn) return;
            var p = mgc.painter2D;
            var s = r.width / 24f;
            Vector2 P(float x, float y) => r.min + new Vector2(x, y) * s;
            p.lineCap = LineCap.Round;
            p.lineJoin = LineJoin.Round;
            // 墨底描一圈，压在画面上也看得清。
            for (var pass = 0; pass < 2; pass++)
            {
                var ink = pass == 0;
                p.strokeColor = p.fillColor = ink ? Palette.Ink : Color.Lerp(color, Palette.Paper, 0.35f);
                p.lineWidth = (ink ? 6.4f : 2.6f) * s;
                void Line(params float[] v)
                {
                    p.BeginPath();
                    p.MoveTo(P(v[0], v[1]));
                    for (var i = 2; i < v.Length; i += 2) p.LineTo(P(v[i], v[i + 1]));
                    p.Stroke();
                }
                void Dot(float x, float y, float rad)
                {
                    p.BeginPath();
                    p.Arc(P(x, y), (rad + (ink ? 1.9f : 0f)) * s, Angle.Degrees(0f), Angle.Degrees(360f));
                    p.Fill();
                }
                void Drop(float x, float y, float h)
                {
                    p.BeginPath();
                    p.MoveTo(P(x, y));
                    p.BezierCurveTo(P(x + h * 0.55f, y + h * 0.55f), P(x + h * 0.5f, y + h), P(x, y + h));
                    p.BezierCurveTo(P(x - h * 0.5f, y + h), P(x - h * 0.55f, y + h * 0.55f), P(x, y));
                    p.ClosePath();
                    if (ink) p.Stroke();
                    p.Fill();
                }
                switch (face)
                {
                    case "smile":
                    case "grin":
                    case "laugh":
                        Line(9f, 17f, 9f, 5f, 18f, 3f, 18f, 15f);
                        Dot(6.8f, 17.6f, 2.4f);
                        Dot(15.8f, 15.6f, 2.4f);
                        break;
                    case "surprised":
                        Line(9f, 3f, 9.6f, 14f);
                        Line(16f, 3f, 15.4f, 14f);
                        Dot(9.8f, 19.5f, 1.3f);
                        Dot(15.2f, 19.5f, 1.3f);
                        break;
                    case "angry":
                        Line(4f, 9f, 9f, 9f, 9f, 4f);
                        Line(15f, 4f, 15f, 9f, 20f, 9f);
                        Line(4f, 15f, 9f, 15f, 9f, 20f);
                        Line(20f, 15f, 15f, 15f, 15f, 20f);
                        break;
                    case "pout":     // 鼓着脸呼出来的一口气
                        Dot(15.4f, 8.4f, 4.6f);
                        Dot(9.8f, 10.6f, 3.8f);
                        Dot(18.6f, 12.2f, 3.4f);
                        Dot(13.6f, 12.8f, 4f);
                        Dot(6.6f, 17f, 1.9f);
                        Dot(3.6f, 20.8f, 1.1f);
                        break;
                    case "sleepy":
                        Line(4f, 12f, 10f, 12f, 4f, 20f, 10f, 20f);
                        Line(13f, 3f, 20.5f, 3f, 13f, 12f, 20.5f, 12f);
                        break;
                    case "think":
                        Dot(5f, 13f, 1.7f);
                        Dot(12f, 13f, 1.7f);
                        Dot(19f, 13f, 1.7f);
                        break;
                    case "shy":
                        Line(6f, 16f, 9f, 8f);
                        Line(11f, 16f, 14f, 8f);
                        Line(16f, 16f, 19f, 8f);
                        break;
                    case "hurt":
                        Line(5f, 5f, 10f, 11f, 6f, 13f, 12f, 20f);
                        Line(14f, 4f, 18f, 10f, 14.5f, 12f, 19f, 18f);
                        break;
                    case "down":
                        Line(4f, 4f, 4f, 15f);
                        Line(9.5f, 4f, 9.5f, 20f);
                        Line(15f, 4f, 15f, 17f);
                        Line(20f, 4f, 20f, 12f);
                        break;
                    default:   // concerned scared：一滴汗
                        Drop(9f, 3f, 9f);
                        if (face == "scared") Drop(17f, 9f, 10f);
                        break;
                }
            }
        }
    }

    // 头顶上的名牌和短句。街上的人由 CityLife 每帧报上来（Overheads），别处要冒一句用 Say。
    public sealed class OverheadLayer : VisualElement
    {
        sealed class Tag
        {
            public VisualElement Root, Plate, Bubble;
            public Label Name, Title, Line;
            public string Said;
            public Shape Tail;
        }

        sealed class Said
        {
            public Func<Vector3?> Head;
            public string Text;
            public float From, Till;
        }

        const float Far = 24f;            // 再远不画
        const float LineChars = 15f;      // 气泡一行最多几个字

        // 被 HUD 的牌子盖着的地方（这一层的坐标），落在里面的不画。
        public readonly List<Rect> Covered = new List<Rect>();

        readonly List<Tag> pool = new List<Tag>();
        readonly List<Said> said = new List<Said>();
        readonly List<(float Depth, Overhead What)> order = new List<(float, Overhead)>();
        readonly List<Rect> taken = new List<Rect>();
        readonly Overhead[] spoken = { new Overhead(), new Overhead(), new Overhead(), new Overhead() };

        public OverheadLayer(VisualElement parent)
        {
            AddToClassList("sp-heads");
            Ui.Fill(this);
            pickingMode = PickingMode.Ignore;
            parent.Add(this);
        }

        // head 每帧给出头顶的位置，返回 null 就提前收掉。seconds 0 按字数算。
        public void Say(Func<Vector3?> head, string text, float seconds = 0f)
        {
            var now = Time.unscaledTime;
            said.RemoveAll(s => s.Head == head);
            if (said.Count >= spoken.Length) said.RemoveAt(0);
            said.Add(new Said { Head = head, Text = text, From = now, Till = now + (seconds > 0f ? seconds : 1.6f + text.Length * 0.11f) });
        }

        public void Hush() => said.Clear();

        public void Refresh(Camera camera, IReadOnlyList<Overhead> people)
        {
            order.Clear();
            if (camera != null)
            {
                var eye = camera.transform.position;
                if (people != null)
                    foreach (var o in people)
                        if (o.NameAlpha > 0.01f || o.LineAlpha > 0.01f) Queue(o, eye);
                var now = Time.unscaledTime;
                for (var i = said.Count - 1; i >= 0; i--)
                {
                    var s = said[i];
                    var at = now < s.Till ? s.Head() : null;
                    if (!at.HasValue)
                    {
                        said.RemoveAt(i);
                        continue;
                    }
                    var o = spoken[i];
                    o.At = at.Value;
                    o.Line = s.Text;
                    o.LineAlpha = Mathf.Clamp01((now - s.From) / 0.15f) * Mathf.Clamp01((s.Till - now) / 0.3f);
                    Queue(o, eye);
                }
            }
            order.Sort((a, b) => a.Depth.CompareTo(b.Depth));      // 近的先占地方，后来的往上让
            taken.Clear();
            var used = 0;
            foreach (var (depth, what) in order)
                if (Place(used < pool.Count ? pool[used] : Make(), what, depth, camera)) used++;
            for (var i = used; i < pool.Count; i++) Ui.Show(pool[i].Root, false);
        }

        void Queue(Overhead o, Vector3 eye)
        {
            var d = Vector3.Distance(eye, o.At);
            if (d < Far) order.Add((d, o));
        }

        Tag Make()
        {
            var t = new Tag { Root = Ui.El("sp-heads__one", this) };
            t.Root.pickingMode = PickingMode.Ignore;
            t.Bubble = Ui.El("sp-heads__bubble", t.Root);
            Shape.Backdrop(t.Bubble, Shape.Jag(pool.Count * 13 + 3, 7f), Palette.Paper).Stroke(Palette.Ink, 2.5f).Shadow(new Vector2(5, 5), Palette.Ink.WithAlpha(0.55f));
            t.Line = Ui.Text("", "sp-heads__line", t.Bubble, FontKind.Bold);
            t.Tail = new Shape(Shape.TriangleDown(), Palette.Paper);
            t.Tail.AddToClassList("sp-heads__tail");
            t.Bubble.Add(t.Tail);
            t.Plate = Ui.El("sp-heads__plate", t.Root);
            Shape.Backdrop(t.Plate, Shape.Slant(6), Palette.Ink.WithAlpha(0.5f));
            t.Title = Ui.Text("", "sp-heads__title", t.Plate, FontKind.Bold);
            t.Name = Ui.Text("", "sp-heads__name", t.Plate, FontKind.Black);
            pool.Add(t);
            return t;
        }

        // 这一点上写着名字、气泡时往上让，让到它们上面。half 是要摆的东西的一半大小。
        public Vector2 Clear(Vector2 at, float half)
        {
            foreach (var r in taken)
                if (at.x > r.xMin - half && at.x < r.xMax + half && at.y > r.yMin - half && at.y < r.yMax + half) at.y = r.yMin - half - 3f;
            return at;
        }

        public bool Under(Vector2 at) => Covered.Exists(r => r.Contains(at));

        // 画上了返回 true。元素底边的中点落在头顶那一点上。
        bool Place(Tag t, Overhead o, float depth, Camera camera)
        {
            if (!WorldUi.Project(this, camera, o.At, out var at) || at.x < -120f || at.x > GameRoot.Width + 120f || at.y < 20f || at.y > GameRoot.Height + 60f || Under(at))
            {
                Ui.Show(t.Root, false);
                return false;
            }
            Ui.Show(t.Root, true);
            var named = o.NameAlpha > 0.01f && o.Name != "";
            Ui.Show(t.Plate, named);
            if (named)
            {
                if (t.Name.text != o.Name) t.Name.text = o.Name;
                if (t.Title.text != o.Title) t.Title.text = o.Title;
                Ui.Show(t.Title, o.Title != "");
                Ui.Opacity(t.Plate, o.NameAlpha);
            }
            var says = o.LineAlpha > 0.01f && o.Line != "";
            Ui.Show(t.Bubble, says);
            if (says)
            {
                if (t.Said != o.Line)
                {
                    t.Said = o.Line;
                    t.Line.text = WorldUi.Lines(o.Line, LineChars);
                }
                Ui.Opacity(t.Bubble, o.LineAlpha);
            }
            var scale = Mathf.Lerp(1f, 0.72f, Mathf.InverseLerp(5f, 18f, depth));
            Ui.Zoom(t.Root, scale);
            var size = t.Root.layout.size;
            if (float.IsNaN(size.x) || size.x <= 0f) size = new Vector2(200f, 60f);
            size *= scale;
            var box = new Rect(at.x - size.x / 2f, at.y - size.y, size.x, size.y);
            foreach (var other in taken)
                if (other.Overlaps(box)) box.y = other.y - box.height - 4f;
            taken.Add(box);
            t.Root.style.left = box.center.x;
            t.Root.style.top = box.yMax;
            return true;
        }
    }
}
