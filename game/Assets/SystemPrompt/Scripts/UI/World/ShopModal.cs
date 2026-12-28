using System.Collections.Generic;
using SystemPrompt.World;
using UnityEngine;
using UnityEngine.UIElements;

namespace SystemPrompt.UI
{
    // 商店：左边货架，右边一张大纸：转着的实物、说明、买几个、买完还剩多少钱；装备另外列出每个人换上以后的数值。
    // 第二页是卖：背包里店家肯收的东西。买不起、卖完了的照样能选来看，按下去店家会说一句。
    public sealed class ShopModal : Modal
    {
        public override bool OwnStick => true;

        static readonly string[] Pages = { "买", "卖" };

        sealed class Row
        {
            public ItemDef Item;
            public ShopItem Stock;     // 卖的那页是 null
            public int Price;
        }

        readonly WorldScreen screen;
        readonly MenuList menu = new MenuList { Styler = StyleRow, ClickPicks = true };
        readonly Nav nav = new Nav();
        readonly VisualElement tabs, list, sheet, facts, gear, faces, stats, buyLine, helloBox, empty;
        readonly ScrollView scroll;
        readonly ItemStage stage;
        readonly Label shopName, keeper, hello, name, kind, what, note, amount, total, balance, after, emptyText, gearNote, buyText;
        readonly VisualElement less, more, buy;
        readonly List<Row> rows = new List<Row>();
        ShopDef shop;
        int page, count = 1, who;
        int visit;      // 第几次开店，Run 靠它知道自己这一次关了没有

        public ShopModal(GameRoot game, WorldScreen screen) : base(game, "sp-wpage sp-shop")
        {
            this.screen = screen;
            var head = Ui.El("sp-whead sp-shop__head", Root);
            Shape.Backdrop(head, Shape.Slant(26), Palette.Ink).Shadow(new Vector2(10, 10), Palette.Green);
            shopName = Ui.Text("", "sp-whead__text", head, FontKind.Black);
            Ui.Text("SHOP", "sp-whead__tag", head, FontKind.MonoBold);
            helloBox = Ui.El("sp-shop__hello", Root);
            Shape.Backdrop(helloBox, Shape.Jag(5, 9f), Palette.Paper).Stroke(Palette.Ink, 3).Shadow(new Vector2(6, 6), Palette.Ink);
            keeper = Ui.Text("", "sp-shop__keeper", helloBox, FontKind.Black);
            hello = Ui.Text("", "sp-shop__line", helloBox, FontKind.Bold);
            tabs = WorldUi.Tabs(Root, Pages, Turn, "sp-shop__tabs");
            var purse = Ui.El("sp-shop__purse", Root);
            Shape.Backdrop(purse, Shape.Slant(12), Palette.Ink).Stroke(Palette.Hex("#FFD23F"), 2);
            new GlyphIcon(Glyph.Token, "sp-shop__purse-icon", purse, Palette.Hex("#FFD23F"));
            balance = Ui.Text("", "sp-shop__balance", purse, FontKind.MonoBold);
            scroll = WorldUi.Scroll(Root, "sp-shop__list");
            list = scroll.contentContainer;
            empty = Ui.El("sp-quests__empty", Root);
            new GlyphIcon(Glyph.Bag, "sp-quests__empty-icon", empty, Palette.Gray);
            emptyText = Ui.Text("", "sp-quests__empty-text", empty, FontKind.Bold);

            sheet = Ui.El("sp-sheet sp-shop__sheet", Root);
            Shape.Backdrop(sheet, Shape.Crooked(18), Palette.Paper).Stroke(Palette.Ink, 4).Shadow(new Vector2(16, 16), Palette.Green);
            var view = Ui.El("sp-shop__view", sheet);
            var dots = new Halftone(Palette.Ink.WithAlpha(0.10f), 16f, 5f);
            Ui.Fill(dots);
            view.Add(dots);
            stage = new ItemStage("sp-shop__stage", view);
            var side = Ui.El("sp-shop__side", sheet);
            kind = Ui.Text("", "sp-shop__kind", side, FontKind.Black);
            name = Ui.Text("", "sp-shop__name", side, FontKind.Black);
            what = Ui.Text("", "sp-shop__what", side, FontKind.Bold);
            note = Ui.Text("", "sp-shop__note", side);
            facts = Ui.El("sp-facts", side);

            gear = Ui.El("sp-shop__gear", sheet);
            faces = Ui.El("sp-shop__faces", gear);
            gearNote = Ui.Text("", "sp-shop__gear-note", gear, FontKind.Bold);
            stats = Ui.El("sp-shop__stats", gear);

            buyLine = Ui.El("sp-shop__buy", sheet);
            less = Step("−", -1);
            amount = Ui.Text("1", "sp-shop__amount", buyLine, FontKind.MonoBold);
            more = Step("+", 1);
            var sums = Ui.El("sp-shop__sums", buyLine);
            total = Ui.Text("", "sp-shop__total", sums, FontKind.MonoBold);
            after = Ui.Text("", "sp-shop__after", sums, FontKind.MonoBold);
            buy = ModalParts.Button(buyLine, "买下", "sp-shop__go");
            buyText = buy.Q<Label>();
            buy.RegisterCallback<ClickEvent>(e =>
            {
                e.StopPropagation();
                Deal();
            });
            WorldUi.Hints(Root, "↑↓ 选择　←→ 数量　Q E 买／卖　Tab 换人试　Enter 成交　Esc 离开", "↑↓ 选择　←→ 数量　LB RB 买／卖　Y 换人试　A 成交　B 离开");
            menu.SelectionChanged += i => Detail(i, true);
        }

