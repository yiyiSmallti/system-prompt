using System;
using System.Collections.Generic;
using SystemPrompt.World;
using UnityEngine;

namespace SystemPrompt.Dungeon
{
    // 潜空间里的一个人（战斗场、探索、镜子共用）：World.Figure 外面的一层。Figure 照旧用（Play、Pose、LookAt……），
    // 这里补上潜空间要的：按身份取外观、挂特效的点（勺头、镜头、尾巴）、身上的光、指定表情、所在的层。
    // 拿着它的人每帧先摆好 Root（脚底，朝 +z），再调 Animate。
    sealed class SeaPerson : IDisposable
    {
        public const string Ladle = "ladle_steel";      // 动作表里 DeepSeek 右手那一件
        const string Phone = "phone_player";
        public const int Usual = 9;                     // 人平时在的层（World.Figure 放的）

        public readonly Figure Figure;
        public Transform Root => Figure.Root;
        public readonly bool DeepSeek;

        public readonly Transform Tip, Bowl, Lens;      // 勺尖、勺头中间、手机顶端（世界坐标每帧跟）
        public readonly Transform TailMiddle, TailEnd;  // 没有尾巴是 null
        public Vector3 ScreenUp => Figure.Prop(Phone) is { } phone ? phone.Root.up : Vector3.up;

        public string Expression { get; private set; }  // 指定的表情，null 是跟着动作
        int layer = -1;
        bool gone;

        static readonly HashSet<string> tailless = new HashSet<string>(); // 报过没有尾巴链的外观

        readonly SeaTrinkets trinkets;                  // 身上的光（腕环、腰间的光点、DeepSeek 的光环）
        PropObject held;                                // 挂点量的是哪一件
        float near, far;                                // 它沿自己 y 轴的两端

        public static string PlayerLook(string gender, bool battle) => Outfits.With("player_" + gender, battle ? "_battle" : "_lounge");

        // 觉醒前是校服（鲸鱼兜帽），觉醒后是战斗服。
        public static string DeepSeekLook(bool awakened) => awakened ? Outfits.With("deepseek", "_battle") : "deepseek";

        public SeaPerson(string look, Transform parent)
        {
            DeepSeek = look.StartsWith("deepseek", StringComparison.Ordinal);
            Figure = new Figure(look, parent);
            SeaShade.Add(Root, true);
            if (Figure.Joint(World.Bone.Head) != Root) trinkets = new SeaTrinkets(Figure, DeepSeek); // 模型没读到的已经报过错
            Tip = Anchor("Tip");
            Bowl = Anchor("Bowl");
            Lens = Anchor("Lens");
            var tail = Figure.Tail();
            if (tail.Length > 1) (TailMiddle, TailEnd) = (tail[tail.Length / 2], tail[tail.Length - 1]);
            else if (DeepSeek && tailless.Add(look)) Debug.LogError($"{look} 没有尾巴链（springs 里 kind 为 tail 的），尾击的光带挂不上");
        }

        Transform Anchor(string name)
        {
            var t = new GameObject(name).transform;
            t.SetParent(Root, false);
            return t;
        }

        public Transform Hips => Figure.Joint(World.Bone.Hips);
        public Transform Chest => Figure.Joint(World.Bone.Chest);
        public Transform Head => Figure.Joint(World.Bone.Head);

        // 装备的饭勺换掉手里那把；没装备就是动作表写的那把。镜头装在手机上，看不出来。
        public void Equip(string weapon)
        {
            if (DeepSeek && !string.IsNullOrEmpty(weapon)) Figure.Swap(Ladle, weapon);
        }

        const float GuardHeld = 0.6f, SpoonHeld = 0.5f; // battle_guard、ds_guard 架得最稳的那一刻，再往后就收手站回去了

        // 架住不动，到下一个动作、Stop 为止。already 是一上来就已经架好。返回架起来要多久。
        public float Brace(bool already = false)
        {
            var (motion, held) = DeepSeek ? ("ds_guard", SpoonHeld) : ("battle_guard", GuardHeld);
            Figure.Play(motion);
            if (already) Figure.Resume(held);
            Figure.Stay(held);
            return Motions.Hit(motion);
        }

        public void Face(string expression)
        {
            if (expression == Expression) return;
            Expression = expression;
            Figure.Face(expression);
        }

        // 身上、后来才读到手里的东西都放到这一层（镜子里的分身、被镜子挡掉的本体）。
        public void Layer(int to)
        {
            if (gone) return;
            layer = to == Usual ? -1 : to;               // 换回平时的层就不用每帧再盖了
            foreach (var t in Root.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = to;
        }

        public void Animate(float dt, float speed)
        {
            if (gone) return;                            // 场子收掉的那一帧还会走到
            Figure.Animate(dt, speed);
            trinkets?.Step(dt);
            if (layer >= 0) Layer(layer);
            Follow();
        }

        // 特效认的几个点跟到这一帧手里的东西上；东西还没读到时停在手上。
        void Follow()
        {
            var thing = Figure.Prop(DeepSeek ? Ladle : Phone);
            if (thing == null)
            {
                Tip.position = Bowl.position = Lens.position = Figure.RightHand.position;
                return;
            }
            if (thing != held) Measure(thing);
            var tip = thing.Root.TransformPoint(0f, far, 0f);
            Tip.position = Lens.position = tip;
            Bowl.position = Vector3.MoveTowards(tip, thing.Root.TransformPoint(0f, near, 0f), 0.07f * thing.Root.lossyScale.y);
        }

        // 握着的地方在原点附近，离原点远的那头是勺头、手机顶。
        void Measure(PropObject thing)
        {
            held = thing;
            float low = 0f, high = 0f;
            foreach (var filter in thing.Root.GetComponentsInChildren<MeshFilter>(true))
            {
                var bounds = filter.sharedMesh.bounds;
                for (var i = 0; i < 8; i++)
                {
                    var corner = bounds.center + Vector3.Scale(bounds.extents, new Vector3((i & 1) * 2 - 1, (i & 2) - 1, (i & 4) / 2 - 1));
                    var y = thing.Root.InverseTransformPoint(filter.transform.TransformPoint(corner)).y;
                    (low, high) = (Mathf.Min(low, y), Mathf.Max(high, y));
                }
            }
            (near, far) = high >= -low ? (low, high) : (high, low);
        }

        // 场子要用 Parts.Free 清运行时做的材质、网格时先调：人物的材质是和大世界共用的，摘出去再收。
        public void Release()
        {
            if (!gone) Root.SetParent(null, false);
            Dispose();
        }

        public void Dispose()
        {
            if (gone) return;
            gone = true;
            trinkets?.Dispose();
            Figure.Dispose();
        }
    }
}
