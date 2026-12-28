using System;
using System.Collections.Generic;
using System.Linq;
using SystemPrompt.Battle;
using UnityEngine;
using UnityEngine.UIElements;
using Random = UnityEngine.Random;

namespace SystemPrompt.UI
{
    // What the open world's battles have over the prologue's (BattleDef.Open; design/stats.md, skills.md, items.md): the
    // skills levels teach, ailments and boosts, the whole bag, 断开连接, and the moves of the noise bodies
    // World/Encounters.cs makes. The prologue's story battles never come in here.
    public sealed partial class BattleScreen
    {
        const int ListRows = 6; // of a long list of skills or items, how many show at once
        const int BossSummons = 6;

        public BattleResult Result { get; private set; } // how the last battle ended, for whoever started it
        bool away;      // 断开连接 went through
        SkillDef echo;  // the last move of the last to fall of a kind that echoes: the others do it over again (水军型)
        int listTop;    // the first row showing of the list that is open
        bool dreaming;  // the plates tell the player whatever 幻觉 makes of them

        static readonly Color Raised = new Color(0.55f, 1f, 0.55f), Lowered = new Color(1f, 0.38f, 0.5f), Lens = new Color(0.5f, 1f, 0.62f), Gone = new Color(0.62f, 0.42f, 1f);

        static Color ColourOf(Ailment a) => a switch
        {
            Ailment.Burn => new Color(1f, 0.52f, 0.2f), Ailment.Freeze => new Color(0.55f, 0.9f, 1f), Ailment.Overload => new Color(1f, 0.88f, 0.3f),
            Ailment.Mirage => new Color(0.78f, 0.5f, 1f), Ailment.Throttle => new Color(1f, 0.68f, 0.45f), _ => new Color(0.52f, 0.66f, 1f),
        };

        List<Combatant> Standing() => enemies.Where(v => !v.Unit.Dead).Select(v => v.Unit).ToList();
        int FoeIndex(Combatant c) => enemies.FindIndex(v => v.Unit == c);
        bool PlayerDown => party[0].Unit.Dead;

        void Mark(Combatant c)
        {
            ViewOf(c)?.Refresh();
            CardOf(c)?.Refresh();
        }

        // Light of `color` over whoever something takes hold of, going up them or sinking.
        void Wash(Combatant c, Color color, bool rising = true, bool bolts = false)
        {
            if (c.IsEnemy) stage?.WashFoe(FoeIndex(c), color, rising, bolts);
            else stage?.WashMember(party.IndexOf(CardOf(c)), color, rising, bolts);
        }

        // ------------------------------------------------------------------ setting out

        void Equip(Combatant unit, PartyMember m)
        {
            unit.Learnt = Skills.Learnt(m.id, m.level);
            if (Preemptive) unit.Edge = unit.Gear.Preemptive;
            if (unit.Gear.Firewall) unit.Raise(Boost.Defence, 1, 4); // their own first turn's end counts as one
        }

        // HP and SP go back as they stand: whoever dropped out comes to with 1.
        void KeepParty()
        {
            foreach (var card in party)
            {
                var m = game.State.Member(card.Unit.Id);
                m.hp = Mathf.Max(1, card.Unit.Hp);
                m.sp = card.Unit.Sp;
            }
        }

        // ------------------------------------------------------------------ choosing

        // What is under 技能: all their level has taught them, or in the prologue its two.
        List<SkillDef> SkillsOf(Combatant unit) =>
            def.Open ? unit.Learnt.Where(s => s.Kind != SkillKind.Passive).ToList() : Skills.MagicOf(unit.Id).ToList();

