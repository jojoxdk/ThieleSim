from workmodel import *
from designs import library
from experiments import soak_fixture
for idx,V in [(40,22),(40,48),(39,22),(0,22)]:
 m=Model(library[idx]);m.attach(400,V)
 soak_fixture(params);params[0,1]=V
 for j in range(64):
  a=m.run(96)
  if j in (31,47,63) or a[6,12]:
   print(idx,V,j+1,a[6,9],a[6,12:16],a[67,15],a[67,7],a[73,2],flush=True)
  assert a[6,12]!=3
  if a[6,12]:break
