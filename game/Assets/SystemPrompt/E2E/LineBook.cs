#if UNITY_EDITOR || SP_E2E
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using SystemPrompt.World;
using UnityEngine;

namespace SystemPrompt.E2E
{
    // 一句话一张图的册子：StageRun（序章）和 QuestLab 的 film（大世界的对话）都往里记。每张图带着那句话、镜头、在场的人，
    // 再量一遍说话的人看不看得见、有没有人叠着、谁摊着两臂。存成 lines.json，由 game/Tools/stage_sheets.py 拼成一页页。
    sealed class LineBook
    {
        const int Wide = 800, High = 450;

        [Serializable] public sealed class Person { public string name, look, pose, act; public bool walking; public float x, y, z, yaw, sx, sy; }

        [Serializable] public sealed class Row
        {
            public string file, node, scene, kind, who, text;
            public float at;
            public Vector3 lens, aim;
            public float fov, ms;                // ms：这一句停着时一帧平均多少毫秒
            public List<Person> people = new List<Person>();
            public List<string> faults = new List<string>();
        }

        [Serializable] sealed class Pages { public List<Row> rows = new List<Row>(); public List<string> errors = new List<string>(); }

        readonly Pages pages = new Pages();
        readonly string dir;
        readonly RenderTexture small = new RenderTexture(Wide, High, 0);
        readonly Texture2D flat = new Texture2D(Wide, High, TextureFormat.RGB24, false);

        public LineBook(string dir)
        {
            this.dir = dir;
            Directory.CreateDirectory(dir);
        }

        public List<Row> Rows => pages.rows;
        public List<string> Errors => pages.errors;
        public bool Clean => Errors.Count == 0 && Rows.All(r => r.faults.Count == 0);

        // 画完一帧以后（WaitForEndOfFrame）再叫。
        public Row Shoot(string node, string scene, string kind, string who, string text)
        {
            var row = new Row { file = $"{Rows.Count + 1:0000}.jpg", node = node, scene = scene, kind = kind, who = who, text = text, at = Time.realtimeSinceStartup };
            var full = ScreenCapture.CaptureScreenshotAsTexture();
            Graphics.Blit(full, small);
            RenderTexture.active = small;
            flat.ReadPixels(new Rect(0, 0, Wide, High), 0, 0);
            RenderTexture.active = null;
            UnityEngine.Object.Destroy(full);
            File.WriteAllBytes(Path.Combine(dir, row.file), flat.EncodeToJPG(84));
            Rows.Add(row);
            if (Rows.Count % 20 == 0) Save();
            return row;
        }

        public void Save() => File.WriteAllText(Path.Combine(dir, "lines.json"), JsonUtility.ToJson(pages, true));

        // 在场的人各在哪、摆着什么姿势。
        public static void Cast(Row row, Camera lens, IReadOnlyList<(string Name, Figure Body, Vector3 At, string Pose, bool Walking)> cast)
        {
            row.lens = lens.transform.position;
            row.aim = lens.transform.forward;
            row.fov = lens.fieldOfView;
            foreach (var (name, f, at, pose, walking) in cast)
            {
                var head = lens.WorldToViewportPoint(f.Eyes);
                row.people.Add(new Person
                {
                    name = name, look = f.Look, pose = pose, act = f.Playing, walking = walking, yaw = f.Root.eulerAngles.y,
                    x = at.x, y = at.y, z = at.z, sx = head.z > 0f ? head.x : -1f, sy = head.z > 0f ? 1f - head.y : -1f,
                });
                if (Spread(f)) row.faults.Add($"{name} 摊着两臂，没有姿势（{pose}）");
            }
            for (var i = 0; i < cast.Count; i++)
                for (var j = i + 1; j < cast.Count; j++)
                {
                    var off = cast[i].At - cast[j].At;
                    if (new Vector2(off.x, off.z).magnitude < 0.3f && Mathf.Abs(off.y) < 0.8f) row.faults.Add($"{cast[i].Name} 和 {cast[j].Name} 叠在一起");
                }
        }

        // 说话的人的脸该看得见。top：对白框的顶在屏幕的几成高；aside：剧本点名的空镜头，人在画外说话不算毛病。
        public static void Face(Row row, Camera lens, Vector3 eyes, float top, bool aside)
        {
            var at = lens.WorldToViewportPoint(eyes);
            var chin = lens.WorldToViewportPoint(eyes + Vector3.down * 0.12f);
            if (aside && (at.z <= 0f || at.x < 0f || at.x > 1f || at.y < 0f || at.y > 1f)) return;
            if (at.z <= 0f || at.x < 0.03f || at.x > 0.97f || at.y < 0f || at.y > 1f) row.faults.Add($"说话的人不在画面里（{at.x:0.00}，{1f - at.y:0.00}）");
            else if (1f - chin.y > top) row.faults.Add($"说话的人的脸被对白框盖住（下巴 {1f - chin.y:0.00}，框顶 {top:0.00}）");
            if (Physics.Linecast(lens.transform.position, eyes, out var hit, 1 << 8, QueryTriggerInteraction.Ignore) && Vector3.Distance(hit.point, eyes) > 0.25f)
                row.faults.Add($"说话的人被 {hit.collider.name} 挡住");
        }

        // 没有动作可放时身子是两臂平伸的。
        static bool Spread(Figure f)
        {
            bool Out(int upper, int hand)
            {
                var arm = f.Joint(hand).position - f.Joint(upper).position;
                return Mathf.Abs(arm.y) < 0.10f && arm.magnitude > 0.27f * f.Height;
            }
            return Out(7, 9) && Out(11, 13);
        }
    }
}
#endif
