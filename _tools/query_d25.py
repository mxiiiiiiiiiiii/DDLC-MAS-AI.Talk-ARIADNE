# -*- coding: utf-8 -*-
import os
PROJ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
# 查询 persistent 里的 D25/圣诞相关话题状态
import sys, zlib, pickle, io, re

path = os.path.join(os.environ["APPDATA"], "RenPy", "Monika After Story", "persistent")
raw = zlib.decompress(open(path, 'rb').read())


class Dummy(dict):
    __hash__ = object.__hash__

    def __init__(self, *a, **k):
        dict.__init__(self)

    def __setstate__(self, state):
        self._state = state


class DummyList(list):
    def __setstate__(self, state):
        self._state = state


class DummySet(set):
    def __setstate__(self, state):
        self._state = state


cache = {}


class Loader(pickle.Unpickler):
    def find_class(self, module, name):
        k = (module, name)
        if k in cache:
            return cache[k]
        low = str(name).lower()
        base = DummySet if 'set' in low else (DummyList if ('list' in low or 'tuple' in low) else Dummy)
        cls = type(str(name), (base,), {})
        cache[k] = cls
        return cls


p = Loader(io.BytesIO(raw), encoding='latin-1').load()
p = getattr(p, '_state', p)
print('键数', len(p))

aff = p.get('_mas_affection')
print('好感:', aff)

PAT = re.compile(r'd25|christmas|tinsel|tree|deco|ornament', re.I)

def show_set(key):
    v = p.get(key)
    if v is None:
        print(key, '= None'); return
    items = [str(x) for x in v] if isinstance(v, (set, list, tuple)) else [str(v)]
    hits = sorted([i for i in items if PAT.search(i)])
    print('\n%s 共 %d 项，命中 %d：' % (key, len(items), len(hits)))
    for h in hits:
        print('   ', h)

for k in ('_seen_ever', 'monika_said_topics', 'random_seen', 'monika_topic', 'current_monikatopic',
          'flagged_monikatopic', 'event_list'):
    show_set(k)

print('\n--- _mas_event_init_lockdb 里命中的键 ---')
lock = p.get('_mas_event_init_lockdb')
if isinstance(lock, dict):
    hits = sorted([str(k) for k in lock.keys() if PAT.search(str(k))])
    for h in hits:
        print('   ', h)
    print('命中', len(hits), '/', len(lock))
