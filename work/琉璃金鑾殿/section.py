"""剖面／立面文字檢視：python section.py x=20 [y0 y1 z0 z1] 或 z=35 / y=14"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.claude/skills/minecraft-bedrock-structure/scripts'))
import numpy as np
from closeup_render import load_structure
src=sys.argv[1]
A,pal=load_structure(src)
X,Y,Z=A.shape
spec=sys.argv[2]
ax,val=spec.split('=');val=int(val)
rng=[int(v) for v in sys.argv[3:7]] if len(sys.argv)>=7 else None
codes={}
def code(k):
    name,st=pal[k]
    if name=='air':return ' .'
    if k not in codes:
        codes[k]='%2s'%(_b36(len(codes)))
    return codes[k]
def _b36(n):
    d='0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ'
    return d[n//62]+d[n%62] if n>=62 else d[n]
if ax=='x':
    y0,y1,z0,z1=rng or (0,Y-1,0,Z-1)
    print('x=%d  rows y %d..%d (top first), cols z %d..%d'%(val,y1,y0,z0,z1))
    print('    '+''.join('%2d'%(z%100) for z in range(z0,z1+1)))
    for y in range(y1,y0-1,-1):print('%3d '%y+''.join(code(int(A[val,y,z])) for z in range(z0,z1+1)))
elif ax=='z':
    y0,y1,x0,x1=rng or (0,Y-1,0,X-1)
    print('z=%d  rows y %d..%d, cols x %d..%d'%(val,y1,y0,x0,x1))
    print('    '+''.join('%2d'%(x%100) for x in range(x0,x1+1)))
    for y in range(y1,y0-1,-1):print('%3d '%y+''.join(code(int(A[x,y,val])) for x in range(x0,x1+1)))
else:
    x0,x1,z0,z1=rng or (0,X-1,0,Z-1)
    print('y=%d  rows z %d..%d, cols x %d..%d'%(val,z0,z1,x0,x1))
    print('    '+''.join('%2d'%(x%100) for x in range(x0,x1+1)))
    for z in range(z0,z1+1):print('%3d '%z+''.join(code(int(A[x,val,z])) for x in range(x0,x1+1)))
for k,c in sorted(codes.items(),key=lambda kv:kv[1]):
    name,st=pal[k]
    s=','.join(f'{a.split(":")[-1]}={b}' for a,b in st.items() if a not in('minecraft:corner',) and b not in (False,))
    print(c,name,s)
