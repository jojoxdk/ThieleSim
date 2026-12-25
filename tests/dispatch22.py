"""Ensure prepared dispatches read fresh inputs across tool and batch changes."""
from workmodel import *
from designs import library,HOME
m=Model(library[HOME]);m.attach(55,0)
initial=params.copy()
def series(prepare):
 params[:]=initial
 m.reset()
 sequence=[]
 for j,nstep in enumerate([32,32,32,32,17,17,17,17,17,1,64,64,64]):
  if not prepare:m.pendingPass=None
  params[0,1]=2.83 if j>=2 else 0
  params[3,1]=-9.81 if j<6 else 0.
  params[4,:3]=[0.,0.,.08]
  if j in (3,7):params[6,3]+=1.
  params[5,0]=0 if j in (3,4,7) else -1
  v=m.run(nstep)
  assert m.tick==int(v[0,15])
  assert np.isfinite(v).all() and v[73,2]==0,(j,v[73,2])
  sequence.append([v[0,2],v[334,4],v[0,1]])
 return np.asarray(sequence)
a=series(True);b=series(False)
print('largest difference in pressure, excursion and current',np.max(abs(a-b),axis=0))
assert abs(a[-1,1])>.0001
assert np.allclose(a,b,rtol=.01,atol=[.5,2.e-6,.001])
print('PASS')
