using System;
using UnityEngine;
using UnityEngine.UIElements;

namespace SystemPrompt.UI
{
    // 陪伴生登记: the player's name and gender, which the Yarn script reads as $player_name / $player_gender, and
    // where to begin: the prologue, or past it, loose in the city (WorldEntry.SkipPrologue).
    public sealed class NewGameModal : Modal
    {
        const int MaxNameLength = 8;
        const int GenderRow = 1, OpeningRow = 2, StartRow = 3;

        readonly TextField nameField;
        readonly Label error;
        readonly VisualElement male;
        readonly VisualElement female;
        readonly VisualElement prologue;
        readonly VisualElement city;
        readonly Label openingNote;
        readonly MenuList rows = new MenuList { Styler = ModalParts.StyleRow };
        string gender = "male";
        bool skip;
        bool typing;

        public NewGameModal(GameRoot game) : base(game, "sp-newgame")
        {
            var panel = ModalParts.Panel(Root, "陪伴生登记", "REGISTRATION", "sp-newgame__panel");
            Ui.Text("共生计划 第一期　AI 特别班陪伴生", "sp-newgame__lead", panel, FontKind.Bold);

            var nameRow = ModalParts.Row(panel, "sp-newgame__row");
            Ui.Text("姓名", "sp-newgame__label", nameRow, FontKind.Black);
            nameField = new TextField { maxLength = MaxNameLength };
            nameField.AddToClassList("sp-newgame__field");
            nameField.textEdition.placeholder = $"最多 {MaxNameLength} 个字";
            Fonts.Apply(nameField, FontKind.Bold);
            nameRow.Add(nameField);
            nameField.RegisterCallback<FocusInEvent>(_ => SetTyping(true));
            nameField.RegisterCallback<FocusOutEvent>(_ => SetTyping(false));
            nameField.RegisterValueChangedCallback(_ => error.text = "");

            var genderRow = ModalParts.Row(panel, "sp-newgame__row");
            Ui.Text("性别", "sp-newgame__label", genderRow, FontKind.Black);
            male = Chip(genderRow, "男", () => SetGender("male"));
            female = Chip(genderRow, "女", () => SetGender("female"));

            var openingRow = ModalParts.Row(panel, "sp-newgame__row");
            Ui.Text("开场", "sp-newgame__label", openingRow, FontKind.Black);
            prologue = Chip(openingRow, "序章", () => SetSkip(false));
            city = Chip(openingRow, "直接进城", () => SetSkip(true));
            city.AddToClassList("is-wide");
            openingNote = Ui.Text("", "sp-newgame__note", openingRow, FontKind.Bold);

            error = Ui.Text("", "sp-newgame__error", panel, FontKind.Bold);
            var buttons = Ui.El("sp-newgame__buttons", panel);
            var start = ModalParts.Button(buttons, "登记并开始");
            WorldUi.Hints(panel, "↑↓ 选择　←→ 切换　Enter 确定　Esc 返回", "↑↓ 选择　←→ 切换　A 确定　B 返回");

            rows.Add(nameRow, () => nameField.Focus());
            rows.Add(genderRow, () => SetGender(gender == "male" ? "female" : "male"));
            rows.Add(openingRow, () => SetSkip(!skip));
            rows.Add(start, Submit);
        }

        static VisualElement Chip(VisualElement parent, string text, Action chosen)
        {
            var chip = Ui.El("sp-chip", parent);
            Shape.Backdrop(chip, Shape.Slant(10), Palette.Ink);
            Ui.Text(text, "sp-chip__text", chip, FontKind.Black);
            chip.RegisterCallback<ClickEvent>(e =>
            {
                e.StopPropagation();
                chosen();
            });
            return chip;
        }

        void SetGender(string value)
        {
            if (gender != value) Game.Audio.Sfx("cursor");
            gender = value;
            Light(male, gender == "male");
            Light(female, gender == "female");
        }

        void SetSkip(bool on)
        {
            if (skip != on) Game.Audio.Sfx("cursor");
            skip = on;
            Light(prologue, !skip);
            Light(city, skip);
            openingNote.text = skip ? "4 月 8 日午休，序章当作看过" : "4 月 7 日，转学第一天";
        }

        static void Light(VisualElement chip, bool on)
        {
            chip.EnableInClassList("is-on", on);
            chip.Q<Shape>().Fill(on ? Palette.Green : Palette.Ink.WithAlpha(0.15f));
        }

        void SetTyping(bool on)
        {
            typing = on;
            GameInput.TextEntryActive = on;
        }

        protected override void OnOpen()
        {
            nameField.SetValueWithoutNotify("");
            error.text = "";
            SetGender("male");
            SetSkip(false);
            rows.Select(0, false);
            nameField.schedule.Execute(() => nameField.Focus());
        }

        protected override void OnClose()
        {
            nameField.Blur();
            SetTyping(false);
        }

        static string Validate(string name) => GameData.NameProblem(name, MaxNameLength, "姓名");

        void Submit()
        {
            var name = nameField.value.Trim();
            var problem = Validate(name);
            if (problem != null)
            {
                error.text = problem;
                Game.Audio.Sfx("crack", 0.6f);
                rows.Select(0, false);
                nameField.Focus();
                return;
            }
            var genderLabel = gender == "male" ? "男" : "女";
            var chosenGender = gender;
            var inCity = skip;
            var ask = inCity ? $"以「{name}」（{genderLabel}）登记，跳过序章直接进城？" : $"以「{name}」（{genderLabel}）登记为陪伴生？";
            Game.Confirm.Ask(ask + "\n开始后不能修改。", () =>
            {
                Close();
                if (inCity) Game.StartInCity(name, chosenGender);
                else Game.StartNewGame(name, chosenGender);
            }, null, "开始", "再想想", false);
        }

        public override void HandleInput()
        {
            if (typing)
            {
                // While typing, only Enter (finish the name) and Esc (stop typing) belong to the menu.
                if (GameInput.Consume(Btn.Confirm))
                {
                    nameField.Blur();
                    rows.Select(Validate(nameField.value.Trim()) == null ? StartRow : 0);
                }
                else if (GameInput.Consume(Btn.Cancel)) nameField.Blur();
                return;
            }
            if (GameInput.Consume(Btn.Cancel))
            {
                Game.Audio.Sfx("cursor");
                Close();
                return;
            }
            if (rows.Index == GenderRow)
            {
                if (GameInput.Consume(Btn.Left)) { SetGender("male"); return; }
                if (GameInput.Consume(Btn.Right)) { SetGender("female"); return; }
            }
            if (rows.Index == OpeningRow)
            {
                if (GameInput.Consume(Btn.Left)) { SetSkip(false); return; }
                if (GameInput.Consume(Btn.Right)) { SetSkip(true); return; }
            }
            rows.HandleInput();
        }
    }
}
