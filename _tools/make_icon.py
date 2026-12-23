# -*- coding: utf-8 -*-
"""把 icon_source.png 裁边、补边距，导出多尺寸 png + ariadne.ico"""
import os
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets", "icon_source.png")
OUT_ASSETS = os.path.join(ROOT, "assets")
OUT_UI = os.path.join(ROOT, "submod", "ARIADNE", "ui")

img = Image.open(SRC).convert("RGBA")

# 用 alpha 通道裁出内容边界（没有 alpha 内容时用非白像素）
bbox = img.split()[3].getbbox()
if bbox is None:
    import PIL.ImageChops as C
    bg = Image.new("RGBA", img.size, (255, 255, 255, 255))
    diff = C.difference(img, bg).convert("L").point(lambda v: 255 if v > 12 else 0)
    bbox = diff.getbbox()
print("内容边界:", bbox)
content = img.crop(bbox)

# 放到正方形画布，四周留 8% 呼吸边距
side = int(max(content.size) * 1.16)
canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
canvas.paste(content, ((side - content.width) // 2, (side - content.height) // 2), content)

def rs(size):
    return canvas.resize((size, size), Image.LANCZOS)

sizes = [16, 24, 32, 48, 64, 128, 256, 512]
for s in sizes:
    rs(s).save(os.path.join(OUT_ASSETS, "icon_%d.png" % s))

# 游戏内用：256 的整数倍尺寸给 Ren'Py
rs(256).save(os.path.join(OUT_UI, "icon.png"))

ico_path = os.path.join(OUT_ASSETS, "ariadne.ico")
canvas.resize((256, 256), Image.LANCZOS).save(
    ico_path, format="ICO", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
)
print("已生成:", ico_path)
print("预览:", os.path.join(OUT_ASSETS, "icon_256.png"))
