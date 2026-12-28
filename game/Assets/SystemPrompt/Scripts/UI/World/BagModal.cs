using System;
using System.Collections.Generic;
using SystemPrompt.Battle;
using SystemPrompt.World;
using UnityEngine;
using UnityEngine.UIElements;

namespace SystemPrompt.UI
{
    // 背包：按 ItemKind 分页，左边一格一格，右边一张纸写着选中的那件。吃的选给谁吃（满的、不能用的写明原因），礼物选送给谁，
    // 装备那一页先选人：上面是他身上的三件，选中一件就列出换上以后每项数值怎么变，回车换上，已经穿着的再按一次脱下来。
    public sealed class BagModal : Modal
    {
        public override bool OwnStick => true;

        const int Columns = 5;
        static readonly ItemKind[] Kinds = (ItemKind[])Enum.GetValues(typeof(ItemKind));

        readonly WorldScreen screen;
        readonly MenuList menu = new MenuList { Styler = StyleTile, Columns = Columns, ClickPicks = true };
        readonly MenuList targets = new MenuList { Styler = StyleTarget, Horizontal = true };
        readonly Nav nav = new Nav();
        readonly VisualElement tabs, grid, sheet, facts, actions, picker, empty, wearer, faces, slots, stats, go, side;
        readonly ScrollView scroll;
        readonly ItemStage stage;
        readonly Label purse, name, kind, what, note, goText, why, emptyText, pickTitle;
        readonly List<(ItemDef Item, int Count)> items = new List<(ItemDef, int)>();
        readonly List<string> choices = new List<string>();
        int page, who;
        bool picking;

        public BagModal(GameRoot game, WorldScreen screen) : base(game, "sp-wpage sp-bag")
        {
            this.screen = screen;
            WorldUi.Heading(Root, "背包", "ITEMS");
            var names = new string[Kinds.Length];
            for (var i = 0; i < names.Length; i++) names[i] = Items.KindLabel(Kinds[i]);
            tabs = WorldUi.Tabs(Root, names, Turn, "sp-bag__tabs");
            var money = Ui.El("sp-shop__purse", Root);
            Shape.Backdrop(money, Shape.Slant(12), Palette.Ink).Stroke(Palette.Hex("#FFD23F"), 2);
            new GlyphIcon(Glyph.Token, "sp-shop__purse-icon", money, Palette.Hex("#FFD23F"));
            purse = Ui.Text("", "sp-shop__balance", money, FontKind.MonoBold);

            wearer = Ui.El("sp-bag__wearer", Root);
            faces = Ui.El("sp-bag__faces", wearer);
            slots = Ui.El("sp-bag__slots", wearer);

            scroll = WorldUi.Scroll(Root, "sp-bag__grid");
            grid = Ui.El("sp-bag__tiles", scroll.contentContainer);
            empty = Ui.El("sp-quests__empty", Root);
            new GlyphIcon(Glyph.Bag, "sp-quests__empty-icon", empty, Palette.Gray);
            emptyText = Ui.Text("", "sp-quests__empty-text", empty, FontKind.Bold);

            sheet = Ui.El("sp-sheet sp-bag__sheet", Root);
            Shape.Backdrop(sheet, Shape.Crooked(18), Palette.Paper).Stroke(Palette.Ink, 4).Shadow(new Vector2(16, 16), Palette.Green);
            var top = Ui.El("sp-bag__top", sheet);
            var view = Ui.El("sp-bag__view", top);
            var dots = new Halftone(Palette.Ink.WithAlpha(0.10f), 16f, 5f);
            Ui.Fill(dots);
            view.Add(dots);
            stage = new ItemStage("sp-bag__stage", view);
            side = Ui.El("sp-bag__side", top);
            kind = Ui.Text("", "sp-shop__kind", side, FontKind.Black);
            name = Ui.Text("", "sp-shop__name", side, FontKind.Black);
            what = Ui.Text("", "sp-shop__what", side, FontKind.Bold);
            note = Ui.Text("", "sp-shop__note", side);
            facts = Ui.El("sp-facts", side);
            stats = Ui.El("sp-bag__stats", sheet);
            picker = Ui.El("sp-bag__picker", sheet);
            pickTitle = Ui.Text("", "sp-bag__pick-title", sheet, FontKind.Black);
            pickTitle.PlaceBehind(picker);
            actions = Ui.El("sp-bag__actions", sheet);
            why = Ui.Text("", "sp-bag__why", actions, FontKind.Bold);
            go = ModalParts.Button(actions, "", "sp-bag__go");
            goText = go.Q<Label>();
            go.RegisterCallback<ClickEvent>(e =>
            {
                e.StopPropagation();
                Act();
            });
            WorldUi.Hints(Root, "↑↓←→ 选择　Q E 换页　Tab 换人　Enter 使用　Esc 返回", "↑↓←→ 选择　LB RB 换页　Y 换人　A 使用　B 返回");
            menu.SelectionChanged += i => Detail(i);
        }

