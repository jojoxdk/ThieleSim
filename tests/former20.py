"""Load a physical former patch gently, release it and then overload the same patch."""
from workmodel import *
from designs import library
import sys
for index in list(map(int,sys.argv[1:])) or [40,39]:
 m=Model(library[index]);m.attach(m.b.fs,0.)
 a=m.mesh
 tube=a.tube
 i=tube[2,0]
 rad=np.linalg.norm(np.array(a.p[i])-np.asarray(a.p)[tube[len(tube)//2]].mean(0))
 edge=[key for (u,v),key in a.damage.items() if a.labels[u]==a.labels[v]=='Former']
 def sample(stage):
  x=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)[tube]
  broken=np.count_nonzero(np.frombuffer(q.read_buffer(cuts),'u4')[edge])
  print(index,stage,'max fold',x[:,:,7].max(),'move',np.linalg.norm(x[2,0,:3]-a.p[i]),'torn',broken,'peak C',x[:,:,8].max(),flush=True)
  assert np.isfinite(x).all()
  return x[:,:,7].max(),broken
 params[15,3]=i
 params[14,3]=3775.
 params[15,:3]=a.p[i]+np.array([.008*rad,0,0])
 m.run(96)
 params[15,3]=-1
 m.run(96)
 assert sample('release')==(0,0)
 params[15,3]=i
 params[14,3]=1_000_000.
 for j in range(1,33):
  params[15,:3]=a.p[i]+np.array([.12*j*rad,0,0])
  m.run(24)
  if sample('pull')[1]:break
 params[15,3]=-1
 m.run(96)
 fold,broken=sample('overload')
 assert broken, 'Max grip failed to tear tube'
print('PASS')
