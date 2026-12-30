using System;
using System.Collections.Generic;
using UnityEngine;

namespace SystemPrompt.World
{
    // 主角和三位伙伴在哪儿穿哪一身。每一身是单独一个模型，名字是平时的模型名加后缀（Resources/World/People/<名字>/）：
    // 潜空间里 _battle（主角和 DeepSeek），主角在家 _lounge，周末 _casual，其余时候是校服：春秋的没有后缀，
    // 夏季的 _summer。五月是换季过渡期，学生陆续换，三位伙伴一日就换；六到九月都穿夏季的。主角平时跟着日子走，也可以在家里的衣柜前指定出门穿哪身。
    // 序章的缓存海例外：主角是
    // 从床上掉下来的，还穿着在家那身；DeepSeek 觉醒以后才换战斗服。
    // 跟着玩家的人只在换地方的时候换，不会走在街上忽然变一身。
    public static class Outfits
    {
        const string Battle = "_battle", Lounge = "_lounge", Casual = "_casual", Summer = "_summer";
        public const string Uniform = "spring", Light = "summer";      // WorldSave.wear 里指定的那身；空是看日子穿
        const string Home = "player_home", Friend = "DeepSeek", Called = "maze_friend";
        static readonly string[] friends = { "chatgpt", "claude", "deepseek" };
        static readonly Dictionary<string, bool> made = new Dictionary<string, bool>();
        static OpenWorld where;
        static bool busy, again;

        // 正在换，或者还没轮到换。
        public static bool Busy => busy;

        // 在这个地方该穿的那一身。主角的模型按性别，伙伴是角色 id 的小写。
        public static string Of(OpenWorld world, string id, PlaceDef place)
        {
            var me = id == GameState.PlayerId;
            var look = me ? "player_" + world.Game.State.playerGender : id.ToLowerInvariant();
            if (place.Kind == PlaceKind.Sea) return me ? With(look, Lounge) : id == Friend && world.Game.State.FormOf(Friend) != null ? With(look, Battle) : look;
            if (place.Kind == PlaceKind.Maze) return With(look, Battle);
            if (me && place.Id == Home) return With(look, Lounge);
            return me ? Outside(world) : Street(look, world);
        }

        // 主角出门穿哪身：衣柜前指定过的，不然看日子。
        public static string Outside(OpenWorld world)
        {
            var look = "player_" + world.Game.State.playerGender;
            return world.Save.wear switch { Uniform => look, Light => With(look, Summer), _ => Street(look, world) };
        }

        static string Street(string look, IWorld world) => Weekend(world) ? With(look, Casual) : Thin(world) > 0f ? With(look, Summer) : look;

        // 学生里几成换了夏季校服：五月一日三成，往后一天多一成，六到九月全换。
        public static float Thin(IWorld world)
        {
            var day = Day(world);
            return day.Month == 5 ? Mathf.Min(0.2f + 0.1f * day.Day, 0.9f) : day.Month is > 5 and < 10 ? 1f : 0f;
        }

        // 学生的夏季校服；没有另做的（别的职业，本来就穿短袖的）返回原来那身。
        internal static string Cool(string look) => !look.EndsWith(Summer, StringComparison.Ordinal) && Has(look + Summer) ? look + Summer : look;

        // 照自己的日程待在外面的 NPC：三位伙伴和主角一样看日子穿；有夏季校服的学生到了五月陆续换，谁先换每次都一样；别人只有一身。
        public static string Out(NpcDef who, IWorld world)
        {
            if (Array.IndexOf(friends, who.Look) >= 0) return Street(who.Look, world);
            var thin = Thin(world);
            if (thin <= 0f) return who.Look;
            var turn = 0;
            foreach (var c in who.Id) turn = (turn * 31 + c) % 997;
            return turn / 997f < thin ? Cool(who.Look) : who.Look;
        }

        // 天亮以前还算前一天：周五的深夜穿校服，周日的深夜穿便服。
        static bool Weekend(IWorld world) => Day(world).DayOfWeek is DayOfWeek.Saturday or DayOfWeek.Sunday;

        static DateTime Day(IWorld world)
        {
            var state = world.Game.State;
            var day = new DateTime(GameData.Year, state.month, state.day);
            return world.Clock.Minutes < WorldClock.Wake ? day.AddDays(-1) : day;
        }

        internal static string With(string look, string suffix)
        {
            var name = look + suffix;
            var asked = made.ContainsKey(name);
            if (Has(name)) return name;
            if (!asked) Debug.LogError($"没有 Resources/World/People/{name}/ 这身衣服，还穿校服");
            return look;
        }

        static bool Has(string name)
        {
            if (!made.TryGetValue(name, out var there)) made[name] = there = Resources.Load<TextAsset>($"World/People/{name}/{name}") != null;
            return there;
        }

        // 穿着这一身的是谁：去掉后缀，剩平时的模型名。
        internal static string Who(string look)
        {
            foreach (var suffix in new[] { Battle, Lounge, Casual, Summer })
                if (look.EndsWith(suffix, StringComparison.Ordinal)) return look.Substring(0, look.Length - suffix.Length);
            return look;
        }

        // 换了地方以后调：该换衣服就黑一下屏换好。读模型要一会儿，中间又换了地方的话，换完再按最后去的地方看一遍。
        public static async Awaitable Change(OpenWorld world)
        {
            (where, again) = (world, true);
            if (busy) return;
            busy = true;
            try
            {
                while (again)
                {
                    again = false;
                    await Dress(where);
                }
            }
            finally { busy = false; }
        }

        static async Awaitable Dress(OpenWorld world)
        {
            if (world.Gone) return;
            // DeepSeek 在潜空间里一直跟着；外面没跟着走的话，出来就散。
            var save = world.Save;
            var inside = world.Place.Kind == PlaceKind.Maze;
            if (!inside && save.Count(Called) > 0)
            {
                save.SetCount(Called, 0);
                if (save.companion == Friend) await world.Follow("");
            }
            var call = inside && save.companion == "" && world.Game.State.party.Contains(Friend);
            var mine = Of(world, GameState.PlayerId, world.Place);
            if (world.Hero.Look == mine && !call && Dressed(world)) return;

            await world.Fade(1f, 0f);            // 换好以前画面黑着
            try
            {
                if (world.Hero.Look != mine) await world.Wear(mine);
                if (call && !world.Gone)
                {
                    save.SetCount(Called, 1);
                    await world.Follow(Friend);
                }
                if (world.Gone || Dressed(world)) return;
                var with = world.Companion;
                var look = Of(world, with.Id, world.Place);
                await Figure.Preload(look);
                if (!world.Gone && world.Companion == with)
                {
                    var was = with.Figure;
                    with.Wear(new Figure(look, world.transform));
                    world.Recast(was, with.Figure);
                }
            }
            finally
            {
                if (!world.Gone) world.Fade(0f, 0.35f).Forget();
            }
        }

        static bool Dressed(OpenWorld world) => world.Companion == null || world.Companion.Look == Of(world, world.Companion.Id, world.Place);
    }
}
