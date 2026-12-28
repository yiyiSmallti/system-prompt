#if UNITY_EDITOR || SP_E2E
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using SystemPrompt.UI;
using SystemPrompt.World;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.UIElements;
using Pointer = UnityEngine.InputSystem.Pointer;

namespace SystemPrompt.E2E
{
    // 序章在 3D 场景里演的几场，一句一句看。从一场的开头读进来，虚拟键盘按确定往下翻：每句台词停稳了拍一张，台词之间的走位、
    // 动作、空镜头每 0.35 秒拍一张；量说话的人的脸在不在画面里、有没有被对白框和墙挡住、有没有人叠在一起、摊着两臂。
    // 中间的战斗一路按确定打过去，不拍；要走迷宫的地方这一场就算完了。
    // 图和台词由 game/Tools/stage_sheets.py 拼成一页页。
    // 用法：<测试版> -stage <输出目录> [-nodes Prologue_Lesson,Prologue_Rooftop] [-gender male] [-pick 1] [-cost] [-spots <目录>]
    // -cost 在每一场第一句台词那里停下来量一遍一帧的时间花在哪（CostProbe）。不写 -nodes 就把序章在 3D 里演的全部演一遍；写了就只演那几个节点。退出码 0 = 没有报错，也没量出毛病。
    // -spots 里的 <场所>.json 换掉游戏里那份站位和机位（房间和潜空间，城里的不换），试机位不用重新出包
    public sealed class StageRun : MonoBehaviour
    {
        const float Settle = 0.6f, Between = 0.35f;
        const string Name = "测试员", Nickname = "大肥鱼";

        static readonly string[] staged =
        {
            "Prologue_SchoolGate", "Prologue_Classroom", "Prologue_Lesson", "Prologue_Rooftop", "Prologue_AfterSchool",
            "Prologue_Evening", "Prologue_Maintenance", "Prologue_CacheSea", "Prologue_Lighthouse", "Prologue_Battle", "Prologue_DeepSea",
            "Prologue_Surface", "Prologue_NextMorning", "Prologue_StudentCouncil",
        };

        LineBook book;
        string outDir, spots, gender = "female";
        float pace;                              // 最近一帧平均多少秒
        string[] nodes;
        int pick;
        System.Text.StringBuilder cost;          // 不量就是空的
        readonly HashSet<string> weighed = new HashSet<string>();
        GameRoot game;
        VisualElement ui;
        Keyboard keys;
        bool finished;

        float Now => Time.realtimeSinceStartup;
        string Node => game.StoryRunner?.CurrentNode;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            var args = Environment.GetCommandLineArgs();
            string Arg(string name) => Array.IndexOf(args, name) is var i && i >= 0 && i + 1 < args.Length ? args[i + 1] : null;
            if (Arg("-stage") is not string dir) return;
            var go = new GameObject("Stage Run");
            DontDestroyOnLoad(go);
            var run = go.AddComponent<StageRun>();
            run.outDir = dir;
            run.nodes = Arg("-nodes")?.Split(new[] { ',', ' ' }, StringSplitOptions.RemoveEmptyEntries);
            run.gender = Arg("-gender") ?? "female";
            run.spots = Arg("-spots");
            run.pick = int.TryParse(Arg("-pick"), out var n) ? n : 0;
            if (Array.IndexOf(args, "-cost") >= 0) run.cost = new System.Text.StringBuilder();
        }

        IEnumerator Start()
        {
            book = new LineBook(outDir);
            Application.logMessageReceived += OnLog;
            AudioListener.volume = 0f;
            Debug.developerConsoleEnabled = false;       // 报错照样进日志，别让红字盖在照片上
            InputSystem.settings.backgroundBehavior = InputSettings.BackgroundBehavior.IgnoreFocus;
            keys = InputSystem.AddDevice<Keyboard>("Stage Keyboard");
            foreach (var device in InputSystem.devices.ToList())
                if (device is Pointer || device is Gamepad || device is Keyboard && device != keys) InputSystem.DisableDevice(device);
            while (GameRoot.Instance == null) yield return null;
            game = GameRoot.Instance;
            ui = game.GetComponent<UIDocument>().rootVisualElement;
            yield return Until(() => game.Title.Ready && !game.Transitions.Busy, 60f, "标题画面");
            game.Settings.textSpeed = GameSettings.TextSpeedLabels.Length - 1;
            foreach (var node in nodes ?? new[] { "Prologue_SchoolGate", "Prologue_Lighthouse", "Prologue_Surface" })     // 中间隔着浅层、深层的探索
            {
                if (finished) yield break;
                yield return Play(node);
            }
            Finish();
        }

