using System.Collections.Generic;
using UnityEngine;

namespace SystemPrompt.World
{
    // 路人用的轻量版：和主角同一套动作，材质共用，越远更新得越稀、网格越粗，太远不画。从池子里拿，Dispose 还回去。
    // 拿着它的人还是每帧摆 Root、调 Animate；这一帧要不要真的动由它自己定。
    public sealed class CrowdFigure : IFigure
    {
        const int Layer = 9, Close = 4;                          // 同时最多几个人用全模
        const float FullAt = 5.5f, NearAt = 11f, FarAt = 26f, GoneAt = 95f;

        static readonly Dictionary<string, Stack<CrowdFigure>> pool = new Dictionary<string, Stack<CrowdFigure>>();
        static readonly List<CrowdFigure> live = new List<CrowdFigure>();
        static int ranked = -1;

        readonly PersonModel model;
        readonly PersonBody body;
        readonly FigureMotor motor;
        readonly FigureSprings springs;
        readonly FigureHands hands;
        readonly FigureShadow.Caster caster;
        FigureFace face;
        readonly string key;
        Shaded shaded;
        float fit = 1f;                                          // 要的身高是模型的几倍
        float away, waited, every;
        readonly float beat = 0.8f + 0.4f * UnityEngine.Random.value;
        int rank;
        bool shown = true, placed = true, settled, talking, casting = true;
        string expression;
        int faced;                                               // 要这个表情的时候动作吩咐过几次

