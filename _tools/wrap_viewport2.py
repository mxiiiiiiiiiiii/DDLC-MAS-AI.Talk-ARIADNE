# -*- coding: utf-8 -*-
import os
PROJ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
# -*- coding: utf-8 -*-
"""重建用户认可的那一版：面板 676 高 + 内容包一层可滚动 viewport（不做任何额外压缩）。"""
import io

P = os.path.join(PROJ, "submod", "ARIADNE", "ariadne_panel.rpy")
with io.open(P, encoding="utf-8") as f:
    lines = f.read().split(u"\n")

for i, l in enumerate(lines):
    if l.strip() == u"ysize 592":
        lines[i] = l.replace(u"ysize 592", u"ysize 676")
        break

start = None
end = None
for i, l in enumerate(lines):
    if u"# ================================================= 连接页" in l:
        start = i
    if l.strip().startswith(u"timer 0.3 repeat True"):
        end = i
        break
assert start and end, (start, end)

body = lines[start:end]
while body and not body[-1].strip():
    body.pop()

new = [
    u"                viewport:",
    u"                    ysize 546",
    u"                    mousewheel True",
    u"                    draggable True",
    u"                    vbox:",
    u"                        spacing 9",
]
for l in body:
    new.append((u"        " + l) if l.strip() else l)

lines[start:end] = new
with io.open(P, "w", encoding="utf-8") as f:
    f.write(u"\n".join(lines))
print(u"重建完成：676 + viewport 546")
