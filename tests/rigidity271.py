"""Compare local indentation at identical grip and travel with free suspension."""
from workmodel import *
from designs import library,replace
for index in (40,39,15,41):
 b=replace(library[index],cone=1)
 m=Model(b);a=m.mesh;m.attach(b.fs,0);params[3,:3]=0
 row=np.array(a.parts['cone']).reshape(9,48)[5]
 i=row[0]
 for grip in (100,500,2500):
  m.reset()
  params[14,3]=grip
  for j in range(1,9):
   params[15]=[*list(a.p[i]-[0,0,.002*j/8]),i]
   v=m.run(32)
  x=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)
  dz=(x[row,2]-a.p[row,2])*1e3
  print(index,grip,'local mm',round(float(.5*(dz[4]+dz[-4])-dz[0]),4),'crease',x[row,7].max(),'cuts',v[73,2],flush=True)
  assert np.isfinite(x).all()