        CrowdFigure(string look, Transform parent, string variant, float height)
        {
            key = look;
            Root = new GameObject(look).transform;
            Root.SetParent(parent, false);
            model = PersonModel.Get(look);
            if (model == null) return;
            body = new PersonBody(model, Root, variant);
            motor = new FigureMotor(model, Root, body.Bones, Root.GetInstanceID());
            springs = new FigureSprings(model, body);
            hands = new FigureHands(model, body, motor);
            caster = FigureShadow.Add(Root, model.Data.height, body);
            foreach (var t in Root.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = Layer;
        }

        public static CrowdFigure Get(string look, Transform parent, string variant = null, float height = 0f)
        {
            CrowdFigure figure = null;
            if (pool.TryGetValue(look, out var free))
                while (free.Count > 0 && figure == null)
                {
                    figure = free.Pop();
                    if (figure.Root == null) { figure.Forget(); figure = null; }      // 换场所时跟着父物体一起没了
                }
            if (figure == null) figure = new CrowdFigure(look, parent, variant, height);
            else
            {
                figure.Root.SetParent(parent, false);
                figure.body?.Wear(variant);
                if (figure.caster != null) FigureShadow.Redress(figure.caster);
            }
            figure.Take(height);
            live.Add(figure);
            return figure;
        }

        void Take(float height)
        {
            Root.gameObject.SetActive(true);
            shown = placed = true;
            talking = false;
            waited = 0f;
            if (body == null) return;
            Height = height > 0f ? height : model.Data.height;
            fit = Height / model.Data.height;
            body.Object.transform.localScale = Vector3.one * fit;
            motor.SetPose(Motions.Standing);
            motor.Clear();
            Umbrella = null;
            Wear(null);
            motor.Look = null;
            motor.Nods = 0f;
            motor.SeatHeight = 0f;
            body.Shown = true;
            Face(null);
        }

        public static async Awaitable Preload(string look)
        {
            await Figure.Preload(look);
            PersonModel.Keep(look);                              // 衣架上的随时会挑到，不等
        }

        public Transform Root { get; }
        public float Height { get; private set; } = 1.6f;
        public Vector3 Eyes => body == null || body.Level > 1 ? Root.position + Vector3.up * (Height * 0.92f) : motor.Eyes;
        public bool Visible => body != null && body.Visible;     // 上一帧有镜头看得见它

        // 每帧第一个来的人给大家按远近排一次。
        static void Rank()
        {
            if (ranked == Time.frameCount) return;
            ranked = Time.frameCount;
            for (var i = live.Count - 1; i >= 0; i--)
            {
                var one = live[i];
                if (one.Root == null) { live.RemoveAt(i); one.Forget(); continue; }
                one.away = one.Root.gameObject.activeInHierarchy ? FigureLight.Away(one.Root.position + Vector3.up) : float.MaxValue;     // 城市藏着时那里的人不算
            }
            // 每帧只挪动一点点，插入排序几乎不花时间。
            for (var i = 1; i < live.Count; i++)
            {
                var one = live[i];
                var k = i - 1;
                while (k >= 0 && live[k].away > one.away) { live[k + 1] = live[k]; k--; }
                live[k + 1] = one;
            }
            for (var i = 0; i < live.Count; i++) live[i].rank = i;
        }

        public void Animate(float dt, float speed)
        {
            if (body == null || !shown) return;
            Rank();
            dt = Mathf.Min(dt, 0.05f);
            var had = body.Level;
            var level = rank < Close && away < FullAt * (had > 0 ? 0.9f : 1f) ? 0 : away < NearAt * (had > 1 ? 0.92f : 1f) ? 1 : away < GoneAt * (had > 2 ? 0.95f : 1f) ? 2 : 3;
            if (level != had) body.Show(level);
            if (level > 1 && level != had) hands.Drop();         // 十几米外看不清手里的东西，伞除外
            if (level == 3) return;
            waited += dt;
            var seen = body.Visible;
            // 看不见的人隔四分之一秒对一次；二十几米外动得稀一点也看不出脚在滑。各人的节拍差一点，不挤在同一帧。
            every = placed || level != had || seen && away < FarAt ? 0f : !seen ? 0.25f : away < FarAt * 1.7f ? 0.03f : 0.06f;
            if (waited < every * beat) return;
            var time = Mathf.Min(waited, 0.25f);
            waited = 0f;
            motor.Scale = fit * Root.localScale.y;               // 高矮差一点，是拿着它的人在 Root 上缩放的
            if (placed)
            {
                placed = settled = false;
                motor.Snap();
                springs.Reset();
                shaded.Reset();
            }
            var near = level < 2 && seen || level == 0;
            motor.Nods = talking ? 1f : 0f;
            hands.Raise();
            motor.Step(time, speed, level == 0 ? Bone.All : Bone.Body, near);
            if (level == 0)
            {
                springs.Step(time, motor, FigureLight.Wind);
                if (body.Face != null)
                {
                    if (face == null)
                    {
                        face = new FigureFace(body.Face, model.Data, Root.GetInstanceID());
                        face.Set(expression, faced);
                    }
                    face.Talking = talking;
                    face.Follow(motor.Mood);
                    face.Step(time, motor.EyeTurn);
                }
            }
            else if (motor.Seated)
            {
                // 坐着的裙摆要搭在腿上：算一次停住就行。
                if (!settled && near) { springs.Settle(motor); settled = true; }
            }
            else springs.Rest();
            if (level < 2) hands.Step(time);
            hands.Shelter(time);
            var cast = away < 28f;
            if (cast != casting) body.Shadows(casting = cast);
            var chest = Root.position + Vector3.up * (Height * 0.75f);
            body.Light(shaded.Step(time, chest, level == 0 ? 0.2f : 0.6f), 0f, near ? motor.HeadAt : chest, near ? motor.HeadTurn : Root.rotation);
        }

        public void Pose(string pose)
        {
            settled = false;
            motor?.SetPose(Motions.Pose(pose));
        }

        public float Play(string motion, string item = null)
        {
            if (motor == null) return 0f;
            var act = Motions.Act(motion);
            return motor.Play(act, hands.Lend(item, act));
        }

        public void LookAt(Vector3? point) { if (motor != null) motor.Look = point; }

        public void Face(string name)
        {
            if (motor == null) return;
            (expression, faced) = (name, motor.Asked);
            face?.Set(name, faced);
        }

        public bool Talking { set => talking = value; }

        public string Umbrella { get => hands?.Umbrella; set { if (hands != null) hands.Umbrella = value; } }

        public void Wear(string item, float askew = 0f) => hands?.Wear(item, askew);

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

        public void Placed() => placed = true;

        void Forget()
        {
            if (caster != null) FigureShadow.Remove(caster);
            hands?.Dispose();
            body?.Dispose();
        }

        // 还回池子。
        public void Dispose()
        {
            if (!live.Remove(this)) return;
            if (Root == null) return;
            Root.gameObject.SetActive(false);
            if (!pool.TryGetValue(key, out var free)) pool[key] = free = new Stack<CrowdFigure>();
            free.Push(this);
        }
    }
}
