# -*- coding: utf-8 -*-
"""ARIADNE 面板素材 v2 —— DDLC 风：纯白底 + 深色硬描边 + 近直角 + 粉点缀
输出：<PROJ>/assets
"""
import os
PROJ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from PIL import Image, ImageDraw

OUT = os.path.join(PROJ, "assets")
os.makedirs(OUT, exist_ok=True)

S = 4
INK = (33, 31, 32)          # 近黑描边，DDLC 的硬边
WHITE = (255, 255, 255)
PINK = (232, 96, 143)
PINK_D = (197, 63, 108)
GRAY_F = (246, 245, 246)
GRAY_B = (150, 148, 150)


def rr(size, radius, fill, outline=INK, width=2):
    w, h = size
    img = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w * S - 1, h * S - 1], radius=radius * S,
                        fill=fill + (255,),
                        outline=(outline + (255,)) if outline else None,
                        width=int(width * S))
    return img.resize((w, h), Image.LANCZOS)


def save(img, name):
    img.save(os.path.join(OUT, name))
    print("写出", name, img.size)


# 主面板：白底 + 2px 深描边，圆角 3
save(rr((140, 140), 3, WHITE, INK, 2), "panel.png")
# 卡片：白底 + 1px 浅灰
save(rr((120, 120), 2, WHITE, GRAY_B, 1), "card.png")
# 输入框：近白底 + 2px 深描边
save(rr((90, 50), 2, (252, 252, 252), INK, 2), "input.png")

# 主按钮：白底黑边 / 悬停粉底黑边 / 按下深粉
save(rr((90, 46), 3, WHITE, INK, 2), "btn.png")
save(rr((90, 46), 3, PINK, INK, 2), "btn_hover.png")
save(rr((90, 46), 3, PINK_D, INK, 2), "btn_down.png")

# 次按钮：浅灰底 + 1px 灰边 / 悬停粉白
save(rr((90, 42), 2, GRAY_F, GRAY_B, 1), "ghost.png")
save(rr((90, 42), 2, (255, 231, 239), PINK, 1), "ghost_hover.png")

# 页签：选中 = 粉底黑边；未选 = 透明
save(rr((90, 38), 3, PINK, INK, 2), "tab_on.png")
save(Image.new("RGBA", (10, 10), (0, 0, 0, 0)), "tab_off.png")

# 角标
save(rr((100, 40), 3, PINK, INK, 2), "badge.png")
save(rr((100, 40), 3, PINK_D, INK, 2), "badge_hover.png")
