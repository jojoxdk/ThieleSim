"""Full mode diaphragm motion relative to its own neck, mm."""
from workmodel import *
from designs import library,replace
import sys,os
steps=int(os.getenv("DISH_BLOCKS","60"))
for spec in sys.argv[1:] or ['40,8,55','39,18,40']:
 ix,V,hz=map(float,spec.split(','))
 b=library[int(ix) if ix!=42 else 40]
 if ix==42:b=replace(library[40],quantity=1)
 m=Model(b);a=m.mesh;m.attach(hz,V)
 tests=[]
 for pre in a.prefixes[1:]:
  hub=a.parts[pre+'cone'][:48];ids=a.parts[pre+'cap']
  setids=set(ids)
  keys=[(f,i,j) for (i,j),f in a.damage.items() if i in setids or j in setids]
  tests.append((hub,ids,keys))
 peak=motion=0.
 for step in range(steps):
  v=m.run(96)
  f=np.frombuffer(q.read_buffer(cuts),'u4')
  p=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)
  z=(p[:a.count,2]-a.p[:,2])*1000
  vals=[]
  for hub,ids,keys in tests:
   h=z[hub].mean()
   broken=[(i,j) for key,i,j in keys if f[key]]
   vals.append((round(float(h),2),round(float(z[ids[-1]]-h),3),round(float(abs(z[ids]-h).max()),3),len(broken)))
   if broken:print([(a.labels[i],a.labels[j],i-ids[0],j-ids[0]) for i,j in broken[:3]])
  peak=max(peak,max(x[2] for x in vals));motion=max(motion,max(abs(x[0]) for x in vals))
  if step%5==0 or any(x[-1] or x[2]>.5 for x in vals) or step==steps-1:print(spec,2*step+2,vals,'total',int(v[73,2]),flush=True)
  assert np.isfinite(p).all()
  if any(x[-1] for x in vals):break
 print(spec,'peak relative mm',peak,'travel mm',motion,'broken',[(a.labels[i],a.labels[j]) for (i,j),flag in a.damage.items() if f[flag]][:5],flush=True)
 assert not any(x[-1] for x in vals)
 if V>0:assert motion>.1
 if ix==40 and V<=8:assert peak<.75
 if ix==39 and V<=18:assert peak<.5
