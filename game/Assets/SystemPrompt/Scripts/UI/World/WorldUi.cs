using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;
using SystemPrompt.World;
using UnityEngine;
using UnityEngine.UIElements;

namespace SystemPrompt.UI
{
    public enum Glyph
    {
        None, Map, Quest, Target, Bag, Camera, Phone, Shop, Food, Wifi, Board, Door, Cat, Sit, Talk, Look, Item, Stall, Chest, Lever,
        Note, Token, Weapon, Wear, Plugin, Gift, Star, Check, Lock, Clock, Home, School, Train, Boss, Heart, Up, Down, Body, Bolt,
    }

    // 大世界界面共用的小线条图标，24×24 格子，Painter2D 画。HUD、地图、背包、商店都用这一套。
    public static class Glyphs
    {
        // L 折线、C 闭合线、F 实心、O 圆圈、D 实心圆、A 圆弧（圆心 半径 起止角度），数字是格子坐标，y 向下。
        static readonly Dictionary<Glyph, (char Op, float[] V)[]> shapes = new Dictionary<Glyph, (char, float[])[]>
        {
            [Glyph.None] = Array.Empty<(char, float[])>(),
            [Glyph.Map] = Read("C 3 6 9 3.5 15 6 21 3.5 21 18 15 20.5 9 18 3 20.5; L 9 3.5 9 18; L 15 6 15 20.5"),
            [Glyph.Quest] = Read("C 5 3 19 3 19 21 5 21; L 12 7 12 13; D 12 16.8 1.5"),
            [Glyph.Target] = Read("F 12 2.5 21.5 12 12 21.5 2.5 12"),
            [Glyph.Bag] = Read("C 4 8 20 8 18.5 21 5.5 21; A 12 8 4 180 360"),
            [Glyph.Camera] = Read("C 3 8 7.5 8 9.5 5 14.5 5 16.5 8 21 8 21 19.5 3 19.5; O 12 13.5 3.8"),
            [Glyph.Phone] = Read("C 7 2.5 17 2.5 17 21.5 7 21.5; L 10.5 18.5 13.5 18.5"),
            [Glyph.Shop] = Read("L 4 10 4 20.5 20 20.5 20 10; F 4 4 20 4 22 10 2 10; L 10 20.5 10 14.5 14 14.5 14 20.5"),
            [Glyph.Food] = Read("F 3 12 21 12 17 20.5 7 20.5; L 9 3.5 8 6 9 8.8; L 14.5 3.5 13.5 6 14.5 8.8"),
            [Glyph.Wifi] = Read("A 12 18 4.8 225 315; A 12 18 9.4 225 315; A 12 18 14 225 315; D 12 18 1.9"),
            [Glyph.Board] = Read("C 3 4 21 4 21 19.5 3 19.5; F 6 7.5 11 7.5 11 13 6 13; L 14 8.5 18 8.5; L 14 12 18 12; L 6 16.3 18 16.3"),
            [Glyph.Door] = Read("L 6 21 6 3 18 3 18 21; D 14.6 12.5 1.4; L 3 21 21 21"),
            [Glyph.Cat] = Read("C 4 4 9 7.5 15 7.5 20 4 20 15 16 20 8 20 4 15; D 9 13.2 1.4; D 15 13.2 1.4"),
            [Glyph.Sit] = Read("L 7 3 7 21; L 7 13 17 13 17 21"),
            [Glyph.Talk] = Read("C 3 4 21 4 21 16 11 16 6.5 20.5 7 16 3 16; D 8 10 1.4; D 12 10 1.4; D 16 10 1.4"),
            [Glyph.Look] = Read("C 2 12 7 6.8 12 5.2 17 6.8 22 12 17 17.2 12 18.8 7 17.2; D 12 12 3"),
            [Glyph.Item] = Read("C 4 8 12 4 20 8 20 17 12 21 4 17; L 4 8 12 12 20 8; L 12 12 12 21"),
            [Glyph.Stall] = Read("F 5 4 19 4 22 9.5 2 9.5; L 4 9 4 20.5; L 20 9 20 20.5; L 4 14.5 20 14.5"),
            [Glyph.Chest] = Read("C 3 10 21 10 21 20 3 20; L 3 10 5 5 19 5 21 10; L 12 10 12 14"),
            [Glyph.Lever] = Read("L 5 20 19 20; L 11 20 16.5 7.5; D 17.5 5.5 2.6"),
            [Glyph.Note] = Read("C 5 3 15 3 19 7 19 21 5 21; L 8.5 10.5 15.5 10.5; L 8.5 14.5 15.5 14.5"),
            [Glyph.Token] = Read("O 12 12 9; C 12 7.2 16.8 12 12 16.8 7.2 12"),
            [Glyph.Weapon] = Read("F 19 2.5 21.5 5 10.5 16 8 13.5; L 5.5 11.5 12.5 18.5; L 3.5 20.5 8 16"),
            [Glyph.Wear] = Read("C 8 4 3.5 7 5.5 11.5 8 10.5 8 20.5 16 20.5 16 10.5 18.5 11.5 20.5 7 16 4 12 7"),
            [Glyph.Plugin] = Read("C 7 7 17 7 17 17 7 17; L 10 3 10 7; L 14 3 14 7; L 10 17 10 21; L 14 17 14 21; L 3 10 7 10; L 3 14 7 14; L 17 10 21 10; L 17 14 21 14"),
            [Glyph.Gift] = Read("C 4 10.5 20 10.5 20 20.5 4 20.5; C 3 6.5 21 6.5 21 10.5 3 10.5; L 12 6.5 12 20.5; L 8 2.8 12 6.5 16 2.8"),
            [Glyph.Star] = Read("F 12 2.5 14.8 9 21.8 9.6 16.5 14.2 18.1 21 12 17.4 5.9 21 7.5 14.2 2.2 9.6 9.2 9"),
            [Glyph.Check] = Read("L 4 12.5 10 18.5 20.5 5.5"),
            [Glyph.Lock] = Read("C 5 11 19 11 19 21 5 21; A 12 11 4.5 180 360"),
            [Glyph.Clock] = Read("O 12 12 9; L 12 6.8 12 12 16 14.2"),
            [Glyph.Home] = Read("L 2.5 12.5 12 4 21.5 12.5; L 5.5 11 5.5 20.5 18.5 20.5 18.5 11; L 12 20.5 12 15.5"),
            [Glyph.School] = Read("C 4 12 20 12 20 20.5 4 20.5; L 12 12 12 3 17 5 12 7; L 8 16 8 20; L 16 16 16 20"),
            [Glyph.Train] = Read("C 6 3.5 18 3.5 18 17 6 17; L 6 11 18 11; L 7 21 9.5 17; L 17 21 14.5 17; D 9 14 1.2; D 15 14 1.2"),
            [Glyph.Boss] = Read("F 12 1.5 14.4 7.5 20 4 18 10.4 23 13.5 17 15 18 21.5 12 17.8 6 21.5 7 15 1 13.5 6 10.4 4 4 9.6 7.5"),
            [Glyph.Heart] = Read("F 12 20.5 3.5 12 3.5 7.5 7 4.5 12 8.2 17 4.5 20.5 7.5 20.5 12"),
            [Glyph.Up] = Read("F 12 5 20 18 4 18"),
            [Glyph.Down] = Read("F 12 19 20 6 4 6"),
            [Glyph.Body] = Read("D 12 6.5 3.8; F 5 21 7 12.5 17 12.5 19 21"),
            [Glyph.Bolt] = Read("F 14 2 5 13.5 11 13.5 9.5 22 19 9.8 12.8 9.8"),
        };

