using System.Collections.Generic;
using SystemPrompt.World;
using UnityEngine;
using UnityEngine.UIElements;

namespace SystemPrompt.UI
{
    // 委托板：今天贴着的小委托，一张一张钉在板上，事情、谁托的、给什么都写在纸上。选中的那张掀起来放大，回车揭下来就算接了；
    // 接过的盖「已接」，做完的盖「完成」。过了一天换一批（WorldSave.dailies，由委托模块贴）。
    public sealed class BoardModal : Modal
    {
        public override bool OwnStick => true;

        static readonly float[] Tilts = { -1.6f, 1.1f, -0.7f, 1.7f, -1.2f, 0.8f };
        static readonly Color[] Pins = { Palette.Red, Palette.Hex("#FFD23F"), Palette.Sea, Palette.Green };

        readonly WorldScreen screen;
        readonly MenuList menu = new MenuList { Columns = 4 };
        readonly Nav nav = new Nav();
        readonly ScrollView scroll;
        readonly VisualElement wall, empty;
        readonly Label left;
        readonly List<QuestDef> notes = new List<QuestDef>();

        public BoardModal(GameRoot game, WorldScreen screen) : base(game, "sp-wpage sp-board")
        {
            this.screen = screen;
            menu.Styler = Style;
            WorldUi.Heading(Root, "委托板", "NOTICE BOARD");
            left = Ui.Text("", "sp-board__left", Root, FontKind.Bold);
            var cork = Ui.El("sp-board__cork", Root);
            Shape.Backdrop(cork, Shape.Crooked(14), Palette.Hex("#23262F")).Stroke(Palette.Ink, 6).Shadow(new Vector2(14, 14), Palette.Green);
            var dots = new Halftone(Palette.Paper.WithAlpha(0.05f), 18f, 4f);
            Ui.Fill(dots);
            cork.Add(dots);
            scroll = WorldUi.Scroll(cork, "sp-board__scroll");
            wall = Ui.El("sp-board__wall", scroll.contentContainer);
            empty = Ui.El("sp-quests__empty", Root);
            new GlyphIcon(Glyph.Board, "sp-quests__empty-icon", empty, Palette.Gray);
            Ui.Text("今天的都被揭走了。明天早上会贴新的。", "sp-quests__empty-text", empty, FontKind.Bold);
            WorldUi.Hints(Root, "↑↓←→ 选择　Enter 揭下来　J 委托册　Esc 返回", "↑↓←→ 选择　A 揭下来　Y 委托册　B 返回");
            menu.SelectionChanged += i => WorldUi.Reveal(scroll, menu[i], 40f);
        }

        protected override IEnumerable<VisualElement> Cascade => wall.Children();

        protected override void OnOpen()
        {
            nav.Reset();
            Fill(0);
        }

        void Fill(int select)
        {
            notes.Clear();
            foreach (var id in Game.State.world.dailies)
            {
                var def = Guide.Def(id);
                if (def == null) Debug.LogError($"委托板上有不认识的委托 {id}");
                else notes.Add(def);
            }
            var quests = Guide.Quests(Game);
            menu.Clear();
            wall.Clear();
            var free = 0;
            for (var i = 0; i < notes.Count; i++)
            {
                var q = notes[i];
                bool done = quests.Done(q.Id), taken = quests.Active(q.Id);
                if (!done && !taken) free++;
                var card = Ui.El("sp-note" + (i % 2 == 1 ? " is-low" : "") + (done || taken ? " is-gone" : ""), wall);
                Ui.Turn(card, Tilts[i % Tilts.Length]);
                Shape.Backdrop(card, Shape.Crooked(9), Palette.Paper);
                var pin = new GlyphIcon(Glyph.None, "sp-note__pin", card);
                pin.generateVisualContent += Pin(Pins[i % Pins.Length]);
                Ui.Text(q.Title, "sp-note__title", card, FontKind.Black);
                var facts = Ui.El("sp-facts", card);
                WorldUi.Fact(facts, Glyph.Body, Guide.NpcName(q.Giver));
                WorldUi.Fact(facts, Glyph.Map, Guide.PlaceName(q.Area));
                Ui.Text(WorldUi.Prose(q.Blurb), "sp-note__blurb", card);
                var foot = Ui.El("sp-note__foot", card);
                WorldUi.Reward(Ui.El("sp-reward", foot), q.Reward);
                if (done || taken)
                {
                    var stamp = Ui.El("sp-note__stamp", card);
                    var ink = done ? Palette.Hex("#2E8F5C") : Palette.Red;
                    Shape.Backdrop(stamp, Shape.Crooked(6), Color.clear).Stroke(ink, 5);
                    Ui.Text(done ? "完成" : "已接", "sp-note__stamp-text", stamp, FontKind.Black).style.color = ink;
                }
                menu.Add(card, Take);
            }
            Ui.Show(empty, notes.Count == 0);
            left.text = notes.Count == 0 ? "" : free > 0 ? $"今天还有 {free} 张没人揭" : "今天的都揭过了";
            if (notes.Count > 0) menu.Select(Mathf.Clamp(select, 0, notes.Count - 1), false);
        }

