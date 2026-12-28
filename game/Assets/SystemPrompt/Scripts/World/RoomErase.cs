using UnityEngine;

namespace SystemPrompt.World
{
    // 凌晨三点，房间从远到近一块块消失，只剩主角往下掉（剧本里的 <<crumble 秒>>，OpenWorld.Crumble）。
    //   var e = new RoomErase(sky);
    //   e.Left(中心, 还留着几米)      每帧给，由远到近
    //   e.Fall(dt)                    四周的碎格往上飘
    //   e.Bare()                      房间已经整个收走了，不用再抹，只留那片深水
    //   e.Dispose()                   天、镜头都换回去
    sealed class RoomErase
    {
        static readonly int Erase = Shader.PropertyToID("_Erase"), Fallen = Shader.PropertyToID("_VoidFall");

        readonly WorldSky sky;
        readonly Material wipe = WorldSky.Load("RoomErase"), deep = WorldSky.Load("RoomVoid");
        float fall;

        public RoomErase(WorldSky sky)
        {
            this.sky = sky;
            sky.Drown(deep, wipe);
        }

        public void Left(Vector3 centre, float metres) => wipe.SetVector(Erase, new Vector4(centre.x, centre.y, centre.z, metres));

        public void Fall(float layers)
        {
            fall += layers;
            Shader.SetGlobalFloat(Fallen, fall);
        }

        public void Bare() => sky.Drown(deep, null);

        public void Dispose()
        {
            if (sky != null) sky.Drown(null, null);
            Object.Destroy(wipe);
            Object.Destroy(deep);
        }
    }
}
