from workmodel import *
from designs import library,replace
from collections import Counter
import sys
for spec in sys.argv[1:]:
 ix,volts,blocks=map(float,spec.split(','))
 b=library[int(ix)];m=Model(b);a=m.mesh;m.attach(b.tuning or b.fs,volts)
 prev=0
 for j in range(int(blocks)):
  v=m.run(96)
  if v[73,2]>prev or j==blocks-1:
   flags=np.frombuffer(q.read_buffer(cuts),'u4')
   count=Counter((a.labels[i],a.labels[k],a.pairs[i,k][3]) for (i,k),key in a.damage.items() if flags[key])
   print(spec,j+1,'travel',round(v[0,6]*1000,2),'open',v[67,15],v[6,12:14],'peak',round(v[2,7]),count.most_common(4),flush=True)
   prev=v[73,2]
   if v[67,15]:break
