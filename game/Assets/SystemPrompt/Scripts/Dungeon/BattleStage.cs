using System.Collections.Generic;
using SystemPrompt.World;
using UnityEngine;

namespace SystemPrompt.Dungeon
{
    // The battle's 3D field (design/systems.md 战斗) behind the 2D battle UI: a round of cache-sea floor ringed
    // by sunken racks, the party on the near side with their backs to the camera, the noise bodies across from
    // them. The camera works after Persona 5's (see the camera section): it opens on the noise bodies from down at
    // their feet, stands low behind whoever is choosing, closes in behind them to pick a target, goes down to
    // the floor for a strike, gets behind the member a noise body comes at, circles the noise bodies when all are
    // down and rises behind the party when they win. 同伴是大世界那套人物和动作（World.Figure，外面一层 SeaPerson），
    // 按战斗场自己的时钟走；攻击的光效在 BattleEffects。
    // BattleScreen pins the name plates, damage numbers and 2D effects to the screen points this gives for
    // each member and noise body.
    public sealed class BattleStage : MonoBehaviour
    {
        static readonly Vector3 Centre = new Vector3(0f, 0f, 3.4f); // between the lines; the camera swings round it
        // 人的走位和动作。出手的时刻从动作表读（Motions.Hit / Act(...).Hits），这里是走多快、站多远，和动作表里没标的几个时刻。
        const float RunSpeed = 6.5f;                  // 冲上去、撤回来的真实速度，米/秒
        const float SwingReach = 1.25f;               // 抡勺子时离噪声体外沿多远
        const float SmashReach = 0.75f;               // 跳劈落地时离噪声体的正面多远：勺头砸在身前 0.98、偏右 0.2 米（ds_smash），低下去的头和手到 0.6 米
        const float SmashRight = 0.2f, SmashCarry = 1.2f, SmashTop = 2.4f; // 跳劈起跳后往前送多远；抡到最高时勺头的高度
        const float TailHit = 0.74f;                  // ds_swing 抡完原地转的那一圈里，尾巴扫到正前方
        const float WinHeld = 2.2f;                   // ds_win 勺子还扛在肩上的最后一刻，再往后就放下来站好了
        const float OnFeet = 1.65f;                   // battle_up、ds_up 爬起来站直了，再往后是伸懒腰和收势
        // 原地的几个动作：看清了多久之后这条指令算完。
        const float GuardSeen = 0.75f, FaceRound = 145f;
        // The hit-stops (Freeze), three to ten frames, the heavier the blow the longer: the slash and the
        // sweep; the tail; the leap's landing; the shutter; 寒流's ice bursting, and each of 深海潜流's; a thrown
        // can or 辣条 bursting; a weakness or critical on top of its blow; a blow on a party member.
        const float StopSlash = 0.07f, StopCross = 0.08f, StopLeap = 0.11f, StopShutter = 0.06f,
            StopIce = 0.08f, StopShard = 0.04f, StopToss = 0.06f, StopWeak = 0.04f, StopTaken = 0.05f;
        // The battle's last blow (Finish): held longest, the kill shot cut to partway through the hold, the win taking
        // over a little later with the cubes still in the air (the camera would otherwise sit on bare racks once they
        // have flown out of the low shot).
        const float StopKill = 0.16f, KillCut = 0.1f, KillSeen = 0.45f;
        const float Whoosh = 0.12f; // how long before a swing's blow its whoosh is heard
        const float RamLands = 0.16f; // a noise body's own dash at a member, to the contact (Lunge)
        static readonly Color Sea = new Color(0.4f, 0.85f, 1f), Frozen = new Color(0.55f, 0.9f, 1f), Flame = new Color(1f, 0.5f, 0.18f);
        static readonly Color Lens = new Color(0.55f, 1f, 0.6f), Harm = new Color(1f, 0.3f, 0.35f), Heal = new Color(0.6f, 1f, 0.55f);
        static readonly Color Volt = new Color(1f, 0.88f, 0.3f), Gale = new Color(0.5f, 1f, 0.78f);
        const float FrameAspect = GameRoot.Width / GameRoot.Height; // the UI's frame, which the shots are framed in

        public Camera Camera { get; private set; }
        readonly List<Member> party = new List<Member>();
        readonly List<Foe> foes = new List<Foe>();
        Shot from, to;
        System.Func<float, float> shotEase;
        bool shotStraight;
        float shotTime, shotLength, spun;
        int moves; // how many times the camera has been sent somewhere (Move), so a late move can see it was overtaken
        Vector3 standing, look;  // where the shot puts the camera, before its drift and shake
        float roll, fov, drift;
        // A shake (Shake): metres, the way it throws the picture across the view (x right, y up), how far in; how
        // many there have been, which picks a shake's own way and tremor without drawing on UnityEngine.Random
        // (the damage rolls draw on it).
        float shake, shakeTime, shakeLength, shakeSeed;
        Vector2 shakeDir;
        int shakes;
        int jitters; // how many Jitter has given, the same way: a cut's slant, a blow's twist, a lance's height
        float punch, punchLeft, punchLength;
        float time;
        // The hit-stop (Freeze): while it holds, the figures, the noise bodies and every move they make on the field
        // (Paced) stand still where the blow caught them; the camera, the sea and the light of the blow go on.
        // `paced` is the field's own clock, game time less the hit-stops.
        float hold, paced;
        bool finishing; // the battle's last blow being seen (Finish)
        BattleEffects effects;
        SeaLens seaLens;
        SeaScene ring;
        // DeepSeek's 饭勺 and the player's 截图 each go through their ways in turn, picking up in the next battle
        // where the last left off, so no two in a row look alike.
        enum Strike { Slash, Sweep, Leap, Tail }
        static int strikes, shots;
        Strike strike; // the 饭勺 under way, whose blow Slash lights
        Member striker;
        SeaPersonLight personLight;
        // Where the party look (Update): at a noise body coming at them for ThreatSeen seconds, at the one the turn's
        // cursor is on, else at the nearest, glancing now and then at whoever's turn it is (actor).
        const float ThreatSeen = 2.5f, GlanceSeen = 0.8f;
        int actor = -1;
        BattleEffects.Held turnLight; // the light under the actor's feet (Ready), gone as their turn ends or they fall
        public enum ShotWay { Shot, Burst }
        public ShotWay Way { get; private set; } // how the last 截图 was taken

        // partyIds in BattleScreen's order (GameState.PlayerId first); foeKinds the noise bodies' kinds.
        // openWorld：大世界迷宫里的战斗，主角穿战斗服；序章被拽进海里时穿的是家居服。
        public static BattleStage Create(string playerGender, IList<string> partyIds, IList<string> foeKinds, bool openWorld)
        {
            var go = new GameObject("Battle Field");
            var stage = go.AddComponent<BattleStage>();
            stage.Build(playerGender, partyIds, foeKinds, openWorld);
            return stage;
        }

        // The field taken down with what was made for it: destroying its GameObject alone would leave its meshes
        // and materials behind, a lot of them every battle (the seabed, the racks' batched mesh, the figures'
        // and noise bodies' looks) and more with every hit.
        public void Drop()
        {
            effects.Dispose();
            ring.Dispose();
            foreach (var m in party) m.Person.Release();
            personLight.Close();
            Parts.Free(gameObject);
            Destroy(gameObject);
        }

        void OnDestroy()
        {
            foreach (var m in party) m.Person.Dispose();
            Shader.SetGlobalFloat(InkId, 0f); // a battle torn down mid-集成 leaves no ink on whatever is drawn next
        }

        void Build(string playerGender, IList<string> partyIds, IList<string> foeKinds, bool openWorld)
        {
            var camGo = new GameObject("Battle Camera");
            camGo.transform.SetParent(transform, false);
            Camera = camGo.AddComponent<Camera>();
            Camera.clearFlags = CameraClearFlags.SolidColor;
            Camera.backgroundColor = DungeonWorld.FogColor;
            Camera.fieldOfView = 46f;
            Camera.nearClipPlane = 0.1f;
            Camera.farClipPlane = 600f;
            Camera.depth = 10f;
            seaLens = SeaLens.Fit(Camera, SeaLens.Battle);
            personLight = SeaPersonLight.Fit(Camera, true);
            effects = new BattleEffects(transform, Camera);

            Parts.Shape("Seabed", transform, SeaArt.Plane(220f), SeaArt.Plain("Seabed"), Centre);
            var sky = Parts.Shape("Sky", transform, SeaArt.Sphere(1f, 0f, 32, 20), SeaArt.Plain("Sky"), Centre).transform;
            sky.localScale = Vector3.one * 420f;
            BuildRacks();
            var motes = Parts.Node("Motes", transform, Centre);
            SeaArt.Particles(motes, "Motes", SeaArt.AtlasDot, SeaArt.AtlasDot, 160, new Vector3(36f, 14f, 36f), 9f, 0.08f, 0.22f, new Color(0.5f, 0.85f, 1f, 0.9f), 0.25f);
            SeaArt.Particles(motes, "Debris", SeaArt.AtlasBubble, SeaArt.AtlasCard, 50, new Vector3(70f, 20f, 70f), 20f, 0.7f, 2.4f, new Color(0.45f, 0.75f, 1f, 0.55f), 0.12f, 12f);

            // The party in a line across, the player on the left; the noise bodies facing them, the middle one
            // further back so all three show between the party's shoulders.
            for (var i = 0; i < partyIds.Count; i++)
            {
                var home = new Vector3((i - (partyIds.Count - 1) / 2f) * 2f - 0.3f, 0f, i * -0.2f);
                var root = Parts.Node(partyIds[i], transform, home);
                var deepSeek = partyIds[i] == "DeepSeek";
                var person = new SeaPerson(deepSeek ? SeaPerson.DeepSeekLook(true) : SeaPerson.PlayerLook(playerGender, openWorld), root);
                person.Equip(GameRoot.Instance.State.Member(partyIds[i]).weapon);
                person.Figure.Pose("stance");
                party.Add(new Member { Root = root, Person = person, Home = home, At = home, Was = home, Glance = 3f + 2.3f * i,
                    Shadow = SeaArt.Shadow(transform, 1f).transform });
            }
            var chief = -1; // a boss or an elite among them (World/NoiseBodies.cs), whom the line is drawn up round
            for (var i = 0; i < foeKinds.Count && chief < 0; i++)
                if (SystemPrompt.World.NoiseBodies.Of(foeKinds[i])?.Boss == true) chief = i;
            for (var i = 0; i < foeKinds.Count; i++)
            {
                var n = foeKinds.Count;
                // Four or more (noise bodies that joined up in the maze) stand closer, the inner ones further back.
                var x = n == 1 ? 0f : n == 2 ? (i * 2 - 1) * 1.7f : n == 3 ? (i - 1) * 2.8f : (i - (n - 1) / 2f) * 2.3f;
                var back = n == 3 && i == 1 || n >= 4 && i > 0 && i < n - 1;
                // 冷知识型, a flat stack of cards, only half as far back: a whole step behind it read as the smallest.
                var home = chief >= 0 ? Court(i, chief, n) : new Vector3(x, 0f, !back ? 6.4f : foeKinds[i] == "coldfact" ? 7f : 7.6f);
                var root = Parts.Node("Noise " + i, transform, home);
                root.rotation = Quaternion.Euler(0f, 180f, 0f);
                var look = new NoiseLook(foeKinds[i], root, i * 2.3f, true);
                look.Unform(); // till the opening brings it in (Opening)
                foes.Add(new Foe { Root = root, Look = look, Home = home, At = home, Shadow = SeaArt.Shadow(transform, look.Shade).transform });
            }

            Cut(Reveal(0f));
        }

        // Where noise body `i` of `n` stands with the boss `chief` among them: the boss in the middle, far enough back
        // for the whole of it to show over the party, the rest in front of it on either side.
        static Vector3 Court(int i, int chief, int n)
        {
            if (i == chief) return new Vector3(0f, 0f, n == 1 ? 7.8f : 8.8f);
            var k = i < chief ? i : i - 1;
            return new Vector3((k % 2 == 0 ? -1f : 1f) * (3.1f + 0.8f * (k / 2)), 0f, 6.2f + 0.9f * (k / 2));
        }

        // The middle of a noise body where it stands now.
        static Vector3 MiddleOf(Foe f) => f.Root.position + Vector3.up * f.Look.Middle;

        // A ring of rack stacks beyond the field, lower in front of the camera's usual side, lost in the fog:
        // modelled in Blender (assets/scenes/battle_ring/, SeaScene.Ring), its fans turning.
        void BuildRacks() => ring = SeaScene.Ring(transform);

