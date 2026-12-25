"""Impulse test. Same geometry and speed, from rest, no prescribed displacement."""
from workmodel import *
from designs import library,replace
def test(material,angle,mode,speed):
 b=replace(library[2],panel=material,grain=angle,braced=0)
 m=Model(b);m.attach(55,0);a=m.mesh;params[3,:3]=0
 ids=np.array(a.panels['Back'])
 results=[]
 for rate in speed:
  m.reset()
  pose=m.initial.copy()
  if mode=='stretch':
   pose[ids,4]=rate*np.sign(a.p[ids,0])
  elif mode=='peel':
   pose[ids,6]=rate*np.sign(a.p[ids,2]+2*a.D-.5*a.wall)
  else:
   params[5]=1,.08,3000,.24;params[6]=0,0,rate,rate
   params[4]=0.,0.,-2*a.D-.012,.011
  q.write_buffer(state,0,pose)
  v=m.run(96)
  flags=np.frombuffer(q.read_buffer(cuts),'u4')
  faces=np.array(a.fractureMeta)
  opened=flags[faces].reshape(-1,2,2).any(2)
  revealed=np.count_nonzero(opened[:,0]!=opened[:,1])
  results.append([*v[6,:4],revealed,v[73,2]])
  print(mode,material,angle,rate,'face/core/leak/damage',v[6,:4], 'reveal',revealed,'total',v[73,2],flush=True)
 return np.asarray(results)
if __name__=='__main__':
 for material,angle in [(0,0),(0,1),(1,0),(1,1),(3,0),(3,1)]:test(material,angle,'stretch',[.1,.4,1.,2.,5.])
 test(3,0,'peel',[.1,.5,1.,2.,5.])
 test(0,0,'impact',[2.,5.,10.,20.])