        static int HpPrice(Combatant unit, SkillDef s) => Mathf.CeilToInt(unit.MaxHp * s.HpCost);
        static bool Affords(Combatant unit, SkillDef s) => s.SpCost <= unit.Sp && HpPrice(unit, s) < unit.Hp;
        static string PriceTag(Combatant unit, SkillDef s) => s.HpCost > 0f ? $"HP {HpPrice(unit, s)}" : $"SP {s.SpCost}";
        static string ReachTag(SkillDef s) => (s.Kind == SkillKind.Support ? "辅助" : Battles.ElementLabel(s.Element)) + (s.AllTargets ? "·全体" : "·单体");

        // Whom an item would do anything for now.
        List<Combatant> Takers(ItemDef item)
        {
            if (item.Attacks) return Standing();
            bool Wants(Combatant c) => item.Revive > 0f ? c.Dead
                : !c.Dead && (item.HealHp > 0 && c.Hp < c.MaxHp || item.HealSp > 0 && c.Sp < c.MaxSp || c.Ailment != Ailment.None && (item.CuresAll || item.Cures == c.Ailment));
            return party.Select(p => p.Unit).Where(Wants).ToList();
        }

        // What is in the bag for a battle, in the table's order, each with whether it would do anything now.
        List<(ItemDef Item, int Count, bool Useful)> BagInBattle() =>
            World.Items.Table.Values.Where(i => i.InBattle && game.State.ItemCount(i.Id) > 0).Select(i => (i, game.State.ItemCount(i.Id), Takers(i).Count > 0)).ToList();

        static Label MoreLabel(VisualElement box)
        {
            var label = Ui.Text("", null, box, FontKind.MonoBold);
            label.style.alignSelf = Align.FlexEnd;
            label.style.fontSize = 20f;
            label.style.color = Palette.Gray;
            label.style.marginTop = 4f;
            Ui.Show(label, false);
            return label;
        }

        // A list longer than its panel has room for shows ListRows of it, moving along with the one picked, and says how
        // many there are above and below.
        void ScrollTo(MenuList menu, Label more, int index)
        {
            if (index >= 0 && index < listTop) listTop = index;
            else if (index >= listTop + ListRows) listTop = index - ListRows + 1;
            listTop = Mathf.Clamp(listTop, 0, Mathf.Max(0, menu.Count - ListRows));
            for (var i = 0; i < menu.Count; i++) Ui.Show(menu[i], i >= listTop && i < listTop + ListRows);
            var below = menu.Count - listTop - ListRows;
            more.text = (listTop > 0 ? $"▲ {listTop}" : "") + (listTop > 0 && below > 0 ? "　" : "") + (below > 0 ? $"▼ {below}" : "");
            Ui.Show(more, more.text.Length > 0);
        }

        // The wheel turns a long list: it picks the next one outside the window, so the window follows by a row.
        bool Wheel(MenuList menu)
        {
            if (GameInput.ScrollY == 0f || menu.Count <= ListRows) return false;
            var to = GameInput.ScrollY < 0f ? listTop + ListRows : listTop - 1;
            if (to >= 0 && to < menu.Count) menu.Select(to);
            return true;
        }

        // Under the commands: the odds of 断开连接 while it is picked, or why 技能 is out.
        void Advise(int index)
        {
            if (def == null || !def.Open || actor < 0 || index < 0 || index >= commandIds.Count) return;
            tip.text = commandIds[index] == "flee" ? $"成功率 {EscapeChance:0}%" : party[actor].Unit.Ailment == Ailment.Throttle ? "限流中，技能用不了" : "";
            Ui.Show(tip, tip.text.Length > 0);
        }

        // design/stats.md 行动顺序与逃跑, in percent.
        float EscapeChance
        {
            get
            {
                if (def.Boss) return 0f;
                if (Preemptive) return 100f;
                var ours = party.Where(p => !p.Unit.Dead).Average(p => p.Unit.Agi);
                var theirs = enemies.Where(v => !v.Unit.Dead).Average(v => v.Unit.Agi);
                return Mathf.Clamp(50f + 2f * (ours - theirs), 10f, 95f);
            }
        }

        // ------------------------------------------------------------------ the party's turns

