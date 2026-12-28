using System;
using System.Collections.Generic;
using UnityEngine;

namespace SystemPrompt.World
{
    // 手里的、身上挂的、脸上戴的、面前桌上的东西：姿势、一次性动作、自己那一套站姿走姿里带着的，到时候露出来；还有递出去的、捡起来的那一件。
    // 第一次用才读模型，收起来的留着下次用。
    sealed class FigureHands : IDisposable
    {
        const int Layer = 9;                                     // 人（OpenWorld.PersonLayer）
        const float Pop = 0.12f;                                 // 递的东西拿出来、收走各用多久，秒
        // 拇指食指捏着的地方、摊开的掌心：右手挂点的坐标，米。
        static readonly Vector3 Tips = new Vector3(-0.032f, 0.014f, 0.058f), Palm = new Vector3(0f, 0.012f, 0.01f);

        readonly PersonModel model;
        readonly PersonBody body;
        readonly FigureMotor motor;
        readonly Transform[] hooks = new Transform[6];
        readonly Dictionary<HandProp, PropObject> props = new Dictionary<HandProp, PropObject>();      // 还在读的是 null
        readonly Dictionary<HandProp, FishingLine> lines = new Dictionary<HandProp, FishingLine>();
        bool disposed;
        readonly Dictionary<string, string> swaps = new Dictionary<string, string>();
        string lent;                                             // 递的、捡的是哪一件
        ActDef lending;                                          // 哪个动作里
        HandProp given;                                          // 这一回动作自己手里的哪件换成了 gift
        string gift;
        PropObject thing;
        float shown;                                             // 露出来几成
        bool palm;                                               // 托在掌心上，不是捏着
        readonly Dictionary<PropObject, Lamp[]> lit = new Dictionary<PropObject, Lamp[]>();            // 亮着的灯，跟着东西走

        public FigureHands(PersonModel model, PersonBody body, FigureMotor motor) => (this.model, this.body, this.motor) = (model, body, motor);

        // 挂东西的地方。掌心：z 出掌心，y 沿手指；胸、胯：在关节上，x 朝自己的右手边，y 朝上，z 朝前，跟着身子转，远近大小跟着身材；
        // 脸：两眼中间；桌上：桌面上人坐着、站着的那一点，朝人的前面，每帧照 FigureMotor.TableAt 放。
        public Transform Hook(int side)
        {
            if (hooks[side] != null) return hooks[side];
            if (side == HandProp.Table)
            {
                var top = new GameObject("TableHook") { layer = Layer }.transform;
                top.SetParent(motor.Root, false);
                top.localScale = Vector3.one * (motor.Scale / motor.Root.localScale.y);
                return hooks[side] = top;
            }
            var (name, bone) = side switch { HandProp.Left => ("LeftPalm", Bone.LeftHand), HandProp.Right => ("RightPalm", Bone.RightHand), HandProp.Chest => ("ChestHook", Bone.Upper), HandProp.Face => ("FaceHook", Bone.Head), _ => ("HipsHook", Bone.Hips) };
            var back = Turn.Back(model.RestTurn[bone]);
            var hook = new GameObject(name) { layer = Layer }.transform;
            hook.SetParent(body.Bones[bone], false);
            hook.localRotation = back;
            if (side <= HandProp.Right)
            {
                var fingers = side == HandProp.Left ? Vector3.left : Vector3.right;      // T 姿时手指朝外，掌心朝下
                hook.localPosition = back * (fingers * 0.085f + Vector3.down * 0.012f) / model.BaseScale;
                hook.localRotation *= Quaternion.LookRotation(Vector3.down, fingers);
            }
            else if (side == HandProp.Face) hook.localPosition = back * model.HeadToEyes / model.BaseScale;      // 东西有多大就多大
            else hook.localScale = Vector3.one * model.Size;
            return hooks[side] = hook;
        }

