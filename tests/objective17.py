"""A resting free body should remain in any orientation. Measure residuals on GPU."""
from workmodel import *
from designs import library,HOME
from collections import Counter
import sys
def rotation(axis,deg):
 axis=np.asarray(axis,dtype=float);axis/=np.linalg.norm(axis)
 t=math.radians(deg);x,y,z=axis
 spin=np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
 return np.eye(3)+math.sin(t)*spin+(1-math.cos(t))*spin@spin
R=rotation([1,-.7,.5],57)
for index in [int(x) for x in sys.argv[1:] if x.isdigit()] or [39,0,1,2,HOME]:
 m=Model(library[index]);a=m.mesh;m.attach(m.b.fs,0.);params[3,:3]=0
 y=m.initial.copy()
 assert np.all(a.mass>0) and np.isfinite(a.mass).all()
 y[:a.count,:3]=a.p@R.T+[.013,2*a.H+.1,.017]
 q.write_buffer(state,0,y)
 print(index,a.count,'mass',a.mass.sum(),flush=True)
 for steps in [1,31,352]:
  v=m.run(steps)
  x=np.frombuffer(q.read_buffer(state),'f').reshape(n,16)[:a.count]
  drift=np.linalg.norm(x[:,:3]-y[:a.count,:3],axis=1)
  speed=np.linalg.norm(x[:,4:7],axis=1)
  k=speed.argmax()
  print(m.tick,'cuts',v[73,2],'pressure',v[0,2],'travel',v[0,6:8],'max drift mm',drift.max()*1000,'speed m/s',speed[k],k,a.labels[k],'top',Counter(a.labels[j] for j in speed.argsort()[-30:]),flush=True)
  if v[73,2]:break
 if '--strict' in sys.argv:assert v[73,2]==0 and drift.max()<2.e-5
