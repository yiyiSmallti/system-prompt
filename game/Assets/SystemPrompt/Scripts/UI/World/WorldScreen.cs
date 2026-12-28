using System;
using System.Collections.Generic;
using SystemPrompt.Battle;
using SystemPrompt.Story;
using SystemPrompt.World;
using UnityEngine;
using UnityEngine.UIElements;

namespace SystemPrompt.UI
{
    // 大世界的屏幕：3D 画面归 OpenWorld，这里是上面那层字。走动时左上角一张小地图、地名和钟点、追踪中的委托，左下角两张小头像，
    // 右上角一排按键提示，别的地方全空着；说话时这些收起来，换 WorldTalk 的对白框。地图、委托册、背包、商店、委托板、拍照
    // 六个界面也由它造好拿着。用法：
    //   screen = new WorldScreen(game, 放屏幕的那一层);   只造一次
    //   screen.Attach(world);                            进大世界时，world.Lines 会接到这里；null 是离开
    //   screen.Show(true / false);                       换屏幕时，和 DungeonScreen.Show 一样
    public sealed class WorldScreen : IInputLayer, ILinePresenter
    {
        const float MiniScale = 1.55f, MiniMaze = 3.2f;       // 小地图一米几个像素；屋子按大小来，尽量一眼看全
        const float Reach = 6f;                               // 离目标这么近就不再标路
        const float AskFar = 26f;                             // 多远看得见有委托的人头顶的记号

        public readonly VisualElement Root;
        public WorldTalk Talk { get; }
        public WorldMap Map { get; }
        public QuestModal Quests { get; }
        public BagModal Bag { get; }
        public ShopModal Shop { get; }
        public BoardModal Board { get; }
        public PhotoMode Photo { get; }
        public OpenWorld World => world;

        readonly GameRoot game;
        readonly VisualElement hud, field, talkLayer, corner, party, slips, prompt, timer, timerFill, quest, waypoint, asks, title, banner, keys;
        readonly OverheadLayer heads;
        readonly MapView mini;
        readonly Label placeName, zoneName, clock, date, questTitle, questStep, questHint, questCount, questFar, promptVerb, promptName, timerName, timerText, wayFar, titleTag, bannerTag, bannerText;
        readonly SplitText titleName;
        readonly Shape bannerShape;
        readonly GlyphIcon questDot, phoneDot;

        OpenWorld world;
        bool shown, hudOn = true;
        float hudAlpha = 1f, slow;
        string district = "", zone = "", waiting = "";
        float waitingSince;
        readonly HashSet<string> titled = new HashSet<string>();      // 这次进来已经报过大字的街区
        int tokens;
        readonly Dictionary<string, int> bag = new Dictionary<string, int>();
        Interactable prompted;
        Vector2 promptAt;
        QuestDef tracked;
        Vector3 goal, goalNow;                                       // 追踪的那条要去的地方；人会走动，画的时候慢慢跟过去
        bool hasGoal;
        readonly List<(IFigure Who, Vector3 At)> askers = new List<(IFigure, Vector3)>();
        int titleShown, bannerShown;
        readonly Queue<(string Tag, string Text, Color Color, string Sound)> banners = new Queue<(string, string, Color, string)>();