        // 每帧在 motor.Step 之后调。
        public void Step(float dt)
        {
            Offer(dt);
            if (motor.Pose != Motions.Umbrella) Want(motor.Pose.Held);      // 伞归 Shelter
            Want(motor.Carried);
            Want(motor.Doing);
            if (motor.Tabled && hooks[HandProp.Table] != null) hooks[HandProp.Table].SetPositionAndRotation(motor.TableAt, motor.TableTurn);
            foreach (var (h, prop) in props)
            {
                if (prop == null) continue;
                var show = motor.Shows(h);
                if (prop.Root.gameObject.activeSelf != show) prop.Root.gameObject.SetActive(show);
                if (show && lines.TryGetValue(h, out var line)) line.Step();
                Shine(prop, show);
            }
            if (worn == null) return;
            leaning = Mathf.MoveTowards(leaning, askew, Straighten * dt);
            worn.Root.localRotation = Quaternion.Euler(-6f, 0f, leaning);
            if (!worn.Root.gameObject.activeSelf) worn.Root.gameObject.SetActive(true);
        }

        // 自己带灯的东西（河灯）拿在手里，照亮捧着它的人。只有大世界里有这种灯。
        void Shine(PropObject prop, bool on)
        {
            if (prop == null || prop.Def.Lamps.Length == 0) return;
            var lamps = OpenWorld.Current?.Sky?.Lamps;
            if (!on || lamps == null)
            {
                if (lit.Remove(prop, out var had) && lamps != null) foreach (var l in had) lamps.Remove(l);
                return;
            }
            if (!lit.TryGetValue(prop, out var own)) lit[prop] = own = PropPool.Lit(new PropPlace { Scale = 1f }, prop.Def);
            for (var i = 0; i < own.Length; i++)
            {
                own[i].Pos = prop.Root.TransformPoint(prop.Def.Lamps[i].Pos);
                lamps.Hang(own[i]);
            }
        }

        void Discard(PropObject prop)
        {
            Shine(prop, false);
            prop?.Dispose();
        }

        // 放 act 的时候用上 id 这件道具，空是照动作自己的。动作写着手里有东西、又没写从几秒到几秒递出去的，这一回把那件换成 id（翻到的那一页、吃的那一口）；
        // 别的是右手里递出去、捡起来的。返回右手是不是拿着它。
        public bool Lend(string id, ActDef act)
        {
            var own = id == null || act == null || act.Lent.y < float.MaxValue ? null : Array.Find(Motions.HeldIn(act, model.Clips.Get(act.Clip)?.Name), h => h.Side <= HandProp.Right);
            if (own != given || gift != id)
            {
                if (given != null) Forget(given);
                if (own != null) Forget(own);
                (given, gift) = (own, id);
            }
            if (own != null) id = null;
            (lent, lending) = (id, act);
            if (id == null) return false;
            if (thing?.Def.Id == id) return true;
            Discard(thing);
            thing = null;
            shown = 0f;
            Bring(id);
            return true;
        }

        // 下次要用时重新读。
        void Forget(HandProp h)
        {
            if (!props.TryGetValue(h, out var prop)) return;
            Discard(prop);
            props.Remove(h);
            lines.Remove(h);
        }

