using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using SystemPrompt.Battle;
using SystemPrompt.UI;
using SystemPrompt.World;
using UnityEngine;
using UnityEngine.UIElements;
using Yarn;
using Yarn.Unity;

namespace SystemPrompt.Story
{
    // The commands listed in the header of story/00-prologue.yarn, and those of the open world's conversations
    // (RegisterHints). Each one changes GameState first and then plays its presentation, so skipping or a missing asset
    // never loses progress.
    public static class StoryCommands
    {
        // The compiled story, every .yarn of it, in Resources.
        public const string Project = "Story/Prologue";

        // The Yarn variable <<nickname_ask 角色>> writes and the phone profile reads.
        public static string NicknameVariable(string who) => "$player_calls_" + who.ToLowerInvariant();

        // The Yarn variable mirroring one of the 陪伴生's abilities (<<stat_up>>), for options like `<<if $stat_guts >= 1>>`.
        public static string StatVariable(string id) => "$stat_" + id;

        // setString and setBool write Yarn variables of the run these commands belong to.
        public static void Register(DialogueRunner runner, GameRoot game, StoryScreen screen, Func<Func<Awaitable>, Awaitable> guard,
            Action<string, string> setString, Action<string, bool> setBool, Action<string, float> setFloat)
        {
            var state = (Func<GameState>)(() => game.State);
            // Commands with something to show lift the wipe a scene in the open world comes in under (StoryScreen.Raise).
            Awaitable Seen(Func<Awaitable> body) => guard(async () =>
            {
                await screen.Raise();
                await body();
            });

            runner.AddCommandHandler("calendar", (Func<int, int, string, Awaitable>)((month, day, slot) => Seen(() =>
            {
                state().SetDate(month, day, slot);
                return screen.ShowCalendar(month, day, slot);
            })));

            runner.AddCommandHandler("scene", (Func<string, Awaitable>)(id => guard(() => screen.ChangeScene(id))));

            runner.AddCommandHandler("cg", (Func<string, Awaitable>)(id => Seen(() => screen.ShowCg(id))));

            runner.AddCommandHandler("music", (Func<string, Awaitable>)(id => guard(() =>
            {
                game.StoryMusic(id == "off" ? null : id);
                return Done();
            })));

            runner.AddCommandHandler("contact_add", (Func<string, Awaitable>)(who => guard(() =>
            {
                if (state().AddContact(who))
                {
                    game.Phone.MarkUnseen(PhoneModal.ContactsApp);
                    screen.PulsePhone();
                }
                return Done();
            })));

            runner.AddCommandHandler("effort_max", (Func<string, string, Awaitable>)((who, form) => Seen(() =>
            {
                state().Awaken(who, form);
                return screen.Awakening(who, form);
            })));

            runner.AddCommandHandler("party_join", (Func<string, Awaitable>)(who => guard(() =>
            {
                state().JoinParty(who);
                return Done();
            })));

            runner.AddCommandHandler("battle", (Func<string, Awaitable>)(id => Seen(() => game.RunBattle(id))));

            runner.AddCommandHandler("dungeon", (Func<string, Awaitable>)(id => Seen(() => game.RunDungeon(id))));

            runner.AddCommandHandler("open_world", (Func<Awaitable>)(() => Seen(() => game.RunWorld())));

            runner.AddCommandHandler("nickname_ask", (Func<string, Awaitable>)(who => Seen(async () =>
            {
                var name = await game.Nickname.Ask(who);
                setString(NicknameVariable(who), name);
                setBool(NicknameVariable(who) + "_sore", GameData.NicknameSore(who, name));
            })));

            runner.AddCommandHandler("coop_rank", (Func<string, int, Awaitable>)((who, rank) => Seen(() =>
            {
                state().SetCoopRank(who, rank);
                game.Phone.MarkUnseen(PhoneModal.CoopApp);
                return screen.CoopCard(who, rank);
            })));

            // <<stat_up 能力ID 数值>>: one of the 陪伴生's five abilities goes up, with the 「胆量 提升了」 notice.
            runner.AddCommandHandler("stat_up", (Func<string, int, Awaitable>)((id, by) => Seen(() =>
            {
                var label = GameData.StatLabel(id);
                if (label == null) Debug.LogError($"<<stat_up {id} {by}>>：GameData.Stats 里没有这个能力");
                setFloat(StatVariable(id), state().RaiseStat(id, by));
                game.Phone.MarkUnseen(PhoneModal.InventoryApp);
                return screen.StatUp(label ?? id, by);
            })));

            runner.AddCommandHandler("ability_unlock", (Func<string, Awaitable>)(id => guard(() =>
            {
                if (!GameData.Abilities.ContainsKey(id)) Debug.LogError($"<<ability_unlock {id}>>：GameData.Abilities 里没有这个能力");
                state().UnlockAbility(id);
                game.Phone.MarkUnseen(PhoneModal.InventoryApp);
                return Done();
            })));

            runner.AddCommandHandler("deadline_set", (Func<string, int, int, Awaitable>)((id, month, day) => Seen(() =>
            {
                state().SetDeadline(id, month, day);
                return screen.DeadlineSet();
            })));

            runner.AddCommandHandler("chapter_end", (Func<string, Awaitable>)(id => Seen(() => screen.ChapterEnd(id))));
            RegisterStaging(runner, game, screen, guard);
        }

