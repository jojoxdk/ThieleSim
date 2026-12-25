from workmodel import *
from designs import library,HOME,replace
from collections import Counter
for changes in [{},{'cone':2},{'cone':0,'roll':1},{'panel':4,'wall':3},{'panel':6,'wall':2}]:
 b=replace(library[HOME],**changes)
 m=Model(b);a=m.mesh
 m.attach(55,2.83)
 for j in range(12):
  v=m.run(96)
  if v[73,2]:break
 flags=np.frombuffer(q.read_buffer(cuts),'u4')
 x=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)[:a.count]
 damaged=Counter((a.labels[i],a.labels[j]) for (i,j),key in a.damage.items() if flags[key])
 print(changes,j,v[0,2],v[0,6:8],x[:,7].max(),a.labels[x[:,7].argmax()],damaged.most_common(4),flush=True)
 assert np.isfinite(x).all()
