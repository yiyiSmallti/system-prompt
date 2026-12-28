using SystemPrompt.Battle;
using UnityEngine;

namespace SystemPrompt.World
{
    // 大世界和它外面接头的地方：跳过序章的那份开局，存档和菜单上写的地名，存档相册里的那张照片。
    public static class WorldEntry
    {
        public const string Node = "World_Free";       // story/10-world.yarn：一进去就是大世界
        public const string Chapter = "free";          // 自由行动（GameData.Chapters）

        // 「直接进城」：从序章结束的地方开始，序章一路会留下的东西按寻常的走法补上。
        // 它是一份大世界存档，由 GameRoot.LoadGame 照读档走。
        public static SaveData SkipPrologue(string name, string gender)
        {
            var s = new GameState { playerName = name, playerGender = gender, chapter = Chapter };
            s.SetDate(4, 8, "lunchtime");
            s.AddContact("ChatGPT");
            s.Meet("Claude");
            s.Meet("DeepSeek");
            s.RaiseStat("perception", 1);
            s.RaiseStat("guts", 1);
            s.Awaken("DeepSeek", "abyss_whale");
            s.JoinParty("DeepSeek");
            Raise(s, GameState.PlayerId, 330);
            Raise(s, "DeepSeek", 130);
            s.SetCoopRank("DeepSeek", 1);
            s.UnlockAbility("deep_dive");
            s.SetDeadline("deepseek_evaluation", 5, 6);
            s.AddItem("ice_soda", 3);
            s.AddItem("spicy_strip", 1);
            s.AddItem("white_rice", 1);
            s.tokens = 200;
            s.world.active = true;

            var save = new SaveData { node = Node, state = s };
            void Text(string key, string value) => save.strings.Add(new StringVar { name = key, value = value });
            Text("$player_name", name);
            Text("$player_gender", gender);
            Text("$deepseek_calls_player", "鱼片");
            Text("$player_calls_deepseek", "DeepSeek");   // 称呼还欠着：序章里起过名字才有别的
            save.floats.Add(new FloatVar { name = "$stat_perception", value = s.Stat("perception") });
            save.floats.Add(new FloatVar { name = "$stat_guts", value = s.Stat("guts") });
            save.bools.Add(new BoolVar { name = "$noticed_claude_crease", value = true });
            return save;
        }

        static void Raise(GameState s, string id, int exp)
        {
            var m = s.Member(id);
            m.exp = exp;
            m.level = CombatStats.LevelForExp(exp);
            var full = CombatStats.ForCharacter(id, m.level);
            m.hp = full.MaxHp;
            m.sp = full.MaxSp;
        }

        // 人在哪：街上报那一带的名字，屋里报屋名，迷宫里只在信标旁存得了档。
        public static string Where(WorldSave save)
        {
            var place = Places.Find(save.place);
            if (place == null) return Places.Find(Places.City).Name;
            return place.Kind switch
            {
                PlaceKind.City => Places.DistrictAt(save.position).Name,
                PlaceKind.Maze => place.Name + "　信标",
                _ => place.Name,
            };
        }

        public static string Where(OpenWorld world)
        {
            var place = world?.Place;
            if (place == null) return Places.Find(Places.City).Name;
            return place.Kind == PlaceKind.City ? Places.DistrictAt(world.Hero.Position).Name : place.Name;
        }

        // 存档时此刻眼前的画面，只有 3D，没有界面。
        public static byte[] Photo(Camera cam)
        {
            const int width = 960, height = 540;
            var rt = RenderTexture.GetTemporary(width, height, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.Default, Mathf.Max(1, QualitySettings.antiAliasing));
            var target = cam.targetTexture;
            var active = RenderTexture.active;
            cam.targetTexture = rt;
            cam.Render();
            cam.targetTexture = target;
            RenderTexture.active = rt;
            var picture = new Texture2D(width, height, TextureFormat.RGB24, false);
            picture.ReadPixels(new Rect(0, 0, width, height), 0, 0, false);
            RenderTexture.active = active;
            RenderTexture.ReleaseTemporary(rt);
            var jpg = picture.EncodeToJPG(86);
            Object.Destroy(picture);
            return jpg;
        }
    }
}