        void Update()
        {
            // 人的动作一帧最多走 0.05 秒（Figure.Animate）：卡了一下的那一帧，场上的时钟也只走这么多，出手和命中才对得上。
            var dt = Mathf.Min(Time.unscaledDeltaTime, 0.05f);
            time += dt;
            // What of this frame the hit-stop leaves the bodies (to the fraction of a frame, so a hold lasts as asked).
            var act = Mathf.Max(0f, dt - hold);
            hold = Mathf.Max(0f, hold - dt);
            paced += act;
            DungeonWorld.ApplySea(time, Vector3.zero, 9f);
            ink = Mathf.MoveTowards(ink, inkTo, inkRate * dt);
            Shader.SetGlobalFloat(InkId, ink);
            effects.Shine();
            ring.Animate(time);
            personLight.Use();
            foreach (var m in party)
            {
                // Held, nobody moves: the walk's blend keeps where it was rather than easing toward standing. 被带着走
                // （Glide：跳劈往前送、集成横穿）时不迈步。
                if (act > 0f)
                {
                    var moved = Vector3.Distance(m.Was, m.At) / act;
                    m.Was = m.At;
                    m.Speed = m.Glide ? 0f : Mathf.Lerp(m.Speed, moved, 1f - Mathf.Exp(-14f * act));
                }
                m.Root.localPosition = m.At + m.Jolt;
                m.Root.localRotation = Quaternion.Euler(0f, m.Yaw + m.YawJolt, 0f);
                m.Wince -= dt;
                Watch(m, act);
                // 倒着的、做动作的脸跟动作走；只有顶着盾挨打（姿势不换）时另外皱一下。
                m.Person.Face(m.Wince > 0f && m.Shield != null && !Lying(m) ? "hurt" : null);
                m.Person.Animate(act, m.Speed);
                if (m.High <= 0f) m.High = m.Person.Head.position.y - m.Root.position.y;
                // Lying, the shadow is under the body where it fell (the fall carries it a step aside from where the
                // feet stood) and as long as it is; the first time the hips come down to the seabed, dust rings out
                // (0.14 到 0.17 米是躺平了；主角先跪下，跪着的时候还有 0.35 米上下).
                var hips = transform.InverseTransformPoint(m.Person.Hips.position);
                m.Laid = Mathf.MoveTowards(m.Laid, Lying(m) ? 1f : 0f, act / 0.3f);
                var laid = Mathf.SmoothStep(0f, 1f, m.Laid);
                m.Shadow.localPosition = Vector3.Lerp(new Vector3(m.At.x, 0.02f, m.At.z), new Vector3(hips.x, 0.02f, hips.z), laid);
                m.Shadow.localScale = new Vector3(1f + 0.35f * laid, 1f, 1f + 0.35f * laid);
                if (!Lying(m)) m.Landed = false;
                else if (!m.Landed && hips.y < 0.2f)
                {
                    m.Landed = true;
                    var floor = transform.TransformPoint(new Vector3(hips.x, 0.05f, hips.z));
                    effects.Ring(floor, Vector3.up, Sea * 0.7f, 1.5f, 0.45f);
                    effects.Sparks(floor + Vector3.up * 0.1f, Color.Lerp(Sea, Color.white, 0.5f), 10, 3.5f);
                    Punch(2.5f, 0.25f);
                    if (m.Person.DeepSeek) m.Person.Figure.Play("tail");
                }
            }
            foreach (var f in foes)
            {
                if (f.Gone) continue;
                // Dizzy while it lies knocked down, wary while picked out. Frozen solid: still, as it was when the
                // ice closed on it. Its heat is read before it cools, or a blow's never shows. Held by the field's
                // hit-stop, unless it is in its own (the rig's, kicked by the blow), which runs out alongside.
                f.Look.BaseMood = f.Down > 0.5f ? cowering ? NoiseMood.Cower : NoiseMood.Dizzy : f.Picked ? NoiseMood.Wary : NoiseMood.Calm;
                f.Look.Pace = f.Frozen ? 0f : 1f;
                var own = f.Look.Rig.Freeze > 0f ? dt : act;
                f.Look.Animate(f.Frozen ? 0f : own, f.Heat, f.Down);
                f.Heat = Mathf.MoveTowards(f.Heat, 0f, own * 2.5f);
                if (!f.Frozen) f.Turn = Mathf.LerpAngle(f.Turn, f.TurnWant, 1f - Mathf.Exp(-6f * own));
                // Knocked down: over onto its side, sunk into the seabed a little. Carried round in a whirlpool:
                // lifted off the seabed, turning. Its shadow shrinks as it rises, and goes as it bursts.
                f.Root.localPosition = f.At + new Vector3(0f, f.Lift - f.Look.Sink * f.Down, 0f);
                f.Root.localRotation = Quaternion.Euler(0f, 180f + f.Spin + f.Turn, f.Down * f.Look.Topple);
                f.Shadow.localPosition = new Vector3(f.At.x, 0.02f, f.At.z);
                var lift = Mathf.Max(0f, f.Lift + f.Look.Rig.Offset.y);
                f.Shadow.localScale = new Vector3(1f, 0f, 1f) * (f.Look.Shade * f.Root.localScale.x * (1f - f.Burst) * f.Look.Formed / (1f + 0.6f * lift)) + Vector3.up;
            }
            UpdateCamera(dt);
            // Held by hand: never quite still. A shake throws the picture the way the blow went and lets it swing
            // back and settle, a little roll with it, a breath of tremor left over; a punch narrows the view at once
            // and lets it back out once the hit-stop lets go.
            var sway = new Vector3(Mathf.Sin(time * 0.71f) + 0.5f * Mathf.Sin(time * 1.37f), 0.6f * Mathf.Sin(time * 0.93f + 1f), 0.5f * Mathf.Sin(time * 0.57f + 2f)) * drift;
            var aim = new Vector3(Mathf.Sin(time * 0.61f + 3f), 0.5f * Mathf.Sin(time * 0.83f), 0f) * drift * 0.5f;
            var turn = Quaternion.LookRotation(look + aim - standing) * Quaternion.Euler(0f, 0f, roll);
            var jolt = Vector3.zero;
            var tilt = 0f;
            if (shakeTime < shakeLength)
            {
                shakeTime += dt;
                var k = Mathf.Clamp01(shakeTime / shakeLength);
                var swing = shake * Mathf.Exp(-5f * k) * Mathf.Cos(2f * Mathf.PI * 11f * shakeTime);
                var tremor = shake * 0.5f * (1f - k);
                // The camera goes against the throw, so the picture goes with it.
                jolt = turn * new Vector3(
                    -shakeDir.x * swing + (Mathf.PerlinNoise(shakeTime * 25f, shakeSeed) - 0.5f) * tremor,
                    -shakeDir.y * swing + (Mathf.PerlinNoise(shakeSeed, shakeTime * 25f) - 0.5f) * tremor, 0f);
                tilt = -15f * swing * shakeDir.x; // 1.5° for a 0.1 m shake thrown square across
            }
            punchLeft -= act;
            var kick = punchLeft > 0f ? punch * Mathf.Pow(punchLeft / punchLength, 2f) : 0f;
            Camera.transform.position = standing + sway + jolt;
            Camera.transform.rotation = turn * Quaternion.Euler(0f, 0f, tilt);
            Camera.fieldOfView = Opened(fov - kick);
        }

        // ------------------------------------------------------------------ camera

        // After Persona 5's battles: low, so the noise bodies loom over the party; tipped off the level (Roll)
        // when something happens, a long lens to pick one thing out and a wide one down on the floor for a
        // strike (Fov); quick to get where it is going and slow to settle; held by hand once there (Drift), and
        // turning slowly round what it looks at while there is time to look (Spin, degrees a second).

        // The noise bodies from down at their feet, tipped, the camera pushing in (push 0 to 1) as the battle opens.
        Shot Reveal(float push) => new Shot(FoeCentre + new Vector3(1.7f - push * 0.5f, -0.8f, -3.4f + push * 0.9f) * FoeBulk, FoeCentre + Vector3.up * 0.3f, 11f, 40f);

        // Behind and right of the party, the whole enemy line in view, the party standing up off the cards.
        public Shot Overview
        {
            get
            {
                var eye = new Vector3(2.7f, 2f, -4.9f);
                return new Shot(eye, Aim(eye, PartyCentre + Vector3.up * 0.9f, 0.4f, 0.44f, 46f, -3f), -3f, 46f, 0.05f);
            }
        }

        // The overview's, lower and wider, the party down near the cards: room over the field for what comes down
        // on them from high above it (转发保平安's arrows).
        Shot Skyward
        {
            get
            {
                var eye = new Vector3(2.7f, 1.6f, -5.2f);
                return new Shot(eye, Aim(eye, PartyCentre + Vector3.up * 0.9f, 0.4f, 0.34f, 56f, -3f), -3f, 56f, 0.05f);
            }
        }

        // Low behind the party, near enough to see the whole line take what came down on all of them (转发保平安's
        // arrows), the noise bodies beyond, the party up off the cards.
        Shot Struck
        {
            get
            {
                var eye = PartyCentre + new Vector3(-1f, 1.3f, -4.4f);
                return new Shot(eye, Aim(eye, PartyCentre + Vector3.up * 1f, 0.52f, 0.56f, 48f, -4f), -4f, 48f, 0.02f);
            }
        }

        // Low behind the member choosing, over their right shoulder: the member just right of the command menu,
        // all but their feet, the noise bodies over the rest of the view, drawn up by a longish lens. With a noise
        // body to aim at: in closer on the line to it, the member's back on the left and the noise body picked
        // out by a long lens. No shot here comes nearer a member than a couple of metres, nor round to their
        // faces: the generated models do not stand a close look, and the cards and cut-ins show the faces in 2D.
        public Shot Behind(int member, int foe = -1)
        {
            var m = party[member].Home;
            if (foe < 0)
            {
                var eye = Over(m, FoeCentre, 2.6f, 1.2f, 0.38f, 0.65f, 40f);
                return new Shot(eye, Aim(eye, m + Vector3.up * 1.1f, 0.38f, 0.5f, 40f, -3f), -3f, 40f, 0.05f);
            }
            var f = foes[foe].Home + Vector3.up * foes[foe].Look.Middle;
            var near = Over(m, f, 2.5f, 1.25f, 0.27f, 0.62f, 38f);
            return new Shot(near, Aim(near, f, 0.62f, 0.56f, 38f, 4f), 4f, 38f, 0.025f);
        }

        // Low, a third of the way over from the party, at a noise body: out to its side, so it crosses the view
        // when it goes for them, or for the one in the middle straight in front, so it comes at the camera, five
        // metres off so it does not fill the view. A little over the middle, clear of the cards.
        public Shot Watch(int foe)
        {
            var f = foes[foe].Home;
            var side = Mathf.Abs(f.x) < 0.5f ? 0f : Mathf.Sign(f.x);
            var eye = new Vector3(f.x * 0.35f + 2.6f * side, 0.7f, f.z * (side == 0f ? 0.3f : 0.4f));
            var roll = side == 0f ? -6f : -6f * side;
            return new Shot(eye, Aim(eye, f + Vector3.up * (foes[foe].Look.Middle - 0.1f), 0.5f, 0.56f, 44f, roll), roll, 44f, 0.03f);
        }

        // Low behind the member a noise body has picked, the noise body over them: it comes at them and the camera.
        // Over the shoulder on the outside of the line, where nobody stands between: the right one on the left
        // of the view, clear of the cards; the left one on the right, stood up over them. Far enough back that
        // the hit throwing them back does not fill the view with them.
        public Shot Threat(int foe, int member)
        {
            var m = party[member].Home;
            var f = foes[foe].Home + Vector3.up * foes[foe].Look.Middle;
            var left = party.Count > 1 && m.x < PartyCentre.x;
            var eye = Over(m, f, 3.2f, left ? 1.3f : 1.05f, left ? 0.68f : 0.3f, left ? 0.4f : 0.6f, 44f);
            return new Shot(eye, Aim(eye, m + Vector3.up * 1.05f, left ? 0.68f : 0.3f, left ? 0.6f : 0.42f, 44f, -6f), -6f, 44f, 0.02f);
        }

        // Down on the floor beside the run at a noise body, tipped, a wide lens: the member comes in from the side
        // (side 1 her right, -1 her left) and strikes across the view, the blow over the cards. At a noise body on
        // the end of the line, out on the outside of it whichever side was asked for: on the inside the next one
        // stands right by the camera. At the one in the middle, with one either side, back down the run off the
        // nearer and the blow off the middle toward it, which turns the view away from it.
        Shot Charge(int member, int foe, float side = 1f)
        {
            Vector3 m = party[member].Home, f = foes[foe].Home;
            var run = f - m;
            run.y = 0f;
            run.Normalize();
            if (Mathf.Abs(f.x) > 0.5f) side = Mathf.Sign(f.x * run.z);
            var right = new Vector3(run.z, 0f, -run.x) * side;
            var eye = Vector3.Lerp(m, f, 0.45f) + right * 2.9f - run * 0.4f + Vector3.up * 0.35f;
            for (var k = 0; k < 8 && Crowded(eye, foe, 4.4f); k++) eye -= run * 0.3f;
            return new Shot(eye, Aim(eye, Vector3.Lerp(m, f, 0.8f) + Vector3.up * 0.95f, 0.5f + 0.08f * side, 0.52f, 54f, 12f * side), 12f * side, 54f);
        }

        // The charge's shot pushed in on a longer lens through the wind-up, there as the blow lands: by half a metre,
        // less where that brings another noise body up by the camera or the camera within 2.2 m of her at `stop`.
        Shot Closing(int member, int foe, float side, Vector3 stop)
        {
            var shot = Charge(member, foe, side);
            for (var k = 5; k > 0; k--)
            {
                var pushed = Pushed(shot, 0.1f * k, 48f);
                var apart = pushed.Position - stop;
                apart.y = 0f;
                if (!Crowded(pushed.Position, foe, 4.4f) && apart.magnitude >= 2.2f) return pushed;
            }
            return shot;
        }

        // Another noise body than `foe` stands within `metres` of `eye` across the seabed.
        bool Crowded(Vector3 eye, int foe, float metres)
        {
            for (var i = 0; i < foes.Count; i++)
            {
                if (i == foe || foes[i].Gone) continue;
                var apart = foes[i].Home - eye;
                apart.y = 0f;
                if (apart.magnitude < metres) return true;
            }
            return false;
        }

        // Out to her right, down on the seabed and looking up, a wide lens: the top of her jump high in the frame,
        // the noise body she comes down on under it; landed, the camera has come in on the blow.
        Shot Under(int member, int foe, bool landed)
        {
            Vector3 m = party[member].Home, f = foes[foe].Home;
            var run = f - m;
            run.y = 0f;
            run.Normalize();
            var right = new Vector3(run.z, 0f, -run.x);
            if (landed) return new Shot(Vector3.Lerp(m, f, 0.7f) + right * 2.4f + Vector3.up * 0.25f, f - run * 0.6f + Vector3.up * 0.7f, 14f, 54f);
            var eye = Vector3.Lerp(m, f, 0.4f) + right * 3.6f - run * 0.8f + Vector3.up * 1.5f;
            var top = Vector3.Lerp(m, f, 0.43f) + Vector3.up * SmashTop;
            return new Shot(eye, Aim(eye, top, 0.38f, 0.7f, 56f, 9f), 9f, 56f);
        }

        // Behind the member and out to their right, a little over their eyes: their back and the phone coming
        // up past their shoulder on the left, the noise body it is held up at beyond (battle_shot).
        // 连拍 (battle_burst, 三下里有举过头顶往下压的): higher and further back. 按站着的头高摆：刚爬起来就举手机的，
        // 这时候头还低着。
        Shot OverPhone(int member, int foe, ShotWay way)
        {
            var m = party[member].Home;
            var f = foes[foe].Home + Vector3.up * foes[foe].Look.Middle;
            var ahead = f - m;
            ahead.y = 0f;
            ahead.Normalize();
            var right = new Vector3(ahead.z, 0f, -ahead.x);
            var eye = party[member].High;
            var phone = m + ahead * 0.46f + Vector3.up * (eye - 0.11f);
            return way switch
            {
                ShotWay.Burst => new Shot(m + right * 0.8f - ahead * 2.6f + Vector3.up * (eye + 0.55f), Vector3.Lerp(phone + ahead * 0.3f, f, 0.5f), 7f, 38f, 0.015f),
                _ => new Shot(m + right * 1.05f - ahead * 2.3f + Vector3.up * (eye + 0.25f), Vector3.Lerp(phone, f, 0.55f), -5f, 40f, 0.015f),
            };
        }

        // Beside the member on its outer side, low and a little behind, looking past it at the noise bodies:
        // what it casts flies across the view instead of from behind its back.
        public Shot Beside(int member)
        {
            var m = party[member].Home;
            var side = m.x >= 0f ? 1f : -1f;
            // The member to the side the camera is on, the noise bodies across from them, all up off the cards.
            var eye = m + new Vector3(2.8f * side, 0.8f, -2f);
            return new Shot(eye, Aim(eye, m + Vector3.up * 0.9f, side > 0f ? 0.3f : 0.7f, 0.57f, 52f, -9f * side), -9f * side, 52f, 0.02f);
        }

        // Out on the member's outer side and behind, a little over their head, three and a half metres off: a pose
        // struck where they stand (防御, 道具, 深度思考) seen full length from over their shoulder, the rest of
        // the party off to the side of the frame. Round degrees from straight behind; past 90 it is from in front
        // and out on the same side (FaceRound, for a hand at the face: the rice ball, the fingers at the temple,
        // which from behind DeepSeek's hair hides), the member then on the other side of the middle so the party
        // beside them is still in. A pose with a hand up
        // `overhead` (the player's rice ball) is taken from further off and aimed higher, so the hand comes under
        // the skill bar (from in front, further still and held lower in the frame).
        public Shot Aside(int member, float round = 45f, bool overhead = false)
        {
            var m = party[member].Home;
            var side = m.x >= 0f ? 1f : -1f;
            var front = round > 90f;
            var eye = m + Quaternion.Euler(0f, -round * side, 0f) * Vector3.back * (overhead ? (front ? 4.4f : 3.8f) : 3.4f) + Vector3.up * 1.4f;
            // Off the middle toward the field, standing up off the cards.
            return new Shot(eye, Aim(eye, m + Vector3.up * (overhead ? 1.25f : 0.95f), side > 0f != front ? 0.6f : 0.4f, overhead ? (front ? 0.5f : 0.64f) : 0.57f, 42f, -5f * side), -5f * side, 42f, 0.02f);
        }

        // Low and off to the left of the noise bodies, all down, turning slowly round them toward the front of the
        // line (round to its end instead, the nearest would come in between): the hold-up before the 集成. They
        // lie across the frame under the prompt that asks for it (BattleScreen), the nearest one down on the
        // left where there are no cards.
        // The hold-up: every body that is down cowers under the party's eyes (NoiseLook's Cower) till the prompt
        // is answered.
        public void Cower(bool on) => cowering = on;
        bool cowering;

        public Shot HoldUp
        {
            get
            {
                var at = FoeCentre + Vector3.down * 0.8f; // lying on the seabed
                var eye = FoeCentre + new Vector3(-4f, -0.55f, -3.6f) * FoeBulk;
                return new Shot(eye, Aim(eye, at, 0.45f, 0.36f, 44f, -5f), -5f, 44f, 0.02f, -4f, at);
            }
        }

