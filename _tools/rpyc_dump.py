# 只读解析 Ren'Py .rpyc，把指定 label 的语句树按顺序打出来
# 用法: python rpyc_dump.py <rpyc> <label名> [最多显示行数]
import sys, pickle, io, zlib, struct

path = sys.argv[1]
target = sys.argv[2] if len(sys.argv) > 2 else None
limit = int(sys.argv[3]) if len(sys.argv) > 3 else 400

data = open(path, 'rb').read()

# rpyc 外包装: "RENPY RPC2" + (slot:int32, start:int32, length:int32)* + slot=0
if data[:10] == b'RENPY RPC2':
    pos = 10
    blob = None
    while pos + 12 <= len(data):
        slot, start, length = struct.unpack('iii', data[pos:pos + 12])
        pos += 12
        if slot == 0:
            break
        if slot == 1:
            blob = data[start:start + length]
    if blob is None:
        print('rpyc 里没有 slot 1')
        sys.exit(1)
    data = blob

try:
    data = zlib.decompress(data)
    print('(已解压)')
except Exception:
    pass

cache = {}


class Node(object):
    def __init__(self, *args, **kwargs):
        self._args = args
        if len(args) == 1 and isinstance(args[0], (str, bytes)):
            self.__dict__['_value'] = args[0]

    def __str__(self):
        v = self.__dict__.get('_value')
        return v if isinstance(v, str) else repr(self.__dict__)

    def __setstate__(self, state):
        if isinstance(state, tuple) and len(state) == 2:
            d, slots = state
            self.__dict__.update(d if isinstance(d, dict) else {})
            if isinstance(slots, dict):
                self.__dict__.update(slots)
        elif isinstance(state, dict):
            self.__dict__.update(state)
        else:
            self.__dict__['_raw'] = state


class Loader(pickle.Unpickler):
    def find_class(self, module, name):
        k = (module, name)
        if k in cache:
            return cache[k]
        cls = type(str(name), (Node,), {'_mod': module, '_name': name})
        cache[k] = cls
        return cls


top = Loader(io.BytesIO(data), encoding='latin-1').load()
print('顶层类型', type(top).__name__)
roots = list(top) if isinstance(top, (tuple, list)) else [top]


def clsname(n):
    return getattr(type(n), '_name', type(n).__name__)


def brief(v, n=90):
    s = v
    if isinstance(s, bytes):
        try:
            s = s.decode('utf-8')
        except Exception:
            s = s.decode('latin-1')
    s = str(s)
    return s[:n]


def label_name(n):
    if clsname(n) != 'Label':
        return None
    return getattr(n, 'name', None)


def find(node, seen=None):
    if seen is None:
        seen = set()
    if node is None or isinstance(node, (int, float, str, bytes, dict)):
        return None
    if isinstance(node, (list, tuple)):
        for x in node:
            r = find(x, seen)
            if r is not None:
                return r
        return None
    if id(node) in seen:
        return None
    seen.add(id(node))
    if label_name(node) == target:
        return node
    for attr in ('block', 'next'):
        v = getattr(node, attr, None)
        if isinstance(v, list):
            for x in v:
                r = find(x, seen)
                if r is not None:
                    return r
        elif v is not None:
            r = find(v, seen)
            if r is not None:
                return r
    return None


def dump(node, depth=0, out=None):
    if out is None:
        out = []
    count = [0]

    def rec(n, d):
        while n is not None and count[0] < limit:
            count[0] += 1
            cn = clsname(n)
            bits = []
            for attr in ('what', 'name', 'target', 'label', 'expression_text', 'msg', 'code'):
                v = getattr(n, attr, None)
                if isinstance(v, (str, bytes, int, float)) and not isinstance(v, bool):
                    bits.append('%s=%s' % (attr, brief(v)))
            out.append('%s%s %s' % ('  ' * d, cn, ' '.join(bits)))
            blk = getattr(n, 'block', None)
            if isinstance(blk, list):
                for x in blk:
                    rec(x, d + 1)
            n = getattr(n, 'next', None)

    rec(node, depth)
    return out


if target is None:
    print('需要 label 名')
    sys.exit(0)

lab = None
for _r in roots:
    lab = find(_r)
    if lab is not None:
        break
if lab is None:
    print('没找到 label:', target)
    names = []
    def collect(n, seen=None):
        if seen is None:
            seen = set()
        if n is None or isinstance(n, (int, float, str, bytes, dict)):
            return
        if isinstance(n, (list, tuple)):
            for x in n:
                collect(x, seen)
            return
        if id(n) in seen:
            return
        seen.add(id(n))
        ln = label_name(n)
        if ln:
            names.append(ln)
        v = getattr(n, 'block', None)
        if isinstance(v, list):
            for x in v:
                collect(x, seen)
        nxt = getattr(n, 'next', None)
        if nxt is not None:
            collect(nxt, seen)
    for _r in roots:
        collect(_r)
    print('该文件里的 label 共', len(names))
    print('含 tinsel/d25 的:', [x for x in names if 'tinsel' in str(x) or 'd25' in str(x)][:40])
    sys.exit(0)

print('\n===== label %s =====' % target)
for line in dump(lab):
    print(line)

