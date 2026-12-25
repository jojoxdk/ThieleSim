from workmodel import *
from experiments import fire_fixture
from designs import library,HOME,replace
# Check both the stock aluminium diaphragm and the combustible paper swap.
for index,b in [(39,library[39]),(0,library[0]),(36,library[36]),
                (36,replace(library[36],cone=1,cone_mm=0.)),(HOME,library[HOME])]:
 m=Model(b);a=m.mesh;m.attach(260,0)
 peak=0.
 fire_fixture(a,params)
 for j in range(26):
  v=m.run(80)
  peak=max(peak,v[71,1])
  x=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)
  if j in [1,4,8,12,19,25]:
   print(index,j+1,'temperature',v[1,4:8].astype(int),'flames',v[71,1],'ash',*[round(float(x[a.parts[key],10].max()),3) for key in ('former','spider','cone','surround')],flush=True)
 if b.cone==3:
  assert peak>0 and x[a.parts['former'],10].max()>=.99
  assert x[a.parts['spider'],10].max()>.05
  assert x[a.parts['cone'],10].max()==0
  continue
 assert v[71,1]>0 and x[a.parts['former'],10].max()>=.99
 for key in ['cone','surround','spider']:
  assert x[a.parts[key],10].max()>.05
print('PASS')
