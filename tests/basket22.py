# Full-mode loading and unloading of a metal channel using the player handle.
from workmodel import *
from designs import library
import sys
for idx in list(map(int,sys.argv[1:])) or [40,39]:
 m=Model(library[idx]);a=m.mesh;m.attach(m.b.fs,0.)
 params[3,:3]=0.
 bars=a.links[(a.links[:,5]==24)&(a.links[:,7]<-100000)]
 assert len(bars)>100
 ids=-bars[:,7].astype(int)
 i=a.parts['basket'][96+9]
 def readback():
  st=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)
  assert np.isfinite(st).all()
  rest=np.frombuffer(q.read_buffer(grid),'f')[ids+3]
  flags=np.frombuffer(q.read_buffer(cuts),'u4')
  return [round(float(1000*np.linalg.norm(st[i,:3]-a.p[i])),4),round(float(rest.max()),4),len(np.unique(bars[flags[bars[:,1].astype(int)]>0,1]))]
 for pull in (.0001,.009,.025,.065):
  m.reset()
  params[15,3]=i;params[14,3]=45000.
  for j in range(8):
   params[15,:3]=a.p[i]+np.array([0,1,0])*pull*m.b.outer*.001*(j+1)/8
   m.run(12)
  loaded=readback()
  params[15,3]=-1
  m.run(240)
  relaxed=readback()
  print(idx,pull,'mm / plastic work / cuts',loaded,relaxed,flush=True)
  if pull<.001:assert relaxed[1:]==[0,0]
  if pull in (.009,.025):assert relaxed[1]>0 and relaxed[2]==0 and .02<relaxed[0]<loaded[0]
  if pull==.065:assert relaxed[2]>0
