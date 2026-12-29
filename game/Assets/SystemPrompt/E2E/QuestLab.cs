#if UNITY_EDITOR || SP_E2E
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using SystemPrompt.Battle;
using SystemPrompt.Dungeon;
using SystemPrompt.Story;
using SystemPrompt.UI;
using SystemPrompt.World;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.UIElements;
using BElement = SystemPrompt.Battle.Element;
using Engine = SystemPrompt.World.Quests;
using Pointer = UnityEngine.InputSystem.Pointer;

namespace SystemPrompt.E2E
{
    // 玩法系统跑一趟：战斗里学到的技能、全部道具、六种异常、每一种噪声体的每一招、断开和战败、结算；商店、送礼、打工、Coop；
    // 存读档；再把写好的委托一条一条从接下做到完。菜单都是按键选的；对话由这里自动往下翻，选项一条路走不通就换一条。
    // 每一步拍照，该发生的事逐条核对，写进 report.txt。连着拍的几张名字末尾是帧号。
    // 用法：HOME=<空目录> CFFIXED_USER_HOME=<同一个> SP_LAB_HOME=<同一个> <测试版> -quest <输出目录> [-questOnly skills,quests:rice,...]
    //       -screen-fullscreen 0 -screen-width 1600 -screen-height 900
    // 存档目录不在 SP_LAB_HOME 里就不跑，免得动到真的存档。退出码 0 = 都核对上、没有错误日志。
    public sealed partial class QuestLab : MonoBehaviour
    {
        const BindingFlags Any = BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic;
        const string Her = "DeepSeek";

        string outDir;
        string[] only;
        GameRoot game;
        VisualElement ui;
        Keyboard kb;
        readonly StringBuilder report = new StringBuilder();
        readonly HashSet<string> logged = new HashSet<string>();
        int failed, shots;
        string group = "start";

        // 画面走过的时间：一帧最多算 0.05 秒。机器忙、帧数低的时候，跟着多等一会儿。
        float clock;
        float Now => clock;
        void Update() => clock += Mathf.Min(Time.unscaledDeltaTime, 0.05f);
        OpenWorld World => OpenWorld.Current;
        GameState State => game.State;
        WorldSave Save => game.State.world;
        Engine Book => Engine.Of(game);
        BattleScreen Battle => game.Battle;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            var args = Environment.GetCommandLineArgs();
            var i = Array.IndexOf(args, "-quest");
            if (i < 0 || i + 1 >= args.Length) return;
            var go = new GameObject("Quest Lab");
            DontDestroyOnLoad(go);
            var lab = go.AddComponent<QuestLab>();
            lab.outDir = args[i + 1];
            var j = Array.IndexOf(args, "-questOnly");
            if (j >= 0 && j + 1 < args.Length) lab.only = args[j + 1].Split(new[] { ',', ' ' }, StringSplitOptions.RemoveEmptyEntries);
            var k = Array.IndexOf(args, "-questPick");
            if (k >= 0 && k + 1 < args.Length) lab.pick = int.Parse(args[k + 1]);
        }

        IEnumerator Start()
        {
            Directory.CreateDirectory(outDir);
            Application.logMessageReceived += OnLog;
            QualitySettings.vSyncCount = 0;
            Application.targetFrameRate = 60;
            AudioListener.volume = 0f;
            Debug.developerConsoleEnabled = false;       // 报错照样进日志，别让红字盖在照片上
            InputSystem.settings.backgroundBehavior = InputSettings.BackgroundBehavior.IgnoreFocus;
            kb = InputSystem.AddDevice<Keyboard>("Lab Keyboard");
            foreach (var device in InputSystem.devices.ToList())
                if (device is Pointer || device is Gamepad || device is Keyboard && device != kb) InputSystem.DisableDevice(device);
            kb.MakeCurrent();

            while (GameRoot.Instance == null) yield return null;
            game = GameRoot.Instance;
            if (!Sandboxed())
            {
                Destroy(game.gameObject);      // 别让它在退出时往真的存档目录里写
                yield return null;
                Finish(3);
                yield break;
            }
            ui = game.GetComponent<UIDocument>().rootVisualElement;
            yield return Until(() => game.Title.Ready && !game.Transitions.Busy, 30f, "标题画面");
            var filming = only != null && only.Any(o => o.StartsWith("film:", StringComparison.Ordinal));
            var asMale = Array.IndexOf(Environment.GetCommandLineArgs(), "-questGender") is var g && g >= 0 && Environment.GetCommandLineArgs().ElementAtOrDefault(g + 1) == "male";
            game.StartInCity("测试员", asMale ? "male" : "female");
            yield return Until(() => World != null && World.Place != null && (World.Exploring || World.Talking), 120f, "进大世界");
            yield return Guard(Free());

            var groups = new (string Id, Func<string, IEnumerator> Body)[]
            {
                ("skills", _ => PartySkills()), ("items", _ => BagItems()), ("ailments", _ => HoldingUp()), ("moves", Moves), ("ends", _ => Endings()), ("sea", _ => OldSea()),
                ("shops", _ => Trade()), ("saves", _ => Saves()), ("timed", _ => Timed()), ("quests", Walkthrough), ("film", FilmScenes), ("wear", _ => Seasons()),
            };
            if (World != null)
                foreach (var (id, body) in groups)
                {
                    // 「moves:popup」只跑那一种，「quests:rice」只做那一条。
                    var asked = only?.FirstOrDefault(o => o == id || o.StartsWith(id + ":", StringComparison.Ordinal));
                    if (only != null && asked == null || id == "film" && !filming) continue;
                    group = id;
                    shots = 0;
                    var from = Now;
                    yield return Guard(body(asked != null && asked.Length > id.Length ? asked.Substring(id.Length + 1) : null));
                    yield return Guard(Clear());
                    Note($"用了 {Now - from:0} 秒");
                }
            Finish(failed > 0 || logged.Count > 0 ? 1 : 0);
        }

