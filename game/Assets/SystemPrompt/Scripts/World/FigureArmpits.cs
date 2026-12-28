using System.Collections.Generic;
using UnityEngine;

namespace SystemPrompt.World
{
    // 腋下骨 armpit_l、armpit_r：抬手时把宽松衣服的袖窿往肩窝里收，不然袖子底下的布从手腕一路连到腰，张成一片蝠翼。
    // 朝向取身子和上臂的正中间，胳膊越抬离肩越近；垂手时一点不动。式子和 art/characters/kit/gusset.py 的 place 一致，两边一起改。
    // 没有宽松上衣的人没有这两根骨头。
    sealed class FigureArmpits
    {
        sealed class Pit
        {
            public Transform Bone;
            public int Arm, Fore;
            public Vector3 Shoulder, Hem, Along, At;       // 站姿里：肩在哪、袖窿离肩多远、上臂指哪（模型坐标）；At、Turn 是骨头在这块布自己的坐标里
            public Quaternion Turn;
            public float Reach, Tight, Most, Still;
        }

        readonly PersonModel model;
        readonly Transform root;                           // 模型那一层：缩放在它上面，坐标才和 T 姿对得上
        readonly Transform[] bones;
        readonly List<Pit> pits = new List<Pit>();

        public FigureArmpits(PersonModel model, Transform root, Transform[] bones)
        {
            this.model = model;
            this.root = bones[Bone.Hips];
            while (this.root.parent != root) this.root = this.root.parent;
            this.bones = bones;
            foreach (var g in model.Data.gussets ?? System.Array.Empty<PersonGusset>())
            {
                var bone = Find(bones[Bone.Upper], g.bone);
                var rest = Find(model.Prefab.transform, g.bone);
                if (bone == null || rest == null)
                {
                    Debug.LogError($"人物 {model.Data.look} 没有腋下骨 {g.bone}");
                    continue;
                }
                var left = g.bone == "armpit_l";
                var p = new Pit
                {
                    Bone = bone, Arm = left ? Bone.LeftArm : Bone.RightArm, Fore = left ? Bone.LeftFore : Bone.RightFore,
                    Shoulder = Unity(g.shoulder), Hem = Unity(g.hem), Along = Unity(g.along).normalized, Tight = g.tight, Most = g.most,
                };
                p.Reach = p.Hem.magnitude;
                p.Still = Far(p, p.Along);
                // T 姿里这块布在哪，骨头就绑在哪。
                Place(p, Quaternion.identity, model.RestAt[p.Arm], model.RestAt[p.Fore], out var at, out var turn);
                var top = model.Prefab.transform;
                p.At = Quaternion.Inverse(turn) * (top.InverseTransformPoint(rest.position) - at);
                p.Turn = Quaternion.Inverse(turn) * (Quaternion.Inverse(top.rotation) * rest.rotation);
                pits.Add(p);
            }
        }

        // 骨头都写好以后。
        public void Step()
        {
            if (pits.Count == 0) return;
            var home = Quaternion.Inverse(root.rotation);
            var chest = home * bones[Bone.Upper].rotation * Quaternion.Inverse(model.RestTurn[Bone.Upper]);
            foreach (var p in pits)
            {
                Place(p, chest, root.InverseTransformPoint(bones[p.Arm].position), root.InverseTransformPoint(bones[p.Fore].position), out var at, out var turn);
                p.Bone.SetPositionAndRotation(root.TransformPoint(at + turn * p.At), root.rotation * (turn * p.Turn));
            }
        }

        // 站姿里的点 x 搬到 at + turn * x。
        static void Place(Pit p, Quaternion chest, Vector3 shoulder, Vector3 elbow, out Vector3 at, out Quaternion turn)
        {
            var along = (Quaternion.Inverse(chest) * (elbow - shoulder)).normalized;
            var near = Mathf.Min(1f, 1f + (Far(p, along) - p.Still) / p.Reach * p.Most);
            turn = chest * Quaternion.Slerp(Quaternion.identity, Quaternion.FromToRotation(p.Along, along), 0.5f);
            at = shoulder + turn * (p.Hem * (near - 1f) - p.Shoulder);
        }

        // 胳膊指着 along 的时候，袖窿离肩多远不碍事。
        static float Far(Pit p, Vector3 along) => Mathf.Min(p.Reach, p.Tight / Mathf.Max(Mathf.Sin(Mathf.Acos(Mathf.Clamp(-along.y, -1f, 1f)) * 0.5f), 0.05f));

        static Vector3 Unity(float[] v) => new Vector3(-v[0], v[2], -v[1]);

        static Transform Find(Transform from, string name)
        {
            if (from.name == name) return from;
            foreach (Transform t in from)
                if (Find(t, name) is Transform hit) return hit;
            return null;
        }
    }
}
