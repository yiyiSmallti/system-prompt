using System;
using UnityEngine;

// 内容数据的形状：任务、人物、商店。具体内容在 World/Data/ 下，对话在 story/1x-*.yarn。
namespace SystemPrompt.World
{
    public enum StepKind { Talk, Collect, Reach, Beat, Photo, Give, Buy, Wait, Script }

    // 任务的一步。做完条件由 WorldEvent 推进；Node 不空时，和目标互动会放这段对话，对话结束算完成。
    public sealed class QuestStep
    {
        public string Id;
        public string Text;                    // 追踪栏里的一句话
        public StepKind Kind;
        public string Target;                  // npc / 道具 / spot / 敌群 / 拍照对象 id
        public int Count = 1;
        public string Place = "city";
        public string Spot;                    // 地图标记指到哪（spot、npc 或 door 的 id），空就用 Target
        public string Node;
        public string[] Drops = Array.Empty<string>();   // 这一步期间世界里多出来的可拾取物："道具id@spot id"
        public string[] Slots = Array.Empty<string>();   // 只在这些时段能做，空是不限
        public int Seconds;                    // 限时，0 不限
    }

    public sealed class Reward
    {
        public int Tokens, Exp;
        public (string Id, int Count)[] Items = Array.Empty<(string, int)>();
        public (string Who, int Points)[] Coop = Array.Empty<(string, int)>();
        public (string Stat, int By)[] Stats = Array.Empty<(string, int)>();
    }

    public sealed class QuestDef
    {
        public string Id, Title, Giver, Area, Blurb;
        public string StartNode;               // 接任务的对话；选了接受由 <<quest_start id>> 开始
        public QuestStep[] Steps;
        public Reward Reward = new Reward();
        public string[] Needs = Array.Empty<string>();   // 先完成哪些任务
        public string[] Slots = Array.Empty<string>();   // 什么时段能接
        public bool Daily;                     // 委托板上每天刷新的小委托
    }

    public sealed class NpcPlan
    {
        public string[] Slots = Array.Empty<string>();   // 空是全天
        public string Days = "";                          // "" 每天、"weekday"、"weekend"
        public string Place = "city";
        public string Spot;
        public string Pose = "stand";
        public string When = "";                          // 哪条委托走到哪里才这样，写法见 Quests.Holds；空是一直
        public string Habit = "";                         // 待久了换着做的几样，姿势和小动作都行，空格隔开

        public NpcPlan With(string habit)
        {
            Habit = habit;
            return this;
        }
    }

    public sealed class NpcDef
    {
        public string Id, Name, Look;          // Look 是人物模型 id（Resources/World/People/<Look>/）
        public string Title = "";              // 名牌上的身份，如「缓存便利店 夜班店员」
        public NpcPlan[] Plan;
        public string Node;                    // 平时搭话的对话；按时段和任务状态在 Yarn 里分支
        public string Shop;                    // 看店的人
        public float Height = 1.65f;
        public bool Mute;                      // 只陪着站在那里，没有台词，不能搭话
    }

    public sealed class ShopItem { public string Item; public int Price; public int PerDay; }   // PerDay 0 是不限量

    public sealed class ShopDef
    {
        public string Id, Name, Keeper, Hello;
        public ShopItem[] Stock;
        public string[] Slots = Array.Empty<string>();   // 营业时段，空是全天
        public bool Hot;                                 // 摊子上在煮在炸：开着门就冒热气
    }

    public interface IQuests
    {
        bool Active(string id);
        bool Done(string id);
        string StepOf(string id);              // 当前步骤 id，没接是 ""
        int CountOf(string id);
        void Start(string id);
        void Advance(string id);               // 直接推进到下一步（Script 步骤用）
        void Finish(string id);
        bool Holds(string when);
        string Tracked { get; set; }
        int Changes { get; }                   // 委托每有变动就加一：照委托安排的人（NpcPlan.When）看它变没变
        event Action<string> Changed;
    }
}