        static (char, float[])[] Read(string path)
        {
            var parts = path.Split(';');
            var ops = new (char, float[])[parts.Length];
            for (var i = 0; i < parts.Length; i++)
            {
                var words = parts[i].Trim().Split(' ');
                var v = new float[words.Length - 1];
                for (var k = 0; k < v.Length; k++) v[k] = float.Parse(words[k + 1], CultureInfo.InvariantCulture);
                ops[i] = (words[0][0], v);
            }
            return ops;
        }

        // size 是边长，at 是中心。
        public static void Draw(Painter2D p, Glyph kind, Vector2 at, float size, Color color, float line = 2.2f)
        {
            var s = size / 24f;
            var o = at - new Vector2(size, size) * 0.5f;
            p.strokeColor = color;
            p.fillColor = color;
            p.lineWidth = line * s;
            p.lineCap = LineCap.Round;
            p.lineJoin = LineJoin.Round;
            foreach (var (op, v) in shapes[kind])
            {
                p.BeginPath();
                if (op == 'O' || op == 'D' || op == 'A')
                {
                    var from = op == 'A' ? v[3] : 0f;
                    var to = op == 'A' ? v[4] : 360f;
                    p.Arc(o + new Vector2(v[0], v[1]) * s, v[2] * s, Angle.Degrees(from), Angle.Degrees(to));
                    if (op == 'D') p.Fill();
                    else p.Stroke();
                    continue;
                }
                p.MoveTo(o + new Vector2(v[0], v[1]) * s);
                for (var i = 2; i + 1 < v.Length; i += 2) p.LineTo(o + new Vector2(v[i], v[i + 1]) * s);
                if (op != 'L') p.ClosePath();
                if (op == 'F') p.Fill();
                else p.Stroke();
            }
        }
    }