        VisualElement Step(string text, int by)
        {
            var b = Ui.El("sp-shop__step", buyLine);
            Shape.Backdrop(b, Shape.Slant(6), Palette.Ink);
            Ui.Text(text, "sp-shop__step-text", b, FontKind.Black);
            b.RegisterCallback<ClickEvent>(e =>
            {
                e.StopPropagation();
                Count(count + by);
            });
            return b;
        }

        protected override IEnumerable<VisualElement> Cascade => list.Children();

        // 打开这家店，等玩家离开才回来（<<shop>> 之后剧本接着往下走）。
        public async Awaitable Run(ShopDef def)
        {
            if (def == null || IsOpen) return;
            shop = def;
            var mine = ++visit;
            Open();
            while (IsOpen && mine == visit) await Awaitable.NextFrameAsync();
        }

        protected override void OnOpen()
        {
            nav.Reset();
            who = 0;
            shopName.text = shop.Name;
            keeper.text = Guide.NpcName(shop.Keeper);
            Say(shop.Hello);
            page = 0;
            Turn(0);
        }

        protected override void OnClose()
        {
            stage.Shut();
        }

        void Say(string line)
        {
            hello.text = WorldUi.Prose(line);
            Ui.Show(helloBox, !string.IsNullOrEmpty(line));
            Anim.Tween(0.2f, t => Ui.Turn(helloBox, Mathf.LerpUnclamped(-4f, -1f, t)), Ease.OutBack).Forget();
        }

        void Turn(int to)
        {
            if (IsOpen && to != page) Game.Audio.Sfx("whoosh", 0.4f);
            page = to;
            WorldUi.MarkTab(tabs, page);
            Fill(0);
        }

