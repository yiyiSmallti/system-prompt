using System;
using System.Collections.Generic;
using UnityEngine;

namespace SystemPrompt.World
{
    // 一条任务走到哪了。没有条目是没接过；做完的留着，quest("id") 才知道做完过。
    [Serializable]
    public sealed class QuestEntry
    {
        public string id;
        public int step;                 // QuestDef.Steps 的下标
        public int count;                // 这一步做了几个
        public float left;               // 限时步骤还剩几秒，不限时是 0
        public bool done;
        public bool heard;               // 这一步的 Node 已经说完，只等条件
        public bool paused;              // 限时没赶上，先放着：回到出发的地方再重新开始
        public string fromPlace = "";    // 限时步骤从哪儿起跑
        public Vector3 from;
        public float fromYaw;
        public int day;                  // 走到这一步时是第几天（WorldSave.days）
        public List<string> got = new List<string>();   // 这一步已经拿走的 Drops："道具id@spot id"
    }

    // 大世界的存档：人在哪、几点、任务走到哪一步、拿过什么。挂在 GameState.world 上，跟着剧情的检查点和存档一起走，
    // 所以只放 JsonUtility 认得的东西（public 字段、List、[Serializable]）。旧存档没有这一段，读出来是一份空的。
    // 会用到它的模块直接读写字段；键一律用 Key(场所, id)，城市里的东西场所是 "city"。
    [Serializable]
    public sealed class WorldSave
    {
        public bool begun;               // 开场发的东西发过了（Quests.Begin）
        public bool active;              // 存的时候人在大世界里：GameRoot 进出大世界时改，读档靠它决定回哪边

        public string place = "";        // PlaceDef.Id，空是还没进过大世界
        public Vector3 position;
        public float yaw;
        public int minutes = 12 * 60;    // 几点几分，自由行动从 4 月 8 日午休开始
        public string companion = "";    // 跟着走的人，角色 id
        public string wear = "";         // 主角在衣柜前指定的出门那身（Outfits.Uniform、Light），空是看日子穿

        public string beacon = "";       // 最近用过的信标（wifi 点或迷宫信标的 id）和它在哪，战败回这里
        public string beaconPlace = "";

        public List<string> beacons = new List<string>();    // 点亮过的信标，能传送过去
        public List<string> picked = new List<string>();     // 拾取过、不会再出现的东西
        public List<string> chests = new List<string>();     // 开过的宝箱
        public List<string> switches = new List<string>();   // 扳过的机关、开过的近路
        public List<string> notes = new List<string>();      // 读过的字条
        public List<string> seen = new List<string>();       // 去过的场所和街区
        public List<string> once = new List<string>();       // Yarn 里 once("键") 用过的键，和各种只发生一次的事
        public List<StatEntry> counters = new List<StatEntry>();   // 其余要记的数，键自己起："maze_library/plates"

        public List<QuestEntry> quests = new List<QuestEntry>();
        public string tracked = "";

        public int days;                 // 大世界里睡过几次觉。日期到了五月五日就不往前走，只有它一直加

        // 下面几样过了一天就清空（Renew、NewDay）。
        public int today;                                    // 是哪一天的：月×100+日
        public List<string> dailies = new List<string>();    // 委托板上贴着的
        public List<StatEntry> bought = new List<StatEntry>();     // 限量的货今天买过几份："店/道具"
        public List<string> did = new List<string>();        // 今天做过的："work"、"gift:DeepSeek"、"class"

        public static string Key(string place, string id) => place + "/" + id;

        // 记一笔；原来没有才返回 true。
        public static bool Mark(List<string> list, string key)
        {
            if (list.Contains(key)) return false;
            list.Add(key);
            return true;
        }

        public QuestEntry Quest(string id) => quests.Find(q => q.id == id);

        public int Count(string key) => counters.Find(c => c.id == key)?.value ?? 0;

        public void SetCount(string key, int value)
        {
            var c = counters.Find(x => x.id == key);
            if (c == null) counters.Add(new StatEntry { id = key, value = value });
            else c.value = value;
        }

        public bool Lit(string place, string id) => beacons.Contains(Key(place, id));

        // 点亮或再用一次信标：从此战败回到这里。第一次点亮返回 true。
        public bool Light(string place, string id)
        {
            beacon = id;
            beaconPlace = place;
            return Mark(beacons, Key(place, id));
        }

        // 日期变了：只管一天的账清掉。同一天里再叫不动它，返回 false。
        public bool Renew(int month, int day)
        {
            var now = month * 100 + day;
            if (today == now) return false;
            today = now;
            Clear();
            return true;
        }

        // 又睡醒一次，日期变没变都算新的一天。
        public void NewDay()
        {
            days++;
            Clear();
        }

        void Clear()
        {
            dailies.Clear();
            bought.Clear();
            did.Clear();
        }
    }
}