        // Up behind the party and out to their left, looking out over the field they have cleared: their backs and
        // raised arms right of the middle, over the cards, coming slowly round behind them (slow enough that a long
        // look at the results, which cover the field, still leaves the camera behind them). One fighting alone stands
        // further right, where their art comes in over them at the results, not left standing under the bands.
        public Shot Victory
        {
            get
            {
                var at = PartyCentre + Vector3.up * 1f;
                var eye = PartyCentre + new Vector3(-3.4f, 2.3f, -4f);
                return new Shot(eye, Aim(eye, at, party.Count > 1 ? 0.66f : 0.82f, 0.53f, 40f, -4f), -4f, 40f, 0.03f, -1.5f, at);
            }
        }

        // Framing round the battle UI (1920 by 1080): the command menu down the left (to 0.29 of the width) and
        // the party's cards along the bottom (the lowest fifth, from the right edge to 0.42 with two of them).
        // A member the shot is about stands clear of both: right of the menu, above the cards. Points and lenses
        // are the UI's frame's, which GameRoot letterboxes in the middle of the window; the 3D fills the window
        // round it, so a window of another shape shows more of the field round the same picture.

        // The lens, degrees high, that has the frame see `degrees` high: the same in a window as wide as the frame
        // or wider (the window shows more to the sides); opened up in a narrower one, which has the frame across
        // its whole width with room above and below.
        float Opened(float degrees) => Camera.aspect >= FrameAspect ? degrees
            : 2f * Mathf.Atan(Mathf.Tan(degrees * 0.5f * Mathf.Deg2Rad) * FrameAspect / Camera.aspect) * Mathf.Rad2Deg;

        // Where to look from `eye` to have `subject` at the frame's point (x, y), 0 to 1 from the left and from
        // the bottom, through a lens fov degrees high, with the view tipped roll degrees (Shot.Roll) as it will be.
        Vector3 Aim(Vector3 eye, Vector3 subject, float x, float y, float fov, float roll)
        {
            var tanY = Mathf.Tan(fov * 0.5f * Mathf.Deg2Rad);
            var tanX = tanY * FrameAspect;
            // Where it has to be before the tip turns the picture round its middle.
            var tip = roll * Mathf.Deg2Rad;
            float u = (x - 0.5f) * 2f * tanX, v = (y - 0.5f) * 2f * tanY;
            x = 0.5f + (u * Mathf.Cos(tip) - v * Mathf.Sin(tip)) / (2f * tanX);
            y = 0.5f + (u * Mathf.Sin(tip) + v * Mathf.Cos(tip)) / (2f * tanY);
            var far = Vector3.Distance(eye, subject);
            var look = subject;
            for (var i = 0; i < 5; i++)
            {
                var turn = Quaternion.LookRotation(look - eye);
                var seen = Quaternion.Inverse(turn) * (subject - eye);
                var across = Mathf.Atan(seen.x / seen.z) - Mathf.Atan((x - 0.5f) * 2f * tanX);
                var up = Mathf.Atan(seen.y / seen.z) - Mathf.Atan((y - 0.5f) * 2f * tanY);
                look = eye + turn * Quaternion.Euler(-up * Mathf.Rad2Deg, across * Mathf.Rad2Deg, 0f) * Vector3.forward * far;
            }
            return look;
        }

        // Behind `member` and round off the line on from them to `at`, `back` metres from them and `up` over the
        // seabed: as far round as sets the two apart across the view, the member at frame x `mx` and `at` at `ax`
        // (0 the left edge, 1 the right), through a lens fov degrees high. Round to their right with them on the
        // left of the view, to their left with them on the right.
        Vector3 Over(Vector3 member, Vector3 at, float back, float up, float mx, float ax, float fov)
        {
            var ahead = at - member;
            ahead.y = 0f;
            var far = ahead.magnitude;
            ahead /= far;
            var right = new Vector3(ahead.z, 0f, -ahead.x);
            var half = Mathf.Tan(fov * 0.5f * Mathf.Deg2Rad) * FrameAspect;
            var apart = Mathf.Atan((ax - 0.5f) * 2f * half) - Mathf.Atan((mx - 0.5f) * 2f * half);
            var round = apart + Mathf.Asin(Mathf.Clamp(back * Mathf.Sin(apart) / far, -1f, 1f));
            var eye = member + (right * Mathf.Sin(round) - ahead * Mathf.Cos(round)) * back;
            eye.y = up;
            return eye;
        }

        Vector3 PartyCentre
        {
            get
            {
                var sum = Vector3.zero;
                foreach (var m in party) sum += m.Home;
                return sum / party.Count;
            }
        }

        Vector3 FoeCentre
        {
            get
            {
                var sum = Vector3.zero;
                var n = 0;
                foreach (var f in foes)
                {
                    if (f.Gone) continue;
                    sum += f.Home + Vector3.up * f.Look.Middle;
                    n++;
                }
                return n > 0 ? sum / n : new Vector3(0f, NoiseLook.Height, 6.8f);
            }
        }

        // How many times the size of the small ones the biggest of them is (NoiseLook.Bulk): the shots of the whole
        // line from close by stand that much further off.
        float FoeBulk
        {
            get
            {
                var most = 1f;
                foreach (var f in foes)
                    if (!f.Gone) most = Mathf.Max(most, f.Look.Bulk);
                return most;
            }
        }

        // The noise bodies close from down at their feet, the camera pushing in as they come together out of the
        // pixels one after another (Materialise), then round to `end` (the first to act's shot, or the overview when
        // they act first) — unless something has moved the camera since (the first turn's own move): that stands.
        public void Opening(Shot end, SystemPrompt.Battle.BattleOpening how)
        {
            Run().Forget();
            for (var i = 0; i < foes.Count; i++) Materialise(foes[i], 0.1f * i, how).Forget();

            async Awaitable Run()
            {
                Move(Reveal(1f), 0.75f, Ease.Linear);
                var mine = moves;
                await Anim.Wait(0.75f);
                if (this != null && moves == mine) Move(end, 0.65f);
            }
        }

        // A noise body coming together after `delay` (NoiseLook.Assemble, 0.45 s), showing itself a moment after it
        // is whole (Roar). Caught by a 先制攻击 it reels instead, rocked twice, its eyes 「> <」 through the banner; in
        // a 被偷袭 it roars the louder, leaning at the party.
        async Awaitable Materialise(Foe f, float delay, SystemPrompt.Battle.BattleOpening how)
        {
            var look = f.Look;
            look.Assemble(delay);
            while (!look.Whole)
            {
                await Awaitable.NextFrameAsync();
                if (this == null || f.Gone) return;
            }
            await PacedWait(0.1f);
            if (this == null || f.Gone) return;
            if (how != SystemPrompt.Battle.BattleOpening.Preemptive)
            {
                await Roar(f, how == SystemPrompt.Battle.BattleOpening.Ambush);
                return;
            }
            look.SetMood(NoiseMood.Hurt, 1f);
            look.Rig.Kick(Vector3.right, 0.06f, 8f, 0f, 0f, 15f);
            await PacedWait(0.2f);
            if (this == null) return;
            look.Rig.Kick(Vector3.left, 0.06f, 8f, 0f, 0f, -15f);
        }

        // Whole, it shows itself: drawn up tall and slammed down, angry a moment with everything it has open (its
        // pop-ups, arrows or cards: Windup) and its mouth shouting, a ring of its colour going out over the seabed
        // under it. `loud`: further both ways, and leaning at the party a while. Left wound up if its own attack
        // has started meanwhile (Brace).
        async Awaitable Roar(Foe f, bool loud)
        {
            var look = f.Look;
            var size = loud ? 0.3f : 0.2f;
            look.SetMood(NoiseMood.Angry, 0.6f);
            look.Windup(PartyCentre - f.Home);
            look.Rig.Kick(Vector3.up, 0f, 0f, -size);
            if (loud) look.Rig.Hold(0f, 15f);
            effects.Ring(f.Home + Vector3.up * 0.05f, Vector3.up, look.Tint, 1.6f, 0.4f);
            await PacedWait(0.1f);
            if (this == null || f.Gone) return;
            look.Rig.Kick(Vector3.up, 0f, 0f, size);
            await PacedWait(loud ? 0.5f : 0.4f);
            if (this == null || f.Gone || f.Bracing) return;
            look.Unwind();
            if (loud) look.Rig.Hold(0f);
        }

        // Everyone still standing strikes a pose held as long as the results stay up (battle_win 停在最后一帧，ds_win
        // 停在勺子扛着的时候), shields lowered (the camera going up behind the party would look through them); the
        // player's flash goes off once the phone is up. 返回主角的快门第几秒响（音效跟着它，人还躺着是 -1），和第几秒起
        // 大家都看清了：结算页等到那时再盖上来。
        public (float Shutter, float Seen) Cheer()
        {
            float shutter = -1f, seen = 1.2f;
            for (var i = 0; i < party.Count; i++)
            {
                var m = party[i];
                m.Shield?.Release();
                m.Shield = null;
                if (m.Fall >= 0.5f) continue;
                // Still lying where a blow knocked them: they get up instead.
                if (m.Knocked)
                {
                    seen = Mathf.Max(seen, Rise(i));
                    continue;
                }
                if (m.Person.DeepSeek)
                {
                    WinOnceHome(m).Forget();
                    continue;
                }
                Win(m, "battle_win");
                shutter = Motions.Hit("battle_win");
                seen = Mathf.Max(seen, shutter + 0.75f);
                Snapshot(m, shutter).Forget();
            }
            return (shutter, seen);

            void Win(Member m, string motion, float held = float.MaxValue)
            {
                Begin(m);
                m.Person.Figure.Play(motion);
                m.Person.Figure.Stay(held);
            }

            // 打完最后一下她可能还在往回跑，跑到了再摆。
            async Awaitable WinOnceHome(Member m)
            {
                while (this != null && Away(m)) await Awaitable.NextFrameAsync();
                if (this != null && !Lying(m)) Win(m, "ds_win", WinHeld);
            }

            async Awaitable Snapshot(Member m, float after)
            {
                await Anim.Wait(after);
                if (this == null) return;
                effects.Flash(m.Person.Lens.position, Color.white, 0.5f, 0.15f); // dimmed under 减弱闪光 by Flash
            }
        }

        // The view jolted by up to `metres` over `seconds`, the picture thrown the way `push` goes in the world as
        // the view sees it (straight down when it goes into the view or away out of it, any way at all without
        // one); a lighter one doesn't cut short a heavier still under way. Not with 画面震动 turned off in the
        // settings, like the 2D effects' Fx.Shake.
        public void Shake(float metres, float seconds, Vector3? push = null)
        {
            if (!GameRoot.Instance.Settings.screenShake) return;
            if (shakeTime < shakeLength && metres < shake * Mathf.Exp(-5f * shakeTime / shakeLength)) return;
            var view = Camera.transform;
            var p = push.GetValueOrDefault().normalized;
            var k = ++shakes;
            // Without a push, each a golden angle round from the last.
            var across = push.HasValue ? new Vector2(Vector3.Dot(p, view.right), Vector3.Dot(p, view.up)) : new Vector2(Mathf.Cos(k * 2.4f), Mathf.Sin(k * 2.4f));
            if (push.HasValue && across.magnitude < 0.25f) across = new Vector2(0.3f * Mathf.Sin(k * 12.9898f), -1f);
            shakeDir = across.sqrMagnitude > 0.0001f ? across.normalized : Vector2.down;
            shake = metres;
            shakeTime = 0f;
            shakeLength = seconds;
            shakeSeed = k * 7.31f % 100f;
        }

        // Somewhere between -most and most, scattered from one call to the next by a hash of how many there have
        // been: for how a thing looks only, so the damage rolls' UnityEngine.Random is left alone.
        float Jitter(float most) => most * (2f * Mathf.Repeat(Mathf.Sin(++jitters * 12.9898f) * 43758.547f, 1f) - 1f);

        // The view narrowed by degrees at once, opening back out over seconds: the jolt of a blow landing. With
        // 画面震动 turned off a little of it is left, so a blow still lands.
        public void Punch(float degrees, float seconds)
        {
            punch = GameRoot.Instance.Settings.screenShake ? degrees : degrees * 0.4f;
            punchLeft = punchLength = seconds;
        }

        // A blow landing: everything on the field held for `seconds` (a few frames), the longer of two holds winning.
        // Not a flash nor a shake, so the settings leave it be.
        public void Freeze(float seconds) => hold = Mathf.Max(hold, seconds);

        // A move of a body on the field over `seconds` of the field's clock: held with the rest at a hit-stop, so
        // nothing slides on while its pose stands still.
        public async Awaitable Paced(float seconds, System.Action<float> step, System.Func<float, float> ease = null)
        {
            ease ??= Ease.OutCubic;
            var start = paced;
            while (paced - start < seconds)
            {
                step(ease(Mathf.Clamp01((paced - start) / seconds)));
                await Awaitable.NextFrameAsync();
                if (this == null) return;
            }
            step(1f);
        }

        // `seconds` of the field's clock, for what comes at a moment of a motion (the blow of a swing).
        public Awaitable PacedWait(float seconds) => Until(paced + seconds);

        // 等到场上时钟的 `at` 这一刻。一个动作里的几下都从起手那一刻量，一下一下接着等的话，每次醒来晚的零头会攒起来。
        async Awaitable Until(float at)
        {
            while (paced < at)
            {
                await Awaitable.NextFrameAsync();
                if (this == null) return;
            }
        }

        public void Cut(Shot shot) => Move(shot, 0f);

        // Swings round the field's centre to the shot, rather than cutting straight across it (unless told to go
        // straight, along with someone); fast away and slow to arrive unless told otherwise.
        public void Move(Shot shot, float seconds, System.Func<float, float> ease = null, bool straight = false)
        {
            from = new Shot(standing, look, roll, fov, drift);
            to = shot;
            shotEase = ease ?? Ease.OutCubic;
            shotStraight = straight;
            shotTime = 0f;
            shotLength = seconds;
            spun = 0f;
            moves++;
            if (seconds <= 0f) UpdateCamera(0f);
        }

        void UpdateCamera(float dt)
        {
            shotTime += dt;
            var t = shotLength > 0f ? shotEase(Mathf.Clamp01(shotTime / shotLength)) : 1f;
            Vector3 a = from.Position - Centre, b = to.Position - Centre;
            var angle = Mathf.LerpAngle(Mathf.Atan2(a.x, a.z) * Mathf.Rad2Deg, Mathf.Atan2(b.x, b.z) * Mathf.Rad2Deg, t) * Mathf.Deg2Rad;
            var radius = Mathf.Lerp(new Vector2(a.x, a.z).magnitude, new Vector2(b.x, b.z).magnitude, t);
            var position = shotStraight ? Vector3.Lerp(from.Position, to.Position, t)
                : Centre + new Vector3(Mathf.Sin(angle) * radius, Mathf.Lerp(a.y, b.y, t), Mathf.Cos(angle) * radius);
            look = Vector3.Lerp(from.Look, to.Look, t);
            // There: turning round what it is about, the view turning with it so that stays where it was framed.
            if (shotTime >= shotLength && to.Spin != 0f)
            {
                spun += to.Spin * dt;
                var turn = Quaternion.Euler(0f, spun, 0f);
                position = to.Pivot + turn * (position - to.Pivot);
                look = to.Pivot + turn * (look - to.Pivot);
            }
            standing = position;
            roll = Mathf.Lerp(from.Roll, to.Roll, t);
            fov = Mathf.Lerp(from.Fov, to.Fov, t);
            drift = Mathf.Lerp(from.Drift, to.Drift, t);
        }

        // ------------------------------------------------------------------ anchors for the 2D layer