        // 只在给实验室用的空目录里跑。
        bool Sandboxed()
        {
            var home = Environment.GetEnvironmentVariable("SP_LAB_HOME");
            string Plain(string p) => p.StartsWith("/private/", StringComparison.Ordinal) ? p.Substring(8) : p;
            if (!string.IsNullOrEmpty(home) && Plain(Application.persistentDataPath).StartsWith(Plain(home).TrimEnd('/') + "/", StringComparison.Ordinal)) return true;
            Fail($"存档目录 {Application.persistentDataPath} 不在 SP_LAB_HOME（{home}）里，不跑");
            return false;
        }

        void Finish(int code)
        {
            film?.Save();
            report.Insert(0, $"{failed} 处没通过，{logged.Count} 种错误日志\n\n");
            File.WriteAllText(Path.Combine(outDir, "report.txt"), report.ToString());
            Application.Quit(code);
        }

        // ------------------------------------------------------------------ 战斗的里面

        string Mode => Get<object>(Battle, "mode").ToString();
        List<EnemyView> Foes => Get<List<EnemyView>>(Battle, "enemies");
        List<PartyCard> Party => Get<List<PartyCard>>(Battle, "party");
        BattleStage Stage => Get<BattleStage>(Battle, "stage");
        Combatant Acting => (int)Get<object>(Battle, "actor") is var i && i >= 0 ? Party[i].Unit : null;
        Combatant Unit(string id) => Party.First(c => c.Unit.Id == id).Unit;
        bool Choosing => game.InBattle && Mode == "Command" && Visible(ui.Q(className: "sp-battle__menu"));
        string Banner => ui.Q<Label>(className: "sp-battle__banner-text")?.text ?? "";

        string outcome;      // 上一场怎么完的，还在打是 null

        // 全队定在几级，体力算力回满。
        void Grade(int level)
        {
            foreach (var id in State.party)
            {
                var m = State.Member(id);
                m.level = level;
                m.exp = CombatStats.ExpForLevel(level);
                var s = CombatStats.Of(m);
                (m.hp, m.sp) = (s.MaxHp, s.MaxSp);
            }
        }

        IEnumerator Open(BattleDef def, BattleOpening opening = BattleOpening.Normal, bool choose = true)
        {
            outcome = null;
            Begin().Forget();
            if (choose) yield return Until(() => Choosing || outcome != null, 30f, def.Id + " 的第一道指令");

            async Awaitable Begin()
            {
                var won = await World.Fight(def, opening);
                outcome = won ? "胜利" : Battle.Records[Battle.Records.Count - 1].Outcome;
            }
        }

        // 不打完，直接收。
        IEnumerator Leave()
        {
            if (!game.InBattle) yield break;
            Battle.Abort();
            yield return Until(() => outcome != null && !game.InBattle && !game.Transitions.Busy, 20f, "收了这一场");
            yield return Free();
        }

        // 打不死、也不还手太重的一场，专门看招式。
        static BattleDef Sturdy(string foes, int level)
        {
            var def = Encounters.Make(foes, level);
            foreach (var e in def.Enemies) e.Hp *= 60;
            def.EnemyDamageScale = 0.05f;
            return def;
        }

        // 两边都收拾好：倒下的站起来，血和 SP 满，异常和增减益都没了。
        void Tidy()
        {
            foreach (var c in Party) Fresh(c.Unit);
            foreach (var v in Foes.Where(v => !v.Unit.Dead)) Fresh(v.Unit);
            Get<Dictionary<string, Combatant>>(Battle, "lastTarget").Clear();
        }

        void Fresh(Combatant c)
        {
            var foe = Foes.FindIndex(v => v.Unit == c);
            if (c.Down && foe >= 0)
            {
                Foes[foe].SetDown(false);
                Stage.Down(foe, false);
            }
            if (c.Ailment == Ailment.Freeze && foe >= 0) Stage.Chill(foe, false);
            c.Down = c.Charged = false;
            c.Hp = c.MaxHp;
            c.Sp = c.MaxSp;
            c.Ailment = Ailment.None;
            c.AilmentLeft = 0;
            Array.Clear(Get<int[]>(c, "boosts"), 0, 3);
            Call("Mark", c);
        }

