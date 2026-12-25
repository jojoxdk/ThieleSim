from workmodel import *
from designs import library
for idx in [0,1,2,39,40,41]:
 m=Model(library[idx]);m.attach(55,2.83);a=m.mesh
 ends=np.array([(a.parts['lead'][0],a.parts['winding'][0]),(a.parts['lead'][48],a.parts['winding'][-1])])
 keys=[a.damage[tuple(sorted(pair))] for pair in ends]
 for temperature in [260,1100]:
  m.reset();x=m.initial.copy();x[ends.flatten(),8]=temperature
  q.write_buffer(state,0,x)
  v=m.run(12)
  flags=np.frombuffer(q.read_buffer(cuts),'u4')[keys]
  print(idx,temperature,'cuts',flags,'reason',v[6,12],'amps',v[0,1],flush=True)
  if temperature==260:assert not flags.any() and not v[67,15] and v[0,1]!=0.
  else:assert flags.all() and v[6,12]==4
print('PASS')