        // Their turn goes by without them: what holds them, named, and nothing else.
        async Awaitable PassBy(Combatant c)
        {
            var colour = ColourOf(c.Ailment);
            var bolts = c.Ailment == Ailment.Overload;
            if (c.IsEnemy)
            {
                Quiet(true);
                stage?.Move(stage.Watch(FoeIndex(c)), 0.4f);
                Wash(c, colour, false, bolts);
                await EnemyBar(ViewOf(c), Ailments.Label(c.Ailment));
                await Anim.Wait(0.5f);
                return;
            }
            Quiet(true);
            stage?.Move(stage.Beside(party.IndexOf(CardOf(c))), 0.4f);
            Wash(c, colour, false, bolts);
            game.Audio.Sfx(c.Ailment == Ailment.Standby ? "snore" : "glitch", 0.5f);
            SkillBar(c, $"{Ailments.Label(c.Ailment)}：动不了").Forget();
            await Anim.Wait(0.95f);
        }

        // 幻觉 (design/stats.md 行动和目标随机): what they do this turn is not theirs to say, now and then to no one there.
        async Awaitable<BattleAction?> Wander(Combatant unit)
        {
            var s = session;
            Popup(unit, "幻觉", ColourOf(Ailment.Mirage), null, 52f);
            Wash(unit, ColourOf(Ailment.Mirage));
            game.Audio.Sfx("glitch", 0.6f);
            await Anim.Wait(0.6f);
            if (s.Over) return null;
            var foes = Standing();
            BattleAction At(string command, SkillDef skill) =>
                new BattleAction { Command = command, Skill = skill, Target = skill.AllTargets ? null : foes[Random.Range(0, foes.Count)] };
            var roll = Random.value;
            if (roll < 0.2f) return new BattleAction { Command = "daze" };
            if (roll < 0.3f) return new BattleAction { Command = "guard" };
            var can = SkillsOf(unit).Where(sk => Affords(unit, sk)).ToList();
            if (roll < 0.6f && can.Count > 0) return At("skill", can[Random.Range(0, can.Count)]);
            return At("attack", Skills.NormalAttack(unit.Id));
        }

        // What the player sees of the noise bodies while 幻觉 has them: a weakness each, any but the right one.
        void Dream()
        {
            dreaming = party[0].Unit.Ailment == Ailment.Mirage;
            var labels = new[] { Element.Fire, Element.Ice, Element.Elec, Element.Wind, Element.Physical }.Select(Battles.ElementLabel).ToArray();
            foreach (var v in enemies)
                v.Dream(dreaming ? labels.Where(l => l != v.Unit.TrueWeakness).ElementAt(Random.Range(0, labels.Length - 1)) : null);
        }

        // A turn of theirs over (design/stats.md): what burns them takes its share, though never the last of it; what they
        // wear or know gives a little back; everything that runs out by turns has one less.
        async Awaitable Upkeep(Combatant c)
        {
            var seen = false;
            if (c.Ailment == Ailment.Burn)
            {
                // A boss's whole share would be worth several of the party's blows.
                var share = Ailments.BurnShare * (c.Def is { Boss: true } ? 0.25f : 1f);
                var loss = Mathf.Min(c.Hp - 1, Mathf.Max(1, Mathf.RoundToInt(c.MaxHp * share)));
                if (loss > 0)
                {
                    c.Hp -= loss;
                    seen = true;
                    game.Audio.Sfx("whoosh", 0.4f);
                    Popup(c, loss.ToString(), ColourOf(Ailment.Burn), "灼烧");
                    Wash(c, ColourOf(Ailment.Burn));
                    ViewOf(c)?.Peek(0.9f);
                }
            }
            if (c.Gear != null)
            {
                var hp = Mathf.Min(c.MaxHp - c.Hp, Mathf.RoundToInt(c.MaxHp * c.Gear.Regen));
                var sp = Mathf.Min(c.MaxSp - c.Sp, c.Gear.RegenSp + (c.Knows("power_saving") ? Skills.SavedSp : 0));
                c.Hp += hp;
                c.Sp += sp;
                if (hp > 0) Popup(c, $"+{hp}", Palette.Green, null, 52f);
                if (sp > 0) Popup(c, $"+{sp}", Palette.Sea, "SP", 52f);
            }
            NoteHp();
            var over = c.Tick();
            if (over == Ailment.Freeze && c.IsEnemy) stage?.Chill(FoeIndex(c), false);
            if (over == Ailment.Mirage && !c.IsEnemy) Dream();
            Mark(c);
            if (seen) await Anim.Wait(0.5f);
        }

