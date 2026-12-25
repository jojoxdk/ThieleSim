from networktest import check,library
from chambers import configure
from designs import solve
import numpy as np

for i,b in enumerate(library):
 if b.layout:
  v=check(i,b)
  assert v[73,2]==0
  assert np.all(np.isfinite(solve(b,np.geomspace(10,1000,300),1.)[0]))
for i in (39,106,110,113):
 b=configure(library[i],7)
 check(i,b)
print('PASS')