        public WorldScreen(GameRoot game, VisualElement parent)
        {
            this.game = game;
            Root = Ui.El("sp-screen sp-world", parent);
            Ui.Fill(Root);
            Root.pickingMode = PickingMode.Ignore;
            Root.RegisterCallback<ClickEvent>(_ =>
            {
                if (Talk.Active) Talk.Advance();
            });

            // 标在画面里的（路标、有委托的人）压在头顶的字下面，和 HUD 一起淡出。
            field = Layer(Root);
            asks = Layer(field);
            waypoint = Ui.El("sp-world__way", field);
            new GlyphIcon(Glyph.Target, "sp-world__way-mark is-back", waypoint, Palette.Ink);
            new GlyphIcon(Glyph.Target, "sp-world__way-mark", waypoint, Palette.Green);
            var far = Ui.El("sp-world__way-plate", waypoint);
            Shape.Backdrop(far, Shape.Slant(5), Palette.Ink.WithAlpha(0.72f));
            wayFar = Ui.Text("", "sp-world__way-far", far, FontKind.MonoBold);
            heads = new OverheadLayer(Root);
            hud = Layer(Root);

            // ---- 左上角
            corner = Ui.El("sp-world__corner", hud);
            var frame = Ui.El("sp-world__mini", corner);
            Shape.Backdrop(frame, Shape.Crooked(12), Palette.Ink).Shadow(new Vector2(6, 6), Palette.Ink.WithAlpha(0.45f));
            mini = new MapView("sp-world__mini-view", frame) { Outline = Shape.Crooked(12) };
            var rim = new Shape(Shape.Crooked(12), Color.clear).Stroke(Palette.Paper, 3);
            Ui.Fill(rim);
            frame.Add(rim);
            Ui.Text("N", "sp-world__north", frame, FontKind.MonoBold);

            var place = Ui.El("sp-world__place", corner);
            Shape.Backdrop(place, Shape.Slant(12), Palette.Ink);
            placeName = Ui.Text("", "sp-world__place-name", place, FontKind.Black);
            zoneName = Ui.Text("", "sp-world__place-zone", place, FontKind.Bold);
            var time = Ui.El("sp-world__time", corner);
            Shape.Backdrop(time, Shape.Slant(9), Palette.Ink.WithAlpha(0.66f));
            clock = Ui.Text("", "sp-world__clock", time, FontKind.MonoBold);
            date = Ui.Text("", "sp-world__date", time, FontKind.Bold);

            quest = Ui.El("sp-world__quest", corner);
            Shape.Backdrop(quest, Shape.Slant(9), Palette.Ink.WithAlpha(0.66f));
            var head = Ui.El("sp-world__quest-head", quest);
            new GlyphIcon(Glyph.Target, "sp-world__quest-mark", head, Palette.Green);
            questTitle = Ui.Text("", "sp-world__quest-title", head, FontKind.Black);
            questFar = Ui.Text("", "sp-world__quest-far", head, FontKind.MonoBold);
            var line = Ui.El("sp-world__quest-line", quest);
            questStep = Ui.Text("", "sp-world__quest-step", line, FontKind.Bold);
            questCount = Ui.Text("", "sp-world__quest-count", line, FontKind.MonoBold);
            questHint = Ui.Text("", "sp-world__quest-hint", quest, FontKind.Bold);

            // ---- 右上角
            keys = Ui.El("sp-world__keys", hud);
            Shape.Backdrop(keys, Shape.Slant(14), Palette.Ink.WithAlpha(0.52f));
            Key(Glyph.Map, "M", "↑");
            questDot = Key(Glyph.Quest, "J", "↓");
            Key(Glyph.Bag, "B", "←");
            Key(Glyph.Camera, "C", "→");
            phoneDot = Key(Glyph.Phone, "Tab", "Y");

            // ---- 中间：限时
            timer = Ui.El("sp-world__timer", hud);
            Shape.Backdrop(timer, Shape.Slant(12), Palette.Ink.WithAlpha(0.86f)).Stroke(Palette.Hex("#FFD23F"), 2);
            new GlyphIcon(Glyph.Clock, "sp-world__timer-icon", timer, Palette.Hex("#FFD23F"));
            timerName = Ui.Text("", "sp-world__timer-name", timer, FontKind.Bold);
            var track = Ui.El("sp-world__timer-track", timer);
            timerFill = Ui.El("sp-world__timer-fill", track);
            timerText = Ui.Text("", "sp-world__timer-text", timer, FontKind.MonoBold);

            party = Ui.El("sp-world__party", hud);

            prompt = Ui.El("sp-world__prompt", hud);
            Shape.Backdrop(prompt, Shape.Slant(12), Palette.Ink.WithAlpha(0.88f)).Shadow(new Vector2(5, 5), Palette.Green.WithAlpha(0.9f));
            new KeyCap("F", "X", "sp-world__prompt-key", prompt);
            promptVerb = Ui.Text("", "sp-world__prompt-verb", prompt, FontKind.Black);
            promptName = Ui.Text("", "sp-world__prompt-name", prompt, FontKind.Bold);
            Ui.Show(prompt, false);

            // ---- 说话时也留着的
            slips = Ui.El("sp-world__slips", Root);
            slips.pickingMode = PickingMode.Ignore;
            banner = Ui.El("sp-world__banner", Root);
            bannerShape = Shape.Backdrop(banner, Shape.Slant(16), Palette.Ink.WithAlpha(0.92f)).Shadow(new Vector2(7, 7), Palette.Green);
            bannerTag = Ui.Text("", "sp-world__banner-tag", banner, FontKind.Black);
            bannerText = Ui.Text("", "sp-world__banner-text", banner, FontKind.Black);
            Ui.Show(banner, false);
            title = Ui.El("sp-world__title", Root);
            var band = new Shape(Shape.Slant(30), Palette.Green);
            band.AddToClassList("sp-world__title-band");
            title.Add(band);
            var plate = Ui.El("sp-world__title-plate", title);
            Shape.Backdrop(plate, Shape.Slant(9), Palette.Ink);
            titleTag = Ui.Text("", "sp-world__title-tag", plate, FontKind.MonoBold);
            titleName = new SplitText("", "sp-world__title-name", FontKind.Black);
            title.Add(titleName);
            Ui.Show(title, false);
            foreach (var e in new[] { hud, corner, waypoint, keys, timer, party, prompt, banner, title }) Still(e);

            talkLayer = Layer(Root);
            Talk = new WorldTalk(game, talkLayer) { RoleOf = Guide.RoleOf };

            Map = new WorldMap(game, this);
            Quests = new QuestModal(game, this);
            Bag = new BagModal(game, this);
            Shop = new ShopModal(game, this);
            Board = new BoardModal(game, this);
            Photo = new PhotoMode(game, this);

            Root.schedule.Execute(Tick).Every(0);
            Show(false);
        }

