using System;
using System.Collections.Generic;
using UnityEngine;

namespace SystemPrompt.World
{
    // 路人短句的一组，写在 World/Data/Barks.cs 的 WorldContent.Barks（BarkSet[]）里。条件都是空格分开的几个 id，
    // 空着是不限；几个条件同时满足才会用到这一组，条件写得越细越优先。
    public sealed class BarkSet
    {
        public string Where = "";    // 街区 key 或室内 id：sakura shopping conbini …
        public string Slots = "";    // 时段 id：morning class lunchtime after_school evening late_night
        public string Days = "";     // weekday / weekend
        public string Who = "";      // student adult elder child staff
        public string Doing = "";    // walk stand sit lean phone queue work chat；chat 也包括结伴走的人
        public string Quest = "";    // 任务状态：「任务id」进行中，「任务id=done」做完以后才会说
        public string[] Lines = Array.Empty<string>();   // 一句最好不超过 22 个字；「前半句｜后半句」是两个人一人一句
    }

    // 头顶上要显示的东西：名牌、短句。CityLife 每帧更新，界面照着画（CityLife.Overheads）。
    public sealed class Overhead
    {
        public Vector3 At;                       // 世界坐标，头顶再高一点
        public string Name = "", Title = "";     // 名牌，NameAlpha 0 就是没有
        public string Line = "";                 // 正说的短句，LineAlpha 0 就是没有
        public float NameAlpha, LineAlpha;
    }

    // 路过时听见的半句话：玩家身边几米、镜头里看得见的路人，隔几秒有一个人（或一对）开口。一个人说过就安静一阵，同一句
    // 十分钟内不会再听到。有名字的人不在这里说话，要走过去和他聊。
    sealed class Barks
    {
        const float Near = 1.8f, Far = 7.5f;             // 离玩家多远的人听得见
        const float Quiet = 45f, Again = 600f;           // 一个人、一句话，隔多久才有下一次
        const int Most = 2;                              // 同时几处在说

        // 拆开的一组：条件写得越细，轮到它的机会越大。
        sealed class Rule
        {
            public string[] Where, Slots, Who, Doing, Quest;
            public string Days;
            public string[] Lines;
            public bool Chat;
            public float Weight;
        }

        // 正说着的一句。两个人的话，前半句说完换另一个人接。
        sealed class Saying
        {
            public Person By, Other;
            public string Then;
            public float From, Till, Look;
            public readonly Overhead Over = new Overhead();
        }

        static readonly char[] Bar = { '｜' };

        readonly CityLife owner;
        readonly List<Rule> rules = new List<Rule>();
        readonly List<Saying> sayings = new List<Saying>();
        readonly Dictionary<string, float> heard = new Dictionary<string, float>();
        Life last;
        float now, next = 2f;

        public Barks(CityLife owner)
        {
            this.owner = owner;
            foreach (var b in WorldContent.Barks)
            {
                var r = new Rule { Where = Cut(b.Where), Slots = Cut(b.Slots), Who = Cut(b.Who), Doing = Cut(b.Doing), Quest = Cut(b.Quest), Days = b.Days, Lines = b.Lines };
                var fine = Math.Min(r.Where.Length, 1) + Math.Min(r.Slots.Length, 1) + Math.Min(r.Who.Length, 1) + Math.Min(r.Doing.Length, 1) + (r.Days != "" ? 1 : 0) + (r.Quest.Length > 0 ? 2 : 0);
                r.Chat = Array.IndexOf(r.Doing, "chat") >= 0;
                r.Weight = (1f + fine * fine) * (r.Chat ? 2f : 1f);
                foreach (var line in b.Lines)
                    if (line.IndexOf(Bar[0]) >= 0 && !r.Chat) Debug.LogError($"路人短句「{line}」是两个人说的，要放在 Doing = \"chat\" 的组里");
                rules.Add(r);
            }
        }

        static string[] Cut(string words) => words.Split(' ', StringSplitOptions.RemoveEmptyEntries);

        public void Step(Life life, float dt, List<Overhead> overheads)
        {
            now += dt;
            if (life != last)
            {
                foreach (var s in sayings) End(s);
                sayings.Clear();
                last = life;
                next = now + 2f;
            }
            var calm = owner.World.Exploring;            // 正在对话、摸猫、过门时都别插嘴
            for (var i = sayings.Count - 1; i >= 0; i--)
                if (!Go(sayings[i], life.Town, calm, overheads))
                {
                    End(sayings[i]);
                    sayings.RemoveAt(i);
                }
            if (!calm) { next = Mathf.Max(next, now + 1.5f); return; }
            if (now < next || sayings.Count >= Most) return;
            next = now + (Speak(life) ? life.Town.Roll(4.5f, 9f) : 0.5f);
        }

