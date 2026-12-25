"""Impulse response, ferrite fracture, and an unforced release."""
from workmodel import *
from designs import library
from collections import Counter
import sys
m=Model(library[int(sys.argv[1]) if len(sys.argv)>1 else 0]);a=m.mesh;m.attach(m.b.fs,2.83)
def failures():
 flags=np.frombuffer(q.read_buffer(cuts),'u4')
 return Counter((a.labels[i],a.labels[j],a.pairs[i,j][3]) for (i,j),key in a.damage.items() if flags[key])
for speed in [0,1,10,30,65]:
 m.reset()
 y=m.initial.copy();ids=np.array(a.parts['ferrite'])
 y[ids[:8],4]=speed
 q.write_buffer(state,0,y)
 v=m.run(320)
 x=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)
 displacement=(x[ids,:3]-a.p[ids]).reshape(24,8,3).mean(1)
 print(speed,v[3,:6],failures().most_common(6),'spread mm',np.ptp(displacement[:,0])*1000,flush=True)
 assert np.isfinite(x).all()
 if speed==0:assert v[73,2]==0
assert v[3,4]>0 and v[3,5]>0
print('PASS')
