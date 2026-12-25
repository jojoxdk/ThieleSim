"""Drive, compress the panel, release and heat it through the player's probe."""
from workmodel import *
from designs import library,replace
from materials import panels
for key in (4,5,7):
 b=replace(library[2],panel=key,wall=panels[key].mm,braced=0)
 m=Model(b);m.attach(b.fs,1.);a=m.mesh
 ids=np.array(a.panels['Back'])
 def crush():
  return np.frombuffer(q.read_buffer(grid,900000*4,(len(a.damage)+1)*4),'f').max()
 for _ in range(6):v=m.run(96)
 print(key,'drive',v[73,2],crush(),flush=True)
 assert not v[73,2]
 m.reset()
 pose=m.initial.copy()
 outer=[i for i in ids if i in a.inner]
 inner=[a.inner[i] for i in outer]
 pose[outer,2]+=.12*a.wall
 pose[inner,2]-=.12*a.wall
 q.write_buffer(state,0,pose)
 v=m.run(96)
 print(key,'crush',crush(),v[6,:4],flush=True)
 assert crush()>0.
 m.reset()
 assert crush()==0
 i=ids[0];params[17,0]=-i-1;params[44,0]=100
 for _ in range(15):
  v=m.run(96)
  p=np.frombuffer(q.read_buffer(state,i*64,64),'f')
  if p[10]>.95:break
 print(key,'probe',p[8:11],v[73,2],flush=True)
 assert p[10]>0
 params[17,0]=0;params[44,0]=1.
print('PASS')