        object Call(string method, params object[] args)
        {
            var m = typeof(BattleScreen).GetMethods(Any).First(x => x.Name == method && x.GetParameters().Length == args.Length);
            return m.Invoke(Battle, args);
        }

        // 叫一个里面的 async，等它演完。
        IEnumerator Play(string method, params object[] args)
        {
            var over = false;
            Run().Forget();
            yield return Until(() => over, 30f, method);

            async Awaitable Run()
            {
                try { await (Awaitable)Call(method, args); }
                finally { over = true; }
            }
        }

        // ------------------------------------------------------------------ 战斗的菜单

        string Selected(string box) => ui.Q(className: box)?.Query(className: "sp-skillrow").ToList().FirstOrDefault(r => r.ClassListContains("is-selected"))?.Q<Label>(className: "sp-skillrow__name")?.text;

        bool Commanding(string label) =>
            ui.Query(className: "sp-command").ToList().Any(c => c.ClassListContains("is-selected") && c.Q<Label>(className: "sp-command__text")?.text.StartsWith(label, StringComparison.Ordinal) == true);

        IEnumerator Order(string label)
        {
            yield return Until(() => Choosing, 25f, label + "：轮到选指令");
            for (var i = 0; i < 14 && !Commanding(label); i++) yield return Press(Key.DownArrow);
            if (!Commanding(label)) Fail($"{Banner}的菜单里选不到「{label}」");
            else yield return Press(Key.Enter);
        }

        IEnumerator Row(string box, string mode, string name)
        {
            yield return Until(() => Mode == mode, 5f, name + " 的列表");
            for (var i = 0; i < 40 && Selected(box) != name; i++) yield return Press(Key.DownArrow);
            if (Selected(box) != name) Fail($"列表里选不到「{name}」");
        }

        IEnumerator Aim(Combatant at)
        {
            yield return Until(() => Mode == "Target", 5f, "选目标");
            var targets = Get<List<Combatant>>(Battle, "targets");
            for (var i = 0; i < 8 && targets[(int)Get<object>(Battle, "targetIndex")] != at; i++) yield return Press(Key.RightArrow);
            if (targets[(int)Get<object>(Battle, "targetIndex")] != at) Fail($"选不到 {at.Name}");
        }

        IEnumerator Shutter()
        {
            var t0 = Now;
            while (Battle.Aiming && !Battle.ShutterOpen && Now - t0 < 3f) yield return null;
            if (Battle.ShutterOpen) yield return Press(Key.Enter);
            while (Battle.Aiming && Now - t0 < 4f) yield return null;
        }

        // 用一样东西或者一招。at 是打谁、给谁，全体的不用。
        IEnumerator Use(string menu, string row, Combatant at, float film, float every = 0.18f)
        {
            yield return Order(menu);
            var item = menu == "道具";
            if (row != null)
            {
                yield return Row(item ? "sp-battle__items" : "sp-battle__skills", item ? "Item" : "Skill", row);
                yield return Press(Key.Enter);
            }
            if (at != null)
            {
                yield return Aim(at);
                yield return Press(Key.Enter);
            }
            if (film > 0f) yield return Film((item ? "item-" : "skill-") + (row ?? menu), film, every);
        }

        // 轮到谁都防御，直到 until；「集成」的框一律不发动。
        IEnumerator Pass(Func<bool> until, float seconds, string what)
        {
            var till = Now + seconds;
            while (!until() && outcome == null)
            {
                if (Now > till)
                {
                    Fail($"等了 {seconds:0} 秒没等到：{what}");
                    yield break;
                }
                if (Mode == "Prompt")
                {
                    yield return Press(Key.RightArrow);
                    yield return Press(Key.Enter);
                }
                else if (Choosing) yield return Order("防御");
                else yield return null;
            }
        }

        // 自动打完：都用第一个指令，拍照对准了就按快门。
        IEnumerator Fight()
        {
            var begun = Now;
            while (game.InBattle && Now - begun < 280f)
            {
                if (Battle.Aiming) yield return Shutter();
                else
                {
                    yield return Press(Key.Enter);
                    yield return Wait(0.1f);
                }
            }
            if (game.InBattle) Fail("这一场打了五分钟还没完");
        }

        // ------------------------------------------------------------------ 技能