        // 连拍, 长曝光, 全景 (the player, from where they stand) and 尾击 (DeepSeek, run in): paid in HP, each blow rolled by
        // itself. True when one of them knocked down a noise body that was standing.
        async Awaitable<bool> Strike(Combatant unit, SkillDef skill, Combatant target)
        {
            var s = session;
            var card = CardOf(unit);
            var member = party.IndexOf(card);
            unit.Hp -= HpPrice(unit, skill);
            NoteHp();
            card?.Refresh();
            await CutIn(unit, skill.Name);
            if (s.Over) return false;
            card?.Face.Play(FaceAct.Attack);
            if (unit.Id != GameState.PlayerId)
            {
                var foe = FoeIndex(target);
                var hit = DamageCalc.Compute(unit, target, skill, def);
                if (stage != null) await stage.Dash(member, foe, () => game.Audio.Sfx("whoosh", 0.8f), true);
                if (s.Over) return false;
                stage?.Slash(foe, hit.Missed);
                await ApplyHit(target, hit, false, true);
                return hit.KnockedDown;
            }

            // One noise body more than once, or each of them in turn.
            var shots = skill.AllTargets ? Standing() : Enumerable.Repeat(target, Random.Range(1, skill.MaxHits + 1)).ToList();
            var slow = skill.Steady < 0f;
            stage?.Shoot(member, FoeIndex(shots[0]), shots.Count);
            var down = false;
            for (var i = 0; i < shots.Count; i++)
            {
                await Anim.Wait(i > 0 ? stage?.Between(member) ?? 0.2f : slow ? 0.85f : 0.42f);
                if (s.Over) return false;
                var at = shots[i];
                if (at.Dead) break;
                var foe = FoeIndex(at);
                var hit = DamageCalc.Compute(unit, at, skill, def);
                game.Audio.Sfx("shutter");
                var photo = i == shots.Count - 1 ? stage?.Photo(member, foe, 640, 360) : null;
                stage?.Capture(member, foe, hit.Missed);
                Fx.Flash(fx, Color.white, slow ? 0.45f : 0.14f);
                Fx.Shake(Root, 12f, 0.2f);
                if (photo != null) Thumbnail(photo).Forget();
                ApplyHit(at, hit, false, true).Forget();
                down |= hit.KnockedDown;
            }
            await Aftermath(0.7f);
            return down;
        }

        // 检索, 休眠, 降频: nothing hurt, only how things stand changed.
        async Awaitable Support(Combatant unit, SkillDef skill, Combatant target)
        {
            var s = session;
            var card = CardOf(unit);
            unit.Sp -= skill.SpCost;
            NoteHp();
            card?.Refresh();
            await CutIn(unit, skill.Name);
            if (s.Over) return;
            var view = ViewOf(target);
            var foe = enemies.IndexOf(view);
            if (stage != null) await stage.Spell(party.IndexOf(card), foe, skill.Reveals ? Lens : skill.Lowers != null ? Gone : ColourOf(skill.Inflicts));
            if (s.Over) return;
            view.Peek(1.6f);
            if (skill.Reveals)
            {
                game.Audio.Sfx("confirm");
                foreach (Element e in Enum.GetValues(typeof(Element))) target.Known.Add(e);
                Popup(target, $"弱点：{target.TrueWeakness}", Palette.Green, null, 48f);
                if (target.WeaknessLabel != target.TrueWeakness) view.Shatter().Forget();
                else view.Refresh();
            }
            if (skill.Inflicts != Ailment.None)
            {
                if (DamageCalc.TakesHold(unit, target, skill)) await Afflict(target, skill.Inflicts);
                else Popup(target, "MISS", Palette.Gray, null);
            }
            if (skill.Lowers is Boost what) Shift(target, what, -1, unit.Knows("long_context") ? 5 : 3);
            await Anim.Wait(0.8f);
        }

