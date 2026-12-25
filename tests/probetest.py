from workmodel import *
from designs import library,HOME
for j in (HOME,39,2):
 m=Model(library[j]);m.attach(55,0);a=m.mesh
 params[3,:3]=0
 i=a.parts['cap'][-1]
 params[4]=*list(a.p[i]+[0,0,.009]),.005
 params[5]=1,.015,2700,.4
 params[6]=0,0,-4,1
 first=m.run(16)
 assert first[4,7]==0 and abs(first[4,6]+4)<1e-5
 for k in range(9):
  v=m.run(32)
  x=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)[:a.count]
  print(j,k,v[4,2],v[4,6:8],v[4,12],v[73,2],x[i,2],x[:,7].max(),flush=True)
 assert v[4,12]>0 and v[4,6]>-4
 mass=a.mass
 p=mass@x[:,4:7]+params[5,1]*v[4,4:7]
 print('momentum',p,flush=True)
print('PASS')
