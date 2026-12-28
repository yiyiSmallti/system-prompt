using System;
using UnityEngine;

namespace SystemPrompt.World
{
    // 一件场景模型里平着的水面，模型自己的坐标：每个高度一个盒子。导入时量好存在模型上（Editor/WorldImporter.cs）。
    public sealed class WaterBoxes : MonoBehaviour
    {
        public Bounds[] Boxes = Array.Empty<Bounds>();
    }
}
