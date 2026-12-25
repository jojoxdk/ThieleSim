"""Full solver overload at resonance. No immunity, no thermal acceleration."""
from workmodel import *
from designs import library
import sys
results=[]
for index in map(int,sys.argv[1:] or range(len(library))):
 b=library[index];m=Model(b);a=m.mesh
 # Short burst scaled to the catalog mass and rated displacement.
 volts=2.*b.xmax*.001*math.tau*b.fs*(a.bl+a.rms*b.re/a.bl)/math.sqrt(2)
 m.attach(b.fs,volts)
 q.write_buffer(stats,16,np.array([.5],'f'))
 peak=0.
 for k in range(8):
  v=m.run(96)
  peak=max(peak,abs(v[0,6]))
  if v[73,6]:break
 if v[73,6]:
  f=np.frombuffer(q.read_buffer(cuts),'u4')
  x=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)
  print('faults',[(a.labels[i],a.labels[k],i-a.parts['lead'][0],k-a.parts['lead'][0],round(np.linalg.norm(a.p[i]-a.p[k])*1000,3)) for i,k in a.wireEdges if f[a.damage[min(i,k),max(i,k)]]][:4])
 results.append(int(v[6,12]))
 print(index,'V',round(volts,1),'ms',2*k+2,'peak/Xmax',round(peak*1000/b.xmax,2),'cuts',int(v[73,2]),'wire',int(v[73,6]),'cause',int(v[6,12]),'C',round(v[6,13]),'coil',round(v[2,7]),flush=True)
 assert np.isfinite(v).all()
print("cold breaks",sum(i in (1,2) for i in results))
assert all(x not in (1,2) for x in results)