        void Update()
        {
            QualitySettings.vSyncCount = 0;
            Application.targetFrameRate = cost != null ? -1 : 60;
            pace = pace == 0f ? Time.unscaledDeltaTime : Mathf.Lerp(pace, Time.unscaledDeltaTime, 0.1f);
            if (spots == null || OpenWorld.Current == heard || OpenWorld.Current is not OpenWorld world) return;
            heard = world;
            world.PlaceChanged += _ => Respot(world);
        }

        OpenWorld heard;

        void Respot(OpenWorld world)
        {
            foreach (var l in world.Layouts)
            {
                var file = Path.Combine(spots, l.Key + ".json");
                if (l.Origin != Vector3.zero || !File.Exists(file) || LayoutReader.Parse(File.ReadAllText(file), file, l.Origin, l.Key) is not Layout mine) continue;
                (l.Marks, l.Shots) = (mine.Marks, mine.Shots);
            }
        }

        // 读到这一场开头时该有的样子：前面几场定下的称呼、选过的话。
        SaveData Opening(string node)
        {
            var later = Array.IndexOf(staged, node) > Array.IndexOf(staged, "Prologue_Rooftop");
            var state = new GameState { playerName = Name, playerGender = gender };
            if (node is "Prologue_NextMorning" or "Prologue_StudentCouncil") state.SetDate(4, 8, "morning");
            else if (Array.IndexOf(staged, node) >= Array.IndexOf(staged, "Prologue_Maintenance")) state.SetDate(4, 8, "late_night");
            if (Array.IndexOf(staged, node) > Array.IndexOf(staged, "Prologue_Lighthouse"))
            {
                state.Awaken("DeepSeek", "abyss_whale");
                state.JoinParty("DeepSeek");
            }
            return new SaveData
            {
                node = node,
                state = state,
                strings = new List<StringVar>
                {
                    new StringVar { name = "$player_name", value = Name }, new StringVar { name = "$player_gender", value = gender },
                    new StringVar { name = "$deepseek_calls_player", value = later ? "鱼片" : "" }, new StringVar { name = "$player_calls_deepseek", value = later ? Nickname : "" },
                },
                floats = new List<FloatVar> { new FloatVar { name = "$stat_guts" }, new FloatVar { name = "$stat_perception" } },
                bools = new List<BoolVar>
                {
                    new BoolVar { name = "$told_chatgpt_customer_service" }, new BoolVar { name = "$noticed_claude_crease" },
                    new BoolVar { name = "$player_calls_deepseek_sore", value = later }, new BoolVar { name = "$sea_read_47s" },
                },
            };
        }

        IEnumerator Play(string from)
        {
            var before = game.StoryRunner;
            game.LoadGame(Opening(from));
            yield return Until(() => game.StoryRunner != before && Node == from, 60f, $"读到 {from}");
            var said = game.Story.Backlog.Count;
            float idle = Now, shot = 0f, started = Now;
            while (!finished && !Over(from))
            {
                if (Now - started > 1500f)
                {
                    Fault($"{from} 演了 25 分钟还没完");
                    yield break;
                }
                if (game.InBattle)
                {
                    yield return Press(Key.Enter);
                    yield return Wait(0.2f);
                    idle = shot = Now;
                    said = game.Story.Backlog.Count;
                }
                else if (game.Nickname.IsOpen)
                {
                    yield return Christen();
                    idle = Now;
                }
                else if (game.Story.Backlog.Count > said)
                {
                    said = game.Story.Backlog.Count;
                    var line = game.Story.Backlog[said - 1];
                    yield return Wait(Settle);
                    yield return Shoot(line.Kind.ToString(), line.Speaker, line.Text);
                    if (cost != null && OpenWorld.Current is OpenWorld here && game.Story.Live && weighed.Add(Node))
                    {
                        yield return CostProbe.Run($"{Node}　{line.Text}", here.Camera, cost);
                        File.WriteAllText(Path.Combine(outDir, "cost.txt"), cost.ToString());
                    }
                    yield return Press(Key.Enter);
                    idle = shot = Now;
                }
                else if (Choosing)
                {
                    yield return Wait(0.5f);
                    yield return Shoot("Options", "", string.Join(" / ", ui.Query(className: "sp-option").ToList().Select(o => string.Concat(o.Query<Label>().ToList().Select(l => l.text)))));
                    for (var i = 0; i < pick; i++) yield return Press(Key.DownArrow);
                    yield return Press(Key.Enter);
                    idle = shot = Now;
                    yield return Until(() => !Choosing, 5f, "选项选好");
                    said = Mathf.Min(said, game.Story.Backlog.Count);
                }
                else
                {
                    if (game.Story.Live && !game.Transitions.Busy && Now - shot > Between)
                    {
                        shot = Now;
                        yield return Shoot("Beat", "", "");
                    }
                    // 日期牌、结算牌这种等人按的：安静一阵再按，别把演着的空镜头按没了。
                    if (Now - idle > 6f)
                    {
                        idle = Now;
                        yield return Press(Key.Enter);
                    }
                    yield return null;
                }
            }
        }

