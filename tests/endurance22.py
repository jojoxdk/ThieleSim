"""One simulated second per cone stock, gravity and nominal sine drive."""
from workmodel import *
from designs import library,HOME,replace
from materials import cone_names
for index,stock in [(HOME,k) for k in [1,0,3,2]]+[(39,library[39].cone)]:
 b=replace(library[index],cone=stock)
 m=Model(b);m.attach(b.fs,2.83)
 peak=0;excursion=0
 for j in range(200):
  v=m.run(240)
  assert np.isfinite(v).all()
  peak=max(peak,abs(float(v[0,2])))
  excursion=max(excursion,float(v[334,5]))
  if v[73,2] or v[67,15]:break
 x=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)[:m.mesh.count]
 assert np.isfinite(x).all()
 print(index,cone_names[stock],m.tick,'peak mm',round(1000*excursion,4),'sampled peak Pa',round(peak,3),'crease',x[m.mesh.parts['cone'],7].max(),'cuts',v[73,2],'open',v[67,15],flush=True)
 assert m.tick==48000 and not v[73,2] and not v[67,15] and peak>0 and 0<excursion<.001*b.xmax
 assert not x[m.mesh.parts['cone'],7].max()
print('PASS')