        // 说完了、人走没了返回 false。
        bool Go(Saying s, Town town, bool calm, List<Overhead> overheads)
        {
            if (s.By.Figure == null) return false;
            if (!calm && s.Till > now + 0.25f) { s.Till = now + 0.25f; s.Then = null; }
            if (now >= s.Till)
            {
                if (s.Then == null || s.Other.Figure == null) return false;
                s.By = s.Other;
                Start(s, s.Then, null);
            }
            // 走到墙后面、镜头后面去了：字不能飘在墙上。
            if (now > s.Look)
            {
                s.Look = now + 0.3f;
                if (!Visible(s.By, town)) { s.Till = Mathf.Min(s.Till, now + 0.25f); s.Then = null; }
            }
            s.Over.At = s.By.Head + Vector3.up * 0.32f;
            s.Over.LineAlpha = Mathf.Clamp01((now - s.From) / 0.15f) * Mathf.Clamp01((s.Till - now) / 0.25f);
            overheads.Add(s.Over);
            return true;
        }

        static bool Visible(Person p, Town town) => !p.Hid && town.Eye.Sees(p.Head, 0.1f) && town.Ground.Clear(town.Eye.At, p.Head);

        void Start(Saying s, string line, string then)
        {
            s.From = now;
            s.Till = now + Mathf.Clamp(1.6f + line.Length * 0.11f, 1.9f, 5f);
            s.Then = then;
            s.By.Spoke = now;
            s.Over.Line = line;
            if (s.By.Chat != null) { s.By.Chat.Hushed = true; s.By.Chat.Say(s.By); }
            else s.By.Figure.Talking = true;
        }

        static void End(Saying s)
        {
            foreach (var p in new[] { s.By, s.Other })
            {
                if (p == null) continue;
                if (p.Chat != null) { p.Chat.Hushed = false; if (p.Chat.Speaker == p) p.Chat.Say(null); }
                else if (p.Figure != null) p.Figure.Talking = false;
            }
        }

        bool Speak(Life life)
        {
            var town = life.Town;
            Person one = null;
            var many = 0;
            foreach (var p in town.People)
            {
                if (p.Who == "" || p.Figure == null || now - p.Spoke < Quiet || p.Chat != null && p.Chat.Hushed || Motions.Asleep(p.Posing)) continue;
                var far = Track.Flat(p.At - town.Hero.At).magnitude;
                if (far < Near || far > Far || Mathf.Abs(p.At.y - town.Hero.At.y) > 3f || !town.Eye.Sees(p.Head, -0.2f)) continue;
                if (town.Dice.Next(++many) == 0) one = p;
            }
            if (one == null || !Visible(one, town)) return false;
            Person other = null;
            if (one.Chat != null)
                foreach (var p in one.Chat.With) if (p != one && p.Figure != null && (other == null || town.Luck(0.5f))) other = p;
            var line = Pick(life, one, other != null);
            if (line == null) { one.Spoke = now - Quiet + 6f; return false; }      // 这个人没有话可说，先问别人
            heard[line] = now;
            var parts = line.Split(Bar, 2);
            var s = new Saying { By = one, Other = parts.Length > 1 ? other : null, Look = now + 0.3f };
            Start(s, parts[0], parts.Length > 1 ? parts[1] : null);
            sayings.Add(s);
            return true;
        }

        string Pick(Life life, Person p, bool pair)
        {
            var where = owner.World.District != "" ? owner.World.District : life.Place.Id;
            var dice = life.Town.Dice;
            string line = null;
            var total = 0f;
            foreach (var r in rules)
            {
                if (!Fits(r, life.Town, where, p, pair)) continue;
                string one = null;
                var fresh = 0;
                foreach (var l in r.Lines)
                    if ((!heard.TryGetValue(l, out var at) || now - at > Again) && dice.Next(++fresh) == 0) one = l;
                if (one == null) continue;
                total += r.Weight;
                if (dice.NextDouble() * total < r.Weight) line = one;
            }
            return line;
        }

        bool Fits(Rule r, Town town, string where, Person p, bool pair)
        {
            if (!Any(r.Where, where) || !Any(r.Slots, town.Slot) || !Any(r.Who, p.Who) || r.Days != "" && r.Days == "weekend" != town.Weekend) return false;
            if (r.Doing.Length > 0 && Array.IndexOf(r.Doing, p.Doing) < 0 && !(r.Chat && pair)) return false;
            if (r.Chat && !pair) return false;
            foreach (var q in r.Quest)
            {
                var cut = q.IndexOf('=');
                if (owner.Quests == null || !(cut < 0 ? owner.Quests.Active(q) : owner.Quests.Done(q.Substring(0, cut)))) return false;
            }
            return true;
        }

        static bool Any(string[] list, string one) => list.Length == 0 || Array.IndexOf(list, one) >= 0;
    }
}