        // Who stands where and what the camera shows, for the main story's scenes in the open world (SceneDef.Place,
        // World/StoryStage.cs). Read as they are and logged when wrong, as below: a slip in the staging never stops the story.
        static void RegisterStaging(DialogueRunner runner, GameRoot game, StoryScreen screen, Func<Func<Awaitable>, Awaitable> guard)
        {
            void On(string name, Func<string[], Awaitable> run) => runner.AddCommandHandler(name, (Func<string[], Awaitable>)new Safely(name, run, guard).Run);
            void Now(string name, Action<string[]> run) => On(name, words =>
            {
                run(words);
                return Done();
            });
            OpenWorld Here() => OpenWorld.Current is OpenWorld w && !w.Gone && w.Staged ? w : throw new InvalidOperationException("这一场不在大世界的场景里");
            IFigure Who(string id) => Here().FindFigure(id == "我" ? GameState.PlayerId : id) ?? throw new ArgumentException($"{id} 不在台上");

            On("bring", w => Here().Cast(w[0], null, w[1], w.Length > 2 ? w[2] : "stand"));
            On("extra", w => Here().Cast(w[0], w[1], w[2], w.Length > 3 ? w[3] : "stand"));
            Now("walk", w => Here().Send(w[0], w[1], w.Length > 2 ? w[2] : "stand", w.Length > 3 ? w[3] : ""));
            Now("run", w => Here().Send(w[0], w[1], w.Length > 2 ? w[2] : "stand", run: true));
            Now("pose", w => Here().Posture(w[0], w[1]));
            // <<prop 道具 地点 [几倍大] [几秒] [roll]>>：写了几秒的滑过去、滚过去，不等它到
            On("prop", w => Here().Lay(w[0], w[1], Size(w, 2), w.Length > 3 ? Seconds(w, 3) : 0f, w.Length > 4 && w[4] == "roll"));
            Now("unprop", w => Here().Take(w[0]));
            Now("away", w => Here().Leave(w[0]));
            Now("turn", w => Here().Turn(w[0], w[1], w.Length > 2 && w[2] == "head"));
            Now("with", w => Here().With(w.Length > 0 ? w[0] : null));
            Now("shot", w => Here().Shoot(w[0], w.Length > 1 && w[1] == "hold"));
            Now("lights", w => Here().Lights(w[0] == "on"));
            Now("glow", w => Here().Glow(w.Length > 0 ? w[0] : null));
            Now("face", w => Who(w[0]).Face(w[1]));
            On("act", async w =>
            {
                await screen.Raise();
                Who(w[0]).Play(w[1], w.Length > 2 ? w[2] : null);   // the next line comes while it plays on
                Rap(game, w[1]).Forget();
            });
            Now("sfx", w => game.Audio.Sfx(w[0]));
            On("beat", w => screen.Beat(Seconds(w, 0)));
            On("crumble", w => screen.Crumble(Seconds(w, 0)));
            On("fade_out", async w =>
            {
                await screen.Raise();
                await Here().Fade(1f, 0.6f);
            });
            On("fade_in", w => Here().Fade(0f, 0.6f));

            // The scenes in the latent space (World/SeaStage.cs).
            float Amount(string[] w, int i, float usual) =>
                w.Length <= i ? usual : float.TryParse(w[i], NumberStyles.Float, CultureInfo.InvariantCulture, out var n) && n >= 0f ? n : throw new ArgumentException($"「{w[i]}」不是数");
            Now("noise", w =>
            {
                if (w[1] == "off") Here().Scatter(w[0]);
                else Here().Conjure(w[0], w[1], w[2], w.Length > 3 ? w[3] : "wary");
            });
            Now("drift", w => Here().Drift(w[0], w[1], Amount(w, 2, 0f), w.Length > 3 ? w[3] : null));
            Now("lamp", w => Here().Beam(w[0], Amount(w, 1, 1f)));
            Now("crack", w => Here().Crack(w[0]));
            Now("column", w => Here().Column(w[0]));
            Now("dim", w => Here().Dim(Seconds(w, 0), Amount(w, 1, 1f)));
            Now("lift", w => Here().Lift(Amount(w, 0, 0f), Amount(w, 1, 0f)));
        }

