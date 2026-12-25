"""Test independent moving, mounting, air and radiation paths for multiple radiators."""
from workmodel import *
from designs import library,HOME,replace
from assembly import load,save
import tempfile
b=library[HOME]
with tempfile.TemporaryDirectory(dir='.') as d:
 path=pathlib.Path(d)/'custom.json'
 custom=replace(b,ballast=16.2,pitch=111.,roll=1,braced=0,panel=3,grain=1)
 save(path,custom,58.,2.5)
 assert load(path)==(custom,58.,2.5)
for spec in (b,custom,replace(b,quantity=1,V=2.6),replace(library[39],quantity=2,V=12.)):
 m=Model(spec);a=m.mesh;m.attach(55.,2.83)
 assert len(a.centers)==1+spec.quantity
 assert np.all(a.inv>0)
 assert np.all(np.isfinite(a.nodes))
 if spec==b:assert np.allclose(spec.box(),[324,108,86.5816],atol=.002)
 print(spec.name,spec.box(),spec.tuning,a.count,len(a.faces),flush=True)
 v=m.run(384)
 assert np.all(np.isfinite(v)) and not v[73,2]
 if spec.quantity==2:
  assert all(abs(v[332,4:6])>1e-7)
  for which in (1,2):
   m.reset();params[0,1]=0;params[43]=.04,350,0,which
   v=m.run(384)
   x=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)
   shifts=[(x[a.parts[p+'rim'],2]-a.p[a.parts[p+'rim'],2]).mean() for p in a.prefixes]
   print('pull',which,shifts,'fasteners',v[333,12:15],'seals',v[333,8:11],flush=True)
   counts=np.zeros(3);counts[which]=spec.pr.bolts
   assert np.array_equal(v[333,12:15],counts)
   assert shifts[which]>.002 and shifts[which]>shifts[3-which]+.002
   assert v[333,8+which]<v[333,8+3-which]
print('PASS')
