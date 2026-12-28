using System.Collections.Generic;
using SystemPrompt.Battle;
using SystemPrompt.Story;
using SystemPrompt.UI;
using SystemPrompt.World;
using UnityEngine;
using UnityEngine.UIElements;

namespace SystemPrompt
{
    // Owns the UI Toolkit panel, the screens, the modal stack and the flow between title, story, the open
    // world, the latent-space maze and battle. The whole UI lives in a fixed 1920x1080 frame that is
    // letterboxed to the window; the 3D camera of the world, the maze and the battle field draws under it.
    public sealed class GameRoot : MonoBehaviour
    {
        public const float Width = 1920f;
        public const float Height = 1080f;

        public static GameRoot Instance { get; private set; }

        public GameSettings Settings { get; private set; }
        public SystemData Records { get; private set; }
        public AudioService Audio { get; private set; }
        public GameState State { get; private set; } = new GameState();
        public float PlaySeconds { get; private set; }

        public TitleScreen Title { get; private set; }
        public StoryScreen Story { get; private set; }
        public BattleScreen Battle { get; private set; }
        public DungeonScreen Dungeon { get; private set; }
        public WorldScreen City { get; private set; }

        public Transitions Transitions { get; private set; }

        public GameMenu Menu { get; private set; }
        public BacklogModal Backlog { get; private set; }
        public PhoneModal Phone { get; private set; }
        public ProfileModal Profile { get; private set; }
        public SaveLoadModal SaveLoad { get; private set; }
        public SettingsModal SettingsModal { get; private set; }
        public NewGameModal NewGame { get; private set; }
        public NicknameModal Nickname { get; private set; }
        public ConfirmModal Confirm { get; private set; }

        VisualElement frame;
        VisualElement modalLayer;
        VisualElement noticeLayer;
        readonly List<Modal> modals = new List<Modal>();
        IInputLayer screen;
        StoryController story;

        public bool ModalOpen => modals.Count > 0;
        public VisualElement Frame => frame;
        public bool InStory => story != null;
        public bool InBattle { get; private set; }
        public bool InDungeon { get; private set; }
        public bool InWorld { get; private set; }      // the open world stands, also while a battle or the old maze covers it
        string battleMusic = "battle"; // the battle's own track (BattleDef.Music)
        string dungeonMusic = "sea";   // the area's (DungeonDef.Music)
        string storyMusic;             // <<music 曲名>>: instead of the scene's, until the scene changes or a battle or the maze starts
        bool resultsUp;                // the battle is won and its results are on screen
        public StoryController StoryRunner => story;
        // In the latent space only beside a lit beacon (DungeonScreen.AtBeacon), and then with the maze's state.
        public bool CanSave => story?.Checkpoint != null && !InBattle && (InWorld ? WorldCanSave : !InDungeon || Dungeon.AtBeacon);
        // The open world: anywhere, except that its mazes save through a beacon too. Using one is an interaction, so
        // the world is Busy while the beacon's own save page is up, and never when the menu opens.
        bool WorldCanSave => !InDungeon && OpenWorld.Current is OpenWorld w && w.Place != null && !w.Talking && (w.Place.Kind != PlaceKind.Maze || w.Busy);
        // A beacon save being loaded: its area's <<dungeon>> picks it up (RunDungeon).
        DungeonSave resume;

        void Awake()
        {
            Instance = this;
            DontDestroyOnLoad(gameObject);
            Settings = GameSettings.Load();
            Records = SystemData.Load();
            Settings.ApplyDisplay();
            Audio = gameObject.AddComponent<AudioService>();
            Audio.Init(Settings);
            Fonts.Init();
            global::SystemPrompt.Dungeon.SeaArt.WarmText();
            global::SystemPrompt.Dungeon.SeaArt.WarmCaustics();
            global::SystemPrompt.Dungeon.SeaArt.WarmShaders();
            BuildUi();
            EnterTitle();
            Transitions.Boot().Forget();
        }