        // The commands of the nodes played on the second runner (StoryController.RunHint): hints inside the old maze and a
        // battle, and every conversation of the open world.
        //
        // The runner takes the words after the name as they are and they are read here: its own reading throws on a number
        // it cannot make out and never goes on, and so does a handler that throws, or a command nobody registered. A
        // conversation that hangs holds the whole world still, so whatever goes wrong here is logged and passed over.
        public static void RegisterHints(DialogueRunner runner, GameRoot game, Func<Func<Awaitable>, Awaitable> guard)
        {
            var known = new HashSet<string>();
            var dark = false; // <<fade_out>> not yet taken back
            void On(string name, Func<string[], Awaitable> run)
            {
                known.Add(name);
                runner.AddCommandHandler(name, (Func<string[], Awaitable>)new Safely(name, run, guard).Run);
            }
            void Now(string name, Action<string[]> run) => On(name, words =>
            {
                run(words);
                return Done();
            });
            Quests Book() => Quests.Of(game);
            OpenWorld Here() => OpenWorld.Current is OpenWorld w && !w.Gone ? w : throw new InvalidOperationException("要在大世界里才能用");
            void Tell(Happen what, string id, int count) => OpenWorld.Current?.Report(new WorldEvent(what, id, count));
            // 大世界的界面自己会报进出的东西和钱（WorldScreen.Count），再说一遍就重了。
            void Say(string text)
            {
                if (OpenWorld.Current == null || game.InDungeon) game.Notice(text);
            }

            On("mirror", w => w[0] == "walk" ? game.Dungeon.MirrorWalk() : game.Dungeon.Mirror(w[0] == "on"));
            On("reveal", w => game.Dungeon.Reveal(w[0]));

            // 委托
            Now("quest_start", w => Book().Start(w[0]));
            Now("quest_step", w => Book().Advance(w[0]));
            Now("quest_done", w => Book().Finish(w[0]));

            // 道具和钱
            Now("give", w =>
            {
                var item = Item(w[0]);
                var count = Number(w, 1, 1);
                game.State.AddItem(item.Id, count);
                Say($"得到　{item.Name}{Times(count)}");
                Tell(Happen.Got, item.Id, count);
            });
            Now("take", w =>
            {
                var item = Item(w[0]);
                var count = Mathf.Min(Number(w, 1, 1), game.State.ItemCount(item.Id));
                if (count == 0) return;
                for (var i = 0; i < count; i++) game.State.UseItem(item.Id);
                Say($"交出　{item.Name}{Times(count)}");
                Tell(Happen.Gave, item.Id, count);
            });
            Now("tokens", w =>
            {
                var by = Mathf.Max(Number(w, 0), -game.State.tokens);
                if (by == 0) return;
                game.State.tokens += by;
                Say($"token　{by:+#,0;-#,0}");
            });
            On("shop", w => Shops.Visit(w[0]));
            On("work", _ => Shops.Work(Here()));

            // 人
            Now("coop", w => Coops.Add(game, Character(w[0]), Number(w, 1, 1)));
            On("coop_rank", w =>
            {
                var who = Character(w[0]);
                var rank = Number(w, 1);
                game.State.SetCoopRank(who, rank);
                game.Phone.MarkUnseen(PhoneModal.CoopApp);
                return RankCard(game, who, rank);
            });
            void Raise(string[] w)
            {
                var label = GameData.StatLabel(w[0]) ?? throw new ArgumentException($"没有「{w[0]}」这个能力");
                var by = Number(w, 1, 1);
                runner.VariableStorage.SetValue(StatVariable(w[0]), (float)game.State.RaiseStat(w[0], by));
                game.Phone.MarkUnseen(PhoneModal.InventoryApp);
                game.Audio.Sfx("levelup", 0.6f);
                game.Notice($"{label} +{by}");
            }
            Now("stat", Raise);
            Now("stat_up", Raise);
            Now("ability_unlock", w =>
            {
                if (!GameData.Abilities.ContainsKey(w[0])) throw new ArgumentException($"没有「{w[0]}」这个能力");
                game.State.UnlockAbility(w[0]);
                game.Phone.MarkUnseen(PhoneModal.InventoryApp);
            });
            Now("contact_add", w =>
            {
                if (!game.State.AddContact(w[0])) return;
                game.Phone.MarkUnseen(PhoneModal.ContactsApp);
                game.Notice($"联系人　＋{w[0]}");
            });
            Now("party_join", w =>
            {
                var who = Character(w[0]);
                game.State.JoinParty(who);
                if (WorldSave.Mark(game.State.world.once, "outfit/" + who)) Equipment.Outfit(game.State, who);
            });
            On("nickname_ask", async w =>
            {
                var name = await game.Nickname.Ask(w[0]);
                runner.VariableStorage.SetValue(NicknameVariable(w[0]), name);
                runner.VariableStorage.SetValue(NicknameVariable(w[0]) + "_sore", GameData.NicknameSore(w[0], name));
            });
            Now("deadline_set", w => game.State.SetDeadline(w[0], Number(w, 1), Number(w, 2)));

            // 演出
            Now("face", w => (Here().FindFigure(w[0]) ?? throw new ArgumentException($"{w[0]} 不在这里")).Face(w[1]));
            // <<look 人 地点|人|off>>：只转头和眼睛，换机位就收回来，所以写在 <<shot>> 后面。
            Now("look", w => Here().Gaze(w[0], w[1]));
            On("act", async w =>
            {
                var who = Here().FindFigure(w[0]) ?? throw new ArgumentException($"{w[0]} 不在这里");
                Rap(game, w[1]).Forget();
                // 没有这个动作（或者这个人的模型）时是 0，Figure 那边已经报过。
                await Anim.Wait(Mathf.Min(0.7f, who.Play(w[1], w.Length > 2 ? w[2] : null) * 0.5f)); // the next line comes while it plays on
            });
            Now("sfx", w => game.Audio.Sfx(w[0]));
            // <<loud 音效>>：响得近处的人都回头看主角，鸽子飞走。
            Now("loud", w =>
            {
                game.Audio.Sfx(w[0]);
                Here().Loud();
            });
            Now("music", w => game.StoryMusic(w[0] == "off" ? null : w[0]));
            // 站台边那趟车：<<train stay>> 停在那里开着门，<<train go>> 关门开走。说完话照常跑。
            Now("train", w => Here().Life.Train(w[0] == "stay" || (w[0] == "go" ? false : throw new ArgumentException($"电车只能 stay、go，没有「{w[0]}」"))));
            // <<enter 场所 [站位]>>：黑着的时候换到别的场所去，话接着说。人和东西到了那边再叫、再摆。
            On("enter", w => dark ? Here().Travel(w[0], w.Length > 1 ? w[1] : "") : throw new InvalidOperationException("换场所之前先 <<fade_out>>"));
            Now("pass", w =>
            {
                Here().Clock.Advance(Mathf.Max(0, Number(w, 0)));
                if (dark) Here().Refill();
            });
            // <<weather rain>>：当场下起来；<<weather off>> 又听天气预报的，说完话也是。
            Now("weather", w => Here().Pour(w[0] == "rain" || (w[0] == "off" ? false : throw new ArgumentException($"没有「{w[0]}」这种天气"))));
            // <<until 2 59>>：钟走到今晚的两点五十九，已经过了就不动。
            Now("until", w =>
            {
                var clock = Here().Clock;
                var left = (Number(w, 0) * 60 + Number(w, 1, 0) - clock.Minutes + WorldClock.DayLength) % WorldClock.DayLength;
                if (left < WorldClock.DayLength / 2) clock.Advance(left);
            });
            // 剧情里说谁来了、谁走了，画面上也照办。「我」是主角自己换个地方。
            On("bring", w => Here().Bring(w[0], w[1], w.Length > 2 ? w[2] : "stand"));
            // 自己走过去，不等走到：<<walk 人 地点 [姿势|gone] [端着、捧着走的姿势]>>
            Now("walk", w => Here().Usher(w[0], w[1], w.Length > 2 ? w[2] : "stand", w.Length > 3 ? w[3] : ""));
            // <<away 人>>；<<away 客人 [几米]>>：没有名字的人走开，街上只清主角跟前几米的。
            Now("away", w => Here().SendAway(w[0], w.Length > 1 ? Seconds(w, 1) : 0f));
            // 原地换个样子、摆一件东西：说完话人回到原来的样子，东西收走。<<prop 道具 地点或人 [几倍大] [几秒] [roll]>>：写了几秒的滑过去、滚过去。
            Now("pose", w => Here().Hold(w[0], w[1]));
            // <<wear 人 面具|off [歪几度]>>：戴在脸上，戴着的再说一次是扶正。
            Now("wear", w => Here().Wear(w[0], w[1] == "off" ? null : w[1], Number(w, 2, 0)));
            On("prop", w => Here().Lay(w[0], w[1], Size(w, 2), w.Length > 3 ? Seconds(w, 3) : 0f, w.Length > 4 && w[4] == "roll"));
            Now("unprop", w => Here().Take(w[0]));
            // <<leave 道具>>：摆着的这件说完话不收，主角走远了才没有。
            Now("leave", w => Here().Spare(w[0]));
            // <<linger 人 一句话 表情>>：戏演完人还不走，再搭话说的那一句。
            Now("linger", w => Here().Linger(w[0], w[1], w.Length > 2 ? w[2] : "neutral"));
            Now("view", w => Here().View(w.Length > 0 ? w[0] : null));
            Now("study", w => Here().Study(w[0]));             // 主角把这件道具举到眼前看
            Now("shot", w => Here().Show(w[0], w.Length > 1 && w[1] == "hold"));
            On("fade_out", w =>
            {
                dark = true;
                return Here().Fade(1f, 0.5f);
            });
            On("fade_in", w =>
            {
                dark = false;
                return Here().Fade(0f, 0.6f);
            });

            // Lost, or run from: the rest of the conversation is what happens after a win, so it ends here, and is had again
            // from the start another time.
            On("fight", async w =>
            {
                if (!Encounters.Has(w[0])) throw new ArgumentException($"没有「{w[0]}」这群噪声体");
                if (await Encounters.Fight(Here(), w[0])) return;
                Book().TalkBroken();
                runner.Stop().Forget();
                await Never();
            });

            // Whatever else the story says somewhere (<<scene>>, <<cg>>, a slip of the pen) has nothing to do here.
            foreach (var name in StoryScript.Commands)
            {
                if (known.Contains(name) || name == "wait") continue; // <<wait 秒>> is the runner's own
                var missing = name;
                Now(missing, w => throw new InvalidOperationException("这里用不了这个命令"));
            }

            // The quests follow which nodes were played to their end (World/Quests.cs). This presenter's two hooks are free,
            // and run before whoever started the conversation hears that it is over.
            var presenter = runner.DialoguePresenters.OfType<StoryPresenter>().First();
            var talking = false;
            presenter.NodeEntered = node =>
            {
                if (!talking)
                {
                    talking = true;
                    // What classes, quests and gifts have raised since: the story's own variables catch up.
                    foreach (var (id, _) in GameData.Stats) runner.VariableStorage.SetValue(StatVariable(id), (float)game.State.Stat(id));
                    Book().TalkBegan();
                }
                Book().TalkEntered(node);
            };
            presenter.Completed = () =>
            {
                talking = false;
                Book().TalkEnded();
                if (!dark) return;
                dark = false;
                OpenWorld.Current?.Fade(0f, 0.6f).Forget();
            };
        }

