#!/usr/bin/env python3
"""把 E2E/MotionLab.cs 截的图拼成带标题的大张。

motion_sheets.py <MotionLab 的输出目录> <放图的目录> [--rows 6] [--small] [--faults] [名字 …]
  --small   每段只留上排四张、缩小，一张大图放四十段，先扫一眼
  --faults  只要量出毛病的那几段
  名字      只要名字、外观或动作文件名里带这几个字的
"""
import argparse, json, pathlib
from PIL import Image, ImageDraw, ImageFont

FONT = "/System/Library/Fonts/Hiragino Sans GB.ttc"
WIDE, HIGH = 240, 340                       # MotionLab 一格多大


def main():
    a = argparse.ArgumentParser()
    a.add_argument("source", type=pathlib.Path)
    a.add_argument("out", type=pathlib.Path)
    a.add_argument("names", nargs="*")
    a.add_argument("--rows", type=int, default=5)
    a.add_argument("--small", action="store_true")
    a.add_argument("--faults", action="store_true")
    a = a.parse_args()
    rows = json.loads((a.source / "report.json").read_text())["rows"]
    if a.faults:
        rows = [r for r in rows if r["faults"]]
    if a.names:
        rows = [r for r in rows if any(n in (r["name"], r["look"], r["clip"]) or n in r["file"] for n in a.names)]
    a.out.mkdir(parents=True, exist_ok=True)
    (across, down, cell) = (4, 10, (120, 170)) if a.small else (1, a.rows, (WIDE * 3 // 4, HIGH * 3 // 4))
    title = ImageFont.truetype(FONT, 13 if a.small else 17)
    each = across * down
    for page in range(0, len(rows), each):
        blocks = [block(a.source / r["file"], r, cell, a.small, title) for r in rows[page:page + each]]
        wide, high = max(b.width for b in blocks), max(b.height for b in blocks)
        sheet = Image.new("RGB", (wide * across, high * ((len(blocks) + across - 1) // across)), "white")
        for i, b in enumerate(blocks):
            sheet.paste(b, (i % across * wide, i // across * high))
        path = a.out / f"{'small' if a.small else 'motions'}-{page // each + 1:02}.jpg"
        sheet.save(path, quality=86)
        print(path, len(blocks))


def block(path, row, cell, small, font):
    whole = Image.open(path)
    picks = [i * row["shots"] // 4 for i in range(4)] if small else range(row["shots"])
    lines = 1 if small else 2
    head = 20 if small else 24
    out = Image.new("RGB", (len(picks) * cell[0], head + lines * cell[1]), "white")
    for x, i in enumerate(picks):
        for y in range(lines):
            part = whole.crop((i * WIDE, y * HIGH, (i + 1) * WIDE, (y + 1) * HIGH))
            out.paste(part.resize(cell, Image.LANCZOS), (x * cell[0], head + y * cell[1]))
    text = f"{row['name']}  {row['clip']}  {row['look']}"
    if not small:
        text += f"  {row['length']:.1f} 秒  " + "；".join(row["faults"])
    ImageDraw.Draw(out).text((4, 2), text, fill="#B3261E" if row["faults"] else "#223", font=font)
    return out


if __name__ == "__main__":
    main()
