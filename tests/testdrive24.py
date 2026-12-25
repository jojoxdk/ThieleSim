from workmodel import *
from designs import library
m=Model(library[41]);m.attach(55,2.83);a=m.mesh
for j in range(12):
 v=m.run(128)
 x=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)[:a.count]
 d=np.linalg.norm(x[:,:3]-a.p,axis=1)
 print(j,v[0,:3],v[73,2],np.round(v[335],4),d.max(),a.labels[d.argmax()],flush=True)
 if not np.all(np.isfinite(x)) or d.max()>.1:break
flags=np.frombuffer(q.read_buffer(cuts),'u4')
from collections import Counter
print(Counter((a.labels[i],a.labels[j]) for (i,j),key in a.damage.items() if flags[key]))