        IEnumerator PartySkills()
        {
            Grade(50);
            var def = Sturdy("popup+captcha+mirage", 40);
            yield return Open(def);
            if (outcome != null) yield break;
            yield return Wait(0.4f);
            var left = new Dictionary<string, List<SkillDef>>();
            foreach (var c in Party) left[c.Unit.Id] = Skills.Learnt(c.Unit.Id, 50).Where(s => s.Kind != SkillKind.Passive).ToList();
            var seen = new HashSet<string>();
            var till = Now + 260f;
            while (left.Values.Any(l => l.Count > 0) && Now < till && outcome == null)
            {
                yield return Pass(() => Choosing, 40f, "轮到选指令");
                if (outcome != null) break;
                Tidy();
                var me = Acting;
                if (seen.Add(me.Id))
                {
                    yield return Shot("menu-" + me.Id);
                    yield return Order("技能");
                    yield return Wait(0.3f);
                    yield return Shot("list-" + me.Id);
                    for (var i = 0; i < left[me.Id].Count - 1; i++) yield return Press(Key.DownArrow);
                    if (left[me.Id].Count > 6) yield return Shot("list-end-" + me.Id);
                    yield return Press(Key.Escape);
                    yield return Until(() => Mode == "Command", 5f, "退回指令");
                }
                if (left[me.Id].Count == 0)
                {
                    yield return Order("防御");
                    continue;
                }
                var skill = left[me.Id][0];
                left[me.Id].RemoveAt(0);
                var foe = Foes.First(v => !v.Unit.Dead).Unit;
                int sp = me.Sp, hp = me.Hp, theirs = foe.Hp;
                yield return Use("技能", skill.Name, skill.AllTargets ? null : foe, skill.Kind == SkillKind.Support ? 3.4f : 4.2f, 0.22f);
                Check(skill.SpCost > 0 ? me.Sp >= sp - skill.SpCost && me.Sp <= sp - skill.SpCost + Skills.SavedSp : me.Hp < hp, $"{skill.Name}：{(skill.SpCost > 0 ? $"SP {sp} → {me.Sp}" : $"HP {hp} → {me.Hp}")}，目标 HP {theirs} → {foe.Hp}{(foe.Ailment != Ailment.None ? "，" + Ailments.Label(foe.Ailment) : "")}");
                if (skill.Reveals) Check(foe.Known.Count == Enum.GetValues(typeof(BElement)).Length, "检索看清了全部相性");
                if (skill.Lowers is Boost what) Check(foe.BoostOf(what) < 0, $"{skill.Name}：{Boosts.Label(what)}下降");
            }
            Check(left.Values.All(l => l.Count == 0), "学到的技能全用过：" + string.Join("、", left.Values.SelectMany(l => l).Select(s => s.Name)));
            // 深度思考接冰海：两倍半。
            yield return Pass(() => Choosing && Acting.Id == Her, 40f, "轮到 DeepSeek");
            Tidy();
            yield return Order("深度思考");
            yield return Pass(() => Choosing && Acting.Id == Her, 60f, "又轮到 DeepSeek");
            Check(Acting.Charged, "深度思考以后带着蓄力");
            yield return Leave();
        }

        // ------------------------------------------------------------------ 道具

        IEnumerator BagItems()
        {
            Grade(30);
            State.inventory.RemoveAll(i => Items.Find(i.id)?.Kind != ItemKind.Quest);
            var all = Items.Table.Values.Where(i => i.InBattle).ToList();
            foreach (var i in all) State.AddItem(i.Id, 3);
            Note($"战斗里能用的道具 {all.Count} 种：" + string.Join("、", all.Select(i => i.Name)));
            var def = Sturdy("captcha+popup+buffer", 30);
            foreach (var e in def.Enemies) e.Acts = 0;                    // 不还手，一轮过得快
            yield return Open(def);
            if (outcome != null) yield break;
            Foes.ForEach(v => v.Unit.Agi = 1f);                            // 扔过去的都打得中
            Hurt(null);
            yield return Order("道具");
            yield return Wait(0.3f);
            yield return Shot("list");
            for (var i = 0; i < 9; i++) yield return Press(Key.DownArrow);
            yield return Shot("list-middle");
            yield return Press(Key.Escape);
            var filmed = new HashSet<string>();
            foreach (var item in all)
            {
                yield return Pass(() => Choosing && Acting.Id == GameState.PlayerId, 60f, "轮到主角");
                if (outcome != null) break;
                Tidy();
                Hurt(item);
                var her = Unit(Her);
                var me = Unit(GameState.PlayerId);
                var to = item.All ? null : item.Attacks ? Foes.First(v => !v.Unit.Dead).Unit : her;
                (int, int, Ailment) Of(Combatant c) => (c.Hp, c.Sp, c.Ailment);
                var (a, b, count) = (Of(her), Of(me), State.ItemCount(item.Id));
                var theirs = Foes.Sum(v => v.Unit.Hp);
                // 每一类拍一条：四种属性、吃的、喝的、复活、解异常、全体的。
                var sort = item.Attacks ? item.Element + (item.All ? "all" : "") : item.Revive > 0f ? "revive" : item.All ? "all" : item.CuresAll || item.Cures != Ailment.None ? "cure" : item.HealSp > 0 ? "sp" : item.Id == "white_rice" ? "rice" : "hp";
                var film = filmed.Add(sort);
                yield return Use("道具", item.Name, to, film ? 3f : 0f, 0.2f);
                if (!film) yield return Wait(2.2f);
                var now = Foes.Sum(v => v.Unit.Hp);
                var worked = item.Attacks ? now < theirs : Of(her) != a || Of(me) != b;
                Check(worked && State.ItemCount(item.Id) == count - 1, $"{item.Name}：她 {a} → {Of(her)}，我 {b} → {Of(me)}{(item.Attacks ? $"，敌方 HP {theirs} → {now}" : "")}，还剩 {State.ItemCount(item.Id)}");
            }
            yield return Leave();

            // 该用得上这件东西的样子。
            void Hurt(ItemDef item)
            {
                foreach (var c in Party)
                {
                    c.Unit.Hp = Mathf.Max(1, c.Unit.MaxHp / 3);
                    c.Unit.Sp = c.Unit.MaxSp / 4;
                    if (item != null && (item.CuresAll || item.Cures != Ailment.None)) c.Unit.Suffer(item.CuresAll ? Ailment.Burn : item.Cures);
                }
                if (item != null && item.Revive > 0f)
                {
                    var her = Unit(Her);
                    her.Hp = 0;
                    Stage.Faint(Party.FindIndex(c => c.Unit == her), true);
                }
                foreach (var c in Party) Call("Mark", c.Unit);
            }
        }