        // One command on the second runner: what goes wrong is logged and the conversation goes on. A class of its own, as
        // the runner looks for `params` on the method, which a lambda has no way to carry.
        sealed class Safely
        {
            readonly string name;
            readonly Func<string[], Awaitable> run;
            readonly Func<Func<Awaitable>, Awaitable> guard;

            public Safely(string name, Func<string[], Awaitable> run, Func<Func<Awaitable>, Awaitable> guard)
            {
                this.name = name;
                this.run = run;
                this.guard = guard;
            }

            public Awaitable Run(params string[] words) => guard(async () =>
            {
                try
                {
                    await run(words);
                }
                catch (Exception e)
                {
                    var said = $"<<{name} {string.Join(" ", words)}>>".Replace(" >>", ">>");
                    if (e is IndexOutOfRangeException) Debug.LogError($"{said}：少写了东西");
                    else if (e is ArgumentException || e is InvalidOperationException) Debug.LogError($"{said}：{e.Message}");
                    else Debug.LogException(e);
                }
            });
        }

        // The whole number at `i`; `missing` stands in where nothing is written there.
        static int Number(string[] words, int i, int? missing = null)
        {
            if (i >= words.Length && missing is int left) return left;
            return float.TryParse(words[i], NumberStyles.Float, CultureInfo.InvariantCulture, out var n) ? Mathf.RoundToInt(n) : throw new ArgumentException($"「{words[i]}」不是数字");
        }

