"""Drive the actual Heat soak case. Check continuous runouts, continuing heating and circuit failure."""
from workmodel import *
from designs import library,HOME
from experiments import soak_fixture
for index,level in [(HOME,7),(HOME,22),(0,22),(39,22)]:
 m=Model(library[index])
 m.attach(m.b.fs,0.)
 soak_fixture(params)
 params[0,1]=level
 assert params[10,3]==0 and params[44,2]==0 and params[17,0]>=0
 m0=m.mesh
 for step in range(24 if level==7 else 34):
  a=m.run(240)
  if a[67,15]:break
 print(index,level,'V RMS, s heat',round(a[71,2],3),'peak C',round(a[6,9],2),'peak mm',round(a[334,5]*1000,3),
       'R',round(a[1,0],2),'failure',a[6,12:16],'cuts',a[73,2],flush=True)
 assert a[1,0]>m.b.re and a[334,5]*1000<m.b.xmax and np.isfinite(a).all()
 if level==7:
  assert not a[67,15] and not a[73,2] and not a[2,1] and a[6,9]<125
  continue
 assert a[67,15] and a[6,12] in (1,2,4) and a[6,9]>222
 before=a[1,4]
 for j in range(6):a=m.run(240)
 flags=np.frombuffer(q.read_buffer(cuts),'u4')
 lost=[(m0.labels[i],m0.labels[k],m0.pairs[i,k][3]) for (i,k),key in m0.damage.items() if flags[key]]
 print('post failure C',round(a[1,4],2),'A',a[0,1],'loose turns',a[67,7],'cuts',len(lost),lost[:4],flush=True)
 # Insulation, glue and paper may already be burning at copper failure.
 assert np.isfinite(a).all() and any(r in (2,4) for i,k,r in lost)
 if a[67,15]:assert abs(a[0,1])<1.e-5
 m.reset()
 a=m.run(32)
 assert a[6,12]==0 and not a[67,15] and a[0,1]!=0
print('PASS')
