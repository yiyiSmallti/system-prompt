using System.Collections.Generic;
using SystemPrompt.World;
using UnityEngine;
using Engine = SystemPrompt.World.Quests;

namespace SystemPrompt.UI
{
    // Guide 的数据从哪来：任务引擎、人物、商店、礼物。界面里只有这个文件碰那几个模块。
    public static partial class Guide
    {
        static IReadOnlyList<QuestDef> AllQuests => Content.Quests;
        static IReadOnlyList<NpcDef> AllNpcs => Content.Npcs;

        public static Engine Quests(GameRoot game) => Engine.Of(game);

        // 别的模块等着界面来接的几处；离开大世界时摘掉，免得留着旧的。
        static void Hook(WorldScreen screen, OpenWorld world)
        {
            world.Lines = screen;
            world.Snap = screen.Photo.OpenAt;
            Shops.Opener = screen.Shop.Run;
            Engine.BoardOpener = screen.Board.Open;
        }

        static void Unhook(OpenWorld world)
        {
            world.Lines = null;
            world.Snap = null;
            Shops.Opener = null;
            Engine.BoardOpener = null;
        }

        // 这间屋子是哪家店；这个点上摆的是哪个摊。
        static ShopDef ShopIn(string room) => Shops.Find(room);
        static ShopDef ShopAt(OpenWorld world, string place, Spot spot)
        {
            if (world.Place != null && world.Place.Id == place) return Counter.ShopAt(world, spot);
            foreach (var shop in Content.Shops)
                if (shop.Id == spot.Id || shop.Id == OpenWorld.NameOf(spot)) return shop;
            return null;
        }

        public static bool IsOpen(ShopDef shop, string slot) => Shops.IsOpen(shop, slot);
        public static string Hours(ShopDef shop) => Shops.Hours(shop) is var hours && hours == "全天" ? "全天营业" : hours;

        // 今天还剩几份：-1 不限，0 卖完了。
        public static int Left(GameRoot game, ShopDef shop, ShopItem item) => Shops.Left(game.State, shop, item);
        public static bool Buy(GameRoot game, ShopDef shop, ShopItem item, int count) => Shops.Buy(game.State, shop, item, count);
        // 店家肯收的东西和收购价；手里能卖几个（身上穿着的不算）。
        public static IEnumerable<(ItemDef Item, int Price)> Sellable(GameRoot game, ShopDef shop) => Shops.Sellable(game.State, shop);
        public static int Spare(GameRoot game, ItemDef item) => Shops.Spare(game.State, item);
        public static bool Sell(GameRoot game, ShopDef shop, ItemDef item, int count) => Shops.Sell(game.State, shop, item, count);

        // 身边能收礼物的人；今天还收不收；名字旁边写什么。
        public static List<string> Takers(OpenWorld world) => Gifts.Near(world);
        public static bool CanGift(GameRoot game, string who) => !Gifts.Given(game.State, who);
        public static string GiftNote(GameRoot game, string who) => Gifts.Note(game.State, who);

        // 送出去；背包关上以后由她自己说一句。
        public static bool Gift(OpenWorld world, ItemDef item, string who)
        {
            var line = Gifts.Give(world.Game, item.Id, who);
            if (line == null) return false;
            Thank(world, item, who, line, Gifts.Face(who, item.Id)).Forget();
            return true;
        }

        // 自拍时能摆的动作（FigureMotions 里的名字）；第一个是不摆。
        public static readonly (string Id, string Name)[] Poses =
        {
            (null, "站着"), ("peace", "比耶"), ("wave", "挥手"), ("thumbsup", "竖拇指"), ("cheer", "欢呼"), ("clap", "鼓掌"), ("think", "托下巴"), ("shrug", "摊手"), ("stretch", "伸懒腰"), ("bow", "鞠躬"),
        };

        static async Awaitable Thank(OpenWorld world, ItemDef item, string who, string line, string face)
        {
            while (world.Game.ModalOpen && !world.Gone) await Awaitable.NextFrameAsync();
            if (world.Gone) return;
            // 先递过去，接住了才开口。
            if (!world.Hero.Seated && world.FindFigure(who) is IFigure to) world.Hero.Face(to.Root.position);
            world.Hero.Figure.Play("give", item.Id);
            await Anim.Wait(Motions.Hit("give"));
            if (world.Gone) return;
            var said = world.Say(line, LineKind.Speech, who);
            world.FindFigure(who)?.Face(face);      // Say 一开口先换回平常的脸，表情要在它后面给
            await said;
        }
    }
}
