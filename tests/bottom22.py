from workmodel import *
from designs import library
import sys
for idx in list(map(int,sys.argv[1:])) or [40,39]:
 m=Model(library[idx]);a=m.mesh
 m.attach(max(8,m.b.fs*.5),18)
 ids=np.asarray(a.parts['lead']).reshape(2,48)
 lengths=np.linalg.norm(np.diff(a.p[ids],axis=1),axis=2)
 print(idx,'free braid mg',1e6*a.mass[ids[:,12:]].sum(),flush=True)
 peak=0.
 for j in range(48):
  v=m.run(48)
  st=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)
  strain=np.linalg.norm(np.diff(st[ids,:3],axis=1),axis=2)/lengths-1
  peak=max(peak,float(strain.max()))
  if v[67,15]:break
 flags=np.frombuffer(q.read_buffer(cuts),'u4')
 broken=[(i,j,a.labels[i],a.labels[j]) for (i,j),key in a.damage.items() if flags[key] and 'Lead' in (a.labels[i],a.labels[j])]
 print(idx,'ticks',48*(j+1),'excursion mm',v[334,5]*1000,'gap N',v[2,13],'peak strain',peak,'circuit open',v[67,15],'failure',v[6,12:16],'lead damage',broken[:5],flush=True)
 assert np.isfinite(st).all()
 if idx in (40,39):assert not v[67,15] and not broken
