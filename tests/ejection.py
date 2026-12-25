"""An overloaded assembly can escape the motor without losing its winding shape."""
from workmodel import Model, cuts, q, state
from designs import library, HOME
import numpy as np

m=Model(library[HOME])
m.attach(55.,50.)
a=m.mesh
ring=a.tube[-3]
radius=np.linalg.norm(a.p[ring]-a.p[ring].mean(0),axis=1).mean()
links=[k for (i,j),k in a.damage.items() if a.labels[i]==a.labels[j]=='Former']
peak=heat=0.
minimum=1.
for step in range(56):
 v=m.run(96)
 p=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)
 peak=max(peak,v[334,5])
 heat=max(heat,p[a.parts['former'],8].max())
 xyz=p[ring,:3]
 minimum=min(minimum,np.linalg.norm(xyz-xyz.mean(0),axis=1).mean()/radius)
 assert np.isfinite(p).all()
broken=np.frombuffer(q.read_buffer(cuts),'u4')[links].sum()
print('Peak mm',1000*peak,'former C',heat,'minimum radius ratio',minimum,'broken',broken)
assert peak>.03 and heat<100 and minimum>.90 and not broken