        void BuildUi()
        {
            var panel = ScriptableObject.CreateInstance<PanelSettings>();
            panel.name = "System Prompt Panel";
            panel.themeStyleSheet = Resources.Load<ThemeStyleSheet>("UI/SystemPromptTheme");
            panel.scaleMode = PanelScaleMode.ScaleWithScreenSize;
            panel.referenceResolution = new Vector2Int((int)Width, (int)Height);
            panel.screenMatchMode = PanelScreenMatchMode.Expand; // never smaller than 1920x1080, so the frame always fits
            panel.clearColor = false; // the UI camera clears to black; in the maze the 3D shows through

            var document = gameObject.AddComponent<UIDocument>();
            document.panelSettings = panel;
            var root = document.rootVisualElement;
            Ui.Fill(root);
            root.styleSheets.Add(Resources.Load<StyleSheet>("UI/SystemPrompt"));
            root.AddToClassList("sp-root");
            if (root.panel != null) IgnoreNavigation(root.panel);
            else root.RegisterCallback<AttachToPanelEvent>(e => IgnoreNavigation(e.destinationPanel));

            frame = Ui.El("sp-frame", root);
            var screens = Ui.El("sp-screens", frame);
            Ui.Fill(screens);
            modalLayer = Ui.El("sp-modals", frame);
            Ui.Fill(modalLayer);
            modalLayer.pickingMode = PickingMode.Ignore;
            noticeLayer = Ui.El("sp-notices", frame);
            Ui.Fill(noticeLayer);
            noticeLayer.pickingMode = PickingMode.Ignore;
            Transitions = new Transitions(this, frame);

            Title = new TitleScreen(this, screens);
            Story = new StoryScreen(this, screens);
            Battle = new BattleScreen(this, screens);
            Dungeon = new DungeonScreen(this, screens);
            City = new WorldScreen(this, screens);

            Menu = new GameMenu(this);
            Backlog = new BacklogModal(this);
            Phone = new PhoneModal(this);
            Profile = new ProfileModal(this);
            SaveLoad = new SaveLoadModal(this);
            SettingsModal = new SettingsModal(this);
            NewGame = new NewGameModal(this);
            Nickname = new NicknameModal(this);
            Confirm = new ConfirmModal(this);
        }

        // Every menu is driven by GameInput. UI Toolkit's own arrow and Tab navigation would also move the
        // focus, and with nothing focused it lands on the one focusable element: in the registration, ←→ on
        // the gender row put the cursor back in the name field, so the arrows typed instead of switching.
        static void IgnoreNavigation(IPanel panel) =>
            panel.visualTree.RegisterCallback<NavigationMoveEvent>(e => panel.focusController.IgnoreEvent(e), TrickleDown.TrickleDown);

        void Update()
        {
            GameInput.Update();
            if (InStory && !ModalOpen) PlaySeconds += Time.unscaledDeltaTime;
            // 提示排在哪：大世界里平时在右上角的键和迷宫的维护进度下面；说话时 HUD 都收走了，贴着上沿，不压选项和对白框。
            if (screen == Story) noticeLayer.style.paddingTop = 130f;
            else if (screen != City) noticeLayer.style.paddingTop = StyleKeyword.Null;
            else noticeLayer.style.paddingTop = !ModalOpen && OpenWorld.Current != null && OpenWorld.Current.Talking ? 40f : 256f;
            if (Transitions.Busy)
            {
                Transitions.HandleInput(); // nothing to act on while the screen is covered but hurrying it
                return;
            }
            var top = modals.Count > 0 ? modals[modals.Count - 1] : null;
            Stick(top);
            if (top != null) top.HandleInput();
            else screen?.HandleInput();
        }

        readonly Nav stick = new Nav();
        object stickOn;                // the menu or screen it was on last frame

        // The left stick as the direction buttons, for the menus that only know those. Still pushed from walking when the
        // menu comes up does not count.
        void Stick(Modal top)
        {
            var layer = (object)top ?? screen;
            if (layer != stickOn) stick.Reset();
            stickOn = layer;
            if (top != null ? top.OwnStick : screen == City || screen == Dungeon) return;
            var by = stick.Step();
            if (by.y != 0) GameInput.Press(by.y < 0 ? Btn.Up : Btn.Down);
            if (by.x != 0) GameInput.Press(by.x < 0 ? Btn.Left : Btn.Right);
        }

        void OnApplicationPause(bool paused)
        {
            if (paused) Records.Save();
        }