        // An ailment taking hold (or taking the place of the one before): its name and its colour over them, its mark on
        // their plate or card.
        async Awaitable Afflict(Combatant c, Ailment a)
        {
            c.Suffer(a);
            if (c.IsEnemy) stage?.Chill(FoeIndex(c), a == Ailment.Freeze);
            game.Audio.Sfx(a switch { Ailment.Freeze => "crack", Ailment.Burn => "whoosh", Ailment.Standby => "snore", _ => "glitch" }, 0.6f);
            Popup(c, Ailments.Label(a), ColourOf(a), null, 56f);
            Wash(c, ColourOf(a), a != Ailment.Standby, a == Ailment.Overload);
            ViewOf(c)?.Peek(1.1f);
            Mark(c);
            if (a == Ailment.Mirage && !c.IsEnemy) Dream();
            await Anim.Wait(0.35f);
        }

        // 待机: hit, they are awake.
        void Wake(Combatant c)
        {
            if (c.Ailment != Ailment.Standby) return;
            c.Ailment = Ailment.None;
            c.AilmentLeft = 0;
            Mark(c);
        }

        // One of the three (攻击, 防御, 响应) raised or lowered on someone, or the two cancelling out.
        void Shift(Combatant c, Boost what, int way, int turns = 3)
        {
            c.Raise(what, way, turns);
            var now = c.BoostOf(what);
            Popup(c, Boosts.Label(what) + (now == 0 ? "复原" : now > 0 ? "上升" : "下降"), way > 0 ? Raised : Lowered, null, 48f);
            Wash(c, way > 0 ? Raised : Lowered, way > 0);
            game.Audio.Sfx(way > 0 ? "rise" : "glitch", 0.5f);
            ViewOf(c)?.Peek(1.1f);
            Mark(c);
        }

        // ------------------------------------------------------------------ items

        // Something eaten, drunk, stuck on or plugged in, for one of them or (All) all of them.
        async Awaitable Give(Combatant unit, ItemDef item, Combatant target)
        {
            var s = session;
            var to = target != null ? new List<Combatant> { target } : Takers(item);
            var posed = stage?.UseItem(party.IndexOf(CardOf(unit)), to.Select(c => party.IndexOf(CardOf(c))).ToList(), item.Id);
            SkillBar(unit, item.Name).Forget();
            if (posed != null) await posed;
            else await Anim.Wait(0.75f);
            if (s.Over) return;
            game.Audio.Sfx("levelup", 0.6f);
            foreach (var c in to)
            {
                if (item.Revive > 0f)
                {
                    c.Hp = Mathf.Max(1, Mathf.RoundToInt(c.MaxHp * item.Revive));
                    c.Down = false;
                    stage?.Faint(party.IndexOf(CardOf(c)), false);
                    Popup(c, $"+{c.Hp}", Palette.Green, "重新连接");
                }
                int hp = Mathf.Min(c.MaxHp - c.Hp, item.HpFor(c.Id)), sp = Mathf.Min(c.MaxSp - c.Sp, item.HealSp);
                c.Hp += hp;
                c.Sp += sp;
                if (hp > 0) Popup(c, $"+{hp}", Palette.Green, null);
                if (sp > 0) Popup(c, $"+{sp}", Palette.Sea, "SP");
                if (c.Ailment != Ailment.None && (item.CuresAll || item.Cures == c.Ailment))
                {
                    Popup(c, $"{Ailments.Label(c.Ailment)}解除", Palette.Green, null, 56f);
                    c.Ailment = Ailment.None;
                    c.AilmentLeft = 0;
                    Dream();
                }
                Mark(c);
            }
            NoteHp();
            await Anim.Wait(0.6f);
        }

