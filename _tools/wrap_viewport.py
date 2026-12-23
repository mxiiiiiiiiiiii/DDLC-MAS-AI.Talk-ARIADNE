# -*- coding: utf-8 -*-
import os
PROJ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
# -*- coding: utf-8 -*-
"""把面板三个页签的内容包进一个可滚动 viewport，避免内容溢出面板底部（按钮戳到外面）。"""
import io, re

P = os.path.join(PROJ, "submod", "ARIADNE", "ariadne_panel.rpy")
with io.open(P, encoding="utf-8") as f:
    lines = f.read().split(u"\n")

# 1) 面板高度 592 -> 640
for i, l in enumerate(lines):
    if l.strip() == u"ysize 592":
        lines[i] = l.replace(u"ysize 592", u"ysize 640")
        break

# 2) 定位内容区：从「连接页」注释到 screen 内的 timer 之前
start = None
end = None
for i, l in enumerate(lines):
    if u"# ================================================= 连接页" in l:
        start = i
    if l.strip().startswith(u"timer 0.3 repeat True"):
        end = i
        break
assert start is not None and end is not None, (start, end)

body = lines[start:end]
# 去掉尾部空行，保留内容
while body and not body[-1].strip():
    body.pop()

new_body = []
new_body.append(u"                viewport:")
new_body.append(u"                    ysize 500")
new_body.append(u"                    mousewheel True")
new_body.append(u"                    draggable True")
new_body.append(u"                    vbox:")
new_body.append(u"                        spacing 9")
for l in body:
    new_body.append((u"        " + l) if l.strip() else l)

lines[start:end] = new_body

with io.open(P, "w", encoding="utf-8") as f:
    f.write(u"\n".join(lines))
print("viewport 包装完成，行数", len(lines))