        protected override IEnumerable<VisualElement> Cascade => grid.Children();

        protected override void OnOpen()
        {
            nav.Reset();
            who = 0;
            // 从有东西的第一页打开；上次看的那页还有东西就停在那。
            if (Items.Bag(Game.State, Kinds[page]).Count == 0)
                page = Mathf.Max(0, Array.FindIndex(Kinds, k => Items.Bag(Game.State, k).Count > 0));
            Turn(page);
        }

        protected override void OnClose() => stage.Shut();

        ItemKind Kind => Kinds[page];
        string Wearer => Game.State.party[Mathf.Clamp(who, 0, Game.State.party.Count - 1)];
        ItemDef Now => menu.Index >= 0 && menu.Index < items.Count ? items[menu.Index].Item : null;

        void Turn(int to)
        {
            if (IsOpen && to != page) Game.Audio.Sfx("whoosh", 0.4f);
            page = to;
            WorldUi.MarkTab(tabs, page);
            picking = false;
            Fill(0);
        }

        void Fill(int select)
        {
            var s = Game.State;
            purse.text = WorldUi.Tokens(s.tokens);
            var gear = Kind == ItemKind.Gear;
            Ui.Show(wearer, gear);
            scroll.EnableInClassList("is-gear", gear);
            sheet.EnableInClassList("is-gear", gear);
            if (gear) Dress();
            items.Clear();
            foreach (var x in Items.Bag(s, Kind))
                if (!gear || Equipment.Fits(Equipment.Find(x.Item.Id), Wearer)) items.Add(x);
            menu.Clear();
            grid.Clear();
            foreach (var (item, count) in items)
            {
                var tile = Ui.El("sp-tile", grid);
                Shape.Backdrop(tile, Shape.Crooked(8), Palette.Ink);
                ItemPicture.Icon(item, Ui.El("sp-tile__icon", tile));
                if (count > 1) Ui.Text(count.ToString(), "sp-tile__count", tile, FontKind.MonoBold);
                if (gear)
                {
                    var worn = Equipment.WornBy(s, item.Id);
                    if (worn.Count > 0)
                    {
                        var by = Ui.El("sp-tile__worn", tile);
                        foreach (var id in worn) GearSheet.Face(s, id, 34f, "sp-tile__worn-face", by);
                    }
                    new GlyphIcon(ItemPicture.SlotGlyph(Equipment.Find(item.Id).Slot), "sp-tile__slot", tile, Palette.Paper.WithAlpha(0.75f));
                }
                Ui.Text(item.Name, "sp-tile__name", tile, FontKind.Bold);
                menu.Add(tile, Act);
            }
            Ui.Show(empty, items.Count == 0);
            Ui.Show(sheet, items.Count > 0);
            emptyText.text = $"没有{Items.KindLabel(Kind)}类的东西。";
            if (items.Count > 0) menu.Select(Mathf.Clamp(select, 0, items.Count - 1), false);
        }