        static VisualElement Layer(VisualElement parent)
        {
            var e = Ui.El(null, parent);
            Ui.Fill(e);
            e.pickingMode = PickingMode.Ignore;
            return e;
        }

        // 走动时整层都不吃点击。
        static void Still(VisualElement e)
        {
            e.pickingMode = PickingMode.Ignore;
            foreach (var c in e.Children()) Still(c);
        }

        GlyphIcon Key(Glyph icon, string key, string pad)
        {
            var e = Ui.El("sp-world__key", keys);
            new GlyphIcon(icon, "sp-world__key-icon", e);
            new KeyCap(key, pad, "is-small", e);
            var dot = new GlyphIcon(Glyph.Target, "sp-world__key-dot", e, Palette.Red);
            Ui.Show(dot, false);
            return dot;
        }

        // ------------------------------------------------------------------ 进出

        public void Attach(OpenWorld to)
        {
            if (world != null)
            {
                Talk.Close();
                heads.Hush();
                Guide.Release(world);
            }
            world = to;
            slips.Clear();
            banners.Clear();
            bannerShown++;
            titleShown++;
            Ui.Show(banner, false);
            Ui.Show(title, false);
            district = zone = waiting = "";
            titled.Clear();
            prompted = null;
            tracked = null;
            hasGoal = false;
            askers.Clear();
            Map.Forget();
            if (to == null) return;
            Guide.Bind(this, to, QuestChanged);
            Count();
            BuildParty();
        }

        public void Show(bool on)
        {
            shown = on;
            Ui.Show(Root, on);
            if (!on) Lock(false);
            else BuildParty();
        }

        // 头顶冒一句（同伴、迷宫里的噪声体……）：head 每帧给出位置，返回 null 就收掉。街上路人的短句不走这里，CityLife 自己报。
        public void Say(Func<Vector3?> head, string text, float seconds = 0f) => heads.Say(head, text, seconds);

        public Awaitable PresentLine(LineInfo line, Func<bool> nextRequested, Func<bool> hurryRequested) => Talk.PresentLine(line, nextRequested, hurryRequested);
        public Awaitable<int> PresentOptions(string[] texts, bool[] available, Func<bool> cancelled) => Talk.PresentOptions(texts, available, cancelled);

        // ------------------------------------------------------------------ 输入

        public void HandleInput()
        {
            if (world == null) return;
            if (Talk.Active || world.Talking)
            {
                Talk.HandleInput();
                return;
            }
            if (!world.Exploring) return;
            if (GameInput.Consume(Btn.Use))
            {
                GameInput.Consume(Btn.Skip);
                GameInput.Consume(Btn.Confirm);
                if (world.Nearest != null) world.Interact();
                return;
            }
            if (GameInput.Consume(Btn.Map)) Map.Open();
            else if (GameInput.Consume(Btn.Quests)) Quests.Open();
            else if (GameInput.Consume(Btn.Bag)) Bag.Open();
            else if (GameInput.Consume(Btn.Snap)) Photo.Open();
            else if (GameInput.Consume(Btn.Phone)) game.Phone.Open();
            else if (GameInput.Consume(Btn.Menu)) game.Menu.Open();
            else if (GameInput.Consume(Btn.QuickSave)) game.QuickSave();
            else if (GameInput.Consume(Btn.QuickLoad)) game.QuickLoad();
        }

