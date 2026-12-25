from workmodel import *
from designs import library,replace,HOME
from assembly import save,load
from tempfile import TemporaryDirectory
import pathlib
for kind in (0,3,1):
 b=replace(library[HOME],cone=kind)
 with TemporaryDirectory() as folder:
  path=pathlib.Path(folder)/'diaphragm.json'
  save(path,b,55,2.83)
  assert load(path)[0]==b
 m=Model(b);m.attach(55,2.83);a=m.mesh
 ids=np.asarray(a.parts['cone']).reshape(9,48)
 i=ids[5,22]
 def sample():
  x=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)
  assert np.isfinite(x).all()
  return round(float((x[i,2]-x[5*48+46+ids[0,0],2])*1000),4),round(float(x[ids,7].max()),5)
 v=m.run(512)
 print(kind,'play',sample(),'travel',v[334,5]*1000,'cuts',v[73,2],flush=True)
 assert not v[73,2] and sample()[1]==0
 params[0,1]=0.;params[3,:3]=0.
 for mm in [1,3,6,12]:
  m.reset();params[15,3]=i;params[14,3]=14000.
  for h in range(6):
   params[15,:3]=a.p[i]+[0,0,-mm*.001*(h+1)/6]
   v=m.run(24)
  loaded=sample()
  params[15,3]=-1
  v=m.run(256)
  if mm==6:assert sample()[1]>.01
  if mm==3 and kind==3:assert .08<abs(sample()[0])<abs(loaded[0]) and not v[73,2]
  print(kind,mm,'loaded / released mm, fold',loaded,sample(),'cuts',v[73,2],flush=True)
print('PASS')