        static void StyleTile(VisualElement item, bool on)
        {
            item.Q<Shape>().Fill(on ? Palette.Paper : Palette.Ink.WithAlpha(0.8f)).Stroke(on ? Palette.Ink : Palette.Paper.WithAlpha(0.18f), on ? 3 : 2)
                .Shadow(on ? new Vector2(7, 7) : Vector2.zero, Palette.Green);
            Ui.Zoom(item, on ? 1.06f : 1f);
        }

        // 装备页上面一排：谁、身上三件。
        void Dress()
        {
            var s = Game.State;
            faces.Clear();
            for (var i = 0; i < s.party.Count; i++)
            {
                var index = i;
                var on = s.party[i] == Wearer;
                var f = Ui.El("sp-bag__face" + (on ? " is-on" : ""), faces);
                GearSheet.Face(s, s.party[i], 84f, null, f);
                var rim = new Shape(Shape.Box(), Color.clear).Stroke(on ? Palette.Green : Palette.Paper.WithAlpha(0.35f), on ? 5 : 2);
                Ui.Fill(rim);
                f.Add(rim);
                f.RegisterCallback<ClickEvent>(e =>
                {
                    e.StopPropagation();
                    Game.Audio.Sfx("cursor");
                    who = index;
                    Fill(0);
                });
            }
            slots.Clear();
            var m = s.Member(Wearer);
            var top = Ui.El("sp-bag__who", slots);
            Ui.Text(GearSheet.NameOf(s, Wearer), "sp-bag__who-name", top, FontKind.Black);
            Ui.Text($"Lv{m.level}", "sp-bag__who-level", top, FontKind.MonoBold);
            var row = Ui.El("sp-bag__worn", slots);
            foreach (GearSlot slot in Enum.GetValues(typeof(GearSlot)))
            {
                var g = Equipment.On(m, slot);
                var e = Ui.El("sp-bag__slot", row);
                Shape.Backdrop(e, Shape.Slant(9), Palette.Ink.WithAlpha(0.82f));
                new GlyphIcon(ItemPicture.SlotGlyph(slot), "sp-bag__slot-icon", e, g != null ? Palette.Green : Palette.Gray);
                Ui.Text(g?.Name ?? "没有装", "sp-bag__slot-name" + (g == null ? " is-none" : ""), e, FontKind.Bold);
            }
        }

        // ------------------------------------------------------------------ 右边那张纸

        void Detail(int index)
        {
            if (index < 0 || index >= items.Count) return;
            WorldUi.Reveal(scroll, menu[index], 30f);
            picking = false;
            var (item, count) = items[index];
            stage.Show(item);
            var g = Equipment.Find(item.Id);
            kind.text = g != null ? $"{Equipment.SlotLabel(g.Slot)}{(g.Who != null ? $"（{GearSheet.NameOf(Game.State, g.Who)}专用）" : "")}" : Items.KindLabel(item.Kind);
            kind.style.color = ItemPicture.KindInk(item);
            name.text = item.Name;
            what.text = WorldUi.Prose(item.Description);
            note.text = WorldUi.Prose(item.Note);
            facts.Clear();
            WorldUi.Fact(facts, Glyph.Bag, $"{count} 个");
            if (item.Price > 0 && item.Kind != ItemKind.Quest) WorldUi.Fact(facts, Glyph.Token, $"市价 {WorldUi.Tokens(item.Price)}");
            Ui.Show(stats, g != null);
            if (g != null)
            {
                var m = Game.State.Member(Wearer);
                var on = Equipment.On(m, g.Slot) == g;
                GearSheet.Fill(stats, m, g.Slot, on ? null : g.Id);
                var held = Equipment.Spare(Game.State, g.Id) <= 0 && !on ? Equipment.WornBy(Game.State, g.Id) : null;
                Offer(on ? "脱下" : "装上", held != null && held.Count > 0 ? $"现在在{GearSheet.NameOf(Game.State, held[0])}身上，会换过来。" : "", true);
                return;
            }
            switch (item.Kind)
            {
                case ItemKind.Consumable:
                    var refusal = Refusal(item);
                    if (refusal == null && !item.All) Choices("给谁？", Game.State.party);
                    else Offer("使用", refusal ?? "", refusal == null);
                    break;
                case ItemKind.Gift:
                    var to = Guide.Takers(screen.World);
                    if (to.Count > 0) Choices("送给谁？", to);
                    else Offer("送出去", "身边没有能送的人。", false);
                    break;
                case ItemKind.Quest:
                case ItemKind.Collect:
                    Offer(null, Guide.Quests(Game).UsedIn(item.Id), false);
                    break;
                case ItemKind.Latent:
                    var closed = MazeRun.Refusal(item.Id);
                    Offer("使用", closed ?? "", closed == null);
                    break;
                default:
                    Offer(null, Items.Refusal(Game.State, item, Wearer) ?? "", false);
                    break;
            }
        }

