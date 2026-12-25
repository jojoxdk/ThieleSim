"""Compare equal-duration 48 kHz windows, rotating the order across passes."""
from workmodel import *
from designs import library,HOME
m=Model(library[HOME])
m.attach(55,2.83)
assert m.profile==0
results=[[] for _ in profiles]
for k in range(5):
 for j in range(5):
  i=(k+j)%5
  m.profile=i;m.reset()
  v=m.run(96)
  start=time.perf_counter()
  for _ in range(6):v=m.run(96)
  results[i].append((time.perf_counter()-start)*1000/6)
  assert v[73,2]==0 and not v[67,15] and np.isfinite(v).all()
  assert m.tick==v[0,15]==672
  print(k,i,round(results[i][-1],2),v[334,5],v[0,2],flush=True)
medians=np.median(results,axis=1)
for (name,stride),ms in zip(profiles,medians):
 print(name,'ms/96 ticks',round(ms,2),'speedup',round(medians[0]/ms,2),flush=True)