        // Screen point (pixels, y from the top) of a world point, or false behind the camera.
        public bool ToScreen(Vector3 world, out Vector2 screen)
        {
            var s = Camera.WorldToScreenPoint(world);
            screen = new Vector2(s.x, Screen.height - s.y);
            return s.z > 0.2f;
        }

        // Its middle, or on a big one the front of it toward the party: what lands there shows on it, not inside it.
        public Vector3 FoePoint(int foe)
        {
            var f = foes[foe];
            var at = MiddleOf(f);
            return f.Look.Girth > 0f ? at + Quaternion.Euler(0f, f.Spin, 0f) * Vector3.back * (f.Look.Girth * 0.9f) : at;
        }

        // Where noise body `foe` is in the picture as the camera has it now (pixels, y from the top), standing or
        // lying: the box round its body and what stands off it. Knocked down it lies well beside its plate, which
        // stays over its root (FoePoint). False when it is gone or partly behind the camera.
        public bool FoeOnScreen(int foe, out Rect screen)
        {
            screen = default;
            var f = foes[foe];
            if (f.Gone || f.Root == null) return false;
            var body = f.Look.Body;
            float side = f.Look.Reach + 0.15f, deep = Mathf.Max(f.Look.Own?.Front ?? 0f, NoiseLook.Radius) + 0.15f, foot = f.Look.Own != null ? f.Look.Own.Foot : side;
            float xMin = float.MaxValue, yMin = float.MaxValue, xMax = float.MinValue, yMax = float.MinValue;
            for (var i = 0; i < 8; i++)
            {
                var corner = body.position + body.right * ((i & 1) == 0 ? -side : side) + body.forward * ((i & 2) == 0 ? -deep : deep)
                    + body.up * ((i & 4) == 0 ? -foot : f.Look.Peak);
                if (!ToScreen(corner, out var s)) return false;
                xMin = Mathf.Min(xMin, s.x);
                xMax = Mathf.Max(xMax, s.x);
                yMin = Mathf.Min(yMin, s.y);
                yMax = Mathf.Max(yMax, s.y);
            }
            screen = Rect.MinMaxRect(xMin, yMin, xMax, yMax);
            return true;
        }

        public Vector3 MemberPoint(int member) => party[member].Root.position + Vector3.up * 1.15f;

        // Where a member's hips are, standing or lying where they fell.
        public Vector3 MemberHips(int member) => party[member].Person.Hips.position;

        // A bone of a member as posed now, for the lab's close-ups of a face or a pair of hands.
        public Vector3 MemberBone(int member, HumanBodyBones bone) => party[member].Person.Figure.Joint(bone switch
        {
            HumanBodyBones.Head => World.Bone.Head,
            HumanBodyBones.LeftHand => World.Bone.LeftHand,
            HumanBodyBones.RightHand => World.Bone.RightHand,
            HumanBodyBones.Chest => World.Bone.Chest,
            HumanBodyBones.Hips => World.Bone.Hips,
            _ => throw new System.ArgumentOutOfRangeException(nameof(bone), bone, null),
        }).position;

        // 指定给这位同伴的表情（null 是跟着动作），和脸在哪、朝哪。
        public string MemberFace(int member) => party[member].Person.Expression;
        public (Vector3 at, Vector3 forward) MemberFaceAt(int member)
        {
            var head = party[member].Person.Figure.Head;
            return (head.At, head.Turn * Vector3.forward);
        }

        // Where a blow or a heal lands on a member: MemberPoint while they stand, their chest while they lie (knocked
        // down or gone down: battle_down carries the body down and aside off that spot, so a blow aimed there would
        // burst in the air over them).
        Vector3 Body(int member) => Lying(party[member]) ? party[member].Person.Chest.position : MemberPoint(member);

        static bool Lying(Member m) => m.Knocked || m.Fall > 0f;

        static bool Away(Member m) => (m.At - m.Home).sqrMagnitude > 1e-4f;

        // DeepSeek 打完还在往回跑。敌人动手前先等她到家：弹窗、冲撞的落点和挨打都是按原位算的。
        public bool Returning => party.Exists(Away);

        // ------------------------------------------------------------------ party

        // 下一个动作开始：上一个还没走完的走位、转身作废（Moves、Turns 变了，它们自己停手），人不在原位就直接摆回去，
        // 在原位的转回正面（fromThere：这个动作自己从现在的位置跑起，不摆也不转）。
        int Begin(Member m, bool fromThere = false)
        {
            m.Moves++;
            m.Turns++;
            m.Glide = false;
            if (!fromThere && Away(m))
            {
                m.At = m.Home;
                m.Yaw = 0f;
                m.Person.Figure.Placed();
            }
            else if (!fromThere) Turn(m, 0f, 0.2f);
            Halt(m);
            return m.Moves;
        }

        // 站住：速度清掉，不然收尾的余速会把全身动作当场打断。
        static void Halt(Member m)
        {
            m.Speed = 0f;
            m.Was = m.At;
        }

        // 跑过去：按真实速度挪，走还是跑由 Figure 按速度挑。要掉头的，前四分之一的时间在转身，脚下跟着从零加到全速，
        // 不然头一下是倒着滑出去的。被下一个动作顶掉时返回 false。
        async Awaitable<bool> Go(Member m, Vector3 to, int move)
        {
            var from = m.At;
            var way = to - from;
            way.y = 0f;
            var yaw = way.sqrMagnitude > 1e-4f ? Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg : m.Yaw;
            var turned = m.Yaw;
            var about = Mathf.Abs(Mathf.DeltaAngle(turned, yaw)) > 90f;
            var seconds = Mathf.Clamp(way.magnitude / RunSpeed, 0.35f, 0.8f);
            var wake = effects.Streak(m.Root, Sea, 0.7f, 0.22f, "Wake");
            await Paced(seconds, t =>
            {
                if (m.Moves != move) return;
                // 匀加速和匀速两段在 0.25 处位置、速度都接得上，到头正好是 1。
                m.At = Vector3.Lerp(from, to, !about ? t : t < 0.25f ? t * t * 16f / 7f : (t * 8f - 1f) / 7f);
                m.Yaw = Mathf.LerpAngle(turned, yaw, t * 4f);
            }, t => t);
            if (wake != null) Destroy(wake.gameObject, 0.25f);
            if (this == null || m.Moves != move) return false;
            Halt(m);
            return true;
        }

        // 原地转向（不挪脚下的位置），`seconds` 秒转完；没转完又要转的，后一个接过去。
        void Turn(Member m, float yaw, float seconds)
        {
            var from = m.Yaw;
            var turn = ++m.Turns;
            Paced(seconds, t => { if (m.Turns == turn) m.Yaw = Mathf.LerpAngle(from, yaw, t); }).Forget();
        }

        // 直接朝着这边，没转完的作废。
        static void Face(Member m, float yaw)
        {
            m.Turns++;
            m.Yaw = yaw;
        }

        static float YawTo(Member m, Vector3 at) => Mathf.Atan2(at.x - m.At.x, at.z - m.At.z) * Mathf.Rad2Deg;

        // DeepSeek's 饭勺 (design/skills.md 战斗特效): runs at the noise body and, the next of its three ways: 三连
        // (ds_combo), 横抡 (ds_swing), 跳劈 (ds_smash). The bowl trails light through the swing. Done as the blow lands
        // (Slash lights it), she runs back once the motion is through. `swing` is called a moment before each blow
        // lands. With her `tail` (尾击) it is ds_swing again: 勺子先擦它一下，跟着转过来的尾巴才是那一击。
        public async Awaitable Dash(int member, int foe, System.Action swing = null, bool tail = false)
        {
            var m = party[member];
            var move = Begin(m, true);
            strike = tail ? Strike.Tail : (Strike)(strikes++ % 3);
            striker = m;
            var motion = strike == Strike.Slash ? "ds_combo" : strike == Strike.Leap ? "ds_smash" : "ds_swing";
            var target = foes[foe].Home;
            var to = target - m.Home;
            to.y = 0f;
            var ahead = to.normalized;
            var right = new Vector3(ahead.z, 0f, -ahead.x);
            var body = foes[foe].Look;
            var reach = strike == Strike.Leap ? (body.Own?.Front ?? NoiseLook.Radius) + SmashReach : body.Girth + SwingReach;
            var stop = m.Home + ahead * Mathf.Max(0f, to.magnitude - reach);
            if (strike == Strike.Leap) stop -= right * SmashRight;
            foes[foe].LastStrike = stop;
            var yaw = Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg;
            var carry = strike == Strike.Leap ? Mathf.Min(SmashCarry, Vector3.Distance(m.Home, stop)) : 0f;
            var from = stop - ahead * carry;

            Cut(strike == Strike.Leap ? Under(member, foe, false) : Charge(member, foe, strike == Strike.Slash ? 1f : -1f));
            if (!await Go(m, from, move)) return;
            Turn(m, yaw, 0.1f);

            var trail = effects.Streak(strike == Strike.Tail ? m.Person.TailEnd : m.Person.Tip, Sea, 0.16f, 0.2f, "Spoon " + strike);
            if (trail != null) trail.transform.localPosition = Vector3.zero;
            // The tail's is kept in the field's own space: it is her turning that sweeps it.
            var blade = strike == Strike.Tail ? effects.Swipe(m.Person.TailMiddle, m.Person.TailEnd, transform, Sea, () => paced, 0.35f)
                : effects.Swipe(m.Person.Bowl, m.Person.Tip, m.Root, Sea, () => paced);

            var hits = strike == Strike.Tail ? new[] { Motions.Hit(motion), TailHit } : Motions.Act(motion).Hits;
            var lands = hits[hits.Length - 1];
            var began = paced;
            var length = m.Person.Figure.Play(motion);
            switch (strike)
            {
                case Strike.Leap:
                    Carry(hits[0]).Forget();
                    break;
                case Strike.Slash:
                    Move(Closing(member, foe, 1f, stop), lands, Ease.InCubic, true);
                    break;
                default:
                    Move(Closing(member, foe, -1f, stop), lands, Ease.InCubic, true);
                    break;
            }
            // 不止一下的，前面几下只擦着它，最后一下是正经的一击。
            for (var i = 0; i < hits.Length; i++)
            {
                await Until(began + hits[i] - Whoosh);
                if (this == null) return;
                swing?.Invoke();
                await Until(began + hits[i]);
                if (this == null) return;
                if (m.Moves != move) break; // 光带照样由 Back 收掉
                if (i < hits.Length - 1) Nick(foe, i);
                if (i == 0 && strike != Strike.Slash) m.Person.Figure.Play("tail"); // 尾击的尾巴要先甩起来，才赶得上那一击
            }
            Back().Forget();

            // 跳劈：抡起来以后人往前扑，脚下的位移配合动作里的起跳，落地正好砸到。
            async Awaitable Carry(float land)
            {
                const float Look = 0.5f, Off = 0.58f;         // 镜头先动，脚离地那一刻人才往前
                await PacedWait(Look);
                if (this == null || m.Moves != move) return;
                Move(Under(member, foe, true), land - Look);
                await PacedWait(Off - Look);
                if (this == null || m.Moves != move) return;
                m.Glide = true;
                await Paced(land - Off, t => { if (m.Moves == move) m.At = Vector3.Lerp(from, stop, t); }, t => t);
                if (this == null || m.Moves != move) return;
                m.Glide = false;
                Halt(m);
            }

            // Once the motion is nearly through, she runs back where she stood and turns to the field again. The
            // blade's light goes a moment after the blow, so the recovery draws no stray arcs.
            async Awaitable Back()
            {
                await PacedWait(0.15f);
                if (this == null) return;
                if (trail != null) Destroy(trail.gameObject, 0.25f);
                blade?.Release();
                await PacedWait(Mathf.Max(0f, length - lands - 0.45f));
                if (this == null || m.Moves != move) return;
                if (!await Go(m, m.Home, move)) return;
                Turn(m, 0f, 0.2f);
            }
        }

        // One of 横斩's first two cuts going across the noise body (或者尾击里先擦到的勺子): its crescent (the first the
        // sea-blue one, the second the deep blue one back the other way), a little water and a jolt; the blow itself
        // comes last (Slash).
        void Nick(int foe, int cut)
        {
            var f = foes[foe];
            var at = FoePoint(foe) + Vector3.down * 0.15f;
            if (cut == 0) effects.Slash(at, Sea, 1.25f, -32f);
            else effects.Slash(at, new Color(0.15f, 0.45f, 1f), 1.5f, 150f, 0.4f);
            effects.Sparks(at, Sea, 10, 5f);
            f.Look.Rig.Kick(Local(f, BlowDirection(f)), 0.06f, 4f, 0.08f, 0.04f);
            f.Look.Flash(0.4f);
            Shake(0.03f, 0.08f, BlowDirection(f));
        }

        // The 饭勺's blow landing on the noise body, after the way it came in. The slash: three crescents of
        // seawater across it, the deep blue one back the other way. The sweep: two crescents low round its
        // foot and one back over the top, a ring out across the seabed. The leap: crescents straight down, a ring
        // and a spout of water out of the seabed where the bowl lands.
        // Each with water thrown off, sparks and a ring, and held a moment as it lands (not when it `missed`).
        public void Slash(int foe, bool missed = false)
        {
            if (!missed) Freeze(strike switch { Strike.Leap => StopLeap, Strike.Tail => StopCross, _ => StopSlash });
            var at = FoePoint(foe) + Vector3.down * 0.15f;
            var feet = new Vector3(at.x, 0.05f, at.z);
            var facing = (Camera.transform.position - at).normalized;
            switch (strike)
            {
                case Strike.Sweep:
                    var low = at + Vector3.down * 0.45f;
                    effects.Slash(low, Sea, 1.7f, 176f);
                    effects.Slash(low, Color.white, 1.4f, 182f, 0.26f);
                    effects.Slash(at, new Color(0.15f, 0.45f, 1f), 1.6f, 10f, 0.4f);
                    effects.Ring(feet, Vector3.up, Sea, 2.6f, 0.5f);
                    break;
                case Strike.Tail:
                    // One broad flat slap, across and a little up.
                    effects.Slash(at, Sea, 2f, -98f, 0.4f);
                    effects.Slash(at, Color.white, 1.5f, -92f, 0.26f);
                    effects.Ring(feet, Vector3.up, Sea, 2.4f, 0.5f);
                    effects.WaterCrown(feet, Sea);
                    break;
                case Strike.Leap:
                    var bowl = striker.Person.Bowl.position;
                    feet = new Vector3(bowl.x, 0.05f, bowl.z);
                    effects.Slash(at, Color.white, 1.3f, 96f, 0.26f);
                    effects.Slash(at, Sea, 1.7f, 84f);
                    effects.Ring(feet, Vector3.up, Sea, 3.2f, 0.55f);
                    effects.Ring(feet, Vector3.up, Color.white, 2f, 0.35f);
                    effects.Pillar(feet, Sea, 0.7f, 2.6f, 0.5f);
                    effects.WaterCrown(feet, Sea);
                    seaLens.Wave(feet); // the seabed struck
                    break;
                default:
                    // The third of 横斩's cuts (the first two are Nick's).
                    effects.Slash(at, Color.white, 1.0f, -20f, 0.26f);
                    effects.Slash(at, Sea, 1.5f, 35f);
                    break;
            }
            effects.Splash(at, Sea);
            effects.Sparks(at, Sea, 28, 8f);
            effects.Flash(at, Sea, 2.2f);
            effects.Ring(at, facing, Sea, 1.3f, 0.35f);
            if (strike == Strike.Leap) Shake(0.1f, 0.3f, Vector3.down);
            else Shake(0.06f, 0.2f, BlowDirection(foes[foe]));
        }