        // ------------------------------------------------------------------ 异常

        IEnumerator HoldingUp()
        {
            foreach (Ailment a in Enum.GetValues(typeof(Ailment)))
            {
                if (a == Ailment.None) continue;
                Grade(30);
                var def = Sturdy("mirage+captcha", 30);
                // 这一招必中，两个人都染上。
                def.Enemies[0].Moves = new[] { new SkillDef { Id = "lab", Name = "必定" + Ailments.Label(a), Element = BElement.Almighty, Power = 20, Kind = SkillKind.Attack, AllTargets = true, Inflicts = a, Chance = 50f } };
                yield return Open(def);
                if (outcome != null) continue;
                Party.ForEach(c => c.Unit.Agi = 500f);                     // 必中靠命中压过闪避反过来：我方不躲
                Foes.ForEach(v => v.Unit.Agi = 499f);
                yield return Pass(() => Party.All(c => c.Unit.Ailment == a), 60f, $"两个人都{Ailments.Label(a)}");
                yield return Wait(0.5f);
                yield return Shot($"{a}-party");
                def.Enemies[0].Moves = new[] { Encounters.Make("popup", 30).Enemies[0].Moves[0] };
                var her = Unit(Her);
                var round = Now;
                var hp = her.Hp;
                if (Ailments.Stops(a)) yield return Film($"{a}-pass", 4.2f, 0.3f);
                else if (a == Ailment.Throttle)
                {
                    yield return Until(() => Choosing, 10f, "限流时的指令");
                    yield return Wait(0.3f);
                    yield return Shot("Throttle-menu");
                    yield return Pass(() => Choosing && Acting == her, 30f, "限流时轮到她");
                    yield return Wait(0.3f);
                    yield return Shot("Throttle-menu-her");
                    for (var i = 0; i < 5; i++) yield return Press(Key.DownArrow);
                    Check(!Commanding("技能") && !Commanding("深度思考"), "限流时技能和深度思考选不到");
                }
                else if (a == Ailment.Mirage)
                {
                    yield return Shot("Mirage-plates");
                    Check(Foes.All(v => WeakOn(v) != "弱点：" + v.Unit.TrueWeakness), "幻觉时名牌上的弱点都不对：" + string.Join("，", Foes.Select(v => $"{v.Unit.Name}（{v.Unit.TrueWeakness}）{WeakOn(v)}")));
                    yield return Film("Mirage-wander", 9f, 0.45f);
                }
                else
                {
                    yield return Order("防御");
                    yield return Film($"{a}-tick", 3f, 0.25f);
                }
                yield return Pass(() => Choosing && Party.All(c => c.Unit.Ailment == Ailment.None), 120f, $"{Ailments.Label(a)}自己好了");
                Note($"{Ailments.Label(a)}：{Now - round:0} 秒以后好了，她 HP {hp} → {her.Hp}");
                if (outcome != null) continue;

                // 换噪声体染上。
                var foe = Foes[1].Unit;
                Tidy();
                Call("Afflict", foe, a);
                yield return Wait(0.35f);
                yield return Shot($"{a}-foe-onset");
                yield return Wait(0.7f);
                yield return Shot($"{a}-foe-tag");
                Check(Foes[1].Root.Q<Label>(className: "sp-enemy__status")?.text.Contains(Ailments.Label(a)) == true, $"名牌上写着{Ailments.Label(a)}");
                var from = foe.Hp;
                yield return Pass(() => Banner == "敌人的回合" || !Choosing && Mode == "Idle" && Party.All(c => c.Unit.Guarding), 30f, "轮到它们");
                yield return Film($"{a}-foe", a == Ailment.Burn ? 7f : 5f, 0.3f);
                yield return Until(() => Choosing || outcome != null, 40f, "它们那一轮过完");
                if (a == Ailment.Burn) Check(foe.Hp < from, $"灼烧掉血 {from} → {foe.Hp}（{(from - foe.Hp) / (float)foe.MaxHp:P0}）");
                yield return Leave();
            }

            string WeakOn(EnemyView v) => v.Root.Q<Label>(className: "sp-enemy__weak-text")?.text ?? "";
        }

