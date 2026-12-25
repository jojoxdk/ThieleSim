from workmodel import *
from designs import library
from experiments import soak_fixture
m=Model(library[40]);m.attach(55,0);soak_fixture(params)
for h in range(155):
 v=m.run(20)
 if h%10==0 or h>127:
  print(h,v[1,4],v[0,1],v[5,:4],v[7,:3],v[73,2],v[6,12:],v[67,15],flush=True)
 if v[73,2]:break