        // The player's 截图: turns to the noise body where they stand and brings the phone up, battle_shot and
        // battle_burst in turn; 打好几下的 (`count` > 1) 用连拍。要拍几张就做最后那几下，停在出手那一刻等快门 (Capture)，
        // 响一次走到下一下；张数比动作里的还多，多出来的都停在最后那一下上拍。battle_kick 是贴着身踢的，要先有跑过去的走位。
        public void Shoot(int member, int foe, int count = 1)
        {
            var m = party[member];
            Begin(m);
            Way = count > 1 ? ShotWay.Burst : (ShotWay)(shots++ % 2);
            foes[foe].LastStrike = m.Home;
            Turn(m, YawTo(m, foes[foe].Home), 0.2f);
            Move(OverPhone(member, foe, Way), 0.3f);
            var motion = Way == ShotWay.Burst ? "battle_burst" : "battle_shot";
            var hits = Motions.Act(motion).Hits;
            m.Taken = 0;
            m.Beats = new float[count];
            for (var i = 0; i < count; i++) m.Beats[i] = hits[Mathf.Min(Mathf.Max(0, hits.Length - count) + i, hits.Length - 1)];
            m.Person.Figure.Play(motion);
            m.Person.Figure.Resume(m.Beats[0] - 0.4f); // 最早的快门 0.4 秒就响，手机要先举到
            m.Person.Figure.Stay(m.Beats[0]);
        }

        // 下一张离刚拍的这张多久：动作走到下一下，加上快门的顿帧。停在最后那一下上接着拍的，0.2 秒一张。
        public float Between(int member)
        {
            var m = party[member];
            var step = m.Beats[m.Taken] - m.Beats[m.Taken - 1];
            return step > 0f ? step + StopShutter : 0.2f;
        }

        // The shutter: a flash at the phone, and a frame of light snapping shut on the noise body, lit white, and
        // flying back into the phone with the pixels it took off it; held a moment, unless the shot `missed`.
        public void Capture(int member, int foe, bool missed = false)
        {
            var m = party[member];
            var taken = ++m.Taken;
            Turn(m, YawTo(m, foes[foe].Home), 0.1f);
            if (taken == m.Beats.Length) m.Person.Figure.Resume(m.Beats[taken - 1]);
            else if (m.Beats[taken] > m.Beats[taken - 1])
            {
                m.Person.Figure.Resume(m.Beats[taken - 1]);
                m.Person.Figure.Stay(m.Beats[taken]);
            }
            Lower(m, taken).Forget();

            if (!missed) Freeze(StopShutter);
            var at = FoePoint(foe);
            var phone = m.Person.Lens.position;
            effects.Flash(phone, Color.white, 0.9f, 0.2f);
            effects.Flash(at, Color.white, 1.8f, 0.24f, 1.7f);
            effects.Snap(at, phone, Lens, foes[foe].Look.Tint, Lens);
            effects.Ring(at, (Camera.transform.position - at).normalized, Lens, 1.6f, 0.4f);
            Shake(0.05f, 0.15f, BlowDirection(foes[foe]));
        }

        // 后面没有快门了（拍够了，或者目标没了提前收）：放开动作，放完转回正面。
        async Awaitable Lower(Member m, int taken)
        {
            var move = m.Moves;
            await PacedWait(0.45f);
            if (this == null || m.Moves != move || m.Taken != taken) return;
            m.Person.Figure.Resume();
            await PacedWait(0.4f);
            if (this == null || m.Moves != move || m.Taken != taken) return;
            Turn(m, 0f, 0.3f);
        }

        // What the phone saw at the shutter, `width` by `height`: the noise body from the member's phone, close,
        // for the thumbnail of the shot (BattleScreen.ScreenshotFx). The caller releases it.
        public RenderTexture Photo(int member, int foe, int width, int height)
        {
            var photo = new RenderTexture(width, height, 24) { name = "Screenshot" };
            var target = FoePoint(foe);
            var eye = Camera.transform;
            Vector3 position = eye.position;
            Quaternion rotation = eye.rotation;
            var lens = Camera.fieldOfView;
            eye.position = target + (party[member].Person.Lens.position - target).normalized * 3f;
            eye.rotation = Quaternion.LookRotation(target - eye.position);
            Camera.fieldOfView = 34f;
            Camera.aspect = (float)width / height;
            Camera.targetTexture = photo;
            Camera.Render();
            Camera.targetTexture = null;
            Camera.ResetAspect();
            Camera.fieldOfView = lens;
            eye.SetPositionAndRotation(position, rotation);
            return photo;
        }

        // Out on the member's outer side and behind as she casts at the noise body, then running alongside her
        // cast up the field to it (back down the run from another noise body standing by there): 寒流
        // (pv/README.md S15, 镜头快速横移跟随).
        Shot Alongside(int member, int foe, Vector3 target, bool there)
        {
            var m = party[member].Home;
            var run = target - m;
            run.y = 0f;
            run.Normalize();
            var side = new Vector3(run.z, 0f, -run.x) * (m.x >= 0f ? 1f : -1f);
            var roll = m.x >= 0f ? -8f : 8f;
            if (!there) return new Shot(m + side * 3.4f - run * 1.3f + Vector3.up * 1.1f, Vector3.Lerp(m + Vector3.up * 1.2f, target, 0.35f), roll, 50f, 0.02f);
            var eye = target + (side * 3.4f - run * 2.2f) * foes[foe].Look.Bulk + Vector3.down * 0.2f;
            for (var k = 0; k < 8 && Crowded(eye, foe, 4f); k++) eye -= run * 0.3f;
            return new Shot(eye, target, roll * 0.75f, 46f);
        }

        // Down onto a noise body 寒流 has knocked flat, from where the camera is, turning as it falls: where its middle
        // will be lying (Update's pose at Down 1) a little under the middle of the picture.
        public void Floored(int foe)
        {
            var f = foes[foe];
            var lying = f.At + new Vector3(0f, f.Lift - f.Look.Sink, 0f) + Quaternion.Euler(0f, 180f + f.Spin, f.Look.Topple) * new Vector3(0f, f.Look.Middle, 0f);
            Move(new Shot(standing, Aim(standing, lying + Vector3.up * 0.2f, 0.5f, 0.42f, fov, roll), roll, fov, 0.02f), 0.3f, Ease.OutCubic, true);
        }

        // Casts where she stands, turned to it: the player battle_cast (手机举过头顶), DeepSeek ds_wave (召浪) or, for
        // the one over all of them (`great`), ds_burst with the tail whipping as it bursts. A ring of cold at her
        // feet, wider charged; done as the motion lands. 放完转回正面。
        async Awaitable Cast(int member, bool charged, Vector3 target, bool great = false)
        {
            var m = party[member];
            var move = Begin(m);
            var motion = CastMotion(member, great);
            Turn(m, YawTo(m, target), 0.15f);
            var length = m.Person.Figure.Play(motion);
            effects.Ring(m.Home + Vector3.up * 0.05f, Vector3.up, Frozen, charged ? 2.1f : 1.4f, 0.8f);
            if (charged) effects.Pillar(m.Home, Frozen, 0.9f, 3.5f, 0.7f);
            var lands = Motions.Hit(motion);
            await PacedWait(lands);
            if (this == null) return;
            if (motion == "ds_burst") m.Person.Figure.Play("tail");
            Front().Forget();

            async Awaitable Front()
            {
                await PacedWait(Mathf.Max(0f, length - lands - 0.2f));
                if (this != null && m.Moves == move) Turn(m, 0f, 0.3f);
            }
        }

        string CastMotion(int member, bool great) => !party[member].Person.DeepSeek ? "battle_cast" : great ? "ds_burst" : "ds_wave";

        // 施法的光从哪出：DeepSeek 是勺头，主角是举起来的手机。
        Vector3 CastPoint(int member) => party[member].Person.DeepSeek ? party[member].Person.Tip.position : party[member].Person.Lens.position;

        // 寒流 (S15): her palm thrown out at the noise body and a current of cold carrying crystals of ice from
        // it, the camera running along beside it; the noise body frozen solid where it stands (`frozen` called
        // then), and a moment later the ice bursting. Done as it bursts, for the hit.
        public async Awaitable Current(int member, int foe, bool charged, System.Action frozen)
        {
            var target = FoePoint(foe);
            Move(Alongside(member, foe, target, false), 0.35f);
            await Cast(member, charged, target);
            if (this == null) return;
            const float Flight = 0.42f;
            var hand = CastPoint(member);
            effects.Flash(hand, Frozen, charged ? 1.8f : 1.3f, 0.25f);
            Move(Alongside(member, foe, target, true), Flight + 0.15f, Ease.InOutCubic);
            await effects.Stream(hand, target, Frozen, charged ? 0.6f : 0.38f, Flight);
            if (this == null) return;
            var f = foes[foe];
            f.LastStrike = party[member].Home;
            var shell = effects.Freeze(MiddleOf(f), Frozen, (charged ? 1.25f : 1.05f) * f.Look.Bulk);
            f.Frozen = true;
            Frost(f, true);
            frozen?.Invoke();
            Shake(0.08f, 0.2f, BlowDirection(f));
            Punch(4f, 0.3f);
            await PacedWait(0.5f); // long enough to see it stopped in the ice
            if (this == null) return;
            Break(f, shell, StopIce);
        }

        // 深海潜流 (S16): a whirlpool of cold light opening under the noise bodies, the camera down in it so it
        // fills the view, carrying them round and up in it as the camera pulls fast back to take it all in; all frozen together as it bursts (`frozen`
        // called then), the ice on each bursting one after another and the noise bodies back where they stood.
        // Done as the last bursts, for the hits.
        public async Awaitable Maelstrom(int member, IList<int> targets, bool charged, System.Action frozen)
        {
            var beside = Beside(member);
            Move(beside, 0.4f);
            // The whale of light called up as she casts (the PV's S12): rising out of sparks beyond her in the side
            // shot, and after the cut diving out of the sky into the whirlpool (BattleEffects.Summon).
            var away = beside.Look - beside.Position;
            away.y = 0f;
            var pool = FoeCentre;
            pool.y = 0f;
            var rise = beside.Look + away.normalized * 4.5f - Vector3.up * 0.6f;
            effects.Summon(beside.Position, rise, rise + Vector3.up * 1.4f + away.normalized * 0.5f, pool, charged ? 8f : 7f, 0.4f + Motions.Hit(CastMotion(member, true)), 1.2f, Frozen).Forget();
            await Cast(member, charged, FoeCentre, true);
            if (this == null) return;
            effects.Flash(CastPoint(member), Frozen, 1.6f, 0.3f);
            var centre = FoeCentre;
            centre.y = 0f;
            Cut(new Shot(centre + new Vector3(-1.8f, 1.1f, -4.6f), centre + Vector3.up * 1.4f, -10f, 66f));
            var pulled = false;
            var carried = new List<Foe>();
            foreach (var i in targets) if (!foes[i].Gone) carried.Add(foes[i]);
            foreach (var f in carried) f.LastStrike = centre; // flung out of the whirlpool
            var wide = new Shot(centre + new Vector3(-3.2f, 4.4f, -10f), centre + Vector3.up * 1.2f, -6f, 56f, 0.03f);
            await effects.Maelstrom(centre, 4.2f * (charged ? 1.15f : 1f), Frozen, 1.25f, t =>
            {
                if (!pulled && t > 0.16f)
                {
                    pulled = true;
                    Move(wide, 1f);
                }
                // Round the way the whirlpool turns (clockwise from above), drawn in toward its middle.
                var k = Ease.InOutCubic(t);
                foreach (var f in carried)
                {
                    var off = f.Home - centre;
                    off.y = 0f;
                    f.At = centre + Quaternion.Euler(0f, 50f * k, 0f) * off * (1f - 0.15f * k);
                    f.Spin = 900f * k * k;
                    f.Lift = 1.3f * Mathf.Sin(Mathf.Min(1f, t * 1.3f) * Mathf.PI * 0.5f);
                    f.Heat = 1f;
                }
            });
            if (this == null) return;
            seaLens.Wave(centre + Vector3.up * 1.4f); // the whirl bursting
            var shells = new List<Transform>();
            var mid = Vector3.zero;
            foreach (var f in carried)
            {
                var at = MiddleOf(f);
                shells.Add(effects.Freeze(at, Frozen, (charged ? 1.2f : 1f) * f.Look.Bulk));
                f.Frozen = true;
                Frost(f, true);
                mid += at;
            }
            // Cut in to them as they freeze up in the air, held a moment, the ice and its bursting near enough to see
            // (the whirl brings one round toward the party, so not too near); back out to the whole field once the
            // last has burst.
            if (carried.Count > 0) Cut(new Shot(centre + new Vector3(-2.4f, 1.75f, -5.7f), mid / carried.Count, -8f, 58f, 0.02f));
            Freeze(0.1f);
            frozen?.Invoke();
            Shake(0.12f, 0.3f);
            Punch(5f, 0.35f);
            await PacedWait(0.42f);
            for (var i = 0; i < carried.Count; i++)
            {
                if (this == null) return;
                Break(carried[i], shells[i], StopShard);
                Settle(carried[i]).Forget();
                await PacedWait(0.1f);
            }
            if (this != null) Move(wide, 0.5f);
        }

        // The ice round a frozen noise body bursting and the noise body free again, for the hit, held `stop`.
        void Break(Foe f, Transform shell, float stop)
        {
            Freeze(stop);
            effects.Shatter(shell, Frozen);
            if (shell != null) seaLens.Wave(shell.position);
            Frost(f, false);
            f.Frozen = false;
            f.Heat = 1f;
            Shake(0.1f, 0.25f);
            Punch(5f, 0.3f);
        }

        // A noise body's skin frozen in its ice (NoiseLook.Frost) over 0.12 s, its clock already held (Frozen); or
        // let go at once. Only Break lets a freeze go, before the hit that could knock it down or end it; the skin
        // goes with the noise body when the field is taken down.
        void Frost(Foe f, bool on)
        {
            if (f.Root == null) return;
            if (!on)
            {
                f.Look.Frost = 0f;
                return;
            }
            Anim.Tween(0.12f, t =>
            {
                if (f.Frozen) f.Look.Frost = t;
            }, Ease.Linear, () => f.Root == null || !f.Frozen).Forget();
        }

        // A noise body the whirlpool carried off back where it stood, set down and turned to face the party.
        async Awaitable Settle(Foe f)
        {
            var at = f.At;
            var spin = f.Spin;
            var lift = f.Lift;
            var facing = Mathf.Round(spin / 360f) * 360f;
            await Paced(0.35f, t =>
            {
                f.At = Vector3.Lerp(at, f.Home, t);
                f.Spin = Mathf.Lerp(spin, facing, t);
                f.Lift = Mathf.Lerp(lift, 0f, t);
            });
            f.Spin = 0f;
        }

        // A 冰镇汽水 (or by its element a 辣条, alight, a 干电池, a 手持小风扇) thrown overarm at the noise body, in the
        // hand from the start of the throw (the player's left, the phone staying in the right): it arcs over, turning,
        // and bursts on it in foam and frost (or a ball of flame, bolts, a whirl of air), held a moment unless it
        // `missed`. Done as it bursts, for the hit.
        public async Awaitable Toss(int member, int foe, SystemPrompt.Battle.Element what, bool missed = false)
        {
            var m = party[member];
            var color = Colour(what);
            Move(Beside(member), 0.4f);
            var move = Begin(m);
            var target = FoePoint(foe);
            foes[foe].LastStrike = m.Home;
            Turn(m, YawTo(m, target), 0.15f);
            var motion = m.Person.DeepSeek ? "ds_throw" : "battle_throw";
            m.Person.Figure.Play(motion);
            var toss = effects.Toss(what, m.Person.Figure.LeftHand, Motions.Hit(motion), target, color, 0.5f);
            Front().Forget();
            await toss;

            async Awaitable Front()
            {
                await PacedWait(1f);
                if (this != null && m.Moves == move) Turn(m, 0f, 0.3f);
            }
            if (this == null) return;
            if (!missed) Freeze(StopToss);
            Burst(foe, what);
            Shake(0.08f, 0.25f, BlowDirection(foes[foe]));
            Punch(3f, 0.25f);
        }

