using System.Collections.Generic;
using SystemPrompt.World;
using UnityEngine;
using UnityEngine.UIElements;

namespace SystemPrompt.UI
{
    // 委托册：左边一列委托，分进行中、可接、完成三页；右边一张纸写着选中的那一条：谁托的、什么事、走到哪一步、给什么，
    // 旁边贴一小块地图。回车追踪或取消，M 到地图上看。做完的步骤打勾，后面的步骤不剧透。
    public sealed class QuestModal : Modal
    {
        public override bool OwnStick => true;

        static readonly string[] Pages = { "进行中", "可接", "完成" };

        readonly WorldScreen screen;
        readonly MenuList menu = new MenuList { Styler = StyleRow };
        readonly Nav nav = new Nav();
        readonly VisualElement tabs, list, sheet, body, empty;
        readonly ScrollView scroll;
        readonly Label emptyText, planText;
        readonly VisualElement planBox;
        readonly MapView plan;
        readonly List<QuestDef> shown = new List<QuestDef>();
        int page;

        public QuestModal(GameRoot game, WorldScreen screen) : base(game, "sp-wpage sp-quests")
        {
            this.screen = screen;
            WorldUi.Heading(Root, "委托册", "REQUESTS");
            tabs = WorldUi.Tabs(Root, Pages, Turn, "sp-quests__tabs");
            scroll = WorldUi.Scroll(Root, "sp-quests__list");
            list = scroll.contentContainer;
            empty = Ui.El("sp-quests__empty", Root);
            new GlyphIcon(Glyph.Quest, "sp-quests__empty-icon", empty, Palette.Gray);
            emptyText = Ui.Text("", "sp-quests__empty-text", empty, FontKind.Bold);
            sheet = Ui.El("sp-sheet sp-quests__sheet", Root);
            Shape.Backdrop(sheet, Shape.Crooked(18), Palette.Paper).Stroke(Palette.Ink, 4).Shadow(new Vector2(16, 16), Palette.Green);
            body = Ui.El("sp-quests__body", sheet);
            planBox = Ui.El("sp-quests__plan");
            var frame = Ui.El("sp-quests__plan-frame", planBox);
            plan = new MapView("sp-quests__plan-view", frame) { Dark = false, Ground = Palette.Hex("#C9CBC1"), Outline = Shape.Crooked(9), Scale = 2.7f, MySize = 13f, Cone = false };
            var rim = new Shape(Shape.Crooked(9), Color.clear).Stroke(Palette.Ink, 4);
            Ui.Fill(rim);
            frame.Add(rim);
            planText = Ui.Text("", "sp-quests__plan-text", planBox, FontKind.Bold);
            Root.schedule.Execute(() =>
            {
                if (!IsOpen || planBox.parent == null) return;
                screen.Map.Paint(plan.Centre);
                plan.Refresh();
            }).Every(0);
            WorldUi.Hints(Root, "↑↓ 选择　Q E 换页　Enter 追踪　M 在地图上看　Esc 返回", "↑↓ 选择　LB RB 换页　A 追踪　Y 在地图上看　B 返回");
            menu.SelectionChanged += Detail;
        }

        protected override IEnumerable<VisualElement> Cascade => list.Children();

        protected override void OnOpen()
        {
            nav.Reset();
            var quests = Guide.Quests(Game);
            var start = Guide.Under(Game).Count > 0 || Guide.Open(Game).Count == 0 ? 0 : 1;
            Turn(start);
            var at = shown.FindIndex(q => q.Id == quests.Tracked);
            if (at > 0) menu.Select(at, false);
            Guide.Seen(Game);
        }

        void Turn(int to)
        {
            if (IsOpen && to != page) Game.Audio.Sfx("whoosh", 0.4f);
            page = Mathf.Clamp(to, 0, Pages.Length - 1);
            WorldUi.MarkTab(tabs, page);
            WorldUi.CountTab(tabs, 0, Guide.Under(Game).Count);
            WorldUi.CountTab(tabs, 1, Guide.Open(Game).Count);
            WorldUi.CountTab(tabs, 2, Guide.Finished(Game).Count);
            Fill();
        }

        void Fill()
        {
            shown.Clear();
            shown.AddRange(page == 0 ? Guide.Under(Game) : page == 1 ? Guide.Open(Game) : Guide.Finished(Game));
            menu.Clear();
            list.Clear();
            var tracked = Guide.Quests(Game).Tracked;
            foreach (var q in shown)
            {
                var row = Ui.El("sp-wrow", list);
                Shape.Backdrop(row, Shape.Slant(14), Palette.Ink);
                var mark = new GlyphIcon(page == 2 ? Glyph.Check : page == 1 ? Glyph.Quest : Glyph.Target, "sp-quests__mark", row,
                    page == 2 ? Palette.Green : page == 1 ? Palette.Hex("#FFD23F") : Palette.Green);
                mark.style.visibility = page != 0 || q.Id == tracked ? Visibility.Visible : Visibility.Hidden;
                mark.userData = page;
                var text = Ui.El("sp-wrow__text", row);
                Ui.Text(q.Title, "sp-wrow__name", text, FontKind.Black);
                Ui.Text($"{Guide.NpcName(q.Giver)}　{Guide.PlaceName(q.Area)}", "sp-wrow__sub", text, FontKind.Bold);
                if (q.Daily) Ui.Text("今日", "sp-wrow__tag", row, FontKind.Black);
                menu.Add(row, Act);
            }
            Ui.Show(empty, shown.Count == 0);
            Ui.Show(sheet, shown.Count > 0);
            emptyText.text = page == 0 ? "手上没有委托。\n街上头顶有黄色记号的人，可以去问问。" : page == 1 ? "现在没有新的委托。\n换个时段再转转。" : "还没有做完的委托。";
            if (menu.Index >= 0) Detail(menu.Index);
        }

