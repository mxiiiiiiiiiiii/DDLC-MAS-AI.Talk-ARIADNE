import sys, zlib, pickle
p=sys.argv[1]
raw=open(p,"rb").read()
if raw[:1]!=b'\x78':
    raw=zlib.decompress(raw[1:])
class Fake(object):
    def __init__(self,*a,**k):
        self.__dict__["_args"]=a
    def __setstate__(self,s):
        self.__dict__["_state"]=s
    def __setitem__(self,k,v): pass
    def append(self,x): pass
    def __hash__(self): return id(self)
    def __eq__(self,o): return self is o
class U(pickle.Unpickler):
    def find_class(self,m,n):
        if n in ("RevertableDict",): return dict
        if n in ("RevertableList",): return list
        if n in ("RevertableSet",): return set
        return Fake
data=U(__import__("io").BytesIO(raw)).load()
ed=data.get("event_database") if isinstance(data,dict) else None
print("event_database type:", type(ed), "len:", len(ed) if ed is not None else None)
for e in (ed or []):
    st=getattr(e,"_state",None)
    if isinstance(st,tuple) and len(st)==2:
        d=st[1] if isinstance(st[1],dict) else st[0]
    else:
        d=st
    el = st[2] if isinstance(st,tuple) and len(st)>2 else None
    print("---", type(e).__name__)
    if isinstance(st,tuple):
        for i,x in enumerate(st):
            if isinstance(x,dict):
                keys=[k for k in x.keys()]
                print("  dict#",i,keys[:12])
                for k in ("eventlabel","label","prompt"):
                    if k in x: print("   ",k,"=",x[k])