    // 一个图标元素，颜色写在代码里，或者 USS 的 --icon-color。
    public sealed class GlyphIcon : VisualElement
    {
        static readonly CustomStyleProperty<Color> IconColor = new CustomStyleProperty<Color>("--icon-color");

        Glyph kind;
        Color color;
        readonly bool own;

        public GlyphIcon(Glyph kind, string classes, VisualElement parent = null, Color? color = null)
        {
            this.kind = kind;
            own = color.HasValue;
            this.color = color ?? Palette.Paper;
            pickingMode = PickingMode.Ignore;
            Ui.AddClasses(this, classes);
            generateVisualContent += Draw;
            if (!own)
                RegisterCallback<CustomStyleResolvedEvent>(_ =>
                {
                    if (!customStyle.TryGetValue(IconColor, out var c) || c == this.color) return;
                    this.color = c;
                    MarkDirtyRepaint();
                });
            parent?.Add(this);
        }

        public Glyph Kind
        {
            set
            {
                if (kind == value) return;
                kind = value;
                MarkDirtyRepaint();
            }
        }

        public Color Tint
        {
            set
            {
                if (color == value) return;
                color = value;
                MarkDirtyRepaint();
            }
        }

        void Draw(MeshGenerationContext mgc)
        {
            var r = contentRect;
            if (r.width <= 0 || r.height <= 0) return;
            Glyphs.Draw(mgc.painter2D, kind, r.center, Mathf.Min(r.width, r.height), color);
        }
    }

    // 键帽：手里是键鼠还是手柄，字跟着换。
    public sealed class KeyCap : VisualElement
    {
        readonly Label label;
        readonly string key, pad;

        public KeyCap(string key, string pad, string classes = null, VisualElement parent = null)
        {
            this.key = key;
            this.pad = pad;
            AddToClassList("sp-key");
            Ui.AddClasses(this, classes);
            pickingMode = PickingMode.Ignore;
            label = Ui.Text("", "sp-key__text", this, FontKind.MonoBold);
            Refresh();
            schedule.Execute(Refresh).Every(150);
            parent?.Add(this);
        }

        void Refresh()
        {
            var text = GameInput.OnPad ? pad : key;
            if (label.text == text) return;
            label.text = text;
            EnableInClassList("is-pad", GameInput.OnPad && text.Length == 1);
        }
    }

    // 手柄左摇杆当方向键（GameInput 的上下左右只认十字键），还有页签的左右换页：Q / E，手柄 LB / RB。
    public sealed class Nav
    {
        const float First = 0.32f, Again = 0.09f;

        Vector2Int held;
        float next;
        float turned;
        bool shoulder;

        // 打开界面时调一次：按着没放的键不算。
        public void Reset()
        {
            held = Stick();
            next = Time.unscaledTime + First;
            turned = GameInput.Turn;
            shoulder = GameInput.SkipHeld;
        }

        static Vector2Int Stick()
        {
            if (!GameInput.OnPad) return Vector2Int.zero;
            var m = GameInput.Move;
            if (m.magnitude < 0.6f) return Vector2Int.zero;
            return Mathf.Abs(m.x) > Mathf.Abs(m.y) ? new Vector2Int(m.x > 0 ? 1 : -1, 0) : new Vector2Int(0, m.y > 0 ? -1 : 1);
        }

        // 这一帧摇杆走一步：x 右，y 下。
        public Vector2Int Step()
        {
            var now = Stick();
            if (now == Vector2Int.zero)
            {
                held = now;
                return now;
            }
            if (now != held)
            {
                held = now;
                next = Time.unscaledTime + First;
                return now;
            }
            if (Time.unscaledTime < next) return Vector2Int.zero;
            next = Time.unscaledTime + Again;
            return now;
        }

