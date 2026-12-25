"""Measure individual paper fibres during a real workbench spring pull."""
from workmodel import *
from designs import library, replace
import sys
for index in map(int,sys.argv[1:] or [40,39]):
 b=replace(library[index],cone=1);m=Model(b);a=m.mesh;m.attach(b.fs,2.83)
 cone=np.array(a.parts["cone"]).reshape(9,48)
 edges=[]
 for row in range(9):
  for j in range(48):
   i=cone[row,j]
   for dr,dj in [(0,1),(1,0),(1,1),(1,-1)]:
    if row+dr<9:
     k=cone[row+dr,(j+dj)%48];edges.append((i,k,a.damage[min(i,k),max(i,k)]))
 i,j,c=np.asarray(edges).T
 span=np.linalg.norm(a.p[i]-a.p[j],axis=1)
 def sample():
  x=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)
  cut=np.frombuffer(q.read_buffer(cuts),'u4')[c]!=0
  strain=np.linalg.norm(x[i,:3]-x[j,:3],axis=1)/span-1
  assert np.isfinite(strain).all()
  return np.round([100*strain[~cut].max(),100*np.percentile(strain[~cut],99),cut.sum(),x[cone,7].max()],4)
 v=m.run(384);print(index,'play max%, p99%, tears, crease',sample(),flush=True)
 assert not v[73,2] and sample()[3]==0
 params[0,1]=0.;params[3,:3]=0.
 pick=cone[5,22]
 for grip,mm in [(14000,3),(14000,6),(14000,12),(1e6,40)]:
  m.reset();params[15,3]=pick;params[14,3]=grip
  for h in range(6):
   params[15,:3]=a.p[pick]+[0,0,-mm*.001*(h+1)/6]
   m.run(24)
  load=sample()
  params[15,3]=-1;m.run(256)
  released=sample()
  print(index,grip,mm,load,released,flush=True)
  assert load[0]<2.5 and released[0]<1.
  if mm<=6:assert not released[2]
  if mm==6:assert released[3]>.05
  if mm==40:assert released[2]>0
print('PASS')
