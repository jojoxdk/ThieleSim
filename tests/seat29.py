"""A torn seat must release its condensed roll moment, on either diagonal."""
from workmodel import *
from designs import library
for index in (40,39,117,122):
 m=Model(library[index]);a=m.mesh
 for j,(lip,seat,_) in enumerate(a.rollers):
  for h in (0,47):
   for side in (0,-1,1):
    m.attach(m.b.fs,0.)
    x=m.initial.copy()
    x[lip+h,6]=.25
    q.write_buffer(state,0,x)
    if side:
     key=a.damage[seat-48+(h+side)%48,seat+h]
     q.write_buffer(cuts,key*4,np.ones(1,'u4'))
    m.run(1)
    reaction=np.frombuffer(q.read_buffer(stats,16*(6200+192*j+4*h),64),'f').reshape(4,4)[:,:3]
    if side:assert not reaction.any(),(index,j,h,side,reaction)
    else:
     assert np.linalg.norm(reaction[0])>1.e-6
     assert np.linalg.norm(reaction.sum(0))<1.e-5
 print(index,'PASS',flush=True)
