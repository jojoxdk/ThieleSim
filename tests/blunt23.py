"""Launch the actual spherical workbench probe at a paper meridian."""
from workmodel import *
from designs import library,replace
for idx in [40,39]:
 m=Model(replace(library[idx],cone=1));a=m.mesh;m.attach(55.,0.)
 r=m.b.outer*.0005
 for part in ('cone','cap'):
  ids=np.array(a.parts[part]);i=ids[5*48+24] if part=='cone' else ids[-1]
  for speed in [1.,2.,3.,5.,8.]:
   m.reset()
   radius=.166*r
   params[4]=[*a.p[i,:2],a.p[i,2]+radius+.035*r,radius]
   params[5]=1,.015,2700.,.4;params[6]=0,0,-speed,1
   v=m.run(480)
   params[5,0]=-1
   v=m.run(240)
   x=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)
   assert np.isfinite(x).all()
   flags=np.frombuffer(q.read_buffer(cuts),'u4')
   losses=[(a.labels[u],a.labels[w]) for (u,w),key in a.damage.items() if flags[key]]
   sheet_breaks=losses.count((part.title(),part.title()))
   if (part=='cap' and speed==1) or (part=='cone' and speed==2):
    assert x[ids,7].max()>.1 and sheet_breaks==0 and len(losses)<=2,(idx,part,losses)
   if speed==8:
    assert sheet_breaks>0,(idx,part,losses)
   print(idx,part,speed,'sheet breaks',sheet_breaks,'force reading N',round(float(v[4,12]),2),'fold',round(float(x[ids,7].max()),4),'cuts',len(losses),losses[:2],flush=True)
print('PASS')
