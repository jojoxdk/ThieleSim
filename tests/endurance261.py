"""Repeated cold impact fixture. Reload launch conditions only, retaining
plastic rest lengths, cut flags and impact history across successive hits."""
from workmodel import *
from designs import library
import sys
xl="--xl" in sys.argv
m=Model(library[39 if xl else 40]);a=m.mesh
# Sample the inward stroke before contact. The speed factors below target
# comparable accumulated impact work for the two different gap depths.
m.attach(m.b.fs*.5,55 if xl else 95)
params[44,0]=0
q.write_buffer(stats,16,np.array([.5],"f"))
for n in ([96]*5 if xl else [96,48]):m.run(n)
launch=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16).copy()
params[0,1]=0
launch[:,4:7]*=1.155 if xl else 1.58
ids=[k for (i,j),k in a.damage.items() if a.labels[i]==a.labels[j]=='Former']
rim=a.tube[-1]
tip=a.axial[-48:]
addr=np.array([int(link[3]) for link in tip])
span=np.array([a.p[int(link[1]),2]-a.p[int(link[0]),2] for link in tip])
prev=0
for hit in range(1,221):
 pose=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16).copy()
 pose[:,:3]=launch[:,:3];pose[:,4:7]=launch[:,4:7]
 q.write_buffer(state,0,pose)
 v=m.run(72 if xl else 48)
 flags=np.frombuffer(q.read_buffer(cuts),'u4')
 work=.001*flags[250000+np.array(rim)]
 assert work.mean()>prev
 prev=work.mean()
 if hit in (1,2,5,10,25,50,100,150,175,200,220):
  history=np.frombuffer(q.read_buffer(grid,int(addr.min())*4,int(addr.max()-addr.min()+4)*4),'f')
  crush=-np.mean(history[addr-addr.min()+2]/span)
  if hit==25:early=crush
  print(hit,'shortening %',round(100*crush,2), np.round([prev,work.max(),v[73,9]],3),'paper splits',flags[ids].sum(),'glue',v[67,7],'wire',v[73,6],flush=True)
 assert np.isfinite(pose).all()
 assert not flags[ids].any() and not v[73,6] and not v[73,8]
 if hit<=150:assert not v[67,7]
assert .01<early<.06 and early+.02<crush<.15
assert .85<v[73,9]<1.6
print('PASS')
