"""One initial impulse on a physically unbolted driver, no subsequent torque."""
from workmodel import *
from designs import library,HOME
for index in [39,0,1,2,HOME]:
 m=Model(library[index]);a=m.mesh;m.attach(m.b.fs,0.)
 params[3,:3]=0.
 neighbors=[[] for _ in a.mass]
 flags=np.zeros(CUT_WORDS,'u4')
 for (i,j),(_,_,_,role) in a.pairs.items():
  if role==5:flags[a.damage[i,j]]=1
  else:neighbors[i].append(j);neighbors[j].append(i)
 seed=a.parts['winding'][0];seen={seed};queue=[seed]
 while queue:
  for j in neighbors[queue.pop()]:
   if j not in seen:queue.append(j);seen.add(j)
 driver=np.array(sorted(seen))
 assert flags.sum()==m.b.bolts and not seen.intersection(a.parts['cabinet'])
 for name in ['cap','spider','basket','rim','ferrite','terminal','motor']:
  assert set(a.parts[name]).issubset(seen),name
 y=m.initial.copy()
 center=np.average(a.p[driver],axis=0,weights=a.mass[driver])
 r=a.p[driver]-center
 y[driver,:3]+=np.array([0.,a.H+.15,.5])
 y[driver,4:7]=np.cross([0.,8.,0.],r)
 q.write_buffer(cuts,0,flags);q.write_buffer(state,0,y)
 for step in range(10):v=m.run(128)
 x=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)
 final=x[driver,:3]
 u,_,vt=np.linalg.svd(r.T@(final-final.mean(0)))
 rot=u@vt
 angle=math.atan2(rot[2,0],rot[2,2])
 expected=8*m.tick/48000
 print(index,len(driver),'angle deg',math.degrees(angle),'nominal',math.degrees(expected),'new cuts',v[73,2],flush=True)
 assert np.isfinite(x).all() and angle>expected*.65 and v[73,2]==0
print('PASS')