        // What was thrown going off on the noise body: Toss's own, and the ones beside it a whole pack reaches.
        public void Burst(int foe, SystemPrompt.Battle.Element what)
        {
            var at = FoePoint(foe);
            var color = Colour(what);
            switch (what)
            {
                case SystemPrompt.Battle.Element.Fire: effects.Blaze(at, color); break;
                case SystemPrompt.Battle.Element.Elec: effects.Zap(at, color); break;
                case SystemPrompt.Battle.Element.Wind: effects.Gust(at, color); break;
                default: effects.Fizz(at, color); break;
            }
            foes[foe].Heat = 1f;
        }

        static Color Colour(SystemPrompt.Battle.Element what) => what switch
        {
            SystemPrompt.Battle.Element.Fire => Flame, SystemPrompt.Battle.Element.Elec => Volt,
            SystemPrompt.Battle.Element.Wind => Gale, SystemPrompt.Battle.Element.Ice => Frozen, _ => Lens,
        };

        // A skill that does no harm of itself (检索, 休眠, 降频): her palm out at the noise body and a thread of
        // `color` across to it, washing over it as it lands. Done then.
        public async Awaitable Spell(int member, int foe, Color color)
        {
            Move(Beside(member), 0.4f);
            await Cast(member, false, FoePoint(foe));
            if (this == null) return;
            var hand = CastPoint(member);
            effects.Flash(hand, color, 1f, 0.25f);
            Move(Watch(foe), 0.35f, Ease.InOutCubic);
            await effects.Thread(hand, FoePoint(foe), color, 0.32f);
            if (this == null) return;
            WashFoe(foe, color);
            foes[foe].Heat = 0.6f;
        }

        // An ailment or a boost taking hold (BattleRules): its colour washing over them, up or (`rising` false) down.
        public void WashFoe(int foe, Color color, bool rising = true, bool bolts = false) =>
            effects.Wash(foes[foe].Home, FoePoint(foe), color, rising, bolts);

        public void WashMember(int member, Color color, bool rising = true, bool bolts = false) =>
            effects.Wash(party[member].Root.position, Body(member), color, rising, bolts);

        // A noise body with 冻结 on it: greyed into the ice's blue until it wears off.
        public void Chill(int foe, bool on)
        {
            var f = foes[foe];
            if (f.Root != null && !f.Frozen) f.Look.Frost = on ? 0.75f : 0f;
        }

        const string DrinkProp = "energy_drink"; // battle_item 左手拿的那一件

        // 防御: braced where they stand, a shield of cells of light raised between them and the noise bodies and
        // held there until their next turn (Unguard), flaring where a blow lands on it. Not from the floor.
        public async Awaitable Guard(int member, bool lens = false)
        {
            var m = party[member];
            if (m.Fall > 0f || m.Knocked) return;
            Move(Aside(member), 0.35f);
            var lands = TakeGuard(m);
            await PacedWait(lands);
            if (this == null) return;
            var at = MemberPoint(member) + Vector3.forward * 0.75f;
            var color = lens ? Lens : Sea;
            m.Shield?.Release();
            m.Shield = effects.Barrier(at, Vector3.forward, color);
            effects.Flash(at, color, 1.2f, 0.25f);
            await PacedWait(Mathf.Max(0f, GuardSeen - lands));
        }

        // 摆出防御的姿势停住（already：一上来就架着），返回姿势到位的时刻。
        float TakeGuard(Member m, bool already = false)
        {
            Begin(m);
            return m.Person.Brace(already);
        }

        // Out of the guard (its pose let go) and the shield down. Knocked down or fainted since, the motion held is
        // the one they lie in, not the guard's, and stays: they get up with Rise, or not at all.
        public void Unguard(int member)
        {
            var m = party[member];
            if (m.Shield == null) return;
            if (!Lying(m)) m.Person.Figure.Stop();
            m.Shield.Release();
            m.Shield = null;
        }

        // 道具: the player drinks it (battle_item，左手那罐换成这件道具的模型); DeepSeek 吃掉 (ds_eat). Gone in a flash
        // as the ones it is for are lit green; done then. The player holds it up overhead, so their shot is raised to
        // keep it under the skill bar.
        public async Awaitable UseItem(int member, IList<int> targets, string item)
        {
            var m = party[member];
            var deepSeek = m.Person.DeepSeek;
            Move(Aside(member, FaceRound, !deepSeek), 0.35f);
            Begin(m);
            var motion = deepSeek ? "ds_eat" : "battle_item";
            if (!deepSeek)
            {
                var model = Catalog.Find(item) != null;
                if (!model) Debug.LogError($"道具 {item} 没有模型，手里拿的还是那罐能量饮料");
                m.Person.Figure.Swap(DrinkProp, model ? item : null);
            }
            m.Person.Figure.Play(motion);
            await PacedWait(Motions.Hit(motion));
            if (this == null) return;
            effects.Flash(deepSeek ? m.Person.Head.position : m.Person.Figure.LeftHand.position, Color.white, 0.6f, 0.25f);
            foreach (var i in targets)
            {
                effects.Ring(party[i].Root.position + Vector3.up * 0.05f, Vector3.up, Heal, 1.1f, 0.6f);
                effects.Sparks(Body(i), Heal, 18, 2.5f);
            }
        }

        // 深度思考: DeepSeek stops to think (ds_think), rings of cold light spreading at her feet; done as her eyes
        // open.
        public async Awaitable Think(int member)
        {
            var m = party[member];
            Move(Aside(member, FaceRound), 0.4f);
            Begin(m);
            m.Person.Figure.Play("ds_think");
            await PacedWait(0.35f);
            if (this == null) return;
            effects.Ring(m.Home + Vector3.up * 0.05f, Vector3.up, Frozen, 1.2f, 0.7f);
            effects.Thoughts(MemberPoint(member) + Vector3.up * 0.75f, Frozen, 1.4f);
            await PacedWait(Motions.Hit("ds_think") - 0.35f);
            if (this == null) return;
            effects.Ring(m.Home + Vector3.up * 0.05f, Vector3.up, Frozen, 0.9f, 0.6f);
        }

        // 深度思考's charge held under her feet (held) until her next skill spends it.
        public void Charged(int member, bool held)
        {
            var m = party[member];
            m.Aura?.Release();
            m.Aura = held ? effects.Aura(m.Root, Frozen) : null;
        }

        // The 集成's black and white (SeaCommon.cginc SeaInk): how far the frame is inked, eased toward `to` over
        // `seconds`. The party's and the noise bodies' renderers say what they are (Role), the field is whatever says
        // nothing. ApplySea clears the global every frame, so it is gone with the stage.
        static readonly int InkId = Shader.PropertyToID("_SeaInk"), RoleId = Shader.PropertyToID("_InkRole");
        float ink, inkTo, inkRate;
        MaterialPropertyBlock roleBlock;

        public void Ink(float to, float seconds)
        {
            inkTo = to;
            inkRate = seconds > 0f ? Mathf.Abs(to - ink) / seconds : 1000f;
            if (seconds <= 0f) ink = to;
        }

        void Role(Transform root, float role)
        {
            roleBlock ??= new MaterialPropertyBlock();
            foreach (var r in root.GetComponentsInChildren<Renderer>(true))
            {
                if (r is ParticleSystemRenderer || r is TrailRenderer) continue;
                r.GetPropertyBlock(roleBlock);
                roleBlock.SetFloat(RoleId, role);
                r.SetPropertyBlock(roleBlock);
            }
        }

        void Roles(bool on)
        {
            foreach (var m in party) Role(m.Root, on ? 1f : 0f);
            foreach (var f in foes) if (f.Root != null) Role(f.Root, on ? 0.5f : 0f);
        }

        // 集成 (PV U14): the frame goes black and white, the party paper-white on an ink field, and they dash across in
        // front of the noise bodies one after another, each from its own camera, trailing light and cutting each as
        // they pass (`pass` as each dash sets off, `hit` with the noise body each blow lands on, held a moment): the
        // player sprinting by, the phone's shutter going at each of them; DeepSeek leant into her run with the 饭勺. Then a cut to the field from over the party, back in their places, and DeepSeek's whale
        // of light swims up out of the seabed and over the noise bodies, colour coming back as it passes (`strike`).
        // Ends with everyone home and the camera on the overview.
        public async Awaitable AllOut(IList<int> members, System.Action pass, System.Action strike, System.Action<int> hit = null)
        {
            var line = float.MaxValue;
            foreach (var f in foes) if (!f.Gone) line = Mathf.Min(line, f.Home.z);
            line = (line == float.MaxValue ? 6.4f : line) - 1.1f;
            // Under the 2D layer's flash they are all off the field, so nobody stands between the camera and
            // the dashes; whoever has fainted stays where they lie, under the bottom of the view. Knocked down by a
            // blow, they are up for it all the same: the lying let go out there, before their dash.
            foreach (var i in members)
            {
                var m = party[i];
                Begin(m);
                m.At = m.Was = m.Root.localPosition = new Vector3(-12f, 0f, line);
                m.Person.Figure.Placed();
                if (!m.Knocked) continue;
                m.Knocked = false;
                m.Person.Figure.Stop();
            }
            Move(Dashes(0, line), 0.35f);
            await Anim.Wait(0.35f);
            if (this == null) return;
            // 减弱闪光: the change of the whole frame is slower and stops short of full black and white.
            Roles(true);
            Ink(BattleEffects.Calm ? 0.75f : 1f, BattleEffects.Calm ? 0.25f : 0.08f);
            for (var k = 0; k < 3 && members.Count > 0; k++)
            {
                var member = members[k % members.Count];
                var m = party[member];
                var dir = k % 2 == 0 ? 1f : -1f;
                Vector3 from = new Vector3(-9f * dir, 0f, line + k * 0.25f), to = new Vector3(9f * dir, 0f, line + k * 0.25f);
                if (k > 0) Cut(Dashes(k, line));
                m.At = m.Was = m.Root.localPosition = from;
                Halt(m);
                m.Glide = true; // carried: the dash's own motion does the legs
                var phone = !m.Person.DeepSeek;
                var color = phone ? Lens : Sea;
                // Each faces the way they run: the player lunging with battle_all, the phone's shutter going at each
                // noise body they pass; DeepSeek sweeping as she goes (ds_combo). 出手的那一帧对在这一趟中间。
                Face(m, 90f * dir);
                var motion = phone ? "battle_all" : "ds_combo";
                var hits = Motions.Act(motion).Hits;
                m.Person.Figure.Placed();
                m.Person.Figure.Play(motion);
                m.Person.Figure.Resume(Mathf.Max(0f, hits[phone ? 0 : 1] - 0.2f));
                var trail = effects.Streak(m.Root, color, 1.1f, 0.3f);
                var blade = phone ? null : effects.Streak(m.Person.Tip, Sea, 0.16f, 0.2f, "Spoon Dash");
                if (blade != null) blade.transform.localPosition = Vector3.zero;
                pass?.Invoke();
                var cut = new HashSet<int>();
                await Paced(0.42f, t =>
                {
                    m.At = Vector3.Lerp(from, to, t);
                    for (var i = 0; i < foes.Count; i++)
                    {
                        if (foes[i].Gone || cut.Contains(i) || (m.At.x - foes[i].Home.x) * dir < 0f) continue;
                        cut.Add(i);
                        var f = foes[i];
                        var at = FoePoint(i);
                        if (phone)
                        {
                            effects.Flash(m.Person.Lens.position, Color.white, 0.5f, 0.1f);
                            effects.Ring(at, (Camera.transform.position - at).normalized, Lens, 1.2f, 0.3f);
                        }
                        effects.Slash(at, color, 1.4f, Jitter(60f) + (dir > 0 ? 0f : 180f), 0.3f);
                        effects.Sparks(at, Color.white, 16, 9f);
                        f.Heat = 1f;
                        f.LastStrike = from;
                        f.Look.Rig.Kick(Local(f, new Vector3(dir, 0.6f, 0f).normalized), 0.15f, 25f, 0.2f, 0.05f, 30f * dir);
                        f.Look.Flash(0.6f);
                        Freeze(0.05f);
                        hit?.Invoke(i);
                    }
                }, Ease.Linear);
                if (this == null) return;
                // The last dash's light goes with the cut that follows it, the others' fade behind them.
                var last = k == 2 || members.Count == 0;
                if (trail != null) Destroy(trail.gameObject, last ? 0f : 0.35f);
                if (blade != null) Destroy(blade.gameObject, last ? 0f : 0.25f);
                m.Person.Figure.Stop();
                m.Glide = false;
            }

            // A cut, and they are back in their places under the bottom of the frame: whoever guarded is behind their
            // shield, braced again. The whale swims over an inked field, brighter for it, and colour floods back as it
            // passes over the noise bodies.
            foreach (var m in party)
            {
                m.At = m.Was = m.Root.localPosition = m.Home;
                Face(m, 0f);
                Halt(m);
                m.Person.Figure.Placed();
                if (m.Shield != null && !Lying(m)) TakeGuard(m, true);
            }
            Cut(Breach(line));
            await effects.Whale(new Vector3(-16f, -5f, line + 12f), new Vector3(0f, 9f, line + 1.5f), new Vector3(16f, -5f, line - 4f),
                10f, 1.6f, new Color(Sea.r * 1.4f, Sea.g * 1.4f, Sea.b * 1.4f, Sea.a), () =>
                {
                    var centre = Vector3.zero;
                    var n = 0;
                    for (var i = 0; i < foes.Count; i++)
                    {
                        if (foes[i].Gone) continue;
                        foes[i].LastStrike = new Vector3(foes[i].Home.x, -5f, foes[i].Home.z - 3f); // up out of the seabed and back
                        effects.Pillar(foes[i].Home, Sea, 0.9f, 6.5f, 1f);
                        effects.Sparks(FoePoint(i), Sea, 30, 10f, 0.12f);
                        effects.Flash(FoePoint(i), Color.white, 2f, 0.35f);
                        centre += foes[i].Home;
                        n++;
                    }
                    if (n > 0) effects.Ring(centre / n + Vector3.up * 0.05f, Vector3.up, Sea, 9f, 0.7f);
                    Shake(0.15f, 0.5f, Vector3.up);
                    Ink(0f, 0.35f);
                    strike?.Invoke();
                });
            if (this == null) return;
            Ink(0f, 0.2f);
            await Anim.Wait(0.3f);
            if (this == null) return;
            Roles(false);
            Move(Overview, 0.6f);
        }

        // The 集成's dashes, each from its own camera, all side on to the line they run along (`line`) and three
        // metres or more from it: low and square on, close enough that the dash crosses the whole frame, the noise
        // bodies lying beyond it a little under the middle; low from the other side, tipped over; high and three
        // quarters on.
        Shot Dashes(int k, float line)
        {
            switch (k)
            {
                case 1:
                    return new Shot(new Vector3(-0.8f, 0.45f, line - 3.6f), new Vector3(0f, 0.8f, line + 1f), -14f, 58f, 0.02f);
                case 2:
                    return new Shot(new Vector3(-3.2f, 2.6f, line - 3f), new Vector3(0.5f, 0.5f, line + 1.4f), 10f, 50f, 0.02f);
                default:
                    var eye = new Vector3(0.8f, 1f, line - 4.2f);
                    return new Shot(eye, Aim(eye, new Vector3(0f, 0.6f, line + 1.2f), 0.5f, 0.44f, 50f, 4f), 4f, 50f, 0.02f);
            }
        }

        // High behind the party and over their heads, they back home at the cut and out of the bottom of the
        // frame: the noise bodies lying low across the middle, over the cards, and the whale's arc over the field
        // above them.
        Shot Breach(float line)
        {
            var eye = new Vector3(-0.3f, 3.4f, -1.6f);
            return new Shot(eye, Aim(eye, new Vector3(0f, 0.4f, line + 1.1f), 0.5f, 0.28f, 56f, 0f), 0f, 56f, 0.02f);
        }

