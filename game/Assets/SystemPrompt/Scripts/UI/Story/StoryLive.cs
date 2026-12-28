using System;
using SystemPrompt.World;
using UnityEngine;
using UnityEngine.UIElements;

namespace SystemPrompt.UI
{
    // The scenes that play in the open world's own places (SceneDef.Place): the painted background and the portraits step
    // aside and the 3D shows through, with the cast and the camera run by OpenWorld (StoryStage.cs). The wipe to such a
    // scene stays down while the script puts everyone in their places, and the first thing worth seeing lifts it.
    public sealed partial class StoryScreen
    {
        OpenWorld set;     // where the scene plays; null is a painted background
        bool curtain;      // the wipe is down and the cast still taking its places

        public bool Live => set != null;

        async Awaitable EnterPlace(SceneDef def)
        {
            var e = epoch;
            HideAllLines();
            if (!curtain) await game.Transitions.Cover(WipeTo(def), Places.Find(def.Place)?.Kind == PlaceKind.Sea ? Places.Find(def.Place).Name : def.Label);
            curtain = true;
            OpenWorld world = null;
            if (e == epoch)
            {
                // Whatever went wrong is in the log; the story goes on over the painting rather than hang under the wipe.
                try { world = await game.StageScene(def); }
                catch (Exception x) { Debug.LogException(x); }
            }
            if (e != epoch)
            {
                await Raise();
                return;
            }
            Stage.Clear();
            if (world != null)
            {
                ClearCg();
                SetLive(world);
                game.StoryMusic(null);
            }
            else ShowScene(def);
            RefreshHud();
            if (world == null) await Raise();
        }

        // Into the latent space it dives and out of it it surfaces; from one scene to the next in the same sea it only goes dark.
        Wipe WipeTo(SceneDef def)
        {
            var from = set?.Place;
            var to = Places.Find(def.Place);
            if (to != null && to.Kind == PlaceKind.Sea) return from == to ? Wipe.Fade : Wipe.Dive;
            return from != null && from.Kind == PlaceKind.Sea ? Wipe.Surface : Wipe.Location;
        }

        // Back from the maze or a battle under a wipe that is still down (GameRoot.RunDungeon, RunBattle): what comes next in
        // the script lifts it, as after a <<scene>>.
        public void Hold() => curtain = true;

        void SetLive(OpenWorld world)
        {
            set = world;
            Ui.Show(bgHost, world == null);
            Root.style.backgroundColor = world != null ? new StyleColor(Color.clear) : new StyleColor(StyleKeyword.Null);
            if (world != null)
            {
                bgBack.image = bgFront.image = null;
                ambientBack.Set(Ambient.None);
                ambientFront.Set(Ambient.None);
            }
            game.Restage();
        }

        // Lifts the wipe once the cast stands ready. Every command with something to show calls it first.
        public async Awaitable Raise()
        {
            if (!curtain) return;
            var e = epoch;
            while (e == epoch && set != null && !set.Gone && !set.Posed) await Awaitable.NextFrameAsync();
            curtain = false;
            await game.Transitions.Reveal();
        }

        // <<beat 秒>>: nobody says anything, the picture has the screen for a while. A click moves on.
        public async Awaitable Beat(float seconds)
        {
            await Raise();
            if (SkipWanted) return;
            HideAllLines();
            await WaitBeat(0.3f, seconds);
        }

        // <<crumble 秒>>: the room goes piece by piece and leaves the hero falling.
        public async Awaitable Crumble(float seconds)
        {
            await Raise();
            HideAllLines();
            if (set != null) await set.Crumble(SkipWanted ? 0f : seconds);
        }

        // The mouth of whoever is speaking: the portrait's, or the figure's (which opened with the line, OpenWorld.Line).
        void Talk(string speaker, float seconds)
        {
            if (set == null) Stage.Talk(speaker, seconds);
            else if (seconds <= 0f) set.Quiet();
        }

        // The speech box's spike follows the speaker's head on screen, as the camera and the figure move.
        float? spike;

        void AimSpike(LineInfo line)
        {
            if (set == null || !(line.Kind == LineKind.Speech || line.Kind == LineKind.Shadow || line.Kind == LineKind.Player)) return;
            float? x = null;
            if (Cg == null && set.Mouthpiece is Vector3 head && WorldUi.Project(ui, set.Camera, head, out var at) && at.x > 0f && at.x < ui.layout.width) x = at.x - BoxLeft;
            if (x == spike || x is float to && spike is float was && Mathf.Abs(to - was) < 3f) return;
            spike = x;
            boxShape.Outline(BoxOutline(x));
        }
    }
}
