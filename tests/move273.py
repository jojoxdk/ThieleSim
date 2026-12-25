"""Move the cabinet by the real node grip and verify complete fastener paths."""
from workmodel import *
from designs import library
import sys,os
slow=bool(os.getenv("CARRY"))
def trial(ix,k):
 m=Model(library[ix]);a=m.mesh;m.attach(*m.b.audition)
 ids=a.parts["cabinet"]; i=max(ids,key=lambda t:a.p[t,1]-.4*abs(a.p[t,0]))
 base=a.p[ids].mean(0)
 params[14,3]=k
 for j in range(36):
  u=min(1,j/(35 if slow else 18));u=u*u*(3-2*u)
  params[15]=[*list(a.p[i]+u*np.array([.075,.04,.03])*(.3 if slow else 1.)),i]
  v=m.run(96)
  if v[73,4:6].any():break
 x=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)[:a.count]
 travel=np.linalg.norm(x[ids,:3].mean(0)-base)*1000
 f=np.frombuffer(q.read_buffer(cuts),'u4')
 lost=[(a.labels[p],a.labels[t]) for (p,t),key in a.damage.items() if f[key]]
 print(ix,k,"N/m",2*j+2,"ms",round(float(travel),2),"mm",v[73,4:6],"out",len(lost),lost[:3],flush=True)
 params[15,3]=-1
 mountkeys=[a.damage[pair] for pair in a.mounts]
 assert not f[mountkeys].any()
 return travel>1 and not v[73,4:6].any() and np.isfinite(x).all() and (not slow or not lost)
assert all([trial(*map(int,s.split(','))) for s in sys.argv[1:] or ['40,2304','39,2304','0,2304']])