        // 全队都不能用才算不能用，原因说第一个人的。
        string Refusal(ItemDef item)
        {
            string first = null;
            foreach (var id in Game.State.party)
            {
                var no = Items.Refusal(Game.State, item, id);
                if (no == null) return null;
                first ??= no;
            }
            return first;
        }

        void Offer(string verb, string reason, bool can)
        {
            choices.Clear();
            sheet.EnableInClassList("is-plain", Kind != ItemKind.Gear);     // 下面没有别的内容，图就放大摆在上面
            Ui.Show(pickTitle, false);
            Ui.Show(picker, false);
            Ui.Show(actions, true);
            Ui.Show(go, verb != null);
            goText.text = verb ?? "";
            WorldUi.Ready(go, can);
            why.text = WorldUi.Prose(reason);
        }

        void Act()
        {
            var item = Now;
            if (item == null || picking) return;
            var s = Game.State;
            var g = Equipment.Find(item.Id);
            if (g != null)
            {
                if (Equipment.On(s.Member(Wearer), g.Slot) == g) Equipment.TakeOff(s, Wearer, g.Slot);
                else Equipment.Equip(s, Wearer, g.Id);
                Game.Audio.Sfx("slap", 0.6f);
                Fill(menu.Index);
                return;
            }
            if (choices.Count > 0) Pick();
            else if (item.Kind == ItemKind.Consumable && item.All && Refusal(item) == null) Finish(Items.Use(s, item.Id, Wearer));
            else if (item.Kind == ItemKind.Latent && MazeRun.Refusal(item.Id) == null)
            {
                Finish(MazeRun.Use(item.Id));
                if (item.Id == "reconnect") Close();      // 断线重连等背包关上才走，也免得再按一下白扣一个
            }
            else Refuse();
        }

        void Refuse()
        {
            Game.Audio.Sfx("crack", 0.5f);
            Anim.Tween(0.24f, t => Ui.Offset(why, Mathf.Sin(t * Mathf.PI * 4f) * 10f * (1f - t), 0f), Ease.Linear).Forget();
        }

        void Finish(string told)
        {
            if (string.IsNullOrEmpty(told)) { Refuse(); return; }
            Game.Audio.Sfx("heartbeat", 0.6f);
            Game.Notice(told);
            var at = menu.Index;
            picking = false;
            Fill(at);
        }

        // ------------------------------------------------------------------ 选人