        // Seconds, metres: more than nothing.
        static float Seconds(string[] words, int i) =>
            float.TryParse(words[i], NumberStyles.Float, CultureInfo.InvariantCulture, out var n) && n > 0f ? n : throw new ArgumentException($"「{words[i]}」不是秒数、米数");

        // How many times its own size; nothing written there leaves it as it is.
        static float Size(string[] words, int i) =>
            i >= words.Length ? 1f : float.TryParse(words[i], NumberStyles.Float, CultureInfo.InvariantCulture, out var n) && n > 0f ? n : throw new ArgumentException($"「{words[i]}」不是倍数");

        static ItemDef Item(string id) => Items.Find(id) ?? throw new ArgumentException($"没有「{id}」这个道具");
        static string Character(string id) => GameData.Character(id)?.Id ?? throw new ArgumentException($"没有「{id}」这个角色");
        static string Times(int count) => count > 1 ? $" ×{count}" : "";

        // 用指节敲桌子的动作，每落一下响一声。
        static async Awaitable Rap(GameRoot game, string act)
        {
            var last = 0f;
            foreach (var at in Motions.Raps(act))
            {
                await Anim.Wait(at - last);
                last = at;
                game.Audio.Sfx("knock", 0.7f);
            }
        }

        // <<coop_rank>> outside the story screen: the card slammed over the world, till a key or three seconds.
        static async Awaitable RankCard(GameRoot game, string who, int rank)
        {
            var layer = Ui.El("fx-coop", game.Frame);
            Ui.Fill(layer);
            layer.pickingMode = PickingMode.Ignore;
            var card = CoopCardView.Build(GameData.Character(who), rank, layer);
            card.AddToClassList("fx-coop__card");
            game.Audio.Sfx("levelup");
            await Anim.Tween(0.4f, t =>
            {
                layer.style.opacity = Mathf.Clamp01(t * 2f);
                Ui.Turn(card, Mathf.Lerp(-30f, -4f, t));
                Ui.Zoom(card, Mathf.Lerp(0.3f, 1f, t));
            }, Ease.OutBack);
            var stamp = Fx.Stamp(layer, $"RANK {rank}", Palette.Green, 92f, -10f, new Vector2(1330, 640));
            game.Audio.Sfx("slam");
            await Anim.Wait(2f);
            await Fx.Dismiss(stamp);
            await Ui.FadeOutAndRemove(layer, 0.25f);
        }

