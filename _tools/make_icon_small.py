# -*- coding: utf-8 -*-
"""为 16/24/32 这类极小尺寸画一个简化版图标（去掉三行诗，只留框 + 绿火花），
否则文字在 16px 会糊成一团。"""
import os
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_ASSETS = os.path.join(ROOT, "assets")
OUT_UI = os.path.join(ROOT, "submod", "ARIADNE", "ui")

INK = (33, 31, 32, 255)
PINK = (232, 96, 143, 255)
GREEN = (74, 160, 84, 255)

S = 8          # 超采样倍数
N = 256 * S

def sc(*v):
    return [x * S for x in v]

img = Image.new("RGBA", (N, N), (0, 0, 0, 0))
d = ImageDraw.Draw(img)

# 气泡外框（深色）
d.rectangle(sc(28, 36, 202, 172), fill=INK)
# 气泡内层（粉色）
d.rectangle(sc(44, 52, 186, 156), fill=PINK)
# 小尾巴
d.polygon([(52 * S, 172 * S), (92 * S, 172 * S), (52 * S, 210 * S)], fill=INK)

# 三行诗的简化：三条白色短横线（极简，小尺寸也不糊）
for i, y in enumerate((78, 104, 130)):
    w = 118 if i < 2 else 96
    d.rectangle(sc(64, y, 64 + w, y + 9), fill=(255, 255, 255, 255))

# 右上角绿色像素火花
for (x, y) in [(176, 30), (190, 42), (204, 30), (190, 58), (218, 54), (176, 66), (232, 42)]:
    d.rectangle(sc(x, y, x + 14, y + 14), fill=GREEN)

# 主体收进画布，保持和正式图标一样的边距
bbox = img.split()[3].getbbox()
body = img.crop(bbox)
side = int(max(body.size) * 1.16)
canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
canvas.paste(body, ((side - body.width) // 2, (side - body.height) // 2), body)

for s in (16, 24, 32, 48, 56, 96):
    canvas.resize((s, s), Image.LANCZOS).save(os.path.join(OUT_ASSETS, "icon_small_%d.png" % s))
print("简化版已生成")
