"""Contact and induction regression. Test physical pair detection with a shorted braid."""
from workmodel import *
from designs import library,HOME
for ix in (0,39,HOME):
 m=Model(library[ix]);m.attach(m.b.fs,15.)
 a=m.mesh
 params[3,:3]=0;params[9,0]=1;params[10,3]=63
 l=a.parts['lead'][28];j=a.parts['rim'][31]
 # Two fixtures, identical geometry. First keep the contact insulated,
 # then expose copper and ground the chassis.
 for ground,bare in [(1,0),(0,1),(1,1)]:
  m.reset()
  params[8,2]=ground
  flags=np.zeros(CUT_WORDS,'u4')
  for pair,key in a.damage.items():
   if l in pair:flags[key]=1
  q.write_buffer(cuts,0,flags)
  sample=m.initial[l].copy();sample[9]=bare
  sample[:3]=a.p[j]+[0,0,.85*(a.nodes[l,14]+a.nodes[j,14])]
  hottest=0.
  for cycle in range(6):
   q.write_buffer(state,64*l,sample)
   v=m.run(1)
   hottest=max(hottest,v[5,5])
  temp=np.frombuffer(q.read_buffer(state,j*64+32,4),'f')[0]
  print(ix,ground,bare,'power',hottest,'rim C',temp,'A',v[0,1], 'bypass',v[1,8],flush=True)
  assert (hottest>0)==bool(ground and bare)
  if ground and bare:assert temp>20 and v[1,8]>.95
 m.reset();params[10,3]=0;params[8,2]=0
 v=m.run(48)
 wire=a.parts['winding'][301]
 # The live grab saturates at a finite impulse. Normal pulling must
 # now leave continuity intact. Apply an isolated elongation to test
 # the protective opening transient under actual current.
 params[15]=*list(a.p[wire]+[.08,0,0]),wire
 params[14,3]=1.e5
 v=m.run(12)
 print('after pull',ix,v[73,6],flush=True)
 if not v[67,15]:
  sample=np.frombuffer(q.read_buffer(state,64*wire,64),'f').copy()
  sample[:3]+=(a.p[wire]-a.p[wire-1])*2.5
  q.write_buffer(state,64*wire,sample)
  v=m.run(2)
 print('break',ix,v[67,15],v[5,9],v[4,15],flush=True)
 assert v[67,15] and v[0,1]==0 and v[5,9]>0
 params[15,3]=-1
print('PASS')