        // What the scripts ask with, in both runners. Declared to the compiler too, or a .yarn using them does not compile.
#if UNITY_EDITOR
        [UnityEditor.InitializeOnLoadMethod]
#endif
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void RegisterFunctions() => Actions.AddRegistrationMethod((target, when) =>
        {
            void Add(string name, Delegate ask)
            {
                if (when == RegistrationType.Runtime) target.AddFunction(name, ask);
                else target.RegisterFunctionDeclaration(name, ask.Method.ReturnType, ask.Method.GetParameters().Select(p => p.ParameterType).ToArray());
            }
            GameState State() => GameRoot.Instance.State;

            // "" 没接过、现在这一步的 id、"done"
            Add("quest", (Func<string, string>)(id =>
            {
                var quests = Quests.Of(GameRoot.Instance);
                return quests.Done(id) ? "done" : quests.StepOf(id);
            }));
            // 大世界里的第几天
            Add("days", (Func<float>)(() => State().world.days));
            // 这个委托做完几天了：当天 0，没做完 -1
            Add("since", (Func<string, float>)(id => Quests.Of(GameRoot.Instance).Since(id)));
            Add("has", (Func<string, float>)(item => State().ItemCount(item)));
            Add("tokens", (Func<float>)(() => State().tokens));
            Add("slot", (Func<string>)(() => OpenWorld.Current?.Clock?.Slot ?? State().slot));
            // 现在几点，带小数：三点半是 3.5
            Add("hour", (Func<float>)(() => (OpenWorld.Current?.Clock?.Minutes ?? 0) / 60f));
            Add("stat", (Func<string, float>)(id => State().Stat(id)));
            Add("coop", (Func<string, float>)(who => State().Coop(GameData.Character(who)?.Id ?? who)?.rank ?? 0));
            Add("weekday", (Func<bool>)(() => new DateTime(GameData.Year, State().month, State().day).DayOfWeek is not (DayOfWeek.Saturday or DayOfWeek.Sunday)));
            Add("once", (Func<string, bool>)(key => WorldSave.Mark(State().world.once, "yarn/" + key)));
        });