        async void Bring(string id)
        {
            var made = await PropObject.MakeAsync(id, motor.Root, Vector3.zero, 0f);
            if (made == null) return;                            // 没有这件的已经报过错
            if (disposed || lent != id || thing != null)
            {
                made.Dispose();
                return;
            }
            foreach (var t in made.Root.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = Layer;
            made.Root.gameObject.SetActive(false);
            thing = made;
        }

        // 掌心朝天的托着：目录里写了 palm 的照它放，跟着手转；没写的不管手怎么转都是正的，正面朝对方。
        // 别的捏着下沿举起来，正面朝自己，平躺着的本子、钥匙、信立起来看。
        void Offer(float dt)
        {
            if (thing == null) return;
            var hook = Hook(HandProp.Right);
            var show = lent != null && motor.Acting != null && motor.Acting == lending && motor.ActTime >= lending.Lent.x && motor.ActTime < lending.Lent.y;
            if (show && shown <= 0f) palm = hook.forward.y > 0.35f;
            shown = Mathf.MoveTowards(shown, show ? 1f : 0f, dt / Pop);
            var node = thing.Root;
            if (node.gameObject.activeSelf != shown > 0f) node.gameObject.SetActive(shown > 0f);
            Shine(thing, shown > 0f);
            if (shown <= 0f) return;
            node.localScale = Vector3.one * Mathf.SmoothStep(0f, 1f, shown);
            if (palm && thing.Def.Palm is { } rest)
            {
                node.SetPositionAndRotation(hook.position + hook.rotation * Vector3.LerpUnclamped(rest.At, rest.Boy, model.Grasp), hook.rotation * rest.Turn);
                return;
            }
            var size = thing.Def.Size;
            var ahead = motor.Root.forward;
            ahead.y = 0f;
            var turn = Quaternion.LookRotation(palm ? ahead : -ahead);
            var at = hook.position + hook.rotation * ((palm ? Palm : Tips) * motor.Scale);
            if (palm)
            {
                // 立不住的放倒：又高又细的横在掌心上，薄的仰面躺着，字朝对方。
                if (size.y > 2.5f * Mathf.Max(size.x, size.z))
                {
                    turn *= Quaternion.Euler(0f, 0f, 90f);
                    at += Vector3.up * (size.x * 0.5f) - turn * Vector3.up * (size.y * 0.5f);
                }
                else if (size.z < 0.35f * Mathf.Min(size.x, size.y))
                {
                    turn = Quaternion.LookRotation(Vector3.up, -ahead);
                    at += Vector3.up * (size.z * 0.5f) + ahead * (size.y * 0.5f);
                }
            }
            else if (size.y < 0.045f && size.y < 0.35f * Mathf.Min(size.x, size.z))
            {
                turn = Quaternion.LookRotation(Vector3.down, -ahead);
                at.y += size.z * 0.5f - 0.02f;
            }
            else at.y -= 0.012f;
            node.SetPositionAndRotation(at, turn);
        }

        void Want(HandProp[] held)
        {
            foreach (var h in held) if (!props.ContainsKey(h)) Fetch(h);
        }

        // 后台读，不卡这一帧。
        async void Fetch(HandProp h)
        {
            props[h] = null;
            var id = Resolve(h);
            var at = h.Side <= HandProp.Right ? Vector3.LerpUnclamped(h.At, h.Boy, model.Grasp) : model.Male ? h.Boy : h.At;
            if (h.Laid) at *= model.Size;                        // 桌上的只有远近跟着身材，东西还是那么大
            var prop = await PropObject.MakeAsync(id, Hook(h.Side), at, 0f, h.Scale);
            if (prop == null) return;                            // 没有这件的已经报过错
            if (disposed || id != Resolve(h) || props.TryGetValue(h, out var had) && had != null)      // 读的时候换了别的
            {
                prop.Dispose();
                return;
            }
            prop.Root.localRotation = h.Turn;
            foreach (var t in prop.Root.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = Layer;
            if (FishingLine.On(prop) is { } line) lines[h] = line;
            prop.Root.gameObject.SetActive(false);
            props[h] = prop;
        }

        // 动作表里写的是哪一件（自己的手机换成实际那台）。
        string Listed(HandProp h) => h.Id == HandProp.Own ? Motions.PhoneOf(model.Data.look) : h.Id;

        string Resolve(HandProp h) => h == given ? gift : swaps.TryGetValue(Listed(h), out var to) ? to : Listed(h);

        // 动作表里的 from 换成 to 拿在手上（装备的武器、正在吃的那样东西）；to 是 null 换回原来的。
        public void Swap(string from, string to)
        {
            if ((swaps.TryGetValue(from, out var now) ? now : null) == to) return;
            if (to == null) swaps.Remove(from);
            else swaps[from] = to;
            foreach (var h in new List<HandProp>(props.Keys))
                if (Listed(h) == from) Forget(h);
        }

        // 动作表里叫 id 的那一件实际拿着的东西，露着的优先；还没读好是 null。
        public PropObject Prop(string id)
        {
            if (canopy != null && (canopy.Def.Id == id || Grip?.Id == id)) return canopy;
            PropObject found = null;
            foreach (var (h, prop) in props)
                if (prop != null && Listed(h) == id && (found == null || prop.Root.gameObject.activeSelf)) found = prop;
            return found;
        }

        // ---------------------------------------------------------------- 戴在脸上的

        // 面具：原点在下沿的正中间。提高一点、伸到刘海外面，小孩的面具大人戴着只遮得住上半张脸。
        static readonly Vector3 Brow = new Vector3(0f, -0.034f, 0.06f);
        const float Straighten = 40f;                            // 扶正的时候每秒转几度
        string mask;                                             // 戴着哪一件（道具目录里的），没戴是 null
        PropObject worn;                                         // 还在读的时候是 null
        float askew, leaning;                                    // 该歪几度、这会儿歪几度，正的往自己的左边倒

        // 戴上、摘下（null）；已经戴着的，只把它扶正、推歪。
        public void Wear(string id, float lean)
        {
            askew = lean;
            if (mask == id) return;
            (mask, leaning) = (id, lean);
            worn?.Dispose();
            worn = null;
            if (id != null) Don(id);
        }

        async void Don(string id)
        {
            var made = await PropObject.MakeAsync(id, Hook(HandProp.Face), Brow, 0f);
            if (made == null) return;                            // 没有这件的已经报过错
            if (disposed || mask != id || worn != null)
            {
                made.Dispose();
                return;
            }
            foreach (var t in made.Root.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = Layer;
            made.Root.gameObject.SetActive(false);
            worn = made;
        }

        // ---------------------------------------------------------------- 伞

        const float Unfurl = 0.3f, Furl = 0.2f;                  // 撑开、收拢各用多久，秒
        public string Umbrella;                                  // 该撑哪一把（道具目录里的），没撑是 null
        PropObject canopy;
        string fetching;                                         // 正在读的那一把；没有这件的也一直记着，不再读
        float spread;                                            // 撑开几成

        // 动作表里撑伞那个姿势怎么拿伞。摆着这个姿势、外面又没说是哪一把的，就是它写的那把。
        static HandProp Grip => Motions.Umbrella.Held.Length > 0 ? Motions.Umbrella.Held[0] : null;
        string Wanted => Grip == null ? null : Umbrella ?? (motor.Pose == Motions.Umbrella ? Grip.Id : null);

        // 每帧在 motor.Step 之前调：胳膊该不该举着。刚放到那里的一出来就撑着。
        public void Raise()
        {
            var up = canopy != null && canopy.Def.Id == Wanted && motor.Spare;
            if (motor.Fresh) spread = up ? 1f : 0f;
            motor.Umbrella = up || spread > 0f;
        }

        // 每帧在 motor.Step 之后调，远处也要：伞那么大，隔着一条街都看得见。胳膊举起来了才撑开，收拢了胳膊才放下；换手的时候从这边递到那边。
        public void Shelter(float dt)
        {
            var id = Wanted;
            if (canopy != null && id != null && canopy.Def.Id != id && spread <= 0f)
            {
                canopy.Dispose();
                canopy = null;
            }
            if (canopy == null)
            {
                if (id != null && id != fetching) Unpack(id);
                return;
            }
            if (canopy.Def.Id != id || !motor.Spare) spread = Mathf.Max(0f, spread - dt / Furl);
            else if (motor.Aloft > 0.7f) spread = Mathf.Min(1f, spread + dt / Unfurl);
            var (at, turn) = Hilt(motor.Passed < 1f ? HandProp.Right : HandProp.Left);
            if (motor.Passed is > 0f and < 1f and var passed)
            {
                // 半道上两只胳膊一只正放下、一只刚抬起来，手往哪边歪都不算数：伞照举稳了的样子立着递过去。
                var (to, by) = Hilt(HandProp.Left);
                var stands = Quaternion.Slerp(Stands(HandProp.Right), Stands(HandProp.Left), passed);
                (at, turn) = (Vector3.Lerp(at, to, passed), Quaternion.Slerp(Quaternion.Slerp(turn, by, passed), stands, Mathf.SmoothStep(0f, 1f, Mathf.Min(passed, 1f - passed) * 5f)));
            }
            var node = canopy.Root;
            var size = motor.Scale / motor.Root.localScale.y * Grip.Scale;
            // 镜头钻到伞面跟前时不画，免得糊住整个画面。
            var show = spread > 0f && (at + turn * Vector3.up * (0.6f * size) - FigureLight.Eye).sqrMagnitude > 0.42f;
            if (node.gameObject.activeSelf != show) node.gameObject.SetActive(show);
            if (!show) return;
            node.SetPositionAndRotation(at, turn);
            // 伞面从伞柄上张开，张过头一点再弹回来。
            var back = spread - 1f;
            var open = Mathf.LerpUnclamped(0.06f, 1f, 1f + 2f * back * back * back + back * back);
            node.localScale = new Vector3(open, 1f, open) * size;
        }

        // 伞柄握在这只手里时，伞在世界里的位置和朝向。动作表里写的是右手，左手的对折过来。
        (Vector3 At, Quaternion Turn) Hilt(int side)
        {
            var at = Vector3.LerpUnclamped(Grip.At, Grip.Boy, model.Grasp);
            if (side == HandProp.Left) at.x = -at.x;
            var hook = Hook(side);
            return (hook.TransformPoint(at), hook.rotation * Leans(side));
        }

        // 这只手举稳了的时候，伞在世界里朝哪。
        Quaternion Stands(int side) => motor.Fist(side) * Hook(side).localRotation * Leans(side);

        static Quaternion Leans(int side)
        {
            var turn = Grip.Turn;
            return side == HandProp.Left ? new Quaternion(turn.x, -turn.y, -turn.z, turn.w) : turn;
        }

        async void Unpack(string id)
        {
            fetching = id;
            var made = await PropObject.MakeAsync(id, motor.Root, Vector3.zero, 0f);
            if (made == null) return;                            // 没有这件的已经报过错
            if (fetching == id) fetching = null;
            if (disposed || canopy != null || Wanted != id)
            {
                made.Dispose();
                return;
            }
            foreach (var t in made.Root.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = Layer;
            made.Root.gameObject.SetActive(false);
            canopy = made;
        }

        // 人不画了，手里的东西也收起来：不画的只是身子的网格。
        public void Drop()
        {
            if (canopy != null && canopy.Root != null) canopy.Root.gameObject.SetActive(false);
            if (worn != null && worn.Root != null) worn.Root.gameObject.SetActive(false);
            foreach (var prop in props.Values)
            {
                if (prop == null || prop.Root == null) continue;
                prop.Root.gameObject.SetActive(false);
                Shine(prop, false);
            }
            shown = 0f;
            if (thing == null || thing.Root == null) return;
            thing.Root.gameObject.SetActive(false);
            Shine(thing, false);
        }

        public void Dispose()
        {
            disposed = true;
            foreach (var prop in props.Values) Discard(prop);
            props.Clear();
            Discard(thing);
            canopy?.Dispose();
            worn?.Dispose();
        }
    }

    // 钓竿上的线和浮漂：线从竿尖拉到浮漂，浮漂漂在水面上不跟着竿子晃。模型里的线是斜着的，先套一个架子立起来，拉长就只是一个方向上的缩放。
    sealed class FishingLine
    {
        const float Slack = 0.4f;                                // 竿尖挪出这么远，浮漂才跟过去，米

        readonly Transform cord, bob;
        readonly float length;                                   // 模型里竿尖到浮漂多远
        Vector3 at;                                              // 浮漂在哪，世界坐标
        float? water;
        float last = -1f;

        // 不是钓竿的是 null。
        public static FishingLine On(PropObject rod) => rod.Parts.TryGetValue("A_line", out var line) && rod.Parts.TryGetValue("A_float", out var bob) ? new FishingLine(rod.Root, line, bob) : null;

        FishingLine(Transform rod, Transform line, Transform end)
        {
            var way = end.position - line.position;
            length = way.magnitude / rod.lossyScale.y;
            var along = Quaternion.FromToRotation(Vector3.down, way);
            Transform Frame(Transform part)
            {
                var frame = new GameObject(part.name + "_frame") { layer = part.gameObject.layer }.transform;
                frame.SetParent(rod, false);
                frame.SetPositionAndRotation(part.position, along);
                part.SetParent(frame, true);
                return frame;
            }
            (cord, bob) = (Frame(line), Frame(end));
        }

        // 竿子露着的时候每帧调。
        public void Step()
        {
            var tip = cord.position;
            if (Time.time - last > 0.5f || new Vector2(at.x - tip.x, at.z - tip.z).magnitude > Slack)
            {
                water = FigureLight.Water?.Invoke(tip);
                at = tip;
            }
            last = Time.time;
            var scale = cord.parent.lossyScale.y;
            if (water is float level) at.y = level + 0.006f * Mathf.Sin(last * 1.9f) - 0.12f * Mathf.Max(0f, Mathf.PerlinNoise(last * 0.3f, length) - 0.7f);      // 偶尔往下点一点
            else at = tip + Vector3.down * (length * scale);
            var way = at - tip;
            cord.rotation = Quaternion.FromToRotation(Vector3.down, way);
            cord.localScale = new Vector3(1f, way.magnitude / (length * scale), 1f);
            bob.SetPositionAndRotation(at, Quaternion.identity);
        }
    }
}
