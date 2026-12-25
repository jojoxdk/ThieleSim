from workmodel import *
from designs import library
import sys
ix,volts,blocks=map(int,sys.argv[1:4])
m=Model(library[ix]);a=m.mesh;m.attach(m.b.fs*.5,volts)
w=np.array(a.parts['winding'])
if '--reverse' in sys.argv:q.write_buffer(stats,16,np.array([.5],'f'))
if '--heat' in sys.argv:params[44,0]=100
if '--pull' in sys.argv:
 params[14,3]=1.e6
 params[15]=[*list(a.p[w[574]]+[.07,0,0]),w[574]]
if '--jam' in sys.argv:
 params[14,3]=1.e6
 params[15]=[*a.p[w[574]],w[574]]
def edges(xs):return [a.damage[tuple(sorted(e))] for e in xs]
turns=edges(zip(w,w[48:]));copper=edges(zip(w,w[1:]))
leads=list(set(edges(a.wireEdges))-set(copper))
pitch=np.linalg.norm(a.p[w[48:]]-a.p[w[:-48]],axis=1)
print('ms C base turns copper lead open pitch95 peakPitch',flush=True)
for k in range(blocks):
 v=m.run(96)
 if k%5==0 or k==blocks-1 or v[73,6]:
  flags=np.frombuffer(q.read_buffer(cuts),'u4')
  p=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)[w,:3]
  extension=np.linalg.norm(p[48:]-p[:-48],axis=1)/pitch
  print(2*k+2,round(v[2,7]),int(v[67,7]),*(int(flags[key].sum()) for key in (turns,copper,leads)),int(v[67,15]),*np.round(np.percentile(extension,[95,100]),3),flush=True)
  if v[73,6] or v[67,15]:
   print("first reason and temperature",v[6,12:14],"winding, lead",v[1,2:4],flush=True)
   print([(a.labels[i],a.labels[j],i,j) for i,j in a.wireEdges if flags[a.damage[tuple(sorted((i,j)))]]][:4]);break

if '--check' in sys.argv:
 assert np.isfinite(p).all()
 if '--heat' in sys.argv:
  # Either conductor may melt first. Check the initiating event
  # independently from any subsequent mechanical breaks.
  assert v[6,12]==4 and v[6,13]>=1085 and v[67,15]
  assert flags[copper].any() or flags[leads].any()
  assert flags[turns].sum()>0
 elif '--pull' in sys.argv:
  assert v[6,12]==1 and v[6,13]<100 and flags[copper].sum()>0
 else:
  dose=np.frombuffer(q.read_buffer(cuts,250000*4,16384*4),'u4')
  assert dose[a.tube[-1]].mean()>3000 and v[73,9]>0
  paper=[key for (i,j),key in a.damage.items() if a.labels[i]==a.labels[j]=='Former']
  assert not flags[paper].any() and not v[67,7]
  assert not flags[turns].any() and not flags[copper].any() and not flags[leads].any()
  assert not v[67,15] and np.percentile(extension,95)<1.22
 print('PASS')