        // 摇杆的一步用在这张表上；用掉了返回 true。
        public static bool Move(MenuList list, Vector2Int step)
        {
            if (step == Vector2Int.zero || list.Count == 0) return false;
            var by = list.Columns > 1 ? step.x + step.y * list.Columns : list.Horizontal ? step.x : step.y;
            if (by == 0) return false;
            list.Move(by);
            return true;
        }

        public int Page()
        {
            var page = 0;
            var turn = GameInput.Turn;
            if (!GameInput.OnPad)
            {
                if (turn < -0.5f && turned >= -0.5f) page = -1;
                else if (turn > 0.5f && turned <= 0.5f) page = 1;
            }
            turned = turn;
            var right = GameInput.SkipHeld;
            if (GameInput.OnPad)
            {
                if (GameInput.Consume(Btn.Log)) page = -1;
                else if (right && !shoulder) page = 1;
            }
            shoulder = right;
            return page;
        }
    }

    // 大世界那几页共用的零件。
    public static class WorldUi
    {
        // 右下角的按键说明，键鼠和手柄各一句。
        public static Label Hints(VisualElement parent, string keys, string pad)
        {
            var l = ModalParts.Hints(parent, keys);
            Keys(l, keys, pad);
            return l;
        }

        // 一行按键说明跟着手上的东西换：键鼠一句，手柄一句。
        public static void Keys(Label l, string keys, string pad)
        {
            void Show()
            {
                var text = GameInput.OnPad ? pad : keys;
                if (l.text != text) l.text = text;
            }
            Show();
            l.schedule.Execute(Show).Every(150);
        }

        // 一排页签：选中的是绿的。返回的函数换到第几页。
        public static VisualElement Tabs(VisualElement parent, string[] names, Action<int> pick, string classes = null)
        {
            var row = Ui.El("sp-tabs " + (classes ?? ""), parent);
            new KeyCap("Q", "LB", "sp-tabs__key", row);
            for (var i = 0; i < names.Length; i++)
            {
                var index = i;
                var tab = Ui.El("sp-tab", row);
                Shape.Backdrop(tab, Shape.Slant(12), Palette.Ink.WithAlpha(0.9f));
                Ui.Text(names[i], "sp-tab__text", tab, FontKind.Black);
                Ui.Text("", "sp-tab__count", tab, FontKind.MonoBold);
                tab.RegisterCallback<ClickEvent>(e =>
                {
                    e.StopPropagation();
                    pick(index);
                });
            }
            new KeyCap("E", "RB", "sp-tabs__key", row);
            return row;
        }

        public static void MarkTab(VisualElement tabs, int on)
        {
            var i = 0;
            foreach (var e in tabs.Children())
            {
                if (!e.ClassListContains("sp-tab")) continue;
                e.EnableInClassList("is-on", i == on);
                e.Q<Shape>().Fill(i == on ? Palette.Green : Palette.Ink.WithAlpha(0.9f)).Shadow(i == on ? new Vector2(5, 5) : Vector2.zero, Palette.Ink);
                i++;
            }
        }

        public static void CountTab(VisualElement tabs, int tab, int count)
        {
            var i = 0;
            foreach (var e in tabs.Children())
            {
                if (!e.ClassListContains("sp-tab")) continue;
                if (i++ != tab) continue;
                var label = e.Q<Label>(null, "sp-tab__count");
                label.text = count > 0 ? count.ToString() : "";
                Ui.Show(label, count > 0);
                return;
            }
        }

        // 左上角的大标题：黑斜条，绿影子，后面跟一句英文。
        public static VisualElement Heading(VisualElement parent, string text, string tag)
        {
            var head = Ui.El("sp-whead", parent);
            Shape.Backdrop(head, Shape.Slant(26), Palette.Ink).Shadow(new Vector2(10, 10), Palette.Green);
            Ui.Text(text, "sp-whead__text", head, FontKind.Black);
            Ui.Text(tag, "sp-whead__tag", head, FontKind.MonoBold);
            return head;
        }

        // 只有竖条的滚动区，滚轮归 GameInput（换选中项），这里不接。
        public static ScrollView Scroll(VisualElement parent, string classes)
        {
            var s = new ScrollView(ScrollViewMode.Vertical) { horizontalScrollerVisibility = ScrollerVisibility.Hidden, verticalScrollerVisibility = ScrollerVisibility.Hidden };
            s.AddToClassList("sp-wscroll");
            Ui.AddClasses(s, classes);
            s.RegisterCallback<WheelEvent>(e => e.StopPropagation(), TrickleDown.TrickleDown);
            s.contentContainer.AddToClassList("sp-wscroll__content");
            parent.Add(s);
            return s;
        }