        // 选中吃的、礼物时就把人列在下面；按回车才轮到选人，鼠标可以直接点。
        void Choices(string ask, List<string> people)
        {
            choices.Clear();
            sheet.EnableInClassList("is-plain", false);
            choices.AddRange(people);
            targets.Clear();
            picker.Clear();
            pickTitle.text = ask;
            Ui.Show(pickTitle, true);
            Ui.Show(picker, true);
            Ui.Show(actions, false);
            var item = Now;
            foreach (var id in choices)
            {
                var card = Ui.El("sp-target", picker);
                Shape.Backdrop(card, Shape.Slant(10), Palette.Hex("#E3E4DC"));
                GearSheet.Face(Game.State, id, 76f, "sp-target__face", card);
                var text = Ui.El("sp-target__text", card);
                Ui.Text(GearSheet.NameOf(Game.State, id), "sp-target__name", text, FontKind.Black);
                if (item.Kind == ItemKind.Consumable)
                {
                    var m = Game.State.Member(id);
                    var max = CombatStats.Of(m);
                    if (item.HealHp > 0) Meter(text, "HP", m.hp, max.MaxHp, item.HpFor(id), Palette.Green);
                    if (item.HealSp > 0) Meter(text, "SP", m.sp, max.MaxSp, item.HealSp, Palette.Sea);
                }
                else Ui.Text(Guide.GiftNote(Game, id), "sp-target__note", text, FontKind.Bold);
                var who = id;
                var no = item.Kind == ItemKind.Gift ? null : Items.Refusal(Game.State, item, id);
                if (no != null) Ui.Text(no, "sp-target__note", text, FontKind.Bold);
                targets.Add(card, () => Give(who), item.Kind == ItemKind.Gift ? Guide.CanGift(Game, id) : no == null);
            }
            targets.Deselect();
        }

        void Pick()
        {
            for (var i = 0; i < targets.Count; i++)
            {
                if (targets[i].ClassListContains("is-disabled")) continue;
                picking = true;
                targets.Select(i);
                return;
            }
            Game.Audio.Sfx("crack", 0.5f);
        }

        static void Meter(VisualElement parent, string label, int now, int max, int gain, Color color)
        {
            var row = Ui.El("sp-target__meter", parent);
            Ui.Text(label, "sp-target__meter-label", row, FontKind.MonoBold);
            var track = Ui.El("sp-target__track", row);
            var next = Ui.El("sp-target__fill", track);
            next.style.width = Length.Percent(100f * Mathf.Clamp01((float)(now + gain) / max));
            Ui.Bg(next, color.WithAlpha(0.45f));
            var fill = Ui.El("sp-target__fill", track);
            fill.style.width = Length.Percent(100f * Mathf.Clamp01((float)now / max));
            Ui.Bg(fill, color);
            Ui.Text($"{now}/{max}", "sp-target__meter-value", row, FontKind.MonoBold);
        }

        static void StyleTarget(VisualElement item, bool on)
        {
            item.Q<Shape>().Fill(on ? Palette.Ink : Palette.Hex("#E3E4DC")).Shadow(on ? new Vector2(6, 6) : Vector2.zero, Palette.Green);
        }

        void Give(string id)
        {
            var item = Now;
            if (item == null) return;
            if (item.Kind == ItemKind.Gift)
            {
                if (Guide.Gift(screen.World, item, id)) Close();
                else Refuse();
                return;
            }
            Finish(Items.Use(Game.State, item.Id, id));
        }

        void StopPicking()
        {
            picking = false;
            targets.Deselect();
        }

        public override void HandleInput()
        {
            if (picking)
            {
                if (GameInput.Consume(Btn.Cancel)) { Game.Audio.Sfx("cursor"); StopPicking(); return; }
                if (Nav.Move(targets, nav.Step())) return;
                targets.HandleInput();
                return;
            }
            if (GameInput.Consume(Btn.Cancel) || WorldUi.Again(Btn.Bag)) { Close(); return; }
            var turn = nav.Page();
            if (turn != 0) { Turn((page + turn + Kinds.Length) % Kinds.Length); return; }
            if (GameInput.Consume(Btn.Phone))
            {
                if (Kind != ItemKind.Gear || Game.State.party.Count < 2) return;
                who = (who + 1) % Game.State.party.Count;
                Game.Audio.Sfx("cursor");
                Fill(0);
                return;
            }
            if (GameInput.ScrollY != 0f) { menu.Move(GameInput.ScrollY > 0f ? -Columns : Columns); return; }
            if (Nav.Move(menu, nav.Step())) return;
            menu.HandleInput();
        }
    }
}