        void Fill(int select)
        {
            rows.Clear();
            if (page == 0)
            {
                foreach (var s in shop.Stock)
                {
                    var item = Items.Find(s.Item);
                    if (item == null) Debug.LogError($"商店 {shop.Id} 的货架上有不认识的道具 {s.Item}");
                    else rows.Add(new Row { Item = item, Stock = s, Price = s.Price });
                }
            }
            else foreach (var (item, price) in Guide.Sellable(Game, shop)) rows.Add(new Row { Item = item, Price = price });

            menu.Clear();
            list.Clear();
            foreach (var r in rows)
            {
                var e = Ui.El("sp-wrow sp-shop__row", list);
                Shape.Backdrop(e, Shape.Slant(14), Palette.Ink);
                ItemPicture.Icon(r.Item, Ui.El("sp-wrow__icon", e));
                var text = Ui.El("sp-wrow__text", e);
                Ui.Text(r.Item.Name, "sp-wrow__name", text, FontKind.Black);
                Ui.Text(WorldUi.Prose(r.Item.Description), "sp-wrow__sub", text, FontKind.Bold);
                var left = r.Stock == null ? Game.State.ItemCount(r.Item.Id) : Guide.Left(Game, shop, r.Stock);
                var out0 = r.Stock != null && left == 0;
                var price = Ui.El("sp-shop__price", e);
                Ui.Text(out0 ? "今日售罄" : WorldUi.Tokens(r.Price), "sp-shop__price-text" + (out0 ? " is-out" : r.Stock != null && r.Price > Game.State.tokens ? " is-short" : ""), price, out0 ? FontKind.Black : FontKind.MonoBold);
                if (r.Stock == null) Ui.Text($"有 {left} 个", "sp-shop__left", price, FontKind.Bold);
                else if (left > 0 && r.Stock.PerDay > 0) Ui.Text($"今日剩 {left}", "sp-shop__left", price, FontKind.Bold);
                menu.Add(e, Deal);
            }
            Ui.Show(sheet, rows.Count > 0);
            Ui.Show(empty, rows.Count == 0);
            emptyText.text = page == 0 ? "货架空着。" : "没有店里肯收的东西。";
            balance.text = WorldUi.Tokens(Game.State.tokens);
            if (rows.Count > 0) menu.Select(Mathf.Clamp(select, 0, rows.Count - 1), false);
        }

        static void StyleRow(VisualElement item, bool on)
        {
            item.Q<Shape>().Fill(on ? Palette.Paper : Palette.Ink.WithAlpha(0.82f)).Shadow(on ? new Vector2(8, 8) : Vector2.zero, Palette.Green);
            Ui.Offset(item, on ? 18f : 0f, 0f);
        }

        Row Now => menu.Index >= 0 && menu.Index < rows.Count ? rows[menu.Index] : null;

        // 最多能买几个、卖几个。
        int Most(Row r)
        {
            if (r.Stock == null) return Guide.Spare(Game, r.Item);
            var left = Guide.Left(Game, shop, r.Stock);
            var afford = r.Price > 0 ? Game.State.tokens / r.Price : 99;
            return Mathf.Clamp(Mathf.Min(left < 0 ? 99 : left, afford), 0, 99);
        }

        void Detail(int index, bool fresh)
        {
            var r = Now;
            if (r == null) return;
            WorldUi.Reveal(scroll, menu[index]);
            if (fresh) count = 1;
            var item = r.Item;
            stage.Show(item);
            var g = Equipment.Find(item.Id);
            kind.text = g != null ? $"{Items.KindLabel(item.Kind)}・{Equipment.SlotLabel(g.Slot)}{(g.Who != null ? $"（{GearSheet.NameOf(Game.State, g.Who)}专用）" : "")}" : Items.KindLabel(item.Kind);
            kind.style.color = ItemPicture.KindInk(item);
            name.text = item.Name;
            what.text = WorldUi.Prose(item.Description);
            note.text = WorldUi.Prose(item.Note);
            facts.Clear();
            var have = Game.State.ItemCount(item.Id);
            WorldUi.Fact(facts, Glyph.Bag, have > 0 ? $"背包里有 {have} 个" : "背包里没有");
            Ui.Show(gear, g != null);
            sheet.EnableInClassList("is-gear", g != null);
            if (g != null) Try(g);
            Count(count);
        }

        List<string> Fitters(GearDef g) => Game.State.party.FindAll(id => Equipment.Fits(g, id));

        // 给谁试：脸排一行，选中的那位下面列数值。
        void Try(GearDef g)
        {
            var fit = Fitters(g);
            faces.Clear();
            stats.Clear();
            gearNote.text = fit.Count == 0 ? $"现在同行的人里没有人能装。" : "";
            Ui.Show(gearNote, fit.Count == 0);
            if (fit.Count == 0) return;
            who = (who % fit.Count + fit.Count) % fit.Count;
            for (var i = 0; i < fit.Count; i++)
            {
                var index = i;
                var on = i == who;
                var f = Ui.El("sp-shop__face" + (on ? " is-on" : ""), faces);
                GearSheet.Face(Game.State, fit[i], 64f, null, f);
                var rim = new Shape(Shape.Box(), Color.clear).Stroke(on ? Palette.Green : Palette.Hex("#C9CAC2"), on ? 5 : 3);
                Ui.Fill(rim);
                f.Add(rim);
                f.RegisterCallback<ClickEvent>(e =>
                {
                    e.StopPropagation();
                    who = index;
                    Game.Audio.Sfx("cursor");
                    Try(g);
                });
            }
            var m = Game.State.Member(fit[who]);
            var worn = Equipment.On(m, g.Slot);
            Ui.Text(worn == g ? "已经装着这件" : $"{GearSheet.NameOf(Game.State, m.id)}　{(worn == null ? "空手" : worn.Name)} → {g.Name}", "sp-shop__swap", faces, FontKind.Bold);
            GearSheet.Fill(stats, m, g.Slot, g.Id, true);
        }

