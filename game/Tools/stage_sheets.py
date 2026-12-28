#!/usr/bin/env python3
"""把 E2E/StageRun.cs（测试版加 -stage <目录>）拍下的图和台词拼成一页页，量出毛病的标红。

用法：stage_sheets.py <拍图的目录> <输出目录> [--node Prologue_Rooftop] [--cols 4] [--rows 5] [--faults] [--lines]
--faults 只要有毛病的，--lines 只要台词和选项（不要台词之间的走位）。需要 Pillow。
"""
import argparse
import json
import pathlib

from PIL import Image, ImageDraw, ImageFont

FONTS = ("/System/Library/Fonts/Hiragino Sans GB.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc")
KIND = {"Inner": "心里", "Narration": "旁白", "System": "系统", "Screen": "手机", "File": "文件", "Thinking": "思考", "Options": "选项", "Beat": "（演）"}
WIDE, TALL, NOTE = 480, 270, 64


def font(size):
    for path in FONTS:
        if pathlib.Path(path).exists():
            return ImageFont.truetype(path, size)
    raise SystemExit("找不到中文字体")


def wrap(draw, text, face, width, lines):
    out, line = [], ""
    for c in text:
        if draw.textlength(line + c, font=face) > width:
            out.append(line)
            line = ""
            if len(out) == lines:
                return out[:-1] + [out[-1][:-1] + "…"]
        line += c
    return out + [line] if line else out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("shots")
    ap.add_argument("out")
    ap.add_argument("--node")
    ap.add_argument("--cols", type=int, default=4)
    ap.add_argument("--rows", type=int, default=5)
    ap.add_argument("--faults", action="store_true")
    ap.add_argument("--lines", action="store_true")
    a = ap.parse_args()
    shots, out = pathlib.Path(a.shots), pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    book = json.loads((shots / "lines.json").read_text(encoding="utf-8"))
    rows = [r for r in book["rows"] if (not a.node or r["node"] == a.node) and (not a.faults or r["faults"]) and (not a.lines or r["kind"] != "Beat")]
    small, each = font(15), a.cols * a.rows
    for old in out.glob("stage-*.jpg"):
        old.unlink()
    for page in range(0, len(rows), each):
        some = rows[page:page + each]
        sheet = Image.new("RGB", (a.cols * WIDE, (len(some) + a.cols - 1) // a.cols * (TALL + NOTE)), "white")
        draw = ImageDraw.Draw(sheet)
        for i, r in enumerate(some):
            x, y = i % a.cols * WIDE, i // a.cols * (TALL + NOTE)
            sheet.paste(Image.open(shots / r["file"]).resize((WIDE, TALL), Image.LANCZOS), (x, y))
            head = f'{r["file"][:4]} {r["node"].replace("Prologue_", "")} '
            said = KIND.get(r["kind"], "") + (r["who"] or "") + ("：" if r["text"] else "") + r["text"].replace("\n", " ")
            for n, line in enumerate(wrap(draw, head + said, small, WIDE - 10, 2)):
                draw.text((x + 5, y + TALL + 2 + n * 19), line, font=small, fill="black")
            if r["faults"]:
                draw.text((x + 5, y + TALL + 40), wrap(draw, "；".join(r["faults"]), small, WIDE - 10, 1)[0], font=small, fill="red")
                draw.rectangle((x, y, x + WIDE - 1, y + TALL - 1), outline="red", width=3)
        sheet.save(out / f"stage-{page // each + 1:02}.jpg", quality=86)
    print(f"{len(rows)} 张，{(len(rows) + each - 1) // each} 页；有毛病的 {sum(bool(r['faults']) for r in rows)} 张，报错 {len(book['errors'])} 条")
    for r in rows:
        if r["faults"]:
            print(r["file"][:4], r["node"], "；".join(r["faults"]), "｜", (r["who"] or "") + r["text"][:24])
    for e in book["errors"]:
        print("报错：", e.strip().replace("\n", " ⏎ ")[:400])


if __name__ == "__main__":
    main()
