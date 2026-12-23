# -*- coding: utf-8 -*-
import os
PROJ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
# -*- coding: utf-8 -*-
"""压缩连接页垂直间距，让内容一屏放得下（原来底部按钮被切掉）。"""
import io

P = os.path.join(PROJ, "submod", "ARIADNE", "ariadne_panel.rpy")
with io.open(P, encoding="utf-8") as f:
    t = f.read()

# 面板内边距
t = t.replace(u"            xpadding 26\n            ypadding 20\n",
              u"            xpadding 26\n            ypadding 18\n")
# 卡片内边距 11 -> 9
t = t.replace(u"ypadding 11", u"ypadding 9")
# 输入框内边距 5 -> 4（不碰 tone 页按钮的 ypadding 5 写法不同行）
t = t.replace(u"                                    ypadding 5\n", u"                                    ypadding 4\n")
t = t.replace(u"                                        ypadding 5\n", u"                                        ypadding 4\n")
# 去掉两处 null height 2
t = t.replace(u"                                null height 2\n", u"")
# 连接页内 vbox spacing 8 -> 6
t = t.replace(u"                    vbox:\n                        spacing 8\n",
              u"                    vbox:\n                        spacing 6\n")

with io.open(P, "w", encoding="utf-8") as f:
    f.write(t)
print("紧凑化完成")