        // ------------------------------------------------------------------ 每帧

        void Tick()
        {
            if (!shown || world == null) return;
            var dt = Mathf.Min(Time.unscaledDeltaTime, 0.05f);
            var modal = game.ModalOpen;
            var talking = Talk.Active || world.Talking;
            if (!world.Talking && !Talk.Choosing) Talk.Close();
            Lock(Photo.IsOpen ? Photo.WantsMouse : world.Looking && !modal && Application.isFocused);
            Root.pickingMode = talking && !modal ? PickingMode.Position : PickingMode.Ignore;     // 说话时随便点哪里都是往下读

            // 走动时的字淡进淡出，不要一闪。
            var want = !modal && !talking;
            hudAlpha = Mathf.MoveTowards(hudAlpha, want ? 1f : 0f, dt * (modal ? 12f : 6f));
            if (hudOn != hudAlpha > 0f)
            {
                hudOn = hudAlpha > 0f;
                Ui.Show(hud, hudOn);
                Ui.Show(field, hudOn);
            }
            if (hudOn)
            {
                Ui.Opacity(hud, hudAlpha);
                Ui.Opacity(field, hudAlpha);
            }
            Ui.Show(talkLayer, !modal);
            var photo = Photo.IsOpen;
            slips.style.visibility = banner.style.visibility = title.style.visibility = modal ? Visibility.Hidden : Visibility.Visible;
            // 说话时进出的小条排到左边，不压对白框和选项；还有小条亮着时先不挪，免得当面跳过去。
            if (slips.childCount == 0) slips.EnableInClassList("is-talking", Talk.Active);
            heads.style.visibility = modal && !photo ? Visibility.Hidden : Visibility.Visible;
            heads.Refresh(world.Camera, modal ? null : Guide.Overheads(world));

            slow -= dt;
            var tick = slow <= 0f;
            if (tick) slow = 0.2f;
            if (tick) Count(true);
            if (!modal && !talking) Whereabouts();
            if (!hudOn)
            {
                heads.Covered.Clear();
                return;
            }
            if (tick) Slow();
            Mini();
            Prompt(dt);
            Way(dt);
            Asks();
        }

        // 五分之一秒一次的：钟、委托、头像、标记。
        void Slow()
        {
            var s = game.State;
            var minutes = world.Clock.Minutes;
            clock.text = WorldClock.Label(minutes);
            date.text = $"{s.DateLabel}　{GameData.SlotLabel(world.Clock.Slot)}";
            Ui.Show(questDot, Guide.HasNew(game));
            Ui.Show(phoneDot, s.contacts.Count > 0 && game.Phone.HasUnseen);

            var at = world.Player.Position;
            var quests = Guide.Quests(game);
            var before = tracked;
            var step = Guide.Tracked(game, out tracked);
            hasGoal = step != null && quests.Locate(tracked.Id, out goal);
            if (tracked != before || (goal - goalNow).sqrMagnitude > 64f) goalNow = goal;
            Ui.Show(quest, step != null);
            if (step != null)
            {
                questTitle.text = tracked.Title;
                questStep.text = WorldUi.Lines(step.Text, 17f);
                questCount.text = $"{quests.CountOf(tracked.Id)}/{step.Count}";
                Ui.Show(questCount, step.Count > 1);
                questFar.text = hasGoal ? Far(goal, at) : "";
                questHint.text = WorldUi.Lines(quests.Hint(tracked.Id), 18f);
                Ui.Show(questHint, questHint.text != "");
            }
            Guide.Askers(world, askers);
            var timed = quests.Timed(out var timedDef, out var left, out var whole);
            Ui.Show(timer, timed);
            if (timed)
            {
                timerName.text = timedDef.Title;
                timerText.text = $"{(int)left / 60}:{(int)left % 60:00}";
                timerFill.style.width = Length.Percent(100f * Mathf.Clamp01(left / Mathf.Max(1f, whole)));
                timer.EnableInClassList("is-late", left < Mathf.Max(10f, whole * 0.2f));
            }
            RefreshParty();

            mini.Pins.Clear();
            Guide.Pins(world, game, mini.Pins, at, mini.contentRect.width * 0.75f / mini.Scale);
            mini.Art = Map.ArtOf(world);
            mini.Ways = world.Place != null && world.Place.Kind == PlaceKind.Maze && world.Layouts.Count > 0 ? world.Layouts[0] : null;
            mini.Seen = Map.SeenNode;

            // 牌子底下不再画名字和记号。
            heads.Covered.Clear();
            foreach (var e in new[] { corner, party, keys })
                if (e.layout.width > 0f) heads.Covered.Add(hud.WorldToLocal(e.worldBound));
        }