        void OnApplicationQuit() => Records.Save();

        // ------------------------------------------------------------------ modals

        public void OpenModal(Modal m)
        {
            modals.Remove(m);
            modals.Add(m);
            modalLayer.Add(m.Root);
            m.Root.BringToFront();
            Stacked();
        }

        // The modal removes its own layer once its exit animation has played.
        public void CloseModal(Modal m)
        {
            var wasTop = modals.Count > 0 && modals[modals.Count - 1] == m;
            modals.Remove(m);
            if (wasTop && modals.Count > 0) modals[modals.Count - 1].Regain();
            Stacked();
        }

        // Every modal under another marked (is-under: its key hints go, the top one's would land on them), and the
        // story told whether anything full-screen is up.
        void Stacked()
        {
            for (var i = 0; i < modals.Count; i++) modals[i].Root.EnableInClassList("is-under", i < modals.Count - 1);
            Story.SetCovered(modals.Exists(x => x.CoversScreen));
        }

        void CloseAllModals()
        {
            for (var i = modals.Count - 1; i >= 0; i--) modals[i].Close();
        }

        public void Notice(string text)
        {
            var n = Ui.El("sp-notice", noticeLayer);
            Shape.Backdrop(n, Shape.Slant(14), Palette.Ink.WithAlpha(0.94f)).Stroke(Palette.Green, 2);
            Ui.Text(text, "sp-notice__text", n, FontKind.Bold);
            NoticeLife(n).Forget();
        }

        // 转场盖着的时候不算数，不然读档、战败醒来那几句一闪都看不见。
        async Awaitable NoticeLife(VisualElement n)
        {
            n.style.opacity = 0f;
            while (Transitions.Busy) await Awaitable.NextFrameAsync();
            await Anim.Tween(0.18f, t =>
            {
                n.style.opacity = t;
                n.style.translate = new Translate((1 - t) * 120f, 0);
            });
            for (var seen = 0f; seen < 1.8f; seen += Time.unscaledDeltaTime)
            {
                while (Transitions.Busy) await Awaitable.NextFrameAsync();
                await Awaitable.NextFrameAsync();
            }
            await Ui.FadeOutAndRemove(n, 0.3f);
        }

        // ------------------------------------------------------------------ flow

        void SetScreen(IInputLayer s)
        {
            screen = s;
            Title.Show(s == Title);
            Story.Show(s == Story);
            Battle.Show(s == Battle);
            Dungeon.Show(s == Dungeon);
            City.Show(s == City);
            var staged = s == Story && Story.Live; // the story in one of the open world's places
            OpenWorld.Current?.Show(s == City || staged);
            // The panel's and the frame's own backdrops would hide the 3D cameras.
            var is3d = s == Dungeon || s == Battle || s == City || staged;
            frame.parent.EnableInClassList("is-3d", is3d);
            frame.EnableInClassList("is-3d", is3d);
        }

        // The story went between a painted scene and one in the open world.
        public void Restage()
        {
            if (screen == Story) SetScreen(Story);
        }

        // Slash from the menu; a lost battle loses the signal, the chapter's end switches off.
        public void ShowTitle(Wipe wipe = Wipe.Slash) => Transitions.Play(wipe, EnterTitle).Forget();

        void EnterTitle()
        {
            StopStory();
            CloseAllModals();
            State = new GameState();
            PlaySeconds = 0;
            SetScreen(Title);
            Title.Enter();
        }

        // The story starts once the wipe has cleared, so its first presentation is seen from the start.
        public void StartNewGame(string playerName, string gender)
        {
            StoryController run = null;
            Transitions.Play(Wipe.Slash,
                () => run = BeginStory(new GameState { playerName = playerName, playerGender = gender }, 0),
                after: () =>
                {
                    if (run == story) run.StartNew(playerName, gender);
                }).Forget();
        }

        // 直接进城: past the prologue, into the open world with what it would have left behind.
        public void StartInCity(string playerName, string gender) => LoadGame(WorldEntry.SkipPrologue(playerName, gender));

