"""Measure PRs against their own moving rim. No rendered measurements."""
from workmodel import *
from designs import library,HOME,solve
from collections import Counter
def readings(a,x,p):
 ids=a.parts[p+'rim'][:48]
 r=x[ids,:3];u=r[0]-r[24];u/=np.linalg.norm(u);n=np.cross(u,r[12]-r[36]);n/=np.linalg.norm(n)
 frame=np.array([u,np.cross(n,u),n]).T
 def delta(key):
  j=a.parts[p+key]
  return 1e3*((x[j,:3]-r.mean(0))@frame-(a.p[j]-a.p[ids].mean(0)))
 d=delta('cone');c=d[:48].mean(0)
 return [c[2],np.linalg.norm(c[:2]),np.ptp(d[-48:,2]),np.max(np.linalg.norm(delta('surround'),axis=1))]
def measure(ix,hz,level,duration):
 b=library[ix];m=Model(b);m.attach(hz,level);a=m.mesh
 print('start',ix,hz,level,a.count,solve(b,hz,level)[:5],flush=True)
 pk=0.;w=[]
 for tick in range(0,duration,120):
  v=m.run(120)
  x=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)[:a.count]
  obs=np.array([readings(a,x,p) for p in a.prefixes[1:]])
  w.append(obs)
  if tick%2400==0 or tick+120>=duration or v[73,2]:
   print(m.tick,'axial,offset,rock,roll mm',np.max(np.abs(w),axis=0).astype(float).round(3).tolist(),'Pa',round(v[0,2],1),'cuts',v[73,2],'active mm',round(v[334,5]*1e3,2),flush=True)
   w=[]
   if v[73,2]:
    flags=np.frombuffer(q.read_buffer(cuts),'u4')
    print(Counter((a.labels[i],a.labels[k],a.pairs[i,k][3]) for (i,k),key in a.damage.items() if flags[key]).most_common(8));break
  assert np.isfinite(x).all()
if __name__=='__main__':
 for spec in sys.argv[1:]:
  ix,hz,level,steps=spec.split(',')
  measure(int(ix),float(hz),float(level),int(steps))