        static string Far(Vector3 goal, Vector3 at)
        {
            var d = Vector3.Distance(goal, at);
            return d < Reach ? "" : $"{Mathf.RoundToInt(d)} m";
        }

        void Mini()
        {
            var at = world.Player.Position;
            var kind = world.Place != null ? world.Place.Kind : PlaceKind.City;
            mini.Scale = kind == PlaceKind.City ? MiniScale : MiniMaze;
            mini.Centre = new Vector2(at.x, at.z);
            if (kind == PlaceKind.Room && mini.Art != null) Indoors(mini.Art.Area);
            mini.Me = at;
            mini.MyYaw = world.Player.Yaw;
            mini.LookYaw = world.Camera != null ? world.Camera.transform.eulerAngles.y : world.Player.Yaw;
            mini.Refresh();
            Map.Walked(world);
        }

        // 屋里：整间都放得下就停在正中，太长的跟着人走，走到头不再往外露。
        void Indoors(Rect area)
        {
            var view = mini.contentRect.size - new Vector2(24f, 44f);
            if (view.x <= 0f || area.width <= 0f) return;
            mini.Scale = Mathf.Clamp(Mathf.Min(view.x / area.width, view.y / area.height), 9f, 24f);
            Vector2 half = view * 0.5f / mini.Scale, c = area.center;
            mini.Centre = new Vector2(
                half.x >= area.width * 0.5f ? c.x : Mathf.Clamp(mini.Centre.x, area.xMin + half.x, area.xMax - half.x),
                half.y >= area.height * 0.5f ? c.y : Mathf.Clamp(mini.Centre.y, area.yMin + half.y, area.yMax - half.y));
        }

        // ------------------------------------------------------------------ 地名

        // 走在街区边上来回踩线时不要一直翻：在新街区里待够半秒才算。
        void Whereabouts()
        {
            var key = world.Place == null ? "" : world.Place.Kind == PlaceKind.City ? world.District : world.Place.Id;
            if (key == "" || key == null) return;
            if (key != waiting)
            {
                waiting = key;
                waitingSince = Time.unscaledTime;
            }
            if (key != district && (district == "" || Time.unscaledTime - waitingSince > 0.5f)) Enter(key);
            var where = Guide.ZoneAt(world, world.Player.Position);
            if (where == placeName.text) where = "";
            if (where == zone) return;
            zone = where;
            zoneName.text = where;
            Ui.Show(zoneName, where != "");
        }

        void Enter(string key)
        {
            var first = district == "";
            district = key;
            var name = Guide.PlaceName(key);
            placeName.text = name;
            zone = null;
            if (!first) Anim.Tween(0.24f, t => Ui.Offset(placeName, (1f - t) * -40f, 0f), Ease.OutBack).Forget();
            if (!titled.Add(key)) return;
            var s = game.State;
            Announce(name, $"{Guide.PlaceTag(key)}  {s.DateLabel} {GameData.SlotLabel(s.slot)}");
        }

        // 大字地名：从左边甩进来，停一会儿，往右散掉。
        public void Announce(string name, string tag) => Title(name, tag).Forget();