        static void StyleRow(VisualElement item, bool on)
        {
            item.Q<Shape>().Fill(on ? Palette.Paper : Palette.Ink.WithAlpha(0.82f)).Shadow(on ? new Vector2(8, 8) : Vector2.zero, Palette.Green);
            Ui.Offset(item, on ? 18f : 0f, 0f);
            // 选中的那行是白纸，记号换深一号的颜色。
            var mark = item.Q<GlyphIcon>(null, "sp-quests__mark");
            var asking = (int)mark.userData == 1;
            mark.Tint = asking ? on ? Palette.Hex("#A87B00") : Palette.Hex("#FFD23F") : on ? Palette.Hex("#1F7F4E") : Palette.Green;
        }

        void Detail(int index)
        {
            if (index < 0 || index >= shown.Count) return;
            WorldUi.Reveal(scroll, menu[index]);
            var q = shown[index];
            var quests = Guide.Quests(Game);
            body.Clear();
            var top = Ui.El("sp-quests__top", body);
            Ui.Text(q.Title, "sp-quests__title", top, FontKind.Black);
            var facts = Ui.El("sp-facts", body);
            WorldUi.Fact(facts, Glyph.Body, Guide.NpcName(q.Giver));
            WorldUi.Fact(facts, Glyph.Map, Guide.PlaceName(q.Area));
            if (q.Slots.Length > 0) WorldUi.Fact(facts, Glyph.Clock, Guide.SlotLabels(q.Slots));
            if (q.Daily) WorldUi.Fact(facts, Glyph.Board, "今日委托");
            Ui.Text(WorldUi.Prose(q.Blurb), "sp-quests__blurb", body);

            var middle = Ui.El("sp-quests__middle", body);
            var steps = Ui.El("sp-quests__steps", middle);
            planBox.RemoveFromHierarchy();
            if (page != 2 && screen.Map.Preview(plan, q, out var by))
            {
                middle.Add(planBox);
                planText.text = WorldUi.Prose(by != "" ? by : Guide.PlaceName(Places.DistrictAt(new Vector3(plan.Centre.x, 0f, plan.Centre.y)).Key));
            }
            var done = page == 2;
            var at = page == 0 ? Guide.StepIndex(Game, q) : done ? q.Steps.Length : -1;
            if (page == 1) Ui.Text(WorldUi.Prose($"去找{Guide.NpcName(q.Giver)}聊聊。"), "sp-quests__todo", steps, FontKind.Bold);
            for (var i = 0; i < q.Steps.Length && i <= at; i++)
            {
                var step = q.Steps[i];
                var now = i == at;
                var row = Ui.El("sp-step" + (now ? " is-now" : ""), steps);
                new GlyphIcon(now ? Glyph.Target : Glyph.Check, "sp-step__mark", row, now ? Palette.Green : Palette.Gray);
                Ui.Text(WorldUi.Prose(step.Text), "sp-step__text", row, now ? FontKind.Black : FontKind.Regular);
                if (step.Count > 1) Ui.Text($"{(now ? Mathf.Min(quests.CountOf(q.Id), step.Count) : step.Count)}/{step.Count}", "sp-step__count", row, FontKind.MonoBold);
            }
            var hint = page == 0 ? quests.Hint(q.Id) : "";
            if (hint != "") Ui.Text(WorldUi.Prose(hint), "sp-step__hint", steps, FontKind.Bold);

            var bottom = Ui.El("sp-quests__bottom", body);
            Ui.Text("报酬", "sp-quests__label", bottom, FontKind.Black);
            WorldUi.Reward(Ui.El("sp-reward", bottom), q.Reward);
            if (page != 0) return;
            var on = quests.Tracked == q.Id;
            var button = ModalParts.Button(bottom, on ? "取消追踪" : "追踪", "sp-quests__track");
            WorldUi.Ready(button, true);
            button.RegisterCallback<ClickEvent>(e =>
            {
                e.StopPropagation();
                Game.Audio.Sfx("confirm");
                Act();
            });
        }

        void Act()
        {
            if (menu.Index < 0 || page != 0) return;
            var quests = Guide.Quests(Game);
            var id = shown[menu.Index].Id;
            quests.Tracked = quests.Tracked == id ? "" : id;
            var at = menu.Index;
            Fill();
            menu.Select(at, false);
        }

        void OnMap()
        {
            if (menu.Index < 0 || page == 2) return;
            var q = shown[menu.Index];
            Close();
            screen.Map.OpenAt(q);
        }

        public override void HandleInput()
        {
            if (GameInput.Consume(Btn.Cancel) || WorldUi.Again(Btn.Quests)) { Close(); return; }
            var turn = nav.Page();
            if (turn != 0) { Turn((page + turn + Pages.Length) % Pages.Length); return; }
            if (WorldUi.Again(Btn.Map) || GameInput.OnPad && GameInput.Consume(Btn.Phone)) { OnMap(); return; }
            if (GameInput.ScrollY != 0f) { menu.Move(GameInput.ScrollY > 0f ? -1 : 1); return; }
            if (Nav.Move(menu, nav.Step())) return;
            menu.HandleInput();
        }
    }
}
