"""A/B motor cooling on the same winding, starting temperature and sine input."""
from workmodel import *
from designs import library,replace
from assembly import record,from_record
import sys

def compare(b,fraction):
 edited=replace(b,pole_mm=b.outer*fraction)
 assert from_record(record(edited,b.fs,2.83))[0]==edited
 m=Model(edited)
 m.attach(b.fs,2.83)
 a=m.mesh
 params[44,0]=60.
 ring=a.p[a.parts['motor'][480:528]]
 assert np.isclose(np.linalg.norm(ring[0]-ring[24])*1000,edited.pole_mm)
 initial=m.initial.copy()
 initial[a.parts['winding'],8]=95.
 q.write_buffer(state,0,initial)
 values=[]
 for _ in range(48):
  v=m.run(48)
  assert np.isfinite(v).all() and not v[73,2]
  values.append(v[7,4:12].copy())
 traces=np.array(values)
 assert traces[:,1].min()<0<traces[:,1].max()
 assert np.all(np.diff(traces[:,-1])>=0)
 pole,gap=abs(traces[:,1:3]).max(axis=0)
 print(b.name,edited.pole_mm,'mm','peak flows L/s',pole*1000,gap*1000,'J',v[7,11],'C',v[1,4],flush=True)
 return pole,gap,v[7,11],v[1,4]

for i in list(map(int,sys.argv[1:])) or [40,115]:
 small,stock,large=[compare(library[i],fraction) for fraction in (.025,.092,.145)]
 assert small[0]<stock[0]<large[0] and small[1]>stock[1]>large[1]
 assert small[2]>stock[2]>large[2]>0 and small[3]<stock[3]<large[3]
print('PASS')
