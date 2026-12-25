from workmodel import *
from designs import library
for ix in (40,39,0):
 m=Model(library[ix]);m.attach(m.b.fs,4.)
 params[9,0]=1;params[3,:3]=0
 a=m.mesh;i,j=a.parts['winding'][52:54];key=a.damage[i,j]
 q.write_buffer(cuts,4*key,np.uint32([1]));q.write_buffer(grid,4*30003,np.uint32([1]))
 q.write_buffer(grid,4*880000,np.uint32([(i<<16)|j]))
 for close in [False,True,False]:
  x=m.initial.copy()
  if close:x[j,:3]=x[i,:3]+[0,a.wireRadius*1.8,0]
  q.write_buffer(state,0,x);v=m.run(1)
  print(ix,close,v[0,1],v[7,0],v[67,15])
  assert bool(v[0,1])==close and bool(v[67,15])!=close
  assert np.frombuffer(q.read_buffer(cuts,key*4,4),'u4')[0]
print('PASS')