        async Awaitable Title(string name, string tag)
        {
            var id = ++titleShown;
            bool Gone() => id != titleShown;
            while (game.Transitions.Busy)
            {
                await Awaitable.NextFrameAsync();
                if (Gone()) return;
            }
            var calm = game.Settings.reduceFlash;
            titleName.Text = name;
            titleTag.text = tag;
            Ui.Show(title, true);
            title.style.opacity = 0f;
            game.Audio.Sfx("whoosh", 0.35f);
            await Anim.Tween(0.34f, t =>
            {
                if (Gone()) return;
                Ui.Offset(title, Mathf.LerpUnclamped(-520f, 0f, t), 0f);
                title.style.opacity = Mathf.Clamp01(t * 1.5f);
                titleName.Split(Mathf.Lerp(22f, 2f, t), calm ? 0f : 5f * (1f - t));
            }, Ease.OutBack, Gone);
            await Anim.Wait(2.1f, Gone);
            await Anim.Tween(0.3f, t =>
            {
                if (Gone()) return;
                Ui.Offset(title, 180f * t, 0f);
                title.style.opacity = 1f - t;
                titleName.Split(2f + 18f * t);
            }, Ease.InCubic, Gone);
            if (!Gone()) Ui.Show(title, false);
        }

        // ------------------------------------------------------------------ 互动提示、路标

        void Prompt(float dt)
        {
            var it = world.Exploring && !game.Transitions.Busy ? world.Nearest : null;
            if (it != null && !it.Available) it = null;
            if (it == null || !WorldUi.Project(hud, world.Camera, it.Prompt, out var at))
            {
                if (prompted != null) Ui.Show(prompt, false);
                prompted = null;
                return;
            }
            var size = prompt.layout.size;
            if (float.IsNaN(size.x)) size = new Vector2(240f, 48f);
            at = new Vector2(Mathf.Clamp(at.x + 30f, 330f, 1880f - size.x), Mathf.Clamp(at.y - 24f, 60f, 1000f));
            if (prompted != it)
            {
                prompted = it;
                promptAt = at;
                Ui.Show(prompt, true);
                Anim.Tween(0.18f, t =>
                {
                    if (prompted != it) return;
                    prompt.style.opacity = Mathf.Clamp01(t * 2f);
                    Ui.Zoom(prompt, Mathf.LerpUnclamped(0.7f, 1f, t));
                }, Ease.OutBack).Forget();
            }
            // 街上的人会动，字别跟着抖。
            promptAt = Vector2.Lerp(promptAt, at, 1f - Mathf.Exp(-14f * dt));
            prompt.style.left = promptAt.x;
            prompt.style.top = promptAt.y;
            if (promptVerb.text != it.Verb) promptVerb.text = it.Verb;
            if (promptName.text != it.Label) promptName.text = it.Label;
            Ui.Show(promptName, it.Label != "");
        }

        // 追踪的目标在画面里时，那一点上面一个小菱形和距离；走近了、有提示时让开。
        void Way(float dt)
        {
            var on = false;
            if (hasGoal && world.Exploring)
            {
                goalNow = Vector3.Lerp(goalNow, goal, 1f - Mathf.Exp(-8f * dt));
                var d = Vector3.Distance(goalNow, world.Player.Position);
                if (d > Reach && WorldUi.Project(hud, world.Camera, goalNow + Vector3.up * 2f, out var at) && at.x > 340f && at.x < 1860f && at.y > 60f && at.y < 1020f)
                {
                    on = true;
                    waypoint.style.left = at.x;
                    waypoint.style.top = at.y;
                    Ui.Opacity(waypoint, Mathf.InverseLerp(Reach, Reach + 5f, d) * 0.92f);
                    var far = $"{Mathf.RoundToInt(d)} m";
                    if (wayFar.text != far) wayFar.text = far;
                }
            }
            Ui.Show(waypoint, on);
        }

        // 有委托要托的人头顶一个黄色的记号，走近了才看得见。
        void Asks()
        {
            var shown = 0;
            foreach (var (who, spot) in askers)
            {
                if (who != null && who.Root == null) continue;
                var over = who != null ? who.Eyes + Vector3.up * 0.42f : spot + Vector3.up * 1.7f;
                var d = Vector3.Distance(over, world.Player.Position);
                if (d > AskFar || !WorldUi.Project(hud, world.Camera, over, out var at) || heads.Under(at)) continue;
                at = heads.Clear(at, 21f);
                if (asks.childCount <= shown)
                {
                    var made = Ui.El("sp-world__ask", asks);
                    Shape.Backdrop(made, Shape.Diamond(), Palette.Ink).Stroke(Palette.Hex("#FFD23F"), 3);
                    new GlyphIcon(Glyph.Quest, "sp-world__ask-icon", made, Palette.Hex("#FFD23F"));
                    Still(made);
                }
                var mark = asks[shown++];
                Ui.Show(mark, true);
                mark.style.left = at.x;
                mark.style.top = at.y;
                Ui.Opacity(mark, Mathf.InverseLerp(AskFar, AskFar - 6f, d));
            }
            for (var i = shown; i < asks.childCount; i++) Ui.Show(asks[i], false);
        }

