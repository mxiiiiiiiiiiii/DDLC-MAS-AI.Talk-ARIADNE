# -*- coding: utf-8 -*-
"""把「详细版」和「简化版」图标合成一个多尺寸 ariadne.ico
16/24/32/48 用简化版（不然文字糊成一坨），64 以上用详细版。"""
import os
import struct
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, "assets")

def load(name, size):
    p = os.path.join(A, name)
    return Image.open(p).convert("RGBA").resize((size, size), Image.LANCZOS)

entries = []
for s in (16, 24, 32, 48):
    entries.append((s, load("icon_small_%d.png" % s, s)))
for s in (64, 128, 256):
    entries.append((s, load("icon_%d.png" % s, s)))

blobs = []
for s, im in entries:
    tmp = os.path.join(A, "_tmp_%d.png" % s)
    im.save(tmp, format="PNG")
    with open(tmp, "rb") as f:
        blobs.append((s, f.read()))
    os.remove(tmp)

out = os.path.join(A, "ariadne.ico")
offset = 6 + 16 * len(blobs)
head = struct.pack("<HHH", 0, 1, len(blobs))
dirs = b""
for s, data in blobs:
    b = 0 if s >= 256 else s
    dirs += struct.pack("<BBBBHHII", b, b, 0, 0, 1, 32, len(data), offset)
    offset += len(data)

with open(out, "wb") as f:
    f.write(head + dirs + b"".join(d for _, d in blobs))

print("已写:", out, os.path.getsize(out), "字节，含尺寸", [s for s, _ in blobs])
