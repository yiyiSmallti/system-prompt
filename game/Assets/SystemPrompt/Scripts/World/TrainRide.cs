using UnityEngine;

namespace SystemPrompt.World
{
    // 环线电车的车厢（train_inside）：停站开着门，关门开走，窗外的风景往后退，四十七分钟一圈，又停回原来的站。
    // 门外那一小块站台（A_platform）开走时往后滑，进站时从前面滑来；风景是绕着车厢的一圈画（M_window_scroll），推它的 U 就是开车。
    // 开着的时候下不去（DoorWay 看 Open）。剧情里坐的车（OpenWorld.Travel）一亮就在路上，开到剧情让人下车为止。
    sealed class TrainRide
    {
        public const string Car = "train_inside";
        const float Halt = 9f, Lap = 47f;                 // 停多久、跑一圈多久；一秒是钟上的一分钟
        const float Cruise = 3.4f, Push = 0.55f;          // 风景退得多快，起步和进站多急
        const float Period = 21.6f, Slid = 26f;           // 那圈画多长接上自己；站台滑出多远就在画的外面了
        const float Swing = 1.6f;                         // 车门开关一次

        readonly OpenWorld world;
        readonly Material scenery;
        readonly MovingPart platform;
        readonly MovingPart[] doors;                      // 对着站台的那一道
        float halt = 5f, open = 1f;                       // 还停多久；上车时门开着
        float speed, way, gone, left;                     // 一共跑了多远；离上一次开车多远，离停稳还有多远
        bool through;                                     // 不停站

        public TrainRide(OpenWorld world, PlaceAssets set)
        {
            this.world = world;
            scenery = set.Piece(Car)?.Look("M_window_scroll");
            platform = set.Mover("A_platform");
            doors = new[] { set.Mover("A_door_s1_l"), set.Mover("A_door_s1_r") };
            if (scenery == null || platform == null || doors[0] == null || doors[1] == null) Debug.LogError("电车的车厢里缺 M_window_scroll、A_platform 或 A_door_s1_*，开不起来");
            Show();
        }

        public bool Open => halt > 0f && open > 0.6f;

        // 已经在路上了，一站也不停。
        public void Away()
        {
            through = true;
            halt = open = 0f;
            speed = Cruise;
            gone = left = Slid;
            Show();
        }

        public void Step(float dt)
        {
            if (halt > 0f)
            {
                halt -= dt;
                var was = open;
                open = Mathf.MoveTowards(open, halt > Swing ? 1f : 0f, dt / Swing);
                if (was != open && (was == 0f || was == 1f)) world.Sound.Call("doors", 2f);
                if (halt <= 0f)
                {
                    open = gone = 0f;
                    left = Cruise * (Lap - Cruise / Push);
                    world.Sound.Call("train", 12f);
                }
            }
            else
            {
                var limit = through ? Cruise : Mathf.Min(Cruise, Mathf.Sqrt(2f * Push * left) + 0.02f);
                speed = Mathf.Min(limit, speed + Push * dt);
                var by = speed * dt;
                way += by;
                gone += by;
                if (!through && (left -= by) <= 0f)
                {
                    speed = gone = left = 0f;
                    halt = Halt;
                }
            }
            Show();
        }

        void Show()
        {
            if (scenery != null) scenery.mainTextureOffset = new Vector2(Mathf.Repeat(way / Period, 1f), 0f);
            platform?.Set(halt > 0f ? 0f : gone < Slid ? gone / Slid : !through && left < Slid ? -left / Slid : 1f);
            foreach (var d in doors) d?.Set(Mathf.SmoothStep(0f, 1f, open));
        }
    }
}