        // Jolted back by a hit, away from the noise body that came at them (straight back if none did), held a moment
        // as it lands, sparks off where it struck: battle_hit / ds_hit over it, the body carried a little way (not
        // walked, so the legs keep their stance) and back, turned aside from the blow. Behind a shield, only a
        // shudder and a little push, the guard's pose kept.
        public void Recoil(int member, bool knocked = false)
        {
            var m = party[member];
            Freeze(StopTaken);
            m.Wince = 0.7f;
            m.Shield?.Flare();
            Punch(3f, 0.3f);
            Shake(0.04f, 0.15f, Vector3.ProjectOnPlane(m.Home - FoeCentre, Vector3.up)); // away from the noise bodies
            effects.Sparks(Body(member), Harm, 18, 5f);
            effects.Flash(Body(member), Harm, 1.2f, 0.2f);
            if (m.Fall > 0f) return;
            var away = Vector3.back;
            if (m.Striker != null)
            {
                var from = m.At - m.Striker.localPosition;
                from.y = 0f;
                if (from.sqrMagnitude > 1e-4f) away = from.normalized;
            }
            // Turned toward the side away from the blow (+x is their right).
            var aside = Mathf.Clamp(away.x * 3f, -1f, 1f);
            if (knocked && !m.Knocked)
            {
                if (m.Person.DeepSeek) m.Person.Figure.Play("tail");
                Knock(m);
                return;
            }
            var guarded = m.Shield != null;
            var hit = ++m.Hits;
            if (m.Knocked) return;
            if (!guarded)
            {
                Begin(m);
                m.Person.Figure.Play(m.Person.DeepSeek ? "ds_hit" : "battle_hit");
                if (m.Person.DeepSeek) m.Person.Figure.Play("tail");
            }
            var turn = guarded ? 0f : 6f * aside;
            // Out sharply, a beat, and eased back; the turn back sooner. A later blow takes over.
            Paced(0.41f, t =>
            {
                if (m.Hits != hit) return;
                var s = t * 0.41f;
                var push = s < 0.06f ? Ease.OutCubic(s / 0.06f) : s < 0.09f ? 1f : 0.5f + 0.5f * Mathf.Cos(Mathf.PI * Mathf.Clamp01((s - 0.09f) / 0.32f));
                m.Jolt = away * ((guarded ? 0.04f : 0.08f) * push);
                m.YawJolt = turn * (s < 0.06f ? push : 1f - Mathf.SmoothStep(0f, 1f, (s - 0.06f) / 0.35f));
            }, Ease.Linear).Forget();
        }

        // Down at 0 HP, falling onto the seabed and lying there (battle_down 停在最后一帧); up again when healed.
        public void Faint(int member, bool down)
        {
            var m = party[member];
            var from = m.Fall;
            if (down)
            {
                Unguard(member);
                Charged(member, false);
                if (member == actor)
                {
                    turnLight?.Release();
                    turnLight = null;
                }
                // Already lying where a blow knocked them, they stay there.
                if (!m.Knocked) Fall(m);
                m.Knocked = false;
            }
            else Up(m);
            Paced(0.35f, t => m.Fall = Mathf.Lerp(from, down ? 1f : 0f, t)).Forget();
        }

        void Fall(Member m)
        {
            Begin(m);
            m.Person.Figure.Play(m.Person.DeepSeek ? "ds_down" : "battle_down");
            m.Person.Figure.Stay();
        }

        void Up(Member m)
        {
            Begin(m);
            m.Person.Figure.Play(m.Person.DeepSeek ? "ds_up" : "battle_up");
        }

        // Knocked off their feet by the blow and kept lying there until their turn (Rise).
        void Knock(Member m)
        {
            m.Knocked = true;
            m.Hits++; // an earlier blow's push gives way
            Fall(m);
            var jolt = m.Jolt;
            var turn = m.YawJolt;
            Paced(0.3f, t =>
            {
                m.Jolt = jolt * (1f - t);
                m.YawJolt = turn * (1f - t);
            }).Forget();
        }

        // Up off the seabed at the start of their turn, if a blow knocked them down (BattleScreen.PartyTurn). 返回多久才
        // 站起来，本来就站着的是 0。
        public float Rise(int member)
        {
            var m = party[member];
            if (!m.Knocked) return 0f;
            m.Knocked = false;
            if (m.Fall > 0f) return 0f;
            Up(m);
            return OnFeet;
        }

        // 打空了：主角往边上闪，`lands` 秒后打到的那一刻正好闪开。躺着的、顶着盾的不闪；DeepSeek 没有这个动作。
        async Awaitable Dodge(int member, float lands)
        {
            var m = party[member];
            if (m.Shield != null || m.Person.DeepSeek) return;
            await PacedWait(lands - Motions.Hit("battle_dodge"));
            if (this == null || Lying(m)) return;
            Begin(m);
            m.Person.Figure.Play("battle_dodge");
        }

        // ------------------------------------------------------------------ noise bodies

        // Thrown back off the blow and squashed, held there a moment (its own hit-stop), lit white, its cubes
        // knocked loose and its rows torn, its eyes squeezed shut; then wobbling back.
        public void Hit(int foe)
        {
            var f = foes[foe];
            f.Heat = 1f;
            Punch(4f, 0.3f);
            var look = f.Look;
            look.Rig.Kick(Local(f, BlowDirection(f)), 0.35f, 18f, 0.22f, 0.07f);
            look.Flash(1f);
            look.Tear(0.22f, 0.25f);
            look.Loosen(1f, 0.15f);
            look.SetMood(NoiseMood.Hurt, 0.45f);
        }

        // A blow on a weakness or a critical, lit in the colour of what struck it: thrown further and turned, held
        // longer (the field too, on top of the blow's own hold), flashing that colour and its cells taken into it.
        public void Impact(int foe, SystemPrompt.Battle.Element element, bool critical)
        {
            Freeze(hold + StopWeak);
            var color = element switch
            {
                SystemPrompt.Battle.Element.Ice => Frozen,
                SystemPrompt.Battle.Element.Fire => Flame,
                SystemPrompt.Battle.Element.Elec => Volt,
                SystemPrompt.Battle.Element.Wind => Gale,
                _ => critical ? Harm : Lens,
            };
            var f = foes[foe];
            effects.Impact(FoePoint(foe), color, critical);
            seaLens.Wave(FoePoint(foe));
            Punch(6f, 0.35f);
            Shake(0.1f, 0.25f, BlowDirection(f));
            f.Look.Rig.Kick(Local(f, BlowDirection(f)), 0.3f, 22f, 0.16f, 0.12f, Jitter(25f));
            // The colour itself, only a little paled, its brightest channel just over 1: the flash lays one flat colour
            // over the body and stays near full through the hit-stop, and the lens rolls every channel near 1 off to
            // white, so a paler or brighter one (ice above all, pale already) burns the body out to a white shape, the
            // look of a plain blow's flash (Hit).
            var lit = Color.Lerp(color, Color.white, 0.2f);
            f.Look.Flash(1f, lit * (1.1f / lit.maxColorComponent));
            f.Look.Loosen(0.8f, 0.2f);
            f.Look.Tinge(color, 0.6f);
        }

        // Knocked over onto its side and bouncing where it lands, dust ringing out; or (`down` false) getting up:
        // the spinner over it popping, a hop up off the seabed drawn up tall, a landing squash and a shake.
        public void Down(int foe, bool down)
        {
            var f = foes[foe];
            f.Look.Restore(); // lying without what it threw would read as a part knocked off
            if (down) Fall().Forget();
            else Rise().Forget();

            async Awaitable Fall()
            {
                var from = f.Down;
                await Paced(0.3f, t => f.Down = Mathf.Lerp(from, 1f, t), Ease.OutBack);
                if (f.Root == null || f.Dying || f.Gone) return;
                f.Look.Rig.Kick(Local(f, Vector3.up), 0.18f, 0f, 0.25f);
                effects.Ring(f.Home + Vector3.up * 0.05f, Vector3.up, f.Look.Tint * 0.8f, 1.4f, 0.4f);
            }

            async Awaitable Rise()
            {
                var look = f.Look;
                look.SetMood(NoiseMood.Angry, 1.15f);
                effects.Pixels(look.Crown, look.Tint, look.TintB, 12, 2.5f);
                look.Rig.Hold(0.2f);
                await PacedWait(0.12f);
                if (f.Root == null) return;
                var from = f.Down;
                look.Rig.Hold(-0.2f);
                await Paced(0.2f, t =>
                {
                    f.Down = Mathf.Lerp(from, 0f, Ease.InOutCubic(t));
                    f.Lift = 0.45f * Mathf.Sin(t * Mathf.PI);
                }, Ease.Linear);
                if (f.Root == null) return;
                f.Lift = 0f;
                look.Rig.Hold(0f);
                look.Rig.Kick(Vector3.down, 0.05f, 0f, 0.15f);
                look.Rig.Kick(Vector3.zero, 0f, 0f, 0f, 0f, 12f);
                await PacedWait(0.1f);
                if (f.Root != null) look.Rig.Kick(Vector3.zero, 0f, 0f, 0f, 0f, -12f);
            }
        }

        // Which way the last blow on it sent it, in the world: away from where it came from (the party, when that
        // isn't known), flat, but up as well when it came from under the seabed (the 集成's whale).
        Vector3 BlowDirection(Foe f)
        {
            var from = float.IsInfinity(f.LastStrike.x) ? PartyCentre : f.LastStrike;
            var d = f.Home - from;
            d.y = Mathf.Max(0f, d.y) * 0.5f;
            return d.sqrMagnitude > 0.0001f ? d.normalized : Vector3.forward;
        }

        // A direction in the world as the noise body's rig takes it, turned with it (it faces the party).
        static Vector3 Local(Foe f, Vector3 world) => f.Root.InverseTransformDirection(world);

        // The noise body under the cursor (-1 none): it looks up, wary, flinching back once as it is picked.
        public void Pick(int foe)
        {
            for (var i = 0; i < foes.Count; i++)
            {
                var f = foes[i];
                var picked = i == foe;
                if (picked && !f.Picked && !f.Gone) f.Look.Rig.Kick(Vector3.back, 0.05f, 4f, 0.06f);
                f.Picked = picked;
            }
        }

        // Any noise body still bursting (Vanish), or the battle's last blow not yet seen (Finish): the win waits for
        // them. The last blow's own burst plays on under the win's camera.
        public bool Dying
        {
            get
            {
                if (finishing) return true;
                foreach (var f in foes) if (f.Dying && !f.Last) return true;
                return false;
            }
        }

        // The battle's last blow (BattleScreen: one of the party's own that leaves no noise body standing, not the
        // 集成's): the field held a long moment on it, seen first where it was struck, then from low between the
        // party and the noise body, off the side away from the one who struck (`attacker`), pushing slowly in as it
        // is deleted (Vanish's `last`). Done once it has burst, its cubes still flying: the win's camera takes over.
        public async Awaitable Finish(int foe, int attacker, Rect? stamp = null)
        {
            finishing = true;
            Freeze(StopKill);
            Vanish(foe, stamp, true).Forget();
            await Anim.Wait(KillCut);
            if (this == null) return;
            var shot = KillShot(foe, attacker);
            Cut(shot);
            Move(Pushed(shot, 0.35f), 0.9f, Ease.OutCubic, true);
            await Anim.Wait(KillSeen);
            if (this != null) finishing = false;
        }

        // Low, between the party and the noise body and looking at it, a longish lens, four metres off it and out to
        // the side away from the one who struck it, so they are behind the camera or off its side and seen from behind
        // if at all; back toward the party until it stands clear of all of them by the usual 2.2 m.
        Shot KillShot(int foe, int attacker)
        {
            var f = foes[foe].Home;
            var back = PartyCentre - f;
            back.y = 0f;
            back.Normalize();
            var off = new Vector3(back.z, 0f, -back.x);
            var a = party[Mathf.Clamp(attacker, 0, party.Count - 1)].At - f;
            if (Vector3.Dot(a, off) > 0f) off = -off;
            var eye = f + (back * 4.2f + off * 1.4f) * foes[foe].Look.Bulk + Vector3.up * 0.7f;
            for (var k = 0; k < 8 && party.Exists(m => Vector3.Distance(m.At, eye) < 2.2f); k++) eye += back * 0.3f;
            var roll = 8f * Mathf.Sign(Vector3.Dot(off, Vector3.right) + 0.001f);
            // Wide enough, and down far enough on the seabed, to keep its cubes in view as they fly and land.
            return new Shot(eye, FoePoint(foe) + Vector3.down * 0.4f, roll, 44f, 0.01f);
        }

        // The shot `metres` nearer what it looks at, through a lens `fov` degrees high (its own unless given).
        static Shot Pushed(Shot s, float metres, float fov = 0f) =>
            new Shot(s.Position + (s.Look - s.Position).normalized * metres, s.Look, s.Roll, fov > 0f ? fov : s.Fov, s.Drift, s.Spin, s.Pivot);

        // Deleted: a last blow holding it, lit white, its eyes flickering out; torn, it bursts in its own pixels and
        // a flash of light as a window pops up over it 「已删除」 (「已辟谣」 for a 冷知识型; slid aside, off the stamp up
        // over the blow if it would open under it, `stamp` in the viewport); its cubes fly apart and tumble onto the seabed, going
        // dark, its loose parts flung off, and it is gone. The battle's `last` (Finish) bursts slower, a glint and a
        // thin column of its light standing up out of it.
        public async Awaitable Vanish(int foe, Rect? stamp = null, bool last = false)
        {
            var f = foes[foe];
            if (f.Dying || f.Gone) return;
            f.Dying = true;
            f.Last = last;
            f.Heat = 1f;
            var look = f.Look;
            var dir = BlowDirection(f);
            look.Restore(); // back for its debris to fling
            look.SetMood(NoiseMood.Dying, 0f);
            look.Rig.Kick(Local(f, dir), 0.25f, 20f, 0.3f, 0.08f);
            look.Flash(1f);
            await PacedWait(0.08f);
            if (f.Root == null) return; // the field went while it burst
            var at = FoePoint(foe);
            look.Tear(0.35f, 0.15f);
            effects.Crash(at, look.Tint, look.TintB);
            if (last)
            {
                effects.Star(at, look.Tint, 3f);
                effects.Pillar(f.Home, look.Tint, 0.25f, 5f, 0.6f);
            }
            effects.Notice(at, look.Own != null ? look.Own.Kind.Gone : look.Kind == "coldfact" ? "已辟谣" : "已删除", stamp);
            Shake(0.06f, 0.2f, dir);
            await PacedWait(0.12f);
            if (f.Root == null) return;
            look.BurstFrom(dir, 1f);
            look.Debris(transform, dir);
            await Paced(last ? 0.75f : 0.55f, t =>
            {
                if (f.Root == null) return;
                look.Burst = t;
                f.Burst = t;
            }, t => 1f - (1f - t) * (1f - t)); // fast out, slowing as they fall
            if (f.Root == null) return;
            f.Gone = true;
            f.Dying = false;
            f.Root.gameObject.SetActive(false);
            f.Shadow.gameObject.SetActive(false);
        }

        // 转发型 calls in another noise body (转发到十个群): ten of its own forked arrows shot off it, arcing over to the
        // free place on the line, where the new one comes together out of the pixels as they pour in, then shows
        // itself (Roar) in a column of light. Added after the others, so every index stays; the new one is in the
        // list as soon as this is called, whole once it is done.
        public async Awaitable Summon(string kind, int caller)
        {
            var home = FreePlace();
            var root = Parts.Node("Noise " + foes.Count, transform, home);
            root.rotation = Quaternion.Euler(0f, 180f, 0f);
            var f = new Foe { Root = root, Look = new NoiseLook(kind, root, foes.Count * 2.3f, true), Home = home, At = home, Heat = 1f };
            f.Shadow = SeaArt.Shadow(transform, f.Look.Shade).transform;
            f.Look.Unform(); // in the frame it is made, before anything of it is drawn
            foes.Add(f);
            var c = foes[caller];
            var look = c.Look;
            var tint = look.Tint;
            c.Heat = 1f;
            look.SetMood(NoiseMood.Angry, 1f);
            Unbrace(c, false);
            var braced = c.At;
            Paced(0.38f, t => c.At = Vector3.LerpUnclamped(braced, c.Home, t), Ease.OutBack).Forget();
            effects.Flash(FoePoint(caller), tint, 1.4f, 0.25f);
            f.Look.Assemble(0.4f); // as the first land
            await effects.Relay(k =>
            {
                if (k < 3) look.Rig.Kick(Vector3.down, 0.12f, 0f, 0.1f);
                return look.Kind == "repost" || look.Own != null ? look.Throw(k) : look.Face();
            }, home + Vector3.up * f.Look.Middle, 10, tint);
            look.Unwind();
            while (this != null && !f.Look.Whole) await Awaitable.NextFrameAsync();
            if (this == null) return;
            effects.Pillar(home, tint, 0.8f, 4f, 0.7f);
            effects.Pixels(home + Vector3.up * f.Look.Middle, tint, f.Look.Tint, 36, 4f);
            Shake(0.05f, 0.2f);
            Roar(f, false).Forget();
        }