        // 滚到这一项看得全，上下各留一点，看得出还有。
        public static void Reveal(ScrollView scroll, VisualElement item, float margin = 60f)
        {
            void Go()
            {
                var view = scroll.contentViewport.layout.height;
                var whole = scroll.contentContainer.layout.height;
                if (float.IsNaN(view) || float.IsNaN(whole) || view <= 0f) return;
                float top = item.layout.yMin, bottom = item.layout.yMax, at = scroll.scrollOffset.y;
                for (var e = item.parent; e != null && e != scroll.contentContainer; e = e.parent)
                {
                    top += e.layout.yMin;
                    bottom += e.layout.yMin;
                }
                var to = top - margin < at ? top - margin : bottom + margin > at + view ? bottom + margin - view : at;
                to = Mathf.Clamp(to, 0f, Mathf.Max(0f, whole - view));
                if (Mathf.Abs(to - at) > 0.5f) scroll.scrollOffset = new Vector2(0f, to);
            }
            // 刚放进去的项还没排过版。
            if (float.IsNaN(item.layout.height) || item.layout.height <= 0f) item.schedule.Execute(Go).StartingIn(30);
            else Go();
        }

        // 主按钮：能按是绿的；不能按是灰的，上面的字照样看得清。
        public static void Ready(VisualElement button, bool can)
        {
            button.EnableInClassList("is-selected", can);
            button.EnableInClassList("is-off", !can);
            ModalParts.StyleButton(button, can);
            if (!can) button.Q<Shape>().Fill(Palette.Hex("#D3D4CC"));
        }

        // 图标加一个词。
        public static VisualElement Fact(VisualElement parent, Glyph icon, string text, string classes = null)
        {
            var e = Ui.El("sp-fact " + (classes ?? ""), parent);
            new GlyphIcon(icon, "sp-fact__icon", e, Palette.Hex("#55595F"));
            Ui.Text(text, "sp-fact__text", e, FontKind.Bold);
            return e;
        }

        // 委托的报酬，一样一小块。
        public static void Reward(VisualElement parent, Reward r)
        {
            VisualElement Chip(string text)
            {
                var c = Ui.El("sp-reward__one", parent);
                Shape.Backdrop(c, Shape.Slant(8), Palette.Hex("#E3E4DC"));
                var icon = Ui.El("sp-reward__icon", c);
                Ui.Text(text, "sp-reward__text", c, FontKind.Black);
                return icon;
            }
            if (r.Tokens > 0) new GlyphIcon(Glyph.Token, "sp-reward__glyph", Chip(Tokens(r.Tokens)), Palette.Hex("#A87B00"));
            if (r.Exp > 0) new GlyphIcon(Glyph.Up, "sp-reward__glyph", Chip($"经验 {r.Exp}"), Palette.Hex("#2E8F5C"));
            foreach (var (id, count) in r.Items)
                ItemPicture.Icon(Items.Find(id), Chip($"{Items.NameOf(id)}{(count > 1 ? $" ×{count}" : "")}"));
            foreach (var (who, points) in r.Coop) new GlyphIcon(Glyph.Heart, "sp-reward__glyph", Chip($"{who} +{points}"), Palette.Hex("#D9527E"));
            foreach (var (stat, by) in r.Stats) new GlyphIcon(Glyph.Star, "sp-reward__glyph", Chip($"{Guide.StatName(stat)} +{by}"), Palette.Hex("#2C4A8A"));
        }

        // ---- 中文断行

        const string Opening = "「『（《【〔“‘", Closing = "。，、！？；：」』）》】〕”’…—～";

        static bool Latin(char c) => c > ' ' && c < 127 && c != '<' && c != '>';
        static bool Wide(char c) => c > 0x2E80 && c < 0x9FFF || c > 0xFF00 && c < 0xFFEF;