        // ------------------------------------------------------------------ 同伴

        sealed class Chip
        {
            public string Id;
            public VisualElement Hp, Sp;
            public Label Level;
        }

        readonly List<Chip> chips = new List<Chip>();

        void BuildParty()
        {
            party.Clear();
            chips.Clear();
            if (world == null) return;
            foreach (var id in game.State.party)
            {
                var me = id == GameState.PlayerId;
                var color = me ? Palette.Green : GameData.Character(id)?.Color ?? Palette.Paper;
                var row = Ui.El("sp-world__mate", party);
                Shape.Backdrop(row, Shape.Slant(10), Palette.Ink.WithAlpha(0.66f));
                var face = Ui.El("sp-world__mate-face", row);
                var def = GameData.Character(id);
                if (me) Ui.FaceCrop(GameData.PlayerPortrait(game.State.playerGender), 58f, 58f, null, face, GameData.PlayerFaceZoom, GameData.PlayerFaceY(game.State.playerGender));
                else if (def != null && def.HasPortrait) Ui.FaceCrop(def.PortraitKey(def.DefaultFace), 58f, 58f, null, face);
                var edge = new Shape(Shape.Box(), Color.clear).Stroke(color, 3);
                Ui.Fill(edge);
                face.Add(edge);
                var side = Ui.El("sp-world__mate-side", row);
                var top = Ui.El("sp-world__mate-top", side);
                Ui.Text(me ? game.State.playerName : id, "sp-world__mate-name", top, FontKind.Black);
                var chip = new Chip { Id = id, Level = Ui.Text("", "sp-world__mate-level", top, FontKind.MonoBold) };
                chip.Hp = Gauge(side, Palette.Green);
                chip.Sp = Gauge(side, Palette.Sea);
                chips.Add(chip);
            }
            Still(party);
            RefreshParty();
        }

        static VisualElement Gauge(VisualElement parent, Color color)
        {
            var track = Ui.El("sp-world__gauge", parent);
            var fill = Ui.El("sp-world__gauge-fill", track);
            Ui.Bg(fill, color);
            return fill;
        }

        void RefreshParty()
        {
            if (chips.Count != game.State.party.Count || !chips.TrueForAll(c => game.State.party.Contains(c.Id))) { BuildParty(); return; }
            foreach (var c in chips)
            {
                var m = game.State.Member(c.Id);
                var max = CombatStats.Of(m);
                c.Hp.style.width = Length.Percent(100f * Mathf.Clamp01((float)m.hp / Mathf.Max(1, max.MaxHp)));
                c.Sp.style.width = Length.Percent(100f * Mathf.Clamp01((float)m.sp / Mathf.Max(1, max.MaxSp)));
                Ui.Bg(c.Hp, m.hp < max.MaxHp * 0.3f ? Palette.Red : Palette.Green);
                c.Level.text = $"Lv{m.level}";
            }
        }

        // ------------------------------------------------------------------ 拿到、交出、花掉

        // 背包和钱变了多少，直接和上一次比：不管是捡的、买的、剧情给的都看得见。菜单开着时只记不报，那一页自己会显示。
        void Count(bool tell = false)
        {
            var s = game.State;
            tell &= !game.ModalOpen;
            if (tell && s.tokens != tokens) Slip(null, Glyph.Token, "token", s.tokens - tokens);
            tokens = s.tokens;
            foreach (var stack in s.inventory)
            {
                bag.TryGetValue(stack.id, out var had);
                if (tell && stack.count != had) Slip(Items.Find(stack.id), Glyph.Item, Items.NameOf(stack.id), stack.count - had);
                bag[stack.id] = stack.count;
            }
            if (bag.Count <= s.inventory.Count) return;
            foreach (var id in new List<string>(bag.Keys))
            {
                if (s.inventory.Exists(x => x.id == id)) continue;
                if (tell && bag[id] > 0) Slip(Items.Find(id), Glyph.Item, Items.NameOf(id), -bag[id]);
                bag.Remove(id);
            }
        }