        bool Choosing => ui.Query(className: "sp-option").ToList().Count(o => o.resolvedStyle.display != DisplayStyle.None && o.worldBound.width > 10f) >= 2;

        bool Over(string from) => !game.InBattle && (game.StoryRunner == null || OpenWorld.Current is { Exploring: true } || game.InDungeon
            || (nodes != null ? Node != from : Array.IndexOf(staged, Node) < 0));

        IEnumerator Christen()
        {
            yield return Wait(0.4f);
            ui.Q(className: "sp-nickname").Q<TextField>().value = Nickname;
            for (var i = 0; i < 6 && !game.Confirm.IsOpen; i++) yield return Press(Key.Enter);
            yield return Until(() => game.Confirm.IsOpen, 5f, "称呼确认");
            yield return Wait(0.4f);
            yield return Press(Key.Enter);
            yield return Until(() => !game.ModalOpen, 10f, "称呼定下");
        }

        // ------------------------------------------------------------------ 拍一张、量一遍

        IEnumerator Shoot(string kind, string who, string text)
        {
            yield return new WaitForEndOfFrame();
            var row = book.Shoot(Node, game.State.scene, kind, who, text);
            row.ms = pace * 1000f;
            if (OpenWorld.Current is OpenWorld w && game.Story.Live) Measure(w, row);
        }

        void Measure(OpenWorld w, LineBook.Row row)
        {
            var cast = new List<(string, Figure, Vector3, string, bool)>();
            foreach (var (name, body, pose, walking) in w.OnStage)
                if (body.Figure is Figure f) cast.Add((name, f, body.Position, pose, walking));
            LineBook.Cast(row, w.Camera, cast);
            if (row.kind is not ("Speech" or "Player" or "Shadow") || w.Mouthpiece is not Vector3 eyes || game.Story.Cg != null) return;
            var box = ui.Q(className: "sp-box");
            LineBook.Face(row, w.Camera, eyes, box != null && box.worldBound.height > 10f ? box.worldBound.yMin / ui.panel.visualTree.layout.height : 1f, w.Pinned);
        }

        // ------------------------------------------------------------------ 按键、等待、收尾

        IEnumerator Press(Key key)
        {
            keys.MakeCurrent();
            InputSystem.QueueStateEvent(keys, new KeyboardState(key));
            yield return null;
            if (Time.unscaledDeltaTime < 0.1f) yield return null;    // 帧慢的时候按两帧会算成长按
            InputSystem.QueueStateEvent(keys, new KeyboardState());
            yield return null;
            yield return Wait(0.08f);
        }

        IEnumerator Wait(float seconds)
        {
            var end = Now + seconds;
            while (Now < end) yield return null;
        }

        IEnumerator Until(Func<bool> done, float seconds, string what)
        {
            var end = Now + seconds;
            while (!finished && !done())
            {
                if (Now > end)
                {
                    Fault($"等不到：{what}");
                    Finish();
                    yield break;
                }
                yield return null;
            }
        }

        void Fault(string what) => book.Errors.Add(what);

        readonly HashSet<string> logged = new HashSet<string>();

        void OnLog(string text, string trace, LogType type)
        {
            if (type is LogType.Log or LogType.Warning || !logged.Add(text)) return;
            var last = book.Rows.Count > 0 ? book.Rows[book.Rows.Count - 1] : null;
            book.Errors.Add($"{(last != null ? $"{last.file} 之后（{last.node}）" : "开头")}：{text}\n{trace}");
        }

        void Finish()
        {
            if (finished) return;
            finished = true;
            Application.logMessageReceived -= OnLog;
            book.Save();
            Application.Quit(book.Clean ? 0 : 1);
        }
    }
}
#endif