        // Of the places a line of one to three noise bodies stands on, the one furthest from those still standing.
        Vector3 FreePlace()
        {
            var best = new Vector3(0f, 0f, 6.4f);
            var room = -1f;
            foreach (var x in new[] { -2.8f, 2.8f, 0f, -1.7f, 1.7f })
            {
                var at = new Vector3(x, 0f, 6.4f);
                var nearest = float.MaxValue;
                foreach (var f in foes)
                    if (!f.Gone) nearest = Mathf.Min(nearest, Vector3.Distance(f.Home, at));
                if (nearest <= room) continue;
                room = nearest;
                best = at;
            }
            return best;
        }

        // Where a member looks this frame (Figure.LookAt): nowhere while down. The glances 5 to 8 s apart, varied
        // without drawing on UnityEngine.Random, which the damage rolls draw on.
        void Watch(Member m, float dt)
        {
            var me = party.IndexOf(m);
            m.Threatened -= dt;
            m.Glance -= dt;
            if (m.Glance < -GlanceSeen) m.Glance = 5f + 3f * Mathf.Repeat(time * 0.618f + me * 0.37f, 1f);
            if (Lying(m))
            {
                m.Person.Figure.LookAt(null);
                return;
            }
            if (m.Threatened > 0f && m.Striker != null)
            {
                var high = NoiseLook.Height;
                foreach (var f in foes)
                    if (f.Root == m.Striker) high = f.Look.Middle;
                m.Person.Figure.LookAt(m.Striker.position + Vector3.up * high);
                return;
            }
            if (actor >= 0 && actor != me && m.Glance < 0f && party[actor].Fall <= 0f)
            {
                m.Person.Figure.LookAt(MemberPoint(actor) + Vector3.up * 0.4f);
                return;
            }
            int picked = -1, nearest = -1;
            var near = float.MaxValue;
            for (var i = 0; i < foes.Count; i++)
            {
                var f = foes[i];
                if (f.Gone || f.Dying) continue;
                if (f.Picked) picked = i;
                var d = (f.At - m.At).sqrMagnitude;
                if (d < near)
                {
                    near = d;
                    nearest = i;
                }
            }
            if (picked >= 0) m.Person.Figure.LookAt(FoePoint(picked));
            else m.Person.Figure.LookAt(nearest >= 0 ? FoePoint(nearest) : (Vector3?)null);
        }

        // Their turn come round (BattleScreen.PartyTurn; -1 when it is over): done watching what last came at them,
        // DeepSeek's tail flicked.
        public void Ready(int member, bool oneMore = false)
        {
            actor = member;
            turnLight?.Release();
            turnLight = null;
            if (member < 0) return;
            var m = party[member];
            m.Threatened = 0f;
            m.Striker = null; // a blow after this that nothing came at them for is taken from ahead
            if (m.Fall > 0f) return;
            var deepSeek = m.Person.DeepSeek;
            turnLight = effects.Turn(m.Root, deepSeek ? Frozen : Sea, deepSeek);
            if (deepSeek) m.Person.Figure.Play("tail");
        }

        // A noise body coming at a member (or all of them): they watch it (Update) and are pushed away from it by the
        // blow (Recoil).
        void Threaten(int foe, int member)
        {
            for (var i = 0; i < party.Count; i++)
            {
                if (member >= 0 && i != member) continue;
                var m = party[i];
                m.Striker = foes[foe].Root;
                m.Threatened = ThreatSeen;
            }
        }

        // Its attack coming (BattleScreen.EnemyTurn and Call start it as its skill's name comes up, not waited for: it
        // lives inside the name's time): it backs off from whoever it goes for (member -1: the whole party, or nobody
        // for a call), crouched and leant back, heating up and shaking, turning to them, what it throws drawn out
        // ready (NoiseLook.Windup); held there till the attack lets it go (Lunge, Forward, Summon), and back where it
        // stood if none comes.
        public void Brace(int foe, int member = -1)
        {
            var f = foes[foe];
            if (f.Gone || f.Dying || f.Down > 0.5f) return;
            Facing(member);
            var target = member >= 0 ? party[member].Home : PartyCentre;
            var away = f.Home - target;
            away.y = 0f;
            away.Normalize();
            // The one it goes for itself, all the way round to them: the others only glance (Facing).
            if (member >= 0) f.TurnWant = Mathf.Clamp(Yaw(f, target), -40f, 40f);
            var brace = ++f.Braces;
            f.Bracing = true;
            var look = f.Look;
            look.SetMood(NoiseMood.Angry, 1.6f);
            look.Windup(-away);
            look.Rig.Hold(0.14f, -12f);
            look.Rig.Tremble = 0.02f;
            Hold().Forget();

            async Awaitable Hold()
            {
                Vector3 from = f.At, back = f.Home + away * 0.35f;
                var start = paced;
                while (f.Braces == brace)
                {
                    var t = Mathf.Clamp01((paced - start) / 0.3f);
                    f.At = Vector3.Lerp(from, back, Ease.OutCubic(t));
                    f.Heat = Mathf.Max(f.Heat, t);
                    if (paced - start > 1.6f)
                    {
                        Unbrace(f);
                        await Paced(0.3f, u => f.At = Vector3.Lerp(back, f.Home, u));
                        return;
                    }
                    await Awaitable.NextFrameAsync();
                    if (this == null || f.Root == null) return;
                }
            }
        }

        // The brace let go, by its attack or by none coming: upright and still, its pose given back unless the attack
        // still has to throw what it drew out (it unwinds once it has). The attack moves it back home itself.
        void Unbrace(Foe f, bool unwind = true)
        {
            f.Braces++;
            f.Bracing = false;
            f.Look.Rig.Tremble = 0f;
            f.Look.Rig.Hold(0f);
            if (unwind) f.Look.Unwind();
        }

        // What it wound up for was for itself (a boost, a heal, loading its next): drawn up tall as it takes hold, lit in
        // its colour, and back where it stands.
        public void Gather(int foe, Color color)
        {
            var f = foes[foe];
            if (f.Gone || f.Dying) return;
            Unbrace(f);
            var from = f.At;
            Paced(0.35f, t => f.At = Vector3.Lerp(from, f.Home, t), Ease.OutCubic).Forget();
            f.Heat = 1f;
            f.Look.Rig.Kick(Vector3.up, 0.12f, 0f, -0.28f);
            f.Look.Flash(0.7f, color);
            WashFoe(foe, color);
        }

        // The noise bodies standing watch `member` (whoever's turn it is, whoever one goes for): each turned toward them
        // a little, never more than 20°; -1 straight at the party.
        public void Facing(int member)
        {
            foreach (var f in foes)
            {
                if (f.Gone || f.Dying || f.Down > 0.5f) continue;
                f.TurnWant = member >= 0 ? Mathf.Clamp(Yaw(f, party[member].Home), -20f, 20f) : 0f;
            }
        }

        // Degrees a noise body turns from facing straight at the party's line to face `at`.
        static float Yaw(Foe f, Vector3 at)
        {
            var d = at - f.Home;
            return Mathf.DeltaAngle(0f, Mathf.Atan2(-d.x, -d.z) * Mathf.Rad2Deg);
        }

        // Comes at the party (or the member it picked) from where it braced: a dash drawn out long at them, its
        // front squashed in on the contact, and back where it stands, overshooting a little, its pose given back.
        // Done at the contact. `missed` (here and in the attacks below): known before it comes, so they dodge it (Dodge).
        public async Awaitable Lunge(int foe, int member = -1, bool missed = false)
        {
            var f = foes[foe];
            Threaten(foe, member);
            if (missed) Dodge(member, RamLands).Forget();
            f.Heat = 1f;
            var look = f.Look;
            look.SetMood(NoiseMood.Angry, 0.9f);
            var target = member >= 0 ? party[member].Home : PartyCentre;
            var to = target - f.Home;
            to.y = 0f;
            var reach = f.Home + to.normalized * Mathf.Max(0f, to.magnitude - 1.6f - look.Girth);
            var from = f.At;
            Unbrace(f, false);
            look.Rig.Hold(0f, 0f, 0.35f);
            await Paced(RamLands, t => f.At = Vector3.Lerp(from, reach, t), t => t * t);
            if (f.Root == null) return;
            look.Rig.Hold(0f);
            look.Rig.Kick(Vector3.forward, 0.1f, 10f, 0f, 0.05f, 0f, -0.3f);
            Back().Forget();

            async Awaitable Back()
            {
                await Paced(0.38f, t => f.At = Vector3.LerpUnclamped(reach, f.Home, t), Ease.OutBack);
                look.Unwind();
            }
        }

        // 标题党型's 震惊！: it comes at the member and flings its pop-ups at them one after another as it goes, the
        // last out of its mouth (another kind, from its face); done as the last hits.
        public async Awaitable Bait(int foe, int member, bool missed = false)
        {
            var look = foes[foe].Look;
            Lunge(foe, member).Forget();
            await PacedWait(0.06f);
            if (this == null) return;
            if (missed) Dodge(member, BattleEffects.PopupFlies).Forget();
            await effects.Popups(look.Kind == "clickbait" || look.Own != null ? look.Throw : _ => look.Face(), Body(member), 4, look.Tint, look.Own != null ? look.TintB : Palette.Hex("#FFD23F"));
        }

        // 冷知识型's 你知道吗？: it comes at the member and deals the cards off its stack at them; done as the last hits.
        public async Awaitable Lecture(int foe, int member, bool missed = false)
        {
            var look = foes[foe].Look;
            Lunge(foe, member).Forget();
            await PacedWait(0.06f);
            if (this == null) return;
            if (missed) Dodge(member, look.Own != null ? BattleEffects.PopupFlies : BattleEffects.CardFlies).Forget();
            if (look.Own != null) await effects.Popups(look.Throw, Body(member), 3, look.Tint, look.TintB); // the cards are the 冷知识型's own
            else await effects.Cards(look.Kind == "coldfact" ? look.Throw : _ => look.Face(), Body(member), 3, look.Tint, Palette.Hex("#BFE9FF"));
        }

        // 转发型's 转发保平安: three of its arrows shot off it one after another, each sending it down a little as it
        // goes, that split and come down on the whole party, the camera back to take in the field and the height
        // over it; it settles back where it stands as it shoots. Done when all have landed.
        public async Awaitable Forward(int foe, IList<int> members, IList<int> missed)
        {
            var f = foes[foe];
            foreach (var i in members) Threaten(foe, i);
            f.Heat = 1f;
            var look = f.Look;
            look.SetMood(NoiseMood.Angry, 1.4f);
            Move(Skyward, 0.35f);
            await Anim.Wait(0.2f);
            if (this == null) return;
            var targets = new List<Vector3>();
            foreach (var i in members) targets.Add(Body(i));
            foreach (var i in missed) Dodge(i, look.Own != null ? BattleEffects.PopupFlies : BattleEffects.ArrowRises + BattleEffects.ArrowFalls).Forget();
            Unbrace(f, false);
            var from = f.At;
            Paced(0.38f, t => f.At = Vector3.LerpUnclamped(from, f.Home, t), Ease.OutBack).Forget();
            if (look.Own != null)
            {
                // The arrows are the 转发型's; this one throws what it has, at each of them at once.
                look.Rig.Kick(Vector3.down, 0.25f, 0f, 0.2f);
                var flights = new List<Awaitable>();
                for (var i = 0; i < targets.Count; i++)
                {
                    var first = i * 2;
                    flights.Add(effects.Popups(k => look.Throw(first + k), targets[i], 2, look.Tint, look.TintB));
                }
                foreach (var flight in flights) await flight;
            }
            else await effects.Forward(FoePoint(foe) + Vector3.up * 0.4f, k =>
            {
                look.Rig.Kick(Vector3.down, 0.25f, 0f, 0.2f);
                return look.Kind == "repost" ? look.Throw(k) : look.Face();
            }, targets, look.Tint);
            look.Unwind();
            if (this == null) return;
            // Down behind them as they land, to see them take it: behind the one, or the whole line.
            if (members.Count == 1) Move(Threat(foe, members[0]), 0.25f);
            else if (members.Count > 1) Move(Struck, 0.25f);
            Shake(0.1f, 0.3f, Vector3.down);
        }

        public readonly struct Shot
        {
            public readonly Vector3 Position, Look, Pivot; // Pivot: what it turns round (Spin), by default Look
            public readonly float Roll, Fov, Drift, Spin; // degrees, degrees, metres, degrees a second

            public Shot(Vector3 position, Vector3 look, float roll = 0f, float fov = 46f, float drift = 0f, float spin = 0f, Vector3? pivot = null)
            {
                Position = position;
                Look = look;
                Pivot = pivot ?? look;
                Roll = roll;
                Fov = fov;
                Drift = drift;
                Spin = spin;
            }
        }

        sealed class Member
        {
            public Transform Root;
            public SeaPerson Person;
            public Vector3 Home, At;
            public float Yaw, Speed, Fall;
            public float High;         // 站着时头离地多高，开场量一次
            // Over where they stand and face: pushed by a blow and back (not walked, so the legs don't step) and turned
            // by it; gliding, carried without stepping; where At was last frame, the speed the legs are blended by.
            public Vector3 Jolt, Was;
            public float YawJolt;
            public bool Glide;
            public int Moves, Turns;   // 第几个动作、第几次转身：中途被下一个顶掉时认这个
            public float[] Beats;      // 这次截图的每一张对着动作的第几秒，拍了几张
            public int Taken;
            public Transform Striker;  // the last noise body to come at them
            public float Threatened;   // seconds left of watching it
            public float Glance;       // seconds to the next glance at whoever's turn it is, below 0 while glancing
            public bool Knocked;       // lying where a blow knocked them, till their turn (Rise)
            public float Laid;         // how far the shadow has gone from under the feet to under the lying body
            public bool Landed;        // the fall has reached the seabed (its dust has gone up)
            public float Wince;  // seconds left of the face pulled at a hit
            public int Hits;     // taken so far, so a later blow's push takes over
            public Transform Shadow; // on the seabed, apart so it stays flat when they fall
            public BattleEffects.Held Shield, Aura; // 防御's shield, 深度思考's charge
        }

        sealed class Foe
        {
            public Transform Root;
            public NoiseLook Look;
            public Vector3 Home, At;
            public float Heat, Down;
            public float Spin, Lift; // carried round in 深海潜流's whirlpool
            public bool Gone, Frozen;
            public bool Dying, Picked; // bursting (Vanish); under the cursor (Pick)
            public bool Last;          // the battle's last, bursting on under the win (Finish)
            public float Burst;        // how far it has burst, 0 to 1
            public bool Bracing;       // wound up for its attack (Brace), till the attack lets it go
            public int Braces;         // how many braces and lettings go there have been, so a brace's hold knows it is over
            public float Turn, TurnWant; // degrees it is turned off facing the party, toward who it watches (Facing)
            public Vector3 LastStrike = Vector3.positiveInfinity; // where the last blow on it came from, in the world
            public Transform Shadow;
        }
    }
}