        static System.Action<MeshGenerationContext> Pin(Color color) => mgc =>
        {
            var c = mgc.visualElement.contentRect.center;
            var p = mgc.painter2D;
            void Dot(Vector2 at, float r, Color fill)
            {
                p.fillColor = fill;
                p.BeginPath();
                p.Arc(at, r, Angle.Degrees(0f), Angle.Degrees(360f));
                p.Fill();
            }
            Dot(c + new Vector2(5f, 6f), 12f, Palette.Ink.WithAlpha(0.35f));
            Dot(c, 13f, Palette.Ink);
            Dot(c, 10f, color);
            Dot(c + new Vector2(-3f, -3f), 3f, Color.white.WithAlpha(0.8f));
        };

        void Style(VisualElement item, bool on)
        {
            item.Q<Shape>().Fill(on ? Color.white : Palette.Paper).Stroke(on ? Palette.Ink : Color.clear, on ? 4 : 0)
                .Shadow(on ? new Vector2(12, 14) : new Vector2(6, 7), on ? Palette.Green : Palette.Ink.WithAlpha(0.45f));
            Ui.Zoom(item, on ? 1.05f : 1f);
            item.EnableInClassList("is-on", on);
        }

        void Take()
        {
            if (menu.Index < 0) return;
            var q = notes[menu.Index];
            var quests = Guide.Quests(Game);
            if (quests.Done(q.Id) || quests.Active(q.Id))
            {
                Game.Audio.Sfx("crack", 0.4f);
                return;
            }
            // 深夜只接得了夜里的那几张：别的店关了、人也回家了，六点一到板上就换，接了也做不完
            if (Game.State.slot == "late_night" && !(q.Steps[0].Slots is string[] hours && System.Array.IndexOf(hours, "late_night") >= 0))
            {
                Game.Audio.Sfx("crack", 0.4f);
                Game.Notice("这个点找不到人了。天亮会换一批新的。");
                return;
            }
            quests.Start(q.Id);
            if (!quests.Active(q.Id)) return;
            Game.Audio.Sfx("slap", 0.7f);
            var at = menu.Index;
            Fill(at);
            var stamp = menu[at].Q(null, "sp-note__stamp");
            if (stamp == null) return;
            Anim.Tween(0.22f, t =>
            {
                stamp.style.opacity = Mathf.Clamp01(t * 2f);
                Ui.Zoom(stamp, Mathf.LerpUnclamped(2.1f, 1f, t));
            }, Ease.OutCubic).Forget();
        }

        public override void HandleInput()
        {
            if (GameInput.Consume(Btn.Cancel)) { Close(); return; }
            if (WorldUi.Again(Btn.Quests) || GameInput.OnPad && GameInput.Consume(Btn.Phone))
            {
                Close();
                screen.Quests.Open();
                return;
            }
            if (GameInput.ScrollY != 0f) { menu.Move(GameInput.ScrollY > 0f ? -menu.Columns : menu.Columns); return; }
            if (Nav.Move(menu, nav.Step())) return;
            menu.HandleInput();
        }
    }
}
