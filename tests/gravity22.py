"""Measure gravitational acceleration on the unpowered assembly above the floor."""
from workmodel import *
from designs import library,HOME
for idx in [HOME,39]:
 m=Model(library[idx]);m.attach(55,0);a=m.mesh
 assert np.allclose(params[3,:3],[0,-9.81,0])
 y=m.initial.copy();y[:a.count,1]+=a.H;q.write_buffer(state,0,y)
 m.run(48)
 x=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)[:a.count]
 for group in ['lead','former','winding']:
  ids=a.parts[group]
  acc=np.average(x[ids,5],weights=np.asarray(a.mass)[ids])*1000
  print(idx,group,acc,flush=True)
  assert abs(acc+9.81)<.45
print("PASS")