        public void LoadGame(SaveData data)
        {
            if (data.InWorld)
            {
                LoadWorld(data).Forget();
                return;
            }
            StoryController run = null;
            Transitions.Play(Wipe.Slash,
                () =>
                {
                    run = BeginStory(data.state.Clone(), data.playSeconds);
                    resume = data.InDungeon ? data.dungeon : null;
                },
                after: () =>
                {
                    if (run == story) run.StartFrom(data);
                }).Forget();
        }

        // A save made in the open world: the wipe holds until the city stands again (RunWorld), so the story's
        // screen in between never shows.
        async Awaitable LoadWorld(SaveData data)
        {
            await Transitions.Cover(Wipe.Slash);
            try
            {
                var run = BeginStory(data.state.Clone(), data.playSeconds);
                arriving = true;
                run.StartFrom(data);
                while (run == story && arriving) await Awaitable.NextFrameAsync();
            }
            finally
            {
                arriving = false;
                await Transitions.Reveal();
            }
        }

        public void Continue()
        {
            var latest = SaveSystem.MostRecent();
            if (latest != null) LoadGame(latest.Data);
        }

        StoryController BeginStory(GameState state, float seconds)
        {
            StopStory();
            CloseAllModals();
            State = state;
            PlaySeconds = seconds;
            Phone.ResetSeen();
            Story.Reset();
            Story.RestoreScene();
            SetScreen(Story);
            UpdateMusic();
            story = new StoryController(this, Story);
            story.Finished += OnStoryFinished;
            return story;
        }

        void StopStory()
        {
            // The story let go of first: aborting a battle or a dive runs what awaited it there and then, and that
            // checks it is still the story's (run == story) before it goes on, or a dive left for a load would play
            // its way back up after the load's own dive and take that one down with it.
            var old = story;
            story = null;
            resume = null;
            Battle.Abort();
            InBattle = false;
            Dungeon.Abort();
            InDungeon = false;
            DropSea();
            CloseWorld();
            storyMusic = null;
            resultsUp = false;
            old?.Stop();
        }

        void OnStoryFinished()
        {
            Records.Save();
            ShowTitle(Wipe.Shutdown);
        }

        // Battles (their own track, then the results'), the maze (the area's), a track the story asked for, or
        // else the story's current scene (StoryScreen calls this when the scene changes).
        public void UpdateMusic()
        {
            if (InBattle) Audio.PlayMusic(resultsUp ? "results" : battleMusic);
            else if (InDungeon) Audio.PlayMusic(dungeonMusic);
            else if (InWorld && !string.IsNullOrEmpty(OpenWorld.Current?.Music)) Audio.PlayMusic(OpenWorld.Current.Music);
            else if (storyMusic != null) Audio.PlayMusic(storyMusic);
            else if (GameData.Scenes.TryGetValue(State.scene ?? "", out var def)) Audio.PlayMusic(def.Music);
            else Audio.StopMusic();
        }

        // <<music 曲名>> and <<music off>>; a scene change also ends it (null).
        public void StoryMusic(string name)
        {
            storyMusic = name;
            UpdateMusic();
        }

        // The battle's results coming up: its music gives way to the results'.
        public void ResultsMusic()
        {
            resultsUp = true;
            UpdateMusic();
        }

        // <<battle>>, or a noise body met in the maze: the caller waits here until the results screen
        // closes, then the screen it came from is back.
        public async Awaitable RunBattle(string id, BattleOpening opening = BattleOpening.Normal)
        {
            var def = Battles.Get(id);
            if (def == null)
            {
                Debug.LogError($"<<battle {id}>>：Battles 里没有这场战斗，直接跳过");
                return;
            }
            await RunBattle(def, opening);
        }

        // A battle put together on the spot (noise bodies that joined up in the maze) or one from Battles.
        public async Awaitable RunBattle(BattleDef def, BattleOpening opening = BattleOpening.Normal)
        {
            var run = story;
            var back = screen;
            InBattle = true;
            battleMusic = def.Music;
            storyMusic = null;
            resultsUp = false;
            Awaitable battle = null;
            await Transitions.Cover(Wipe.Battle);
            try
            {
                if (run == story)
                {
                    SetScreen(Battle);
                    UpdateMusic();
                    battle = Battle.Run(def, run, opening); // sets up the field before its first await, so it is ready to reveal
                }
            }
            finally
            {
                await Transitions.Reveal();
            }
            try
            {
                if (battle != null) await battle;
            }
            finally
            {
                if (run == story) InBattle = false;
                resultsUp = false;
            }
            if (run != story) return;
            await Transitions.Cover(Wipe.Slash);
            if (run == story)
            {
                SetScreen(back);
                UpdateMusic();
                if (screen == Story && Story.Live)
                {
                    Story.Hold(); // the script puts everyone where the battle left them before the wipe lifts
                    return;
                }
            }
            await Transitions.Reveal();
        }

