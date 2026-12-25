"""Exercise the GPU roll history with measured lip offsets in the local seat frame."""
from workmodel import *
from designs import library,HOME
m=Model(library[HOME])
m.attach(55,0.)
lip=m.mesh.rollers[0][0]
def bend(x):
 initial=m.initial.copy()
 initial[lip:lip+48,2]+=x*m.b.xmax*.001
 q.write_buffer(state,0,initial)
 # Run the production frame and insertion kernels only. Imposed test
 # offsets are discontinuous and would tear the specimen in a full step.
 q.write_buffer(un,0,params)
 q.submit([m.encode(m.batch[:2],1,1,0)])
 return np.frombuffer(q.read_buffer(stats,32*16,144*16),'f').reshape(144,4).copy()
for x in (0,.4,-.4):
 h=bend(x)
 assert not np.any(h[:,1:])
for x in (1.,1.,1.):h=bend(x)
wear=h[0,1]
assert wear<.0001 and not h[0,2]
assert bend(1.)[0,1]==wear
h=bend(-1.)
assert h[0,1]>wear and not h[0,2]
h=bend(1.25);h=bend(-1.25)
print('First sector',h[0],flush=True)
assert 0<h[0,2]<.0001 and not h[48:,1:].any()
m.reset()
assert not bend(0.).any()
print('Roll reversal, dead band, overload, passive isolation, reset passed')
# Seed the last stage of fatigue in one quadrant. Compare actual bond
# failures at identical drive without changing the applied forces.
for dose in (0.,.5,1.):
 m.reset()
 params[0,1]=2.83
 history=np.zeros((48,4),'f')
 history[:12,2]=dose
 q.write_buffer(stats,32*16,history)
 v=m.run(96)
 flags=np.frombuffer(q.read_buffer(cuts),'u4')
 for j,(_,_,paths) in enumerate(m.mesh.rollers):
  torn=flags[paths.astype(int).reshape(48,2,18)[:,:,[0,17]]]
  print(dose,j,torn[:12].sum(),torn[12:].sum(),flush=True)
  if j or dose<1.:assert not torn.any()
  else:assert torn[:12].any() and not torn[12:].any()
