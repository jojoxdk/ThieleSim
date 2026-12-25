"""Measure the actual local field, including arbitrary rotation and transport."""
from workmodel import *
from designs import library
import sys

axis=np.array([.76,-.51,.39])
axis/=np.linalg.norm(axis)
x,y,z=axis
w=np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
rotation=np.eye(3)+np.sin(1.31)*w+(1-np.cos(1.31))*w@w
for k in list(map(int,sys.argv[1:])) or [40,39,115,127]:
 m=Model(library[k]);a=m.mesh
 ids=np.array(a.parts['winding'])
 def moment(R,speed):
  m.attach(a.b.fs,0.)
  params[3,:3]=0
  params[44,2]=500.
  p=m.initial.copy()
  pos=a.p@R.T
  p[:a.count,:3]=pos+[.03,np.max(abs(pos[:,1]))+.1,.07]
  p[:a.count,4:7]=[.53,-.61,-.4]+np.cross([.55,-.71,.18],pos)
  p[ids,4:7]+=R[:,2]*speed
  q.write_buffer(state,0,p)
  v=m.run(1)
  field=np.frombuffer(q.read_buffer(stats,16000*16,a.count*16),'f').reshape(-1,4)[ids]
  force=-(field[:,:3]*field[:,3:]).sum(0)@R
  return force,float(v[3,9])
 rest,e0=moment(rotation,0)
 flat,emf=moment(np.eye(3),1.)
 turned,e1=moment(rotation,1.)
 print(k,rest,e0,flat,emf,turned,e1,flush=True)
 assert np.linalg.norm(rest)<.0001 and abs(e0)<1.e-4
 assert flat[2]<0 and abs(emf)>.1
 assert np.allclose(flat,turned,rtol=.001,atol=.0002) and np.isclose(emf,e1,rtol=.001)
print('PASS')