        // The area of the latent space that stands: the maze (RunDungeon) and the story's scenes in it (OpenWorld's
        // SeaStage.cs) share it, so a scene ends where the player walks on from and the next one begins where they
        // stopped. Another area, or dry land, takes it down.
        global::SystemPrompt.Dungeon.DungeonWorld sea;

        // Null when the story was left while it was being built.
        public async Awaitable<global::SystemPrompt.Dungeon.DungeonWorld> Sea(global::SystemPrompt.Dungeon.DungeonDef area)
        {
            if (sea != null && sea.Def == area) return sea;
            DropSea();
            var run = story;
            var made = await global::SystemPrompt.Dungeon.DungeonWorld.Create(area, State.playerGender, State.FormOf("DeepSeek") != null);
            if (run != story)
            {
                made.Drop();
                return null;
            }
            return sea = made;
        }

        public void DropSea()
        {
            if (sea == null) return;
            sea.Drop();
            sea = null;
        }

        // <<dungeon>>: the story waits here while the player explores, until the area ends (its goal, or
        // the maintenance running out). The main story goes on in the same sea: the screen stays dark after it until the
        // next <<scene>> has everyone in place, so one has to follow.
        public async Awaitable RunDungeon(string id)
        {
            var run = story;
            var back = screen;
            InDungeon = true;
            Awaitable explore = null;
            var area = global::SystemPrompt.Dungeon.Dungeons.Get(id);
            if (InWorld) area = area?.Again();
            dungeonMusic = area?.Music ?? "sea";
            storyMusic = null;
            var stage = Story.Live ? OpenWorld.Current : null;
            var here = sea != null && sea.Def == area; // a scene has just played in it
            // The area is built while the dive plays, a piece a frame, and the dive holds on DIVE until it is. One still
            // on the screen goes first, under the cover.
            var building = area != null && sea == null ? Sea(area) : null;
            await Transitions.Cover(here ? Wipe.Fade : Wipe.Dive, area != null ? $"{area.Area} · {area.Layer}" : null);
            try
            {
                stage?.GiveBack();
                var world = building != null ? await building : area != null && run == story ? await Sea(area) : null;
                if (run == story)
                {
                    SetScreen(Dungeon);
                    UpdateMusic();
                    var from = resume != null && resume.area == id ? resume : null;
                    resume = null;
                    explore = Dungeon.Run(id, run, world, from);
                }
            }
            finally
            {
                await Transitions.Reveal(explore != null && !here ? Dungeon.Arrive : null);
            }
            try
            {
                if (explore != null) await explore;
            }
            finally
            {
                if (run == story) InDungeon = false;
            }
            if (run != story) return;
            var on = run != null && !InWorld;
            await Transitions.Cover(on ? Wipe.Fade : Wipe.Surface);
            if (run == story)
            {
                Dungeon.Leave();
                if (on) Story.Hold();
                else DropSea();
                SetScreen(back);
                UpdateMusic();
                if (on) return;
            }
            await Transitions.Reveal();
        }

        // <<open_world>>: the player is loose in the city from here on. The story waits on this command; quests and
        // conversations play out in the world on the second runner (StoryController.RunHint). Only the title or a
        // load ends it (StopStory).
        bool arriving; // LoadWorld holds its wipe up until this is done

        public async Awaitable RunWorld()
        {
            var run = story;
            storyMusic = null;
            var covered = arriving;
            if (!covered) await Transitions.Cover(Wipe.Location, "潜川学园");
            try
            {
                if (run == story) await OpenCity(run);
            }
            finally
            {
                if (covered) arriving = false;
                else await Transitions.Reveal();
            }
            while (run == story) await Awaitable.NextFrameAsync();
        }