        // ------------------------------------------------------------------ 每一种噪声体的每一招

        IEnumerator Moves(string asked)
        {
            var kinds = asked != null ? new[] { asked }
                : new[] { "clickbait", "repost", "coldfact", "spam_ghost", "phish_lure", "mirage", "popup", "captcha", "buffer", "elite_loop", "boss_compactor", "boss_index", "boss_queue" };
            foreach (var kind in kinds)
            {
                Grade(30);
                var one = Encounters.IsBoss(kind) ? kind : kind + "+" + kind;
                var def = Sturdy(one, 30);
                yield return Open(def);
                if (outcome != null) continue;
                yield return Wait(0.3f);
                yield return Shot(kind + "-stage");
                var menu = Get<VisualElement>(Battle, "menuRoot");
                foreach (var move in def.Enemies[0].Moves)
                {
                    Tidy();
                    var foe = Foes[0];
                    var level = foe.Unit.Hp;
                    if (move.Mends > 0f) foe.Unit.Hp = foe.Unit.MaxHp / 3;
                    var charge = Array.Exists(def.Enemies[0].Moves, m => m.Kind == SkillKind.Charge) && move.Kind == SkillKind.Magic;
                    if (charge)
                    {
                        foe.Unit.Charged = true;
                        foe.Refresh();
                    }
                    Ui.Show(menu, false);
                    var over = false;
                    var (mine, hers, line) = (Party[0].Unit.Hp, Party[1].Unit.Hp, Foes.Count);
                    Go().Forget();
                    yield return Film($"{kind}-{move.Name}", move.Hurts ? 3.4f : 3f, 0.2f);
                    yield return Until(() => over, 20f, move.Name + " 演完");
                    var told = new List<string>();
                    if (move.Hurts) told.Add($"我 {mine} → {Party[0].Unit.Hp}，她 {hers} → {Party[1].Unit.Hp}");
                    foreach (var c in Party) if (c.Unit.Ailment != Ailment.None) told.Add(c.Unit.Name + Ailments.Label(c.Unit.Ailment));
                    foreach (var c in Party) foreach (Boost b in Enum.GetValues(typeof(Boost))) if (c.Unit.BoostOf(b) != 0) told.Add($"{c.Unit.Name}{Boosts.Label(b)}{(c.Unit.BoostOf(b) > 0 ? "↑" : "↓")}");
                    if (move.Raises is Boost up) Check(foe.Unit.BoostOf(up) > 0, $"{move.Name} 抬高了自己的{Boosts.Label(up)}");
                    if (move.Mends > 0f) Check(foe.Unit.Hp > foe.Unit.MaxHp / 3, $"{move.Name} 回了血");
                    if (move.Kind == SkillKind.Charge) Check(foe.Unit.Charged, $"{move.Name} 在缓冲");
                    if (move.Calls) Check(Foes.Count == line + 1, $"{move.Name} 叫来一只 {Foes.Last().Unit.Name}");
                    Note($"{foe.Unit.Name}「{move.Name}」：{string.Join("，", told)}");
                    Call("Quiet", false, false);
                    Ui.Show(menu, true);
                    yield return null;

                    async Awaitable Go()
                    {
                        try { await (Awaitable)Call("Perform", foe, move); }
                        finally { over = true; }
                    }
                }
                yield return Leave();
            }
            if (asked != null) yield break;

            // 水军型：倒了一只，剩下的把它最后一招再来一遍。
            Grade(30);
            var three = Sturdy("spam_ghost", 5);
            yield return Open(three);
            if (outcome != null) yield break;
            yield return Pass(() => Foes.All(v => v.Unit.LastMove != null) && Choosing, 60f, "三只都出过手");
            var first = Foes[0].Unit;
            first.Hp = 1;
            yield return Use("攻击", null, first, 0f);
            yield return Shutter();
            yield return Pass(() => Banner == "敌人的回合" || Party.All(c => c.Unit.Guarding), 30f, "轮到它们");
            Check(first.Dead, "倒了一只水军型");
            yield return Film("spam_ghost-echo", 9f, 0.35f);
            yield return Leave();
        }

        // ------------------------------------------------------------------ 怎么收场

