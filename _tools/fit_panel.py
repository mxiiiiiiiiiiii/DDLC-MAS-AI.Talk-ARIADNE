# -*- coding: utf-8 -*-
import os
PROJ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
# -*- coding: utf-8 -*-
"""在「上一版」面板上做最小改动：面板加高 + 卡片/输入框内边距微收，
让内容不再溢出面板底部（按钮戳到外面）。只动尺寸，不动结构。"""
import io

P = os.path.join(PROJ, "submod", "ARIADNE", "ariadne_panel.rpy")
with io.open(P, encoding="utf-8") as f:
    t = f.read()

def rep(old, new, expect):
    global t
    n = t.count(old)
    assert n == expect, (old[:40], n, expect)
    t = t.replace(old, new)

# 1) 面板高度 592 -> 692
rep(u"            xsize 712\n            ysize 592\n",
    u"            xsize 712\n            ysize 692\n", 1)

# 2) 面板内边距 20 -> 16
rep(u"            xpadding 26\n            ypadding 20\n",
    u"            xpadding 26\n            ypadding 16\n", 1)

# 3) 外层 vbox 行距 9 -> 7
rep(u"            vbox:\n                spacing 9\n",
    u"            vbox:\n                spacing 7\n", 1)

# 4) 连接页 vbox 行距 8 -> 6
rep(u"                if ar_ptab == u\"conn\":\n                    vbox:\n                        spacing 8\n",
    u"                if ar_ptab == u\"conn\":\n                    vbox:\n                        spacing 6\n", 1)

# 5) 卡片内边距 11 -> 9
rep(u"                            ypadding 11\n", u"                            ypadding 9\n", 4)

# 6) 输入框内边距 5 -> 4
rep(u"                                    xpadding 10\n                                    ypadding 5\n",
    u"                                    xpadding 10\n                                    ypadding 4\n", 3)

# 7) 去掉两处 null height 2（行距已经由 spacing 控制）
rep(u"                                null height 2\n", u"", 2)

with io.open(P, "w", encoding="utf-8") as f:
    f.write(t)
print("OK")
