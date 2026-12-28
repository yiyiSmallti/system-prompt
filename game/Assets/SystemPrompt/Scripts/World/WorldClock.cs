using System;
using UnityEngine;

namespace SystemPrompt.World
{
    // 镜原市的钟。走动时现实 1 秒是这里 1 分钟；对话、菜单、战斗、换场所时停着（OpenWorld 每帧决定走不走）。
    // 一天从早上六点算起：过了零点还是当天的深夜，到六点才翻到第二天，睡过去和熬过去翻页在同一处。
    // 日期和时段写回 GameState（手机、标题、存档都读那里），几点几分由 OpenWorld 存进 WorldSave。
    public sealed class WorldClock : IClock
    {
        public const int DayLength = 24 * 60, Wake = 6 * 60, Maintenance = 3 * 60, MaintenanceMinutes = 5;
        const float MinutesPerSecond = 1f;

        // 每个时段从几点开始，到下一个为止；六点以前还是前一天的深夜。
        static readonly (int From, string Slot)[] Slots =
        {
            (Wake, "morning"), (8 * 60 + 30, "class"), (12 * 60, "lunchtime"), (15 * 60, "after_school"), (18 * 60 + 30, "evening"), (23 * 60, "late_night"),
        };

        // 评测前夜：主线从这里继续，自由行动里每天醒来都是这一天。
        const int LastMonth = 5, LastDay = 5;

        readonly GameState state;
        float part;          // 这一分钟走了多少

        // 睡觉时的画面和场所里的收尾归 OpenWorld 管：拉黑，在黑里做给它的事，再亮回来。
        public Func<Action, Awaitable> Sleeping;

        public int Minutes { get; private set; }
        public string Slot { get; private set; }
        public bool Running { get; set; } = true;
        // 带小数的分钟，给太阳和指针用，一秒跳一下看得出来。
        public float Exact => Minutes + part;

        public event Action<string> SlotChanged;
        public event Action DayChanged;
        // 走到凌晨三点整（跳过去的不算）：维护时刻。
        public event Action MaintenanceBegan;

        public WorldClock(GameState state, int minutes)
        {
            this.state = state;
            Minutes = Wrap(minutes);
            Slot = SlotAt(Minutes);
            state.slot = Slot;
        }

        // 白天 0，深夜 1；四月的镜原六点前后天亮，傍晚六点多天黑。
        public float Night => NightAt(Exact);

        public static float NightAt(float minutes)
        {
            var dawn = Mathf.SmoothStep(1f, 0f, Mathf.InverseLerp(5 * 60, 6 * 60 + 20, minutes));
            var dusk = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(17 * 60 + 45, 19 * 60 + 20, minutes));
            return Mathf.Max(minutes < 12 * 60 ? dawn : 0f, dusk);
        }

        public static string SlotAt(int minutes)
        {
            var slot = Slots[Slots.Length - 1].Slot;
            foreach (var s in Slots)
                if (minutes >= s.From) slot = s.Slot;
            return slot;
        }

        // 时段从几点开始（"等到放学后"这类跳转用）；不认识的返回 -1。
        public static int StartOf(string slot) => Array.Find(Slots, s => s.Slot == slot) is var found && found.Slot != null ? found.From : -1;

        public static string Label(int minutes) => $"{minutes / 60:00}:{minutes % 60:00}";

        // 维护的五分钟：全城的灯都灭着。
        public bool InMaintenance => Minutes >= Maintenance && Minutes < Maintenance + MaintenanceMinutes;

        // 主线停住的那一天：日程里写「主线从这里继续」。
        public bool Held => state.month == LastMonth && state.day == LastDay;

        public DayOfWeek Weekday => new DateTime(GameData.Year, state.month, state.day).DayOfWeek;
        public bool Weekend => Weekday == DayOfWeek.Saturday || Weekday == DayOfWeek.Sunday;

        // 从现在到下一次那个钟点还有几分钟；就是现在的话是整整一天。
        public int Until(int minutes)
        {
            var left = Wrap(minutes - Minutes);
            return left == 0 ? DayLength : left;
        }

        // 剧情换场：直接拨到这个钟点，日期归剧情自己写，中间的事都不算发生过。
        public void Set(int minutes)
        {
            part = 0f;
            Minutes = Wrap(minutes);
            Slot = SlotAt(Minutes);
            state.slot = Slot;
        }

        // OpenWorld 每帧调：dt 是现实秒数。
        public void Step(float dt)
        {
            if (!Running) return;
            part += dt * MinutesPerSecond;
            var whole = (int)part;
            if (whole == 0) return;
            part -= whole;
            Pass(whole, true);
        }

        public void Advance(int minutes)
        {
            if (minutes <= 0) return;
            part = 0f;
            Pass(minutes, false);
        }

        // 一段一段地走，每次停在下一件事的整点上，听的人看到的钟点就是事情发生的钟点。
        void Pass(int minutes, bool lived)
        {
            while (minutes > 0)
            {
                var step = Mathf.Min(minutes, Until(Maintenance));
                foreach (var s in Slots) step = Mathf.Min(step, Until(s.From));
                Minutes = Wrap(Minutes + step);
                minutes -= step;
                if (Minutes == Wake) NextDay();
                var slot = SlotAt(Minutes);
                if (slot != Slot)
                {
                    Slot = slot;
                    state.slot = slot;
                    SlotChanged?.Invoke(slot);
                }
                if (lived && Minutes == Maintenance) MaintenanceBegan?.Invoke();
            }
        }

        // 日期先翻，再报时段：按星期几排的作息听到「早晨」时已经是新的一天。
        void NextDay()
        {
            if (!Held)
            {
                var day = new DateTime(GameData.Year, state.month, state.day).AddDays(1);
                state.month = day.Month;
                state.day = day.Day;
            }
            DayChanged?.Invoke();
        }

        public async Awaitable Sleep()
        {
            void Morning() => Advance(Until(Wake));
            if (Sleeping != null) await Sleeping(Morning);
            else Morning();
        }

        static int Wrap(int minutes) => ((minutes % DayLength) + DayLength) % DayLength;
    }
}
