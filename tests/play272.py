"""Drive the complete assembly without immunity. Report the first actual break."""
from workmodel import *
from designs import library
from collections import Counter
import sys
def play(ix,volts,hz,ms):
 b=library[ix];m=Model(b);a=m.mesh;hz=hz or b.audition[0]
 m.attach(hz,volts)
 peak=0.
 for j in range(ms//2):
  v=m.run(96)
  peak=max(peak,v[334,5]*1000)
  if v[73,2] or v[67,15] or not np.isfinite(v).all():break
 x=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)
 assert np.isfinite(x).all() and np.isfinite(v).all() and peak>0 and v[0,2]!=0
 f=np.frombuffer(q.read_buffer(cuts),'u4')
 failed=[(a.labels[i],a.labels[k],i,k) for (i,k),key in a.damage.items() if f[key]]
 ok=not v[73,4:6].any() and not failed and not v[73,2] and not v[67,15]
 print('OK' if ok else 'FAIL',ix,round(hz,1),'Hz',volts,'V',2*j+2,'ms',round(float(peak),2),'/',b.xmax,'mm',int(v[73,2]),Counter(e[:2] for e in failed).most_common(3),failed[:2],flush=True)
 return ok
if __name__=='__main__':
 results=[]
 for arg in sys.argv[1:] or map(str,range(len(library))):
  i,V,hz,ms=(arg.split(',')+['']*3)[:4]
  results.append(play(int(i),float(V or library[int(i)].audition[1]),float(hz or 0),int(ms or 120)))
 assert all(results)