        IEnumerator Endings()
        {
            // 断开：快得多的时候八成走得掉，走不掉就再来。
            yield return Go(Places.City, "campus_main:gate");
            Grade(50);
            State.tokens = 12345;
            yield return Open(Encounters.Make("captcha", 5));
            var (hp, tries, tokens) = (State.Member(GameState.PlayerId).hp, 0, State.tokens);
            yield return Order("攻击");
            yield return Press(Key.Escape);
            for (var i = 0; i < 6 && !Commanding("断开连接"); i++) yield return Press(Key.DownArrow);
            yield return Wait(0.2f);
            yield return Shot("flee-menu");
            for (; tries < 8 && outcome == null; tries++)
            {
                yield return Order("断开连接");
                yield return Film("flee", 1.8f, 0.2f);
                yield return Until(() => outcome != null || Choosing, 40f, "断开的结果");
            }
            yield return Free();
            Check(outcome == "断开" && Battle.Result == BattleResult.Fled, $"断开连接（试了 {tries} 次）：{outcome}");
            Check(State.tokens == tokens && World.Place.Id == Places.City, "断开不扣钱，人在原地");

            // 断不开。
            var slow = Encounters.Make("captcha", 5);
            slow.EnemyDamageScale = 0.01f;
            yield return Open(slow);
            Foes.ForEach(v => v.Unit.Agi = 900f);
            var stuck = false;
            for (var i = 0; i < 4 && !stuck && outcome == null; i++)
            {
                yield return Order("断开连接");
                yield return Film("flee-fail", 1.8f, 0.2f);
                yield return Until(() => outcome != null || Choosing, 40f, "断开的结果");
                stuck = outcome == null;
            }
            Check(stuck, "对面快得多的时候会断不开");
            yield return Leave();

            // 输了：回最近的信标，扣一成，血满。
            Grade(10);
            State.tokens = 12345;
            Save.beacon = Save.beaconPlace = "";
            var at = World.Hero.Position;
            var hard = Encounters.Make("popup+popup", 8);
            hard.EnemyDamageScale = 200f;
            yield return Open(hard);
            yield return Pass(() => Party.Any(c => c.Unit.Dead) || outcome != null, 60f, "倒下");
            yield return Film("lost", 4f, 0.35f);
            yield return Until(() => outcome != null, 60f, "输完了");
            yield return Until(() => World.Exploring, 30f, "醒过来");
            yield return Shot("woke");
            yield return Wait(0.8f);
            yield return Shot("woke-notice");
            var me = State.Member(GameState.PlayerId);
            Check(outcome == "落败" && Battle.Result == BattleResult.Lost, "输了：" + outcome);
            Check(State.tokens == 12345 - 1200, $"扣了一成（{12345 - State.tokens}）");
            Check(me.hp == CombatStats.Of(me).MaxHp && State.Member(Her).hp > 1, $"血回满（{me.hp}）");
            Note($"在 {at:0} 输的，醒在 {World.District} {World.Hero.Position:0}");
            var near = World.Layouts.SelectMany(l => l.Spots).Where(s => s.Kind == "wifi").Min(s => (s.Pos - World.Hero.Position).magnitude);
            Check(near < 3f, $"醒在信标旁边（{near:0.0} 米）");

            // 结算：连升几级、学会新招、一排掉落。
            Grade(3);
            var rich = Encounters.Make("popup", 5);
            rich.Exp = 9000;
            rich.Tokens = 4350;
            rich.Drops = new[] { ("dry_cell", 2), ("energy_drink", 1), ("data_shard_a", 1), ("ice_soda", 1), ("mints", 1) };
            foreach (var e in rich.Enemies) e.Hp = 1;
            tokens = State.tokens;
            yield return Open(rich, BattleOpening.Preemptive);
            var till = Now + 90f;
            while (outcome == null && Mode != "Results" && Now < till)
            {
                if (Battle.Aiming) yield return Shutter();
                else if (Mode is "Command" or "Target" or "Prompt") yield return Press(Key.Enter);
                else yield return null;
                if (game.InBattle && Battle.Result == BattleResult.Won) break;
            }
            yield return Film("results", 6f, 0.3f);
            yield return Until(() => Mode == "Results", 20f, "结算出齐");
            yield return Wait(0.5f);
            yield return Shot("results");
            foreach (var id in State.party) Note($"{id} Lv3 → Lv{State.Member(id).level}，HP {State.Member(id).hp}/{CombatStats.Of(State.Member(id)).MaxHp}");
            Check(State.tokens == tokens + 8700, $"先制的 token 翻倍（+{State.tokens - tokens}）");
            yield return Press(Key.Enter);
            yield return Until(() => outcome != null, 20f, "离开结算");
            yield return Free();
            Check(outcome == "胜利", "赢了：" + outcome);
        }

        // ------------------------------------------------------------------ 去哪

        // arrive：到了就回来，马上开始的对话留着。
        IEnumerator Go(string place, string spawn, bool wipe = false, bool arrive = false)
        {
            World.Go(place, spawn, wipe).Forget();
            yield return null;
            yield return null;
            yield return Until(() => World.Place.Id == place && !World.Busy && !game.Transitions.Busy, 90f, $"到 {place} {spawn}");
            if (!arrive) yield return Free();
        }

        // 有别的事在演就先办完，能走动了才返回。
        IEnumerator Free()
        {
            var till = Now + 260f;
            while (World == null || !World.Exploring)
            {
                if (Now > till)
                {
                    Fail($"卡住了：Busy {World?.Busy} Talking {World?.Talking} Modal {game.ModalOpen} Battle {game.InBattle}");
                    yield return Shot("jammed");
                    yield break;
                }
                if (game.InBattle) yield return Fight();
                else if (game.ModalOpen) yield return Press(Key.Escape);
                else if (World != null && World.Talking) yield return Press(Key.Enter);
                else yield return null;
            }
        }

