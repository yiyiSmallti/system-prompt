using System.Collections.Generic;
using SystemPrompt.Battle;
using SystemPrompt.World;
using UnityEngine;
using UnityEngine.UIElements;

namespace SystemPrompt.UI
{
    // 换上一件装备以后数值怎么变：左边现在的，右边换上以后的，涨了绿、降了红。商店试看和背包装备页共用。
    public static class GearSheet
    {
        public static string NameOf(GameState s, string member) => member == GameState.PlayerId ? s.playerName : member;

        public static Color ColorOf(string member) => member == GameState.PlayerId ? Palette.Hex("#2E8F5C") : GameData.Character(member)?.Color ?? Palette.Gray;

        public static void Face(GameState s, string member, float size, string classes, VisualElement parent)
        {
            if (member == GameState.PlayerId)
            {
                Ui.FaceCrop(GameData.PlayerPortrait(s.playerGender), size, size, classes, parent, GameData.PlayerFaceZoom, GameData.PlayerFaceY(s.playerGender));
                return;
            }
            var def = GameData.Character(member);
            if (def != null && def.HasPortrait) Ui.FaceCrop(def.PortraitKey(def.DefaultFace), size, size, classes, parent);
        }

        // 十一行数，slot 换成 gear（空着是脱下来）。gear 传 null 就只列现在的，不比。
        public static void Fill(VisualElement parent, PartyMember m, GearSlot slot, string gear, bool two = false)
        {
            parent.Clear();
            var now = CombatStats.Of(m);
            var worn = Equipment.Of(m);
            var (next, load) = gear == null ? (now, worn) : Equipment.Preview(m, slot, gear);
            var rows = new List<(string Name, int From, int To, string Unit)>
            {
                ("最大 HP", now.MaxHp, next.MaxHp, ""), ("最大 SP", now.MaxSp, next.MaxSp, ""),
                ("攻击", worn.Attack, load.Attack, ""), ("命中", worn.Accuracy, load.Accuracy, "%"),
                ("防御", worn.Defence, load.Defence, ""), ("回避", worn.Evade, load.Evade, ""),
                ("体能", now.Strength, next.Strength, ""), ("算力", now.Magic, next.Magic, ""),
                ("稳定", now.Endurance, next.Endurance, ""), ("响应", now.Agility, next.Agility, ""), ("温度", now.Luck, next.Luck, ""),
            };
            foreach (var (name, from, to, unit) in rows)
            {
                var up = to - from;
                if (two && up == 0 && gear != null && (name == "体能" || name == "算力" || name == "稳定" || name == "响应" || name == "温度")) continue;
                var row = Ui.El("sp-stat" + (up > 0 ? " is-up" : up < 0 ? " is-down" : ""), parent);
                Ui.Text(name, "sp-stat__name", row, FontKind.Bold);
                Ui.Text($"{from}{unit}", "sp-stat__from", row, FontKind.MonoBold);
                var mark = new GlyphIcon(up < 0 ? Glyph.Down : Glyph.Up, "sp-stat__mark", row, up > 0 ? Palette.Hex("#1F9D5B") : Palette.Red);
                mark.style.visibility = up == 0 ? Visibility.Hidden : Visibility.Visible;
                var after = Ui.Text(up == 0 ? "" : $"{to}{unit}", "sp-stat__to", row, FontKind.MonoBold);
                after.style.visibility = up == 0 ? Visibility.Hidden : Visibility.Visible;
            }
        }
    }
}