        // <<scene>> to one of the open world's places, under the wipe: the world is built for the first one and kept, the
        // clock goes to the slot of the day, the player to where the scene opens. Null when the story was left meanwhile.
        public async Awaitable<OpenWorld> StageScene(SceneDef def)
        {
            var run = story;
            var opening = new Opening(def.Place, def.At, GameData.StoryMinutes(State.slot));
            var world = OpenWorld.Current ?? await OpenWorld.Create(this, State.world, opening);
            if (run == story && !world.Gone) await world.Stage(opening);
            if (run == story && !world.Gone) return world;
            if (OpenWorld.Current == world && run != story) world.Drop();
            return null;
        }

        async Awaitable OpenCity(StoryController run)
        {
            // Straight on from the story's last scene in it, or built afresh.
            var world = OpenWorld.Current is OpenWorld stood && stood.Staged ? stood : null;
            if (world != null) await world.Strike();
            else world = await OpenWorld.Create(this, State.world);
            if (run != story)
            {
                world.Drop();
                return;
            }
            InWorld = true;
            State.world.active = true;
            State.chapter = WorldEntry.Chapter;
            Story.Vacate();
            world.OldSea = () => RunDungeon("cache_sea_shallows");
            var fresh = !State.world.begun;
            Quests.Of(this).Attach(world);
            City.Attach(world);
            // 头一条委托在界面接上之前就开始了，横幅在这里补上。
            if (fresh && Content.Quest(Quests.Of(this).Tracked) is QuestDef first) City.Banner("新委托", first.Title, Palette.Hex("#FFD23F"), "confirm");
            SetScreen(City);
            UpdateMusic();
        }

        void CloseWorld()
        {
            InWorld = false;
            Quests.Of(this).Detach();
            City.Attach(null);
            OpenWorld.Current?.Drop();
        }

        // ------------------------------------------------------------------ saves

        public bool SaveTo(int slot)
        {
            if (!CanSave)
            {
                var below = InDungeon || OpenWorld.Current?.Place?.Kind == PlaceKind.Maze;
                Notice(InBattle ? "战斗中无法存档" : InDungeon && InWorld ? "从手机下来的这一趟不能存档，回去再存" : below ? "潜空间里只能在点亮的信标旁存档" : "现在无法存档");
                return false;
            }
            SaveData data;
            byte[] photo = null;
            if (InDungeon)
            {
                data = story.Snapshot();
                data.dungeon = Dungeon.Capture();
            }
            else if (InWorld)
            {
                OpenWorld.Current.Capture();
                data = story.Snapshot();
                photo = WorldEntry.Photo(OpenWorld.Current.Camera);
            }
            else
            {
                data = JsonUtility.FromJson<SaveData>(JsonUtility.ToJson(story.Checkpoint));
                if (Story.Live) photo = WorldEntry.Photo(OpenWorld.Current.Camera);
            }
            data.playSeconds = PlaySeconds;
            try
            {
                SaveSystem.Write(slot, data, photo);
            }
            catch (System.Exception e)
            {
                Debug.LogException(e);
                Notice("存档失败：无法写入文件");
                return false;
            }
            Records.Save();
            return true;
        }

        public void QuickSave()
        {
            if (SaveTo(SaveSystem.QuickSlot)) Notice(InDungeon ? "快速存档完成（从这座信标继续）" : InWorld ? "快速存档完成" : "快速存档完成（从本节开头继续）");
        }

        public void QuickLoad()
        {
            var info = SaveSystem.Read(SaveSystem.QuickSlot);
            if (info.Data == null)
            {
                Notice(info.Error ?? "还没有快速存档");
                return;
            }
            LoadGame(info.Data);
            Notice("已读取快速存档");
        }

        // Where the player is, for the pause menu.
        public string PlaceLabel => InWorld ? InDungeon ? GameData.SceneLabel("cache_sea") : WorldEntry.Where(OpenWorld.Current) : GameData.SceneLabel(State.scene);

        // The Yarn variables the phone profile shows as "how she calls you" and "how you call her".
        public string StoryString(string variable) => story?.GetString(variable) ?? "";
        public bool StoryBool(string variable) => story?.GetBool(variable) ?? false;
    }
}