        // A whole pack thrown (一大包辣条): at the one in the middle, going off on every one of them. True when it knocked
        // any of them down.
        async Awaitable<bool> Scatter(Combatant unit, ItemDef item)
        {
            var s = session;
            var card = CardOf(unit);
            SkillBar(unit, item.Name).Forget();
            card?.Face.Play(FaceAct.Attack);
            var to = Standing();
            var middle = to[(to.Count - 1) / 2];
            var skill = Skills.OfItem(item);
            var hits = to.Select(t => (Target: t, Hit: DamageCalc.Compute(unit, t, skill, def))).ToList();
            if (stage != null) await stage.Toss(party.IndexOf(card), FoeIndex(middle), item.Element);
            if (s.Over) return false;
            foreach (var t in to)
                if (t != middle) stage?.Burst(FoeIndex(t), item.Element);
            game.Audio.Sfx(SoundOf(item.Element), 0.8f);
            game.Audio.Sfx("crack");
            var stamped = hits.Any(h => h.Hit.Affinity == Affinity.Weak && !h.Hit.Missed);
            if (stamped) WeakStamp(hits.Where(h => !h.Hit.Missed).Select(h => h.Target), 0.16f);
            foreach (var (t, hit) in hits)
            {
                ApplyHit(t, hit, stamped, true).Forget();
                await Anim.Wait(0.12f);
            }
            await Aftermath(0.7f);
            return hits.Any(h => h.Hit.KnockedDown);
        }

        static string SoundOf(Element e) => e switch { Element.Fire => "whoosh", Element.Wind => "whoosh", Element.Elec => "glitch", _ => "water" };

        // ------------------------------------------------------------------ 断开连接

        async Awaitable Flee(Combatant unit)
        {
            var s = session;
            stage?.Move(stage.Overview, 0.5f);
            SkillBar(unit, "断开连接").Forget();
            game.Audio.Sfx("glitch", 0.7f);
            await Anim.Wait(0.6f);
            if (s.Over) return;
            if (Random.value * 100f < EscapeChance)
            {
                away = true;
                return;
            }
            game.Audio.Sfx("slam", 0.7f);
            var stamp = Fx.Stamp(fx, "断不开……", Palette.Red, 110f, -6f, new Vector2(960, 300));
            await Anim.Wait(0.8f);
            await Fx.Dismiss(stamp);
        }

        // Out of it, with what they have left and nothing won.
        async Awaitable Escape()
        {
            Result = BattleResult.Fled;
            record.Outcome = "断开";
            Quiet(true, true);
            game.Audio.Sfx("whoosh");
            Fx.Stamp(fx, "断开连接", Palette.Green, 130f, -6f, new Vector2(960, 420));
            KeepParty();
            await Anim.Wait(1f);
        }

        // ------------------------------------------------------------------ the noise bodies' turns

        // One noise body's turn. `again`: the last move of one of its kind that fell since their last turn, done over
        // before its own if it is a kind that does that. Running in as help it only gets the one act.
        async Awaitable TheirTurn(Session s, EnemyView view, SkillDef again, bool rushing)
        {
            var e = view.Unit;
            bool Going() => !s.Over && !e.Dead && !PlayerDown;
            if (again != null && e.Def.Echoes && !e.Down && !Ailments.Stops(e.Ailment))
            {
                Popup(e, "复读", Palette.Paper, null, 52f);
                await Perform(view, again);
            }
            for (var acts = rushing ? 1 : e.Def.Acts; acts > 0 && Going(); acts--)
            {
                if (Ailments.Stops(e.Ailment) && !e.Down)
                {
                    await PassBy(e);
                    break;
                }
                await EnemyTurn(view);
            }
            if (Going()) await Upkeep(e);
        }

