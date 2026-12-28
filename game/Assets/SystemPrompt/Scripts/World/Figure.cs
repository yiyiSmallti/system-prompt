using System;
using System.Collections.Generic;
using UnityEngine;

namespace SystemPrompt.World
{
    // 一个会动的人，完整版：主角、同伴、有名字的 NPC。拿着它的人每帧先摆好 Root（脚底，朝 +z），再调 Animate。
    //   坐：Root 放到座位中心（坐面高度，或者座位底下的地上都行），Pose("sit")；起身 Pose(null)，再把 Root 挪到站的地方。
    //   瞬移之后调 Placed()，不然会当成走过去。
    public sealed class Figure : IFigure
    {
        const float NearAt = 13f, FarAt = 30f, GoneAt = 170f;    // 换减面、换远景、不画的距离，米

        readonly PersonModel model;
        readonly PersonBody body;
        readonly FigureMotor motor;
        readonly FigureFace face;
        readonly FigureSprings springs;
        readonly FigureHands hands;
        Shaded shaded;
        readonly float fit = 1f;                                 // 要的身高是模型的几倍
        readonly FigureShadow.Caster caster;
        float waited, fade;
        bool shown = true, placed = true, talking;
        string look;

        // height 0 用模型自己的身高；variant 是配色变体的名字。第一次用某个外观前最好先 await Preload，免得卡一下。
        public Figure(string look, Transform parent, float height = 0f, string variant = null)
        {
            this.look = look;
            Root = new GameObject(look).transform;
            Root.SetParent(parent, false);
            model = PersonModel.Get(look);
            if (model == null) return;                           // 已经报过错；其余的调用都不做事
            Height = height > 0f ? height : model.Data.height;
            body = new PersonBody(model, Root, variant);
            var seed = look.GetHashCode() ^ Root.GetInstanceID();
            fit = Height / model.Data.height;
            motor = new FigureMotor(model, Root, body.Bones, seed) { Scale = fit };
            body.Object.transform.localScale = Vector3.one * fit;
            motor.Footfall = (at, speed) => Footfall?.Invoke(at, speed);
            if (body.Face != null) face = new FigureFace(body.Face, model.Data, seed);
            springs = new FigureSprings(model, body);
            hands = new FigureHands(model, body, motor);
            foreach (var t in Root.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = Layer;
            body.Show(0);
            caster = FigureShadow.Add(Root, Height, body);
        }

        const int Layer = 9;                                     // 人（OpenWorld.PersonLayer）

        // 把模型和走路站立的动作先备好。
        public static async Awaitable Preload(string look)
        {
            var model = await PersonModel.Load(look);
            if (model == null || warm.Contains(look)) return;     // 备过的马上返回：每次进屋都会把全部路人外观再要一遍
            foreach (var gait in new[] { Motions.Walk, Motions.Run, Motions.Sprint })
            {
                model.Clips.Walk(gait);
                await Awaitable.NextFrameAsync();
            }
            warm.Add(look);
        }

        static readonly HashSet<string> warm = new HashSet<string>();

        // 备好了，现在摆出来不会卡。很久没人穿的外观会收走，要再备一次。
        public static bool Ready(string look) => PersonModel.Ready(look);

        public string Look => look;                              // 模型的名字
        public Transform Root { get; }
        public float Height { get; } = 1.6f;
        public Vector3 Eyes => motor == null ? Root.position + Root.up * 1.5f : motor.Eyes;
        public bool Moving => motor != null && motor.Moving;
        public bool Airborne => motor != null && motor.Airborne;
        public string Playing => motor?.Acting?.Clip ?? "";         // 正在放的一次性动作，没有是空的

        // 掌心的挂点：z 出掌心，y 沿手指。手里拿的东西挂在这下面。
        public Transform RightHand => hands == null ? Root : hands.Hook(HandProp.Right);
        public Transform LeftHand => hands == null ? Root : hands.Hook(HandProp.Left);

        // 坐面离 Root 多高（米）。不给就自己量：Root 在坐面上是 0，在地上时量椅子的碰撞体，没有碰撞体按 0.43。
        public float SeatHeight { set { if (motor != null) motor.SeatHeight = value; } }

        // 往下掉的时候从下往上的那股风，米/秒：头发、外套飘起来，裙子照旧压着。平时是 0。
        public float Draft;

        public event Action<Vector3, float> Footfall;            // 脚落地：位置、速度（米/秒）

        // ---------------------------------------------------------------- 每帧

        public void Animate(float dt, float speed)
        {
            if (body == null || !shown) return;
            dt = Mathf.Min(dt, 0.05f);
            motor.Scale = fit * Root.localScale.y;               // 路人按高矮再缩放一点
            if (placed)
            {
                placed = false;
                motor.Snap();
                springs.Reset();
                shaded.Reset();
                waited = 0f;
            }
            var chest = Root.position + Vector3.up * (Height * 0.75f);
            var away = FigureLight.Away(chest);
            var level = away < NearAt * (body.Level > 0 ? 0.92f : 1f) ? 0 : away < FarAt * (body.Level > 1 ? 0.92f : 1f) ? 1 : away < GoneAt ? 2 : 3;
            if (level != body.Level) body.Show(level);
            if (level == 3)
            {
                hands.Drop();
                return;
            }

            // 远处隔几帧动一次；速度照旧，少的时间攒着。
            waited += dt;
            if (level == 2 && waited < 0.03f) return;
            var time = Mathf.Min(waited, 0.1f);
            waited = 0f;

            var near = level < 2;
            motor.Nods = Mathf.MoveTowards(motor.Nods, talking ? 1f : 0f, time * 3f);
            hands.Raise();
            motor.Step(time, speed, near ? Bone.All : Bone.Body, near);
            if (level == 0)
            {
                if (face != null)
                {
                    face.Talking = talking;
                    face.Follow(motor.Mood);
                    face.Step(time, motor.EyeTurn);
                }
                springs.Step(time, motor, FigureLight.Wind, Draft);
            }
            else if (level == 1) springs.Step(time, motor, FigureLight.Wind, Draft);
            else springs.Rest();
            hands.Step(time);
            hands.Shelter(time);
            var lens = Vector3.Distance(FigureLight.Eye, near ? motor.HeadAt : chest);
            // 镜头贴到身上时抖动消隐，免得看见脑袋里面。
            fade = Mathf.InverseLerp(0.52f, 0.24f, lens) * 0.95f;
            body.Light(shaded.Step(time, chest, near ? 0.14f : 0.5f), fade, near ? motor.HeadAt : chest, near ? motor.HeadTurn : Root.rotation);
        }

        // ---------------------------------------------------------------- 吩咐

        public void Pose(string pose) => motor?.SetPose(Motions.Pose(pose));

        // 一次性动作，返回多少秒，没有这个动作返回 0。跳起落地不用叫：空中每帧调 Air 就行。
        public float Play(string motion, string item = null)
        {
            if (motor == null) return 0f;
            switch (motion?.ToLowerInvariant())
            {
                case "jump": return motor.Leap();
                case "land": return motor.Thud(6f);
                case "tail": return springs.Whip();
                case "sitdown": return model.Clips.Get(Motions.SitDown)?.Length ?? 0f;     // 坐下起身由 Pose 带出来
                case "standup": return model.Clips.Get(Motions.StandUp)?.Length ?? 0f;
            }
            var act = Motions.Act(motion);
            return motor.Play(act, hands.Lend(item, act));
        }

        public void Stop() => motor?.Cut();                      // 动作提前收掉

        public void LookAt(Vector3? point) { if (motor != null) motor.Look = point; }

        public void Face(string expression) => face?.Set(expression, motor.Asked);     // null 是没有要求，跟着动作带的走

        public bool Talking { set => talking = value; }

        public bool Shown
        {
            set
            {
                if (shown == value) return;
                shown = value;
                if (body != null) body.Shown = value;
                hands?.Drop();
                if (value) placed = true;
            }
        }

        // 正在做的动作放到第 at 秒停住（不给是停在最后一帧：倒地、胜利定格），下一个动作从那一帧过渡。
        public void Stay(float at = float.MaxValue) => motor?.Stay(at);

        // 停住的动作接着放；还没放到 from 秒的直接跳过去。
        public void Resume(float from = 0f) => motor?.Resume(from);

        // 手里动作表写着 from 的道具换成 to（null 换回来）；拿到手里的那一件（还没读好是 null）。
        public void Swap(string from, string to) => hands?.Swap(from, to);

        public PropObject Prop(string id) => hands?.Prop(id);

        public string Umbrella { get => hands?.Umbrella; set { if (hands != null) hands.Umbrella = value; } }

        public void Wear(string item, float askew = 0f) => hands?.Wear(item, askew);

        // 骨头（World.Bone 的编号），模型没有时是 Root。
        public Transform Joint(int bone) => body == null || body.Bones[bone] == null ? Root : body.Bones[bone];

        // 脸：眼睛中间偏前的位置和朝向。
        public (Vector3 At, Quaternion Turn) Head => motor == null ? (Eyes, Root.rotation) : (motor.HeadAt, motor.HeadTurn);

        // 尾巴的节点，从根到尖；没有尾巴是空的。
        public Transform[] Tail()
        {
            var found = new List<Transform>();
            if (body != null)
                foreach (var spring in model.Data.springs)
                    if (spring.kind == "tail")
                    {
                        foreach (var name in spring.bones) Add(name);
                        Add(spring.bones[spring.bones.Length - 1] + "_end");
                        break;
                    }
            return found.ToArray();

            void Add(string name)
            {
                if (Array.Find(body.Nodes, n => n.name == name) is Transform node) found.Add(node);
            }
        }

        // 离地时每帧在 Animate 前调：竖直速度，米/秒；不再调就是落地。不调的话自己看脚下有没有地。
        public void Air(float rise) => motor?.Rise(rise);

        // 瞬移之后调一次。
        public void Placed() => placed = true;

        // 刚放到那里、摆好姿势，这一帧就要对着他的脸找机位：先把身子算到位，平时要到下一帧才坐下去。
        public void Settle()
        {
            if (motor == null) return;
            motor.Scale = fit * Root.localScale.y;
            motor.Snap();
            hands.Raise();
            motor.Step(1f / 60f, 0f, Bone.All, true);
        }

        public void Dispose()
        {
            Footfall = null;
            hands?.Dispose();
            body?.Dispose();
            if (caster != null) FigureShadow.Remove(caster);
            if (Root != null) UnityEngine.Object.Destroy(Root.gameObject);
        }
    }
}