        void Slip(ItemDef item, Glyph glyph, string name, int by)
        {
            while (slips.childCount >= 6) slips.RemoveAt(0);
            var e = Ui.El("sp-slip", slips);
            var good = by > 0;
            Shape.Backdrop(e, Shape.Slant(11), Palette.Ink.WithAlpha(0.88f)).Shadow(new Vector2(5, 5), (good ? Palette.Green : Palette.Gray).WithAlpha(0.9f));
            var icon = Ui.El("sp-slip__icon", e);
            if (item != null) ItemPicture.Icon(item, icon);
            else new GlyphIcon(glyph, "sp-slip__glyph", icon, Palette.Hex("#FFD23F"));
            Ui.Text(name, "sp-slip__name", e, FontKind.Bold);
            Ui.Text($"{(good ? "+" : "−")}{(item == null ? WorldUi.Tokens(Mathf.Abs(by)) : Mathf.Abs(by).ToString())}", "sp-slip__count" + (good ? "" : " is-less"), e, FontKind.MonoBold);
            Still(e);
            game.Audio.Sfx(item == null ? "coin" : "rise", 0.5f);
            Life(e).Forget();
        }

        static async Awaitable Life(VisualElement e)
        {
            await Anim.Tween(0.22f, t =>
            {
                e.style.opacity = Mathf.Clamp01(t * 2f);
                Ui.Offset(e, (1f - t) * 220f, 0f);
            }, Ease.OutBack);
            await Anim.Wait(2.8f);
            await Anim.Tween(0.25f, t =>
            {
                e.style.opacity = 1f - t;
                Ui.Offset(e, t * 90f, 0f);
            }, Ease.InCubic);
            e.RemoveFromHierarchy();
        }

        // ------------------------------------------------------------------ 委托的横幅

        void QuestChanged(string id)
        {
            var def = Guide.Def(id);
            if (def == null) return;
            var quests = Guide.Quests(game);
            if (quests.Done(id)) Banner("委托完成", def.Title, Palette.Green, "levelup");
            else if (quests.JustStarted == id) Banner(def.Daily ? "今日委托" : "新委托", def.Title, Palette.Hex("#FFD23F"), "confirm");
        }

        // 上方一条横幅；一条一条来。
        public void Banner(string tag, string text, Color color, string sound = null)
        {
            banners.Enqueue((tag, text, color, sound));
            if (banners.Count == 1) RunBanners().Forget();
        }

        async Awaitable RunBanners()
        {
            var id = ++bannerShown;
            bool Gone() => id != bannerShown;
            while (banners.Count > 0)
            {
                while (game.ModalOpen || game.Transitions.Busy || Talk.Active)
                {
                    await Awaitable.NextFrameAsync();
                    if (Gone()) return;
                }
                var (tag, text, color, sound) = banners.Peek();
                bannerTag.text = tag;
                bannerTag.style.color = color;
                bannerText.text = text;
                bannerShape.Shadow(new Vector2(7, 7), color);
                Ui.Show(banner, true);
                if (sound != null) game.Audio.Sfx(sound, 0.8f);
                await Anim.Tween(0.26f, t =>
                {
                    if (Gone()) return;
                    banner.style.opacity = Mathf.Clamp01(t * 2f);
                    banner.style.translate = new Translate(Length.Percent(-50f), new Length((1f - t) * -90f));
                    Ui.Turn(banner, Mathf.LerpUnclamped(-7f, -1.5f, t));
                }, Ease.OutBack, Gone);
                await Anim.Wait(2.4f, Gone);
                await Anim.Tween(0.22f, t =>
                {
                    if (Gone()) return;
                    banner.style.opacity = 1f - t;
                    banner.style.translate = new Translate(Length.Percent(-50f), new Length(t * -60f));
                }, Ease.InCubic, Gone);
                if (Gone()) return;
                Ui.Show(banner, false);
                banners.Dequeue();
            }
        }

        // ------------------------------------------------------------------

        public static void Lock(bool on)
        {
            var want = on ? CursorLockMode.Locked : CursorLockMode.None;
            if (UnityEngine.Cursor.lockState == want) return;
            UnityEngine.Cursor.lockState = want;
            UnityEngine.Cursor.visible = !on;
        }
    }
}
