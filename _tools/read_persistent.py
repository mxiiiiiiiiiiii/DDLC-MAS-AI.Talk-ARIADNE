# 只读分析 MAS 的 persistent（Ren'Py pickle），不执行其中的类
# 用法: python read_persistent.py <persistent 路径> [关键词...]
import sys, zlib, pickle, io, re

path = sys.argv[1]
keys = [k.lower() for k in sys.argv[2:]]

data = open(path, 'rb').read()
head = data[:8]
print('文件大小', len(data), '头部', head)

raw = None
for wbits in (15, -15, 31):
    try:
        raw = zlib.decompress(data, wbits)
        print('zlib 解压成功 wbits=%d -> %d 字节' % (wbits, len(raw)))
        break
    except Exception:
        raw = None
if raw is None:
    raw = data
    print('未压缩，直接当 pickle 读')


class Dummy(object):
    def __init__(self, *a, **k):
        self._args = a
        self._kwargs = k

    def __setstate__(self, state):
        self._state = state


class Dummy(dict):
    __hash__ = object.__hash__

    def __init__(self, *a, **k):
        dict.__init__(self)

    def __setstate__(self, state):
        self._state = state

    def __reduce__(self):
        return (Dummy, ())


class DummyList(list):
    def __setstate__(self, state):
        self._state = state


class DummySet(set):
    def __setstate__(self, state):
        self._state = state


_class_cache = {}


class Loader(pickle.Unpickler):
    def find_class(self, module, name):
        key = (module, name)
        if key in _class_cache:
            return _class_cache[key]
        low = str(name).lower()
        if 'set' in low:
            base = DummySet
        elif 'list' in low or 'tuple' in low:
            base = DummyList
        elif 'dict' in low or 'map' in low:
            base = Dummy
        else:
            base = Dummy
        cls = type(str(name), (base,), {})
        _class_cache[key] = cls
        return cls


try:
    obj = Loader(io.BytesIO(raw), encoding='latin-1').load()
except Exception as e:
    print('unpickle 失败:', repr(e))
    sys.exit(1)

print('顶层类型', type(obj))
if isinstance(obj, Dummy):
    print('顶层是 Dummy，属性', list(getattr(obj, '__dict__', {}).keys())[:10])
    obj = getattr(obj, '_state', obj)

if not isinstance(obj, dict):
    print('顶层不是 dict，无法继续')
    sys.exit(0)

print('键数量', len(obj))
names = sorted([str(k) for k in obj.keys()])
interesting = [n for n in names if any(s in n.lower() for s in
               ('seen', 'event', 'topic', 'christmas', 'tinsel', 'd25', 'affection', 'player'))]
print('\n--- 相关键 ---')
for n in interesting:
    print(' ', n)

def walk(v, depth=0):
    if depth > 3:
        return None
    if isinstance(v, set):
        return sorted([str(x) for x in v])
    if isinstance(v, (list, tuple)):
        return [str(x) for x in v]
    if isinstance(v, dict):
        return {str(k): '...' for k in v.keys()}
    st = getattr(v, '_state', None)
    if st is not None:
        return repr(st)[:300]
    return repr(v)[:200]

print('\n--- 键值抽样 ---')
for n in interesting:
    real = [k for k in obj.keys() if str(k) == n][0]
    v = obj[real]
    if isinstance(v, set):
        items = sorted([str(x) for x in v])
        print('%s: set(%d)' % (n, len(items)))
        hit = [i for i in items if any(k in i.lower() for k in keys)] if keys else items[:15]
        for h in hit[:40]:
            print('    ', h)
    elif isinstance(v, dict):
        ks = [str(k) for k in v.keys()]
        print('%s: dict(%d) ->' % (n, len(ks)), ks[:12])
    else:
        print('%s = %s' % (n, str(walk(v))[:300]))
