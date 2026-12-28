using System;
using SystemPrompt.UI;
using UnityEngine;

namespace SystemPrompt.Dungeon
{
    // 主线借这片海来演（World/SeaStage.cs）：台上的人和镜头归那边，海自己的事在这里。
    //   world.Lend(true / false)            借出去：迷宫自己的两个人、噪声体和出口藏起来 / 还回来
    //   world.Resume(at, yaw)               从主角站着的地方接着探索
    //   world.Stand(at, yaw)                借着的每一帧：人在哪，海底那圈光、影子、这一带的水色跟着走
    //   world.Harden(parent)                照地图放碰撞体：人踩的、镜头撞的都是它们
    //   world.Aim(at, seconds)              灯塔的光转过去照着一处；null 是松开，接着转自己的
    //   world.Soften()                      灯塔的光变成柔和的蓝色
    //   world.Crack(at, yaw)                海底裂开一道缝
    //   world.Raise(at)                     从海底升起一根光柱
    public sealed partial class DungeonWorld
    {
        public bool Lent { get; private set; }

        public void Lend(bool on)
        {
            if (Lent == on) return;
            Lent = on;
            Avatar.Root.gameObject.SetActive(!on);
            Companion.Root.gameObject.SetActive(!on);
            foreach (var e in Enemies)
                if (e.Active) e.Root.gameObject.SetActive(!on);
            ShowGoal(!on && GoalOpen);
            Tidy();
        }

        // 换一场：灯塔接着转自己的，裂缝、光柱收起来，暗下去的水亮回来。
        public void Tidy()
        {
            Aim(null);
            aimed = 0f;
            crack?.Root.gameObject.SetActive(false);
            departure?.Root.gameObject.SetActive(false);
            ResetFog();
        }

        // 台上量的是人自己的肩宽，迷宫里挨着墙要站得开一点：站不下就挪到这一格中间。
        public void Resume(Vector3 at, float yaw)
        {
            at.y = 0f;
            Place(Map.Free(at, SeaAvatar.Radius) ? at : Map.World(Map.CellAt(at)), yaw);
        }

        public void Stand(Vector3 at, float yaw)
        {
            at.y = 0f;
            PlayerPosition = at;
            PlayerYaw = yaw;
            velocity = Vector3.zero;
        }

        public void Footfall(Vector3 at, float speed) => wake.Footfall(at, speed);

        // 从存档直接进到后面的场次，海是新建的：人站的地方要过了防火墙才到得了，那它们早就放行过了。
        public void Unwall(Vector3 at)
        {
            if (Map.FirewallOpen || Map.Path(Map.Find('S')[0], Map.CellAt(at)).Count > 0) return;
            OpenFirewall(true);
            foreach (var f in firewalls) f.Vanish();
        }

        // ---------------------------------------------------------------- 碰撞

        const float Tall = 9f, Low = 1.1f;                  // 机柜这么高，镜头翻不过去；矮墙、缓存块、光板挡脚不挡镜头

        public void Harden(Transform parent)
        {
            GameObject Solid(string name, Vector3 at)
            {
                var go = new GameObject(name) { layer = World.OpenWorld.WorldLayer };
                go.transform.SetParent(parent, false);
                go.transform.localPosition = at;
                return go;
            }
            const float cell = Dungeons.Cell, thick = 1f, around = 60f;
            Solid("Seabed", Centre + Vector3.down * (thick / 2f)).AddComponent<BoxCollider>().size = new Vector3(Map.Width * cell + around, thick, Map.Height * cell + around);
            float HeightAt(int x, int y) => Map.Opaque(x, y) ? Tall : Map.Solid(x, y) ? Low : 0f;
            // 一行里挨着、一样高的并成一块。
            for (var y = 0; y < Map.Height; y++)
            for (int x = 0, next; x < Map.Width; x = next)
            {
                var tall = HeightAt(x, y);
                for (next = x + 1; next < Map.Width && HeightAt(next, y) == tall; next++) { }
                if (tall == 0f) continue;
                Solid("Rack", (Map.World(x, y) + Map.World(next - 1, y)) / 2f + Vector3.up * (tall / 2f)).AddComponent<BoxCollider>().size = new Vector3((next - x) * cell, tall, cell);
            }
            foreach (var (at, radius) in Map.Wrecks)
            {
                var c = Solid("Wreck", new Vector3(at.x, Low / 2f, at.z)).AddComponent<CapsuleCollider>();
                c.radius = radius;
                c.height = Mathf.Max(Low, radius * 2f);
            }
        }

        // ---------------------------------------------------------------- 灯塔的光