        // ------------------------------------------------------------------ 输入、等、记

        static bool Visible(VisualElement e)
        {
            if (e == null || e.panel == null) return false;
            for (var p = e; p != null; p = p.hierarchy.parent)
                if (p.resolvedStyle.display == DisplayStyle.None || p.resolvedStyle.visibility == Visibility.Hidden || p.resolvedStyle.opacity < 0.05f) return false;
            return true;
        }

        IEnumerator Press(Key key)
        {
            InputSystem.QueueStateEvent(kb, new KeyboardState(key));
            yield return null;
            yield return null;
            InputSystem.QueueStateEvent(kb, new KeyboardState());
            yield return null;
            yield return Wait(0.05f);
        }

        IEnumerator Clear()
        {
            InputSystem.QueueStateEvent(kb, new KeyboardState());
            for (var i = 0; i < 8 && game.ModalOpen; i++) yield return Press(Key.Escape);
            yield return Leave();
            if (World != null) yield return Free();
        }

        static IEnumerator Wait(float seconds)
        {
            var till = Time.unscaledTime + seconds;
            while (Time.unscaledTime < till) yield return null;
        }

        IEnumerator Until(Func<bool> done, float seconds, string what)
        {
            var till = Now + seconds;
            while (!done())
            {
                if (Now > till)
                {
                    Fail($"等了 {seconds:0} 秒没等到：{what}");
                    yield return Shot("timeout");
                    yield break;
                }
                yield return null;
            }
        }

        // 一组里哪一步抛了异常，记下来，接着跑下一组。
        IEnumerator Guard(IEnumerator body)
        {
            var stack = new Stack<IEnumerator>();
            stack.Push(body);
            while (stack.Count > 0)
            {
                object now;
                try
                {
                    if (!stack.Peek().MoveNext())
                    {
                        stack.Pop();
                        continue;
                    }
                    now = stack.Peek().Current;
                }
                catch (Exception e)
                {
                    Fail("这一组断了：" + e);
                    while (stack.Count > 0) (stack.Pop() as IDisposable)?.Dispose();
                    yield break;
                }
                if (now is IEnumerator inner) stack.Push(inner);
                else yield return now;
            }
        }

        static T Get<T>(object of, string name)
        {
            var f = of.GetType().GetField(name, Any) ?? throw new MissingFieldException(of.GetType().Name, name);
            return (T)f.GetValue(of);
        }

        void Note(string text)
        {
            var line = $"[{group} {Now:0}] {text}";
            report.AppendLine(line);
            Debug.Log("QuestLab " + line);
        }

        void Fail(string text)
        {
            failed++;
            Note("× " + text);
        }

        bool Check(bool ok, string what)
        {
            if (ok) Note("√ " + what);
            else Fail(what);
            return ok;
        }

        void OnLog(string message, string stack, LogType type)
        {
            if (type != LogType.Error && type != LogType.Exception && type != LogType.Assert) return;
            if (logged.Add(message)) Note($"！{type}：{message}\n{string.Join("\n", stack.Split('\n').Take(6))}");
        }

        IEnumerator Shot(string name)
        {
            yield return new WaitForEndOfFrame();
            Write(ScreenCapture.CaptureScreenshotAsTexture(), $"{group}-{++shots:000}-{name}", 90);
        }

        // 连着拍：半幅，隔 every 秒一张。
        IEnumerator Film(string name, float seconds, float every)
        {
            var id = $"{group}-{++shots:000}-{name}";
            var from = Time.unscaledTime;
            for (var i = 0; Time.unscaledTime < from + seconds; i++)
            {
                while (Time.unscaledTime < from + i * every) yield return null;
                yield return new WaitForEndOfFrame();
                var full = ScreenCapture.CaptureScreenshotAsTexture();
                var rt = RenderTexture.GetTemporary(full.width / 2, full.height / 2, 0);
                full.filterMode = FilterMode.Bilinear;
                Graphics.Blit(full, rt);
                Destroy(full);
                var was = RenderTexture.active;
                RenderTexture.active = rt;
                var half = new Texture2D(rt.width, rt.height, TextureFormat.RGB24, false);
                half.ReadPixels(new Rect(0, 0, rt.width, rt.height), 0, 0);
                half.Apply();
                RenderTexture.active = was;
                RenderTexture.ReleaseTemporary(rt);
                Write(half, $"{id}.{i:00}", 80);
            }
        }

        void Write(Texture2D tex, string name, int quality)
        {
            foreach (var c in Path.GetInvalidFileNameChars().Concat(new[] { ' ', ':' })) name = name.Replace(c, '_');
            File.WriteAllBytes(Path.Combine(outDir, name + ".jpg"), tex.EncodeToJPG(quality));
            Destroy(tex);
        }
    }
}
#endif
