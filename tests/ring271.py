"""Measure permanent annular buckling from actual drive, in sectors per radius."""
from workmodel import *
from designs import library,replace
import sys
for arg in sys.argv[1:] or ['40,4','40,24','40,40','39,55']:
 index,V=map(int,arg.split(','))
 b=replace(library[index],cone=1)
 m=Model(b);a=m.mesh;m.attach(b.fs,V)
 cone=np.array(a.parts['cone']).reshape(9,48)
 for j in range(40):
  v=m.run(48)
  x=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)
  d=np.frombuffer(q.read_buffer(stats,572000*16,432*16),"f").reshape(9,48,4)[:,:,1]
  assert np.allclose(d,x[cone,11])
  p=x[cone,:3]
  t=np.diff(p,axis=0);t/=np.maximum(np.linalg.norm(t,axis=2,keepdims=True),1e-10)
  bend=np.linalg.norm(np.diff(t,axis=0),axis=2)
  assert np.isfinite(bend).all()
  if j%4==3 or (d>.01).any():
   print(arg,j+1,round(v[0,6]*1000,2),int(v[73,2]),'bend',np.round(bend.mean(1),3),'scar',(d>.01).sum(1),flush=True)
  if v[73,2]>1200:break
  if V<=4:assert d.max()==0 and not v[73,2]
  if j==19 and (index,V) in [(40,24),(39,55)]:
   rings=(d>.01).sum(1)
   assert rings.max()>=44 and np.partition(rings,-2)[-2]<12,rings