        static readonly Color SoftLight = new Color(0.45f, 0.72f, 1f);   // 和深层那盏一样
        Color light;                                        // 灯光现在的颜色
        bool soft;
        Material beamLook, coreLook, haloLook;
        float sweep, lampDip;                               // 自己转到多少度；照着人的时候比平时再低头多少度
        bool aiming;
        float aimed, aimSeconds = 1f, slid = 1f;            // 0 自己转，1 照着；从上一处滑到这一处走了多少
        Vector3 aimAt, aimFrom;

        // 用 seconds 秒转过去照着 at。null 是松开，从照着的方向接着转。
        public void Aim(Vector3? at, float seconds = 1f)
        {
            aimSeconds = Mathf.Max(seconds, 0.01f);
            aiming = at.HasValue;
            if (at is not Vector3 to) return;
            aimFrom = aimed > 0f ? Vector3.Lerp(aimFrom, aimAt, Ease.InOutCubic(slid)) : to;
            aimAt = to;
            slid = aimed > 0f ? 0f : 1f;
        }

        // 觉醒以后，灯塔的光变成柔和的蓝色。now：一上来就已经是了。
        public void Soften(bool now)
        {
            soft = true;
            if (now) light = SoftLight;
        }

        // 光落到 at 的那一下：周围亮一亮，海底荡开一圈。
        public void Strike(Vector3 at)
        {
            Glims.Light(at + Vector3.up, light * 0.6f, 14f, 0.9f, time);
            Glims.Pulse(new Vector3(at.x, 0f, at.z), light * 0.6f, time);
        }

        void TurnLamp(float dt)
        {
            var to = soft ? SoftLight : Def.Lighthouse;
            if (light != to) light = Vector4.MoveTowards(light, to, dt * 0.35f);
            aimed = Mathf.MoveTowards(aimed, aiming ? 1f : 0f, dt / aimSeconds);
            slid = Mathf.MoveTowards(slid, 1f, dt / aimSeconds);
            // Tilted down to the seabed they turn at half the speed, so a place they pass over lights up for over a
            // second every 15 s: the lamp going on and off, seen from anywhere in the shallows.
            if (aimed < 1f) sweep += dt * (Def.BeamTilt > 0f ? 12f : 24f);
            var turn = Quaternion.Euler(0f, sweep, 0f);
            var u = Ease.InOutCubic(aimed);
            lampDip = 0f;
            if (u > 0f)
            {
                var way = (Vector3.Lerp(aimFrom, aimAt, Ease.InOutCubic(slid)) - lampBeams.position).normalized;
                // The beams point BeamTilt down from the lamp's forward: forward raised by as much puts them on it.
                turn = Quaternion.Slerp(turn, Quaternion.LookRotation(way) * Quaternion.Euler(-Def.BeamTilt, 0f, 0f), u);
                lampDip = (Mathf.Asin(-way.y) * Mathf.Rad2Deg - Def.BeamTilt) * u;
                if (aimed >= 1f) sweep = Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg;
            }
            lampBeams.localRotation = turn;
            beamLook.SetColor("_Color", light * Mathf.Lerp(0.22f, 0.6f, u));
            if (coreLook != null) coreLook.SetColor("_Color", light * 0.4f);
            haloLook.SetColor("_Color", light * (Def.BeamTilt > 0f ? 0.3f : 0.5f));
        }

        // ---------------------------------------------------------------- 裂缝和光柱

        SeaCrack crack;

        public void Crack(Vector3 at, float yaw)
        {
            crack ??= new SeaCrack(transform, light);
            crack.Root.SetPositionAndRotation(new Vector3(at.x, 0f, at.z), Quaternion.Euler(0f, yaw, 0f));
            crack.Open(time);
            Strike(at);
        }

        // A column of light comes up out of the seabed, sparks going up it.
        public void Raise(Vector3 at)
        {
            at.y = 0f;
            departure ??= new SeaColumn(transform, at, Def.Lighthouse, 2.8f);
            departure.Root.gameObject.SetActive(true);
            departure.Root.position = at;
            departure.Rise(time, 0.7f);
            Glims.Pulse(at, Def.Lighthouse * 0.7f, time);
            Glims.Light(at + Vector3.up, Def.Lighthouse * 0.6f, 10f, 1f, time);
            for (var i = 0; i < 30; i++)
            {
                var r = UnityEngine.Random.insideUnitCircle * 1.2f;
                wake.Spark(at + new Vector3(r.x, UnityEngine.Random.Range(0.05f, 0.6f), r.y), Vector3.up * UnityEngine.Random.Range(3f, 7f) + new Vector3(r.x, 0f, r.y) * 0.3f,
                    UnityEngine.Random.Range(0.08f, 0.18f), UnityEngine.Random.Range(0.8f, 1.4f), Color.Lerp(Color.white, Def.Lighthouse, UnityEngine.Random.value));
            }
        }
    }
}
