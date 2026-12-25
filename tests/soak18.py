from workmodel import *
from designs import library
import sys
for case in sys.argv[1:]:
 ix,hz,V,mul,steps=map(int,case.split(','))
 m=Model(library[ix]);a=m.mesh;m.attach(hz,V)
 params[44,0]=mul
 print('Case',case,'Cu grams',sum(a.mass[a.parts['winding']])*1000,flush=True)
 for j in range(0,steps,240):
  v=m.run(240)
  x=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)[:a.count]
  if j%1200==0 or v[67,15] or j+240>=steps:
   print(round(m.tick*mul/48000,3),'T',np.round(v[1,4:8],1),'meanW',round(v[6,8],2),'failure',v[6,12:14],'R',round(v[1,0],2),'enamel',round(x[a.parts['winding'],9].max(),3),'bypass',round(v[1,8],2),'cuts',v[73,2],'loose',v[67,7],'open',v[67,15],'x',round(v[334,5]*1000,2),flush=True)
  assert np.isfinite(x).all()
  if v[67,15] or v[73,2]>3500:
   flags=np.frombuffer(q.read_buffer(cuts),'u4')
   from collections import Counter
   lost=[(i,k,a.pairs[i,k][3]) for (i,k),key in a.damage.items() if flags[key]]
   print(Counter((a.labels[i],a.labels[k],role) for i,k,role in lost).most_common(6),[(i,k,x[i,8],x[k,8]) for i,k,r in lost if r in (2,4)][:3],flush=True)
   break