        // 拆成不能从中间断开的小块：字带着前后的标点，「Wi-Fi」这种带连字符的词整个算一块，末尾凑够三个字。标签自己一块。
        static List<string> Blocks(string text)
        {
            var blocks = new List<string>();
            for (var i = 0; i < text.Length;)
            {
                var start = i;
                if (text[i] == '<' && text.IndexOf('>', i) is var close && close > 0)
                {
                    i = close + 1;
                    blocks.Add(text.Substring(start, i - start));
                    continue;
                }
                while (i < text.Length && Opening.IndexOf(text[i]) >= 0) i++;
                if (i < text.Length && Latin(text[i])) while (i < text.Length && Latin(text[i])) i++;
                else if (i < text.Length && text[i] != '<' && !char.IsWhiteSpace(text[i]) && Closing.IndexOf(text[i]) < 0) i++;
                while (i < text.Length && Closing.IndexOf(text[i]) >= 0) i++;
                if (i == start) i++;
                blocks.Add(text.Substring(start, i - start));
            }
            while (blocks.Count > 6 && blocks[blocks.Count - 1] is var last && last[0] != '<' && last.Length < 4 && blocks[blocks.Count - 2] is var before && before[0] != '<' && !string.IsNullOrWhiteSpace(before))
            {
                blocks.RemoveAt(blocks.Count - 1);
                blocks[blocks.Count - 1] = before + last;
            }
            return blocks;
        }

        // 正文用它：标点不落在行首，词不拆开，最后一行也不只剩一个字。比 Ui.GluePunctuation 多管后两样。
        public static string Prose(string text)
        {
            if (string.IsNullOrEmpty(text)) return text;
            var sb = new StringBuilder(text.Length + 48);
            foreach (var u in Blocks(text))
            {
                if (u.Length < 2 || u[0] == '<')
                {
                    sb.Append(u);
                    continue;
                }
                // 引擎只在 nobr 外面的字后头断行，两块 nobr 挨着就断不开：最后一个字留在外面。
                var inside = Wide(u[u.Length - 1]) ? u.Length - 1 : u.Length;
                sb.Append("<nobr>").Append(u, 0, inside).Append("</nobr>").Append(u, inside, u.Length - inside);
            }
            return sb.ToString();
        }

        // 短句自己定断在哪儿：几行差不多长，尽量断在标点后面。most 是一行最多几个字宽；标签要写 white-space: nowrap。
        public static string Lines(string text, float most)
        {
            if (string.IsNullOrEmpty(text) || Span(text) <= most) return text;
            var blocks = Blocks(text);
            var cost = new float[blocks.Count + 1];
            var from = new int[blocks.Count + 1];
            for (var end = 1; end <= blocks.Count; end++)
            {
                cost[end] = float.MaxValue;
                var wide = 0f;
                for (var start = end - 1; start >= 0; start--)
                {
                    if (blocks[start][0] != '<') wide += Span(blocks[start]);
                    if (wide > most && start < end - 1) break;
                    var last = blocks[end - 1];
                    var free = Mathf.Max(0f, most - wide) / most;
                    var here = cost[start] + 1f + free * free + (end < blocks.Count && Closing.IndexOf(last[last.Length - 1]) < 0 ? 0.45f : 0f);
                    if (here >= cost[end]) continue;
                    cost[end] = here;
                    from[end] = start;
                }
            }
            var rows = new List<string>();
            for (var end = blocks.Count; end > 0; end = from[end]) rows.Insert(0, string.Concat(blocks.GetRange(from[end], end - from[end])).Trim());
            return string.Join("\n", rows);
        }

        // 逐字显示时，第 n 个字从哪儿开始（标签不算字）。
        public static List<int> Stops(string rich)
        {
            var stops = new List<int>(rich.Length);
            for (var i = 0; i < rich.Length; i++)
            {
                if (rich[i] == '<' && rich.IndexOf('>', i) is var close && close > 0) i = close;
                else stops.Add(i);
            }
            return stops;
        }

        // 大概几个字宽：汉字算一个，拉丁字母算半个多一点。
        public static float Span(string text)
        {
            var n = 0f;
            foreach (var c in text) n += c < 0x2000 ? 0.56f : 1f;
            return n;
        }

        // 打开这一页的键再按一下就关。手柄上那几个是十字键，在菜单里是上下左右，不算。
        public static bool Again(Btn b) => !GameInput.OnPad && GameInput.Consume(b);

        public static string Tokens(int amount) => amount.ToString("N0", CultureInfo.InvariantCulture);

        // 世界里的一点落在这层界面的哪里；在镜头背后是 false。边上不裁，要不要画自己看坐标。
        public static bool Project(VisualElement layer, Camera camera, Vector3 at, out Vector2 local)
        {
            local = default;
            if (layer.panel == null || camera == null) return false;
            var v = camera.WorldToViewportPoint(at);
            if (v.z <= 0.15f) return false;
            var top = layer.panel.visualTree.layout;
            local = layer.WorldToLocal(new Vector2(v.x * top.width, (1f - v.y) * top.height));
            return true;
        }
    }
}