        void Count(int to)
        {
            var r = Now;
            if (r == null) return;
            var most = Most(r);
            count = Mathf.Clamp(to, 1, Mathf.Max(1, most));
            amount.text = count.ToString();
            less.EnableInClassList("is-off", count <= 1);
            more.EnableInClassList("is-off", count >= most);
            var sum = r.Price * count;
            var selling = r.Stock == null;
            var soldOut = !selling && Guide.Left(Game, shop, r.Stock) == 0;
            total.text = soldOut ? "" : $"{(selling ? "+" : "−")}{WorldUi.Tokens(sum)}";
            var rest = Game.State.tokens + (selling ? sum : -sum);
            after.text = soldOut ? $"余额 {WorldUi.Tokens(Game.State.tokens)}" : rest < 0 ? $"余额 {WorldUi.Tokens(Game.State.tokens)}，还差 {WorldUi.Tokens(-rest)}" : $"余额 {WorldUi.Tokens(Game.State.tokens)} → {WorldUi.Tokens(rest)}";
            after.EnableInClassList("is-short", rest < 0 && !soldOut);
            buyText.text = selling ? "卖出" : soldOut ? "售罄" : rest < 0 ? "钱不够" : "买下";
            WorldUi.Ready(buy, most > 0);
        }

        void Deal()
        {
            var r = Now;
            if (r == null) return;
            if (Most(r) <= 0)
            {
                Game.Audio.Sfx("crack", 0.5f);
                Say(r.Stock == null ? "这件还穿在身上呢。" : Guide.Left(Game, shop, r.Stock) == 0 ? "今天的卖完了，明天再来。" : "钱好像不太够。");
                return;
            }
            var ok = r.Stock == null ? Guide.Sell(Game, shop, r.Item, count) : Guide.Buy(Game, shop, r.Stock, count);
            if (!ok)
            {
                Game.Audio.Sfx("crack", 0.5f);
                return;
            }
            Game.Audio.Sfx("coin");
            Say(r.Stock == null ? $"「{r.Item.Name}」我收下了。" : count > 1 ? $"「{r.Item.Name}」{count} 份，拿好。" : $"「{r.Item.Name}」，拿好。");
            var at = menu.Index;
            count = 1;
            Fill(at);
            Anim.Tween(0.3f, t => Ui.Zoom(balance, Mathf.Lerp(1.22f, 1f, t)), Ease.OutBack).Forget();
        }

        public override void HandleInput()
        {
            if (GameInput.Consume(Btn.Cancel)) { Close(); return; }
            var turn = nav.Page();
            if (turn != 0) { Turn(1 - page); return; }
            if (GameInput.Consume(Btn.Phone))
            {
                var g = Now != null ? Equipment.Find(Now.Item.Id) : null;
                if (g != null)
                {
                    who++;
                    Game.Audio.Sfx("cursor");
                    Try(g);
                }
                return;
            }
            var step = nav.Step();
            if (GameInput.Consume(Btn.Left) || step.x < 0) { Change(-1); return; }
            if (GameInput.Consume(Btn.Right) || step.x > 0) { Change(1); return; }
            if (GameInput.ScrollY != 0f) { menu.Move(GameInput.ScrollY > 0f ? -1 : 1); return; }
            if (Nav.Move(menu, step)) return;
            menu.HandleInput();
        }

        void Change(int by)
        {
            var before = count;
            Count(count + by);
            Game.Audio.Sfx(count == before ? "crack" : "cursor", count == before ? 0.3f : 1f);
        }
    }
}