        static async Awaitable Done()
        {
            await Awaitable.NextFrameAsync();
        }

        static Awaitable Never() => new AwaitableCompletionSource().Awaitable;
    }

    // What the compiled story holds, looked at from outside: which commands a node can come to, through every jump and
    // detour. A `=>` line group's own nodes are not followed (which one is picked is only known as it runs).
    public static class StoryScript
    {
        static readonly Dictionary<string, HashSet<string>> reached = new Dictionary<string, HashSet<string>>(); // node → its commands, whole
        static IDictionary nodes;

        // The program's own collections are protobuf's, an assembly this one has no reference to: read as plain ones.
        static IDictionary Nodes => nodes ??= Resources.Load<YarnProject>(StoryCommands.Project)?.Program is Program p
            ? (IDictionary)typeof(Program).GetProperty("Nodes").GetValue(p) : new Hashtable();

        static IEnumerable<Instruction> InstructionsOf(object node) => ((IEnumerable)typeof(Node).GetProperty("Instructions").GetValue(node)).Cast<Instruction>();

        // Every command used anywhere, by its first word.
        public static List<string> Commands => Nodes.Values.Cast<object>().SelectMany(InstructionsOf).Select(Command).Where(c => c != null).Select(FirstWord).Distinct().ToList();

        // The node moves this quest on by itself (<<quest_step>>, <<quest_done>>).
        public static bool Drives(string node, string quest) => Reached(node).Contains("quest_step " + quest) || Reached(node).Contains("quest_done " + quest);

        // The player can come out of it with the quest taken on.
        public static bool Starts(string node, string quest) => Reached(node).Contains("quest_start " + quest);

        // There is a battle in it.
        public static bool Fights(string node) => Reached(node).Any(c => FirstWord(c) == "fight");

        static string FirstWord(string command) => command.Split(' ')[0];

        static string Command(Instruction i) => i.InstructionTypeCase == Instruction.InstructionTypeOneofCase.RunCommand ? i.RunCommand.CommandText.Trim() : null;

        static HashSet<string> Reached(string from)
        {
            if (string.IsNullOrEmpty(from)) return new HashSet<string>();
            if (reached.TryGetValue(from, out var all)) return all;
            all = new HashSet<string>();
            var seen = new HashSet<string> { from };
            var next = new Queue<string>(seen);
            while (next.Count > 0)
            {
                var node = next.Dequeue();
                if (!Nodes.Contains(node)) continue;
                foreach (var i in InstructionsOf(Nodes[node]))
                {
                    if (Command(i) is string said) all.Add(said);
                    var to = i.InstructionTypeCase switch
                    {
                        Instruction.InstructionTypeOneofCase.RunNode => i.RunNode.NodeName,
                        Instruction.InstructionTypeOneofCase.DetourToNode => i.DetourToNode.NodeName,
                        _ => null,
                    };
                    if (to != null && seen.Add(to)) next.Enqueue(to);
                }
            }
            return reached[from] = all;
        }
    }
}
