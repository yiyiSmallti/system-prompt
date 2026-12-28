using System.Collections.Generic;
using UnityEngine;

namespace SystemPrompt.World
{
    // 下雨谁撑伞：淋得着的都撑，走到檐下、雨停了收起来。撑着是什么样子看 FigureHands.Shelter。
    sealed class Umbrellas
    {
        // 各人自己的那把。没写的小孩是黄的，老街和神社有人打油纸伞，别人随手拿一把。
        static readonly Dictionary<string, string> Own = new Dictionary<string, string>
        {
            ["player_female"] = "umbrella_clear", ["player_male"] = "umbrella_clear",      // 透明的，不挡着玩家看路
            ["chatgpt"] = "umbrella_clear", ["claude"] = "umbrella_rose", ["deepseek"] = "umbrella_navy",
            ["astro"] = "umbrella_stars", ["miko"] = "umbrella_paper", ["mask_seller"] = "umbrella_paper", ["fortune"] = "umbrella_paper",
            ["lost_child"] = "umbrella_kid", ["cap_kid"] = "umbrella_kid",
        };

        readonly Town town;
        float since;                                             // 雨下了多久

        public Umbrellas(Town town) => this.town = town;

        public void Step(float dt)
        {
            since = town.Raining ? since + dt : 0f;
            foreach (var p in town.People) Mind(p, dt);
            Mind(town.Hero, dt);
            if (town.Friend != null) Mind(town.Friend, dt);
        }

        // 画面盖着的时候：该撑的都已经撑着了。
        public void Settle()
        {
            if (town.Raining) since = 9f;
            foreach (var p in town.People) Now(p);
            Now(town.Hero);
            if (town.Friend != null) Now(town.Friend);
        }

        void Now(Person p)
        {
            p.Soak = 0f;
            p.Slow = true;
            Mind(p, 0f);
        }

        // 要去别的场所了：玩家和同伴跟着走，伞收起来。
        public void Fold()
        {
            if (town.Hero.Figure != null) town.Hero.Figure.Umbrella = null;
            if (town.Friend?.Figure != null) town.Friend.Figure.Umbrella = null;
        }

        void Mind(Person p, float dt)
        {
            var figure = p.Figure;
            if (figure == null || !town.Raining && figure.Umbrella == null)
            {
                p.Soak = 0f;
                return;
            }
            if ((p.Soak -= dt) > 0f) return;
            var wet = town.Raining && town.Ground.Open(p.At);
            if (wet == (figure.Umbrella != null))
            {
                p.Slow = false;
                p.Soak = town.Roll(0.4f, 0.8f);
                return;
            }
            // 刚下起来时先后不一；走进檐下的多走两步再收，路过一小截檐子的就不收了。没人看着的说换就换。
            if (!p.Slow && p.Unseen <= 0.3f)
            {
                p.Slow = true;
                p.Soak = wet ? town.Roll(0.1f, since < 2f ? 5f : 0.5f) : town.Roll(0.8f, 2.2f);
                return;
            }
            p.Slow = false;
            figure.Umbrella = wet ? p.Umbrella ??= Pick(p) : null;
            if (!wet && p.Posing == "umbrella") figure.Pose(p.Posing = null);
        }

        string Pick(Person p)
        {
            var look = p.Look != "" ? Wardrobe.Look(p.Look) : (p.Figure as Figure)?.Look ?? "";
            if (Own.TryGetValue(Outfits.Who(look), out var own)) return own;
            if (p.Who == "child") return "umbrella_kid";
            var old = Places.DistrictAt(p.At)?.Key is "oldtown" or "shrine";
            if (old && p.Who != "student" && town.Luck(0.35f)) return "umbrella_paper";
            var luck = town.Roll(0f, 1f);
            return luck < 0.42f ? "umbrella_clear" : luck < 0.72f || People.Find(look)?.gender == "male" ? "umbrella_navy" : "umbrella_rose";
        }
    }
}