        // Its next move of those it has (Battles.MoveOf).
        async Awaitable Decide(EnemyView view)
        {
            var e = view.Unit;
            var room = Standing().Count < 3 && summons < (def.Boss ? BossSummons : MaxSummons);
            e.LastMove = Battles.MoveOf(e, room);
            await Perform(view, e.LastMove);
        }

        async Awaitable Perform(EnemyView view, SkillDef skill)
        {
            var s = session;
            var e = view.Unit;
            var foe = enemies.IndexOf(view);
            record.FoeActs++;
            Quiet(true);
            if (skill.Calls)
            {
                await Call(view, skill.Name);
                return;
            }
            if (!skill.Hurts)
            {
                stage?.Move(stage.Watch(foe), 0.4f);
                stage?.Brace(foe);
                await EnemyBar(view, skill.Name);
                if (s.Over) return;
                await Ready(view, skill);
                return;
            }
            var alive = party.Where(p => !p.Unit.Dead).ToList();
            if (alive.Count == 0) return;
            var victims = skill.AllTargets ? alive : new List<PartyCard> { alive[Random.Range(0, alive.Count)] };
            var one = victims.Count == 1 ? party.IndexOf(victims[0]) : -1;
            var times = Random.Range(1, skill.MaxHits + 1);
            for (var i = 0; i < times; i++)
            {
                if (one >= 0) stage?.Move(stage.Threat(foe, one), 0.35f);
                else stage?.Move(stage.Watch(foe), 0.4f);
                stage?.Brace(foe, one);
                if (i == 0) await EnemyBar(view, skill.Name);
                else await Anim.Wait(0.2f);
                if (s.Over) return;
                var up = victims.FindAll(v => !v.Unit.Dead);
                var hits = up.ConvertAll(card => DamageCalc.Compute(e, card.Unit, skill, def)); // before it comes, as EnemyTurn
                await StrikeFx(view, skill, up, hits);
                for (var k = 0; k < up.Count; k++)
                {
                    var target = up[k].Unit;
                    await ApplyHit(target, hits[k]);
                    if (s.Over) return;
                    if (!hits[k].Missed && !target.Dead && skill.Lowers is Boost what && target.BoostOf(what) >= 0) Shift(target, what, -1);
                }
                await Anim.Wait(0.25f);
                if (s.Over || PlayerDown || victims.All(v => v.Unit.Dead)) break;
            }
            if (skill.Kind != SkillKind.Magic || !e.Charged) return;
            e.Charged = false; // what it was loading is out
            view.Refresh();
        }

        // A move of its own on itself: loading the next (缓冲型; knocked down, it loses it), a boost, a mending.
        async Awaitable Ready(EnemyView view, SkillDef skill)
        {
            var e = view.Unit;
            var foe = enemies.IndexOf(view);
            view.Peek(1.4f);
            if (skill.Kind == SkillKind.Charge)
            {
                e.Charged = true;
                game.Audio.Sfx("heartbeat", 0.8f);
                stage?.Gather(foe, ColourOf(Ailment.Standby));
                Popup(e, "缓冲中", Palette.Paper, null, 56f);
                view.Refresh();
            }
            if (skill.Raises is Boost what)
            {
                stage?.Gather(foe, Raised);
                Shift(e, what, 1, 4); // this turn's end counts as one
            }
            if (skill.Mends > 0f)
            {
                var hp = Mathf.Min(e.MaxHp - e.Hp, Mathf.RoundToInt(e.MaxHp * skill.Mends));
                e.Hp += hp;
                game.Audio.Sfx("levelup", 0.5f);
                stage?.Gather(foe, Raised);
                Popup(e, $"+{hp}", Palette.Green, null);
                view.Refresh();
            }
            await Anim.Wait(0.8f);
        }
    }
}
