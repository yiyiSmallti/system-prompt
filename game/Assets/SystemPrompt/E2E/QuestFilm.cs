#if UNITY_EDITOR || SP_E2E
using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using SystemPrompt.Story;
using SystemPrompt.UI;
using SystemPrompt.World;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace SystemPrompt.E2E
{
    // 大世界里写好的对话一句一句看：镜头、走位、动作、手里的东西。每句停稳了拍一张，句子之间半秒一张，量说话的人看不看得见、有没有人叠着。
    // 只有点名才跑：-questOnly film:mirror_coins+river_lantern+Campus_Gui_Dance@canteen_aunt@evening
    //   委托 id：从接下演到做完，没有对话的步骤直接算完成；节点名：只演那一段，后面可以跟 @和谁（或站在哪个点）@什么时段。
    // -questPick 1：选项头一次选第二个。图用 game/Tools/stage_sheets.py 拼。
    // 模型还没做出来的人借一个学生的样子站着，学生也替大人、老人、小孩当路人，看得见站位和动作。
    public sealed partial class QuestLab
    {
        static readonly string[] Men =
        {
            "teacher_homeroom", "librarian", "guard", "band_bass", "band_guitar", "club_ai_head", "gardener", "book_owner", "phone_master", "boutique_staff", "record_owner",
            "photographer", "ramen_uncle", "clocksmith", "scrap_seller", "courier", "river_grandpa", "station_staff", "cap_kid", "shrine_grandpa",
        };
        static readonly string[] Boys = { "crowd_boy_a", "crowd_boy_b" }, Girls = { "crowd_girl_a", "crowd_girl_b", "crowd_girl_c" };

        LineBook film;
        Ears ears;
        string scene = "";
        int pick;

        // 进大世界之前换：人一露面样子就定了。
        static void Borrow()
        {
            int man = 0, woman = 0;
            foreach (var npc in Content.Npcs)
            {
                if (People.Find(npc.Look) != null) continue;
                npc.Look = Array.IndexOf(Men, npc.Id) >= 0 ? Boys[man++ % Boys.Length] : Girls[woman++ % Girls.Length];
            }
            foreach (var look in People.All)
                if (look.crowd) look.who = new[] { "student", "adult", "elder", "child", "staff" };
        }

        IEnumerator FilmScenes(string asked)
        {
            film = new LineBook(outDir);
            game.Settings.textSpeed = GameSettings.TextSpeedLabels.Length - 1;
            Grade(60);
            State.tokens = 200000;
            ears = new Ears { Shown = World.Lines };
            World.Lines = ears;
            foreach (var one in asked.Split('+'))
            {
                if (Content.Quest(one) is QuestDef q) yield return Perform(q);
                else
                {
                    var parts = one.Split('@');
                    var npc = parts.Length > 1 ? Content.Npc(parts[1]) : Content.Npcs.FirstOrDefault(n => n.Node == parts[0]);
                    yield return Stand(npc?.Id, npc == null && parts.Length > 1 ? parts[1] : null, World.Place.Id, parts.Length > 2 ? new[] { parts[2] } : Array.Empty<string>(), parts[0]);
                    yield return Roll(parts[0], npc?.Id);
                }
                if (World == null) break;
                film.Save();
            }
            if (World != null) World.Lines = ears.Shown;
            foreach (var row in film.Rows)
                foreach (var fault in row.faults) Fail($"{row.file} {row.node}「{row.text}」：{fault}");
            Note($"拍了 {film.Rows.Count} 张");
        }

        // 一条委托从接下到做完。
        IEnumerator Perform(QuestDef q)
        {
            Settle(q.Id);
            Save.quests.RemoveAll(e => e.id == q.Id);
            if (!string.IsNullOrEmpty(q.StartNode))
            {
                yield return Stand(q.Giver, null, Places.City, q.Slots, q.Id + "-start");
                yield return Roll(q.StartNode, q.Giver);
            }
            if (World == null) yield break;
            if (Save.Quest(q.Id) == null) Book.Start(q.Id);
            Book.Tracked = q.Id;
            for (var guard = 0; World != null && Book.Active(q.Id) && guard < 40; guard++)
            {
                var i = Book.Index(q.Id);
                var s = q.Steps[i];
                if (!string.IsNullOrEmpty(s.Node))
                {
                    var whom = !string.IsNullOrEmpty(s.Target) && Content.Npc(s.Target) != null ? s.Target : !string.IsNullOrEmpty(s.Spot) && Content.Npc(s.Spot) != null ? s.Spot : null;
                    var goal = !string.IsNullOrEmpty(s.Target) && Items.Find(s.Target) == null && !Encounters.Has(s.Target) ? s.Target
                        : s.Drops.Length > 0 ? s.Drops[s.Drops.Length - 1].Split('@')[1] : s.Spot;      // 捡齐了才放的，人在最后一件跟前
                    Supply(s);
                    yield return Stand(whom, whom == null ? goal : null, s.Place, s.Slots, $"{q.Id}-{s.Id}", s.Kind == StepKind.Reach);
                    yield return Roll(s.Node, whom);
                    if (World == null) yield break;
                }
                else if (s.Kind == StepKind.Wait && s.Seconds == 0)
                {
                    yield return Skip(World.Time.Until(WorldClock.Wake) + 60);
                    yield return Until(() => !Book.Active(q.Id) || Book.Index(q.Id) != i, 6f, $"{q.Id}-{s.Id} 等到了");
                }
                else Supply(s);
                if (Book.Active(q.Id) && Book.Index(q.Id) == i) Book.Advance(q.Id);
            }
            Check(World != null && Book.Done(q.Id), $"{q.Id}「{q.Title}」演完了");
        }

        // 这一步要捡的、要买的直接放进包里。
        void Supply(QuestStep s)
        {
            foreach (var drop in s.Drops) State.AddItem(drop.Split('@')[0], 1);
            if (s.Kind is StepKind.Collect or StepKind.Buy or StepKind.Give && Items.Find(s.Target) != null) State.AddItem(s.Target, s.Count);
        }

        // 到了时候，站到那个人或者那个点跟前。reach：走到跟前自己就开始的，先到附近再走近，直接落在那一点上会和等在那里的人叠着。
        IEnumerator Stand(string whom, string goal, string place, string[] slots, string name, bool reach = false)
        {
            yield return Free();
            if (whom != null) yield return Attend(whom, slots, name);
            else
            {
                yield return Hour((slot, _) => slots.Length == 0 || slots.Contains(slot), name);
                var known = !string.IsNullOrEmpty(goal);
                var to = known && Places.Find(goal) != null ? goal : known ? PlaceOf(goal, place) : place;
                var point = known && Places.Find(goal) == null ? goal : "";
                if (reach && point != "")
                {
                    if (World.Place.Id != to) yield return Go(to, "", false, true);
                    point = Close(goal) ?? goal;
                }
                yield return Go(to, point, false, true);
                if (World.Exploring && known && World.FindSpot(goal) is Spot spot)
                {
                    var way = World.Hero.Position - spot.Pos;
                    yield return Beside(spot.Pos, reach ? Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg : spot.Yaw, reach ? 2.8f : 1.3f, null);
                }
            }
            yield return Wait(0.4f);
        }

        // 离这个点最近、又不会一落地就算走到了的另一个点。
        string Close(string goal)
        {
            if (!(World.FindSpot(goal) is Spot to)) return null;
            string found = null;
            var least = 40f;
            foreach (var l in World.Layouts)
                foreach (var s in l.Spots)
                {
                    var far = Vector3.Distance(s.Pos, to.Pos);
                    if (far < 6f || far >= least || Mathf.Abs(s.Pos.y - to.Pos.y) > 1.5f || s.Kind == "wifi") continue;
                    (found, least) = ($"{l.Key}:{s.Id}", far);
                }
            return found;
        }

        // 演一段，从头到人能走动为止。走到地方自己就开始的（Reach）不用再叫。
        IEnumerator Roll(string node, string whom)
        {
            scene = node;
            var over = false;
            var asked = new Dictionary<string, int>();
            int seen = ears.Count;
            float shot = Now, till = Now + 500f;
            if (World.Exploring) Talk().Forget();
            while (World != null && !(over && World.Exploring))
            {
                if (Now > till)
                {
                    Fail($"{node} 演不完：Busy {World.Busy} Talking {World.Talking} Modal {game.ModalOpen} Battle {game.InBattle}");
                    break;
                }
                if (!over && World.Exploring && !World.Talking) over = true;
                else if (game.InBattle)
                {
                    yield return Fight();
                    till = Now + 500f;
                }
                else if (game.ModalOpen) yield return Press(Key.Escape);
                else if (ears.Choices is string[] choices && ears.Count != seen)
                {
                    yield return Wait(0.5f);
                    yield return Frame("Options", "", string.Join(" / ", choices));
                    // 一场里又问到同一组，就往下选一个，不然问不完。
                    var key = string.Join("|", choices);
                    asked[key] = asked.TryGetValue(key, out var was) ? was + 1 : pick;
                    for (var i = 0; i < Mathf.Min(asked[key], choices.Length - 1); i++) yield return Press(Key.DownArrow);
                    seen = ears.Count;
                    yield return Press(Key.Enter);
                    yield return Until(() => ears.Count != seen || ears.Choices == null, 6f, $"{node} 选好「{key}」");
                    shot = Now;
                }
                else if (ears.Line is LineInfo line)
                {
                    if (ears.Count != seen)
                    {
                        yield return Wait(0.6f);
                        seen = ears.Count;
                        yield return Frame(line.Kind.ToString(), line.Speaker, line.Text);
                    }
                    yield return Press(Key.Enter);
                    shot = Now;
                }
                else if (Now - shot > 0.5f)
                {
                    shot = Now;
                    yield return Frame("Beat", "", "");
                }
                else yield return null;
            }

            async Awaitable Talk()
            {
                try { await World.Talk(node, whom == null ? null : World.Things.FirstOrDefault(t => t.Label == Content.Npc(whom).Name)); }
                finally { over = true; }
            }
        }

        IEnumerator Frame(string kind, string who, string text)
        {
            yield return new WaitForEndOfFrame();
            var w = World;
            if (w == null) yield break;
            var row = film.Shoot(scene, $"{w.Place.Id} {w.Time.Slot}", kind, who, text);
            var names = new Dictionary<IFigure, string>();
            foreach (var npc in Content.Npcs)
                if (w.FindFigure(npc.Name) is IFigure f) names[f] = npc.Name;
            var cast = new List<(string, Figure, Vector3, string, bool)>();
            if (w.Hero.Figure is Figure hero) cast.Add(("我", hero, w.Hero.Position, w.Hero.Seated ? "坐着" : "", false));
            if (w.Companion?.Figure is Figure friend && friend.Root != null) cast.Add((w.Companion.Id, friend, friend.Root.position, w.Companion.Seated ? "坐着" : "", false));
            foreach (var p in w.Life.Town?.People ?? new List<Person>())    // 正在换地方的那一会儿没有街区
                if (p.Figure is Figure f && f.Root != null && (p.At - w.Hero.Position).sqrMagnitude < 64f) cast.Add((names.TryGetValue(f, out var name) ? name : "路人", f, f.Root.position, p.Posing ?? p.Doing, p.Speed > 0.1f));
            LineBook.Cast(row, w.Camera, cast);
            if (kind is not ("Speech" or "Player" or "Shadow")) yield break;
            if (Get<IFigure>(w, "speaking") is not IFigure mouth || mouth.Root == null)
            {
                // 电话里的、隔着窗户喊的本来就看不见，是不是漏了请人过来，看图时留意。
                if (Content.Npcs.Any(n => n.Name == who) || GameData.Character(who) != null) row.text = $"（人不在画面里）{row.text}";
                yield break;
            }
            var box = ui.Q(className: "sp-wtalk__box");
            LineBook.Face(row, w.Camera, mouth.Eyes, Visible(box) ? box.worldBound.yMin / ui.panel.visualTree.layout.height : 1f, kind == "Player" && Get<bool>(w, "onlooking"));
        }

        // 夹在对话和真的对话框之间：正停在哪一句、正问着什么。
        sealed class Ears : ILinePresenter
        {
            public ILinePresenter Shown;
            public LineInfo Line { get; private set; }
            public string[] Choices { get; private set; }
            public int Count { get; private set; }               // 说到第几句，问也算一句

            public async Awaitable PresentLine(LineInfo line, Func<bool> nextRequested, Func<bool> hurryRequested)
            {
                Line = line;
                Count++;
                try { await Shown.PresentLine(line, nextRequested, hurryRequested); }
                finally { Line = null; }
            }

            public async Awaitable<int> PresentOptions(string[] texts, bool[] available, Func<bool> cancelled)
            {
                Choices = texts;
                Count++;
                try { return await Shown.PresentOptions(texts, available, cancelled); }
                finally { Choices = null; }
            }
        }
    }
}
#endif
