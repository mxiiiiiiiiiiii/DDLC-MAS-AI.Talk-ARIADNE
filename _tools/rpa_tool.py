# 列出 / 抽取 Ren'Py 归档 .rpa 里的文件（RPA-3.0 / 3.2）
# 用法: python rpa_tool.py <rpa> list [关键词]
#       python rpa_tool.py <rpa> get <内部路径> <输出文件>
import sys, zlib, pickle, io, os

rpa = sys.argv[1]
cmd = sys.argv[2]

f = open(rpa, 'rb')
header = f.readline().decode('latin-1').strip()
parts = header.split()
print('头:', header[:60])

if parts[0] not in ('RPA-3.0', 'RPA-3.2'):
    print('未知归档格式')
    sys.exit(1)

offset = int(parts[1], 16)
key = int(parts[2], 16)
f.seek(offset)
index_raw = zlib.decompress(f.read())
idx = pickle.loads(index_raw, encoding='latin-1')

# 3.0: {name: [(offset, length), ...]}  (偏移和长度已 XOR key)
entries = {}
for name, val in idx.items():
    if isinstance(val, list) and val:
        first = val[0]
        if isinstance(first, tuple) and len(first) >= 2:
            off, ln = first[0], first[1]
            entries[name] = (off ^ key, ln ^ key)
        else:
            entries[name] = (0, 0)
    else:
        entries[name] = (0, 0)

if cmd == 'list':
    kw = sys.argv[3].lower() if len(sys.argv) > 3 else None
    names = sorted(entries)
    hits = [n for n in names if (kw is None or kw in n.lower())]
    print('总文件数', len(names), ' 命中', len(hits))
    for n in hits[:80]:
        print('  ', n)
else:
    name = sys.argv[3]
    out = sys.argv[4]
    off, ln = entries[name]
    f.seek(off)
    data = f.read(ln)
    open(out, 'wb').write(data)
    print('抽出', name, len(data), '字节 ->', out)
