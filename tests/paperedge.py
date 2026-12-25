from workmodel import *
from designs import library
for index in [i for i,b in enumerate(library) if b.roll==3 and (b.family=="radio" or b.combo)][:4]:
 m=Model(library[index]); a=m.mesh
 ids=np.array(a.parts['surround']); i=ids[8*96]
 setids=set(ids)
 edges=np.array([(u,v,k) for (u,v),k in a.damage.items() if u in setids or v in setids])
 def measure():
  broken=np.frombuffer(q.read_buffer(cuts),'u4')[edges[:,2]]>0
  x=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)
  u,v,_=edges[broken].T
  print(index,'broken',len(u),'ties',sum(abs(u-v)==48),'crease',np.sum(x[ids,7]>.001),'peak',x[ids,7].max(),'grip mm',1000*np.linalg.norm(x[i,:3]-a.p[i]),flush=True)
  return len(u),np.sum(x[ids,7]>.001)
 m.attach(m.b.fs,.2)
 m.run(1440);assert measure()==(0,0)
 for pull in (.02,.22):
  m.reset();params[0,1]=0;params[14,3]=2000;params[15,3]=i
  for j in range(10):
   params[15,:3]=a.p[i]+[0,0,pull*.001*m.b.outer*(j+1)/10]
   m.run(24)
  params[15,3]=-1;m.run(144);cutsMade,folds=measure()
  assert 0<folds<len(ids)//4
  if pull==.02:assert not cutsMade
  else:assert 0<cutsMade<48
