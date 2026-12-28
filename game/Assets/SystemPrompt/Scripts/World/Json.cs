using System;
using System.Globalization;
using System.Text;

namespace SystemPrompt.World
{
    public enum JsonKind : byte { None, Null, Bool, Number, String, Array, Object }

    // 只读的小 JSON，给场景布局用（JsonUtility 读不了嵌套数组和随意的键）。整份解析成一张平铺的格子表，Json 只是指着
    // 其中一格的把手：找不到的字段是 Kind 为 None 的空把手，可以接着往下取；数字和字符串用到才取，字符串取时才分配。
    // Where 说得出这一格在哪个文件的哪个字段，报数据错误用。解析不碰 Unity，可以放在后台线程。
    public readonly struct Json
    {
        struct Cell
        {
            public JsonKind Kind;
            public bool Escaped;       // 字符串里有反斜杠转义
            public bool KeyEscaped;
            public int Parent, Next;   // 所在的数组或对象；同级的下一格（没有就是上级结束的地方）
            public int Count;          // 数组、对象有几项
            public int From, To;       // 字符串在原文里的范围，不含引号
            public int KeyFrom, KeyTo;
            public double Number;
        }

        sealed class Doc
        {
            public string File, Text;
            public Cell[] Cells;
            public int Used;
        }

        readonly Doc doc;
        readonly int at;

        Json(Doc doc, int at)
        {
            this.doc = doc;
            this.at = at;
        }

        public JsonKind Kind => doc == null ? JsonKind.None : doc.Cells[at].Kind;
        public bool Exists => Kind != JsonKind.None && Kind != JsonKind.Null;
        public int Count => doc == null ? 0 : doc.Cells[at].Count;
        public string File => doc == null ? "" : doc.File;

        // 在对象里的键名；数组里的是 ""。
        public string Key
        {
            get
            {
                if (doc == null) return "";
                ref var c = ref doc.Cells[at];
                return c.KeyEscaped ? Unescape(doc.Text, c.KeyFrom, c.KeyTo) : doc.Text.Substring(c.KeyFrom, c.KeyTo - c.KeyFrom);
            }
        }

        public Json this[string key]
        {
            get
            {
                if (Kind != JsonKind.Object) return default;
                var cells = doc.Cells;
                for (int i = at + 1, end = cells[at].Next; i < end; i = cells[i].Next)
                {
                    ref var c = ref cells[i];
                    if (c.KeyEscaped ? Unescape(doc.Text, c.KeyFrom, c.KeyTo) == key
                        : c.KeyTo - c.KeyFrom == key.Length && string.CompareOrdinal(doc.Text, c.KeyFrom, key, 0, key.Length) == 0) return new Json(doc, i);
                }
                return default;
            }
        }

        public Json this[int index]
        {
            get
            {
                if (doc == null || index < 0 || index >= doc.Cells[at].Count) return default;
                var i = at + 1;
                while (index-- > 0) i = doc.Cells[i].Next;
                return new Json(doc, i);
            }
        }

        public double Number(double fallback = 0) => Kind == JsonKind.Number ? doc.Cells[at].Number : fallback;
        public float Float(float fallback = 0f) => Kind == JsonKind.Number ? (float)doc.Cells[at].Number : fallback;
        public int Int(int fallback = 0) => Kind == JsonKind.Number ? (int)Math.Round(doc.Cells[at].Number) : fallback;
        public bool Bool(bool fallback = false) => Kind == JsonKind.Bool ? doc.Cells[at].Number != 0 : fallback;

        public string String(string fallback = "")
        {
            if (Kind != JsonKind.String) return fallback;
            ref var c = ref doc.Cells[at];
            return c.Escaped ? Unescape(doc.Text, c.From, c.To) : doc.Text.Substring(c.From, c.To - c.From);
        }

        // 文件名: spots[3].pos
        public string Where
        {
            get
            {
                if (doc == null) return "（没有这个字段）";
                var path = "";
                for (var i = at; i != 0; i = doc.Cells[i].Parent)
                {
                    var up = doc.Cells[i].Parent;
                    if (doc.Cells[up].Kind == JsonKind.Object) path = "." + new Json(doc, i).Key + path;
                    else
                    {
                        var index = 0;
                        for (var s = up + 1; s != i; s = doc.Cells[s].Next) index++;
                        path = "[" + index + "]" + path;
                    }
                }
                return doc.File + ": " + path.TrimStart('.');
            }
        }

        // ---------------------------------------------------------------- 逐项

        public Items GetEnumerator() => new Items(doc, at);

        public struct Items
        {
            readonly Doc doc;
            readonly int end;
            int i;

            internal Items(object doc, int at)
            {
                this.doc = (Doc)doc;
                end = doc == null ? 0 : this.doc.Cells[at].Count > 0 ? this.doc.Cells[at].Next : at;
                i = doc == null ? 0 : -at - 1;     // 负的：还没开始
            }

            public Json Current => new Json(doc, i);

            public bool MoveNext()
            {
                if (doc == null) return false;
                i = i < 0 ? -i : doc.Cells[i].Next;
                return i < end;
            }
        }

        // ---------------------------------------------------------------- 解析

        // 写坏了抛 FormatException，带文件名、行、列。
        public static Json Parse(string text, string file = "")
        {
            if (text == null) throw new FormatException($"{file}: 是空的");
            var doc = new Doc { File = file, Text = text, Cells = new Cell[Math.Max(64, text.Length / 8)] };
            var i = 0;
            Value(doc, ref i, 0, 0);
            Space(text, ref i);
            if (i < text.Length) throw Bad(doc, i, "后面多出内容");
            return new Json(doc, 0);
        }

        static void Value(Doc doc, ref int i, int parent, int depth)
        {
            if (depth > 64) throw Bad(doc, i, "嵌套太深");
            var text = doc.Text;
            Space(text, ref i);
            if (i >= text.Length) throw Bad(doc, i, "内容没写完");
            if (doc.Used == doc.Cells.Length) Array.Resize(ref doc.Cells, doc.Cells.Length * 2);
            var me = doc.Used++;
            doc.Cells[me].Parent = parent;
            switch (text[i])
            {
                case '{':
                    doc.Cells[me].Kind = JsonKind.Object;
                    Children(doc, ref i, me, depth, '}');
                    break;
                case '[':
                    doc.Cells[me].Kind = JsonKind.Array;
                    Children(doc, ref i, me, depth, ']');
                    break;
                case '"':
                    doc.Cells[me].Kind = JsonKind.String;
                    doc.Cells[me].Escaped = Quoted(doc, ref i, out doc.Cells[me].From, out doc.Cells[me].To);
                    break;
                case 't': Word(doc, ref i, "true", me, JsonKind.Bool, 1); break;
                case 'f': Word(doc, ref i, "false", me, JsonKind.Bool, 0); break;
                case 'n': Word(doc, ref i, "null", me, JsonKind.Null, 0); break;
                default:
                    doc.Cells[me].Kind = JsonKind.Number;
                    doc.Cells[me].Number = Digits(doc, ref i);
                    break;
            }
            doc.Cells[me].Next = doc.Used;
        }

        static void Children(Doc doc, ref int i, int me, int depth, char close)
        {
            var text = doc.Text;
            i++;
            Space(text, ref i);
            if (i < text.Length && text[i] == close) { i++; return; }
            while (true)
            {
                int keyFrom = 0, keyTo = 0;
                var keyEscaped = false;
                if (close == '}')
                {
                    Space(text, ref i);
                    if (i >= text.Length || text[i] != '"') throw Bad(doc, i, "这里该是带引号的键");
                    keyEscaped = Quoted(doc, ref i, out keyFrom, out keyTo);
                    Space(text, ref i);
                    if (i >= text.Length || text[i] != ':') throw Bad(doc, i, "键后面缺冒号");
                    i++;
                }
                var child = doc.Used;
                Value(doc, ref i, me, depth + 1);
                ref var c = ref doc.Cells[child];
                c.KeyFrom = keyFrom;
                c.KeyTo = keyTo;
                c.KeyEscaped = keyEscaped;
                doc.Cells[me].Count++;
                Space(text, ref i);
                if (i >= text.Length) throw Bad(doc, i, $"缺 {close}");
                var next = text[i++];
                if (next == close) return;
                if (next != ',') throw Bad(doc, i - 1, $"这里该是逗号或 {close}");
            }
        }

        static void Word(Doc doc, ref int i, string word, int me, JsonKind kind, double number)
        {
            if (string.CompareOrdinal(doc.Text, i, word, 0, word.Length) != 0) throw Bad(doc, i, "认不出的内容");
            i += word.Length;
            doc.Cells[me].Kind = kind;
            doc.Cells[me].Number = number;
        }

        // 引号里的范围，返回里面有没有转义。i 停在收尾的引号后面。
        static bool Quoted(Doc doc, ref int i, out int from, out int to)
        {
            var text = doc.Text;
            var escaped = false;
            from = ++i;
            for (; i < text.Length; i++)
            {
                var c = text[i];
                if (c == '\\') { escaped = true; i++; }
                else if (c == '"')
                {
                    to = i++;
                    return escaped;
                }
            }
            throw Bad(doc, from - 1, "字符串没有收尾的引号");
        }

        static readonly double[] Tens = { 1e0, 1e1, 1e2, 1e3, 1e4, 1e5, 1e6, 1e7, 1e8, 1e9, 1e10, 1e11, 1e12, 1e13, 1e14, 1e15, 1e16, 1e17, 1e18 };

        // 布局里九成是数字，位数不多的自己算，比 double.Parse 快一个量级；长的交给它。
        static double Digits(Doc doc, ref int i)
        {
            var text = doc.Text;
            var from = i;
            var minus = text[i] == '-';
            if (minus) i++;
            long value = 0;
            int digits = 0, fraction = 0;
            for (; i < text.Length && text[i] >= '0' && text[i] <= '9'; i++, digits++) if (digits < 18) value = value * 10 + (text[i] - '0');
            if (digits == 0) throw Bad(doc, from, "认不出的内容");
            if (i < text.Length && text[i] == '.')
            {
                i++;
                var point = digits;
                for (; i < text.Length && text[i] >= '0' && text[i] <= '9'; i++, digits++)
                    if (digits < 18) { value = value * 10 + (text[i] - '0'); fraction++; }
                if (digits == point) throw Bad(doc, i, "小数点后面缺数字");
            }
            var plain = digits <= 18;
            if (i < text.Length && (text[i] == 'e' || text[i] == 'E'))
            {
                plain = false;
                i++;
                if (i < text.Length && (text[i] == '+' || text[i] == '-')) i++;
                var exponent = i;
                while (i < text.Length && text[i] >= '0' && text[i] <= '9') i++;
                if (i == exponent) throw Bad(doc, i, "指数后面缺数字");
            }
            if (plain) return (minus ? -value : value) / Tens[fraction];
            return double.Parse(text.AsSpan(from, i - from), NumberStyles.Float, CultureInfo.InvariantCulture);
        }

        static void Space(string text, ref int i)
        {
            while (i < text.Length && (text[i] == ' ' || text[i] == '\n' || text[i] == '\r' || text[i] == '\t' || text[i] == '\uFEFF')) i++;
        }

        static string Unescape(string text, int from, int to)
        {
            var s = new StringBuilder(to - from);
            for (var i = from; i < to; i++)
            {
                if (text[i] != '\\') { s.Append(text[i]); continue; }
                switch (text[++i])
                {
                    case 'n': s.Append('\n'); break;
                    case 't': s.Append('\t'); break;
                    case 'r': s.Append('\r'); break;
                    case 'b': s.Append('\b'); break;
                    case 'f': s.Append('\f'); break;
                    case 'u' when i + 4 < to && ushort.TryParse(text.AsSpan(i + 1, 4), NumberStyles.AllowHexSpecifier, CultureInfo.InvariantCulture, out var code):
                        s.Append((char)code);
                        i += 4;
                        break;
                    default: s.Append(text[i]); break;     // \" \\ \/，写坏的转义原样留下
                }
            }
            return s.ToString();
        }

        static FormatException Bad(Doc doc, int i, string what)
        {
            int line = 1, column = 1;
            for (var c = 0; c < i && c < doc.Text.Length; c++)
                if (doc.Text[c] == '\n') { line++; column = 1; }
                else column++;
            return new FormatException($"{doc.File} 第 {line} 行第 {column} 列：{what}");
        }
    }
}
