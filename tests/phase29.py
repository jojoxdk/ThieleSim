"""Check the linear estimate independently of graph sampling and drive level."""
from designs import *

for i,b in enumerate(library):
 f=np.geomspace(10,b.max_hz,100)
 p=response(b,f,2.83)
 assert np.isfinite(p).all(),i
 assert np.allclose(p[:5],solve(b,f,2.83)[:5])
 assert np.allclose(p[5:],response(b,f,0)[5:])
 for j in (16,50,83):
  phi,delay=response(b,f[j],1.)[5:]
  assert np.allclose([phi,delay],[p[5][j],p[6][j]]),i
  test=f[j]*np.linspace(.99995,1.00005,9)
  angle=np.unwrap(np.angle(solve(b,test,1.)[7]))
  slope=np.polyfit(test-test.mean(),angle,1)[0]
  assert np.isclose(delay,-slope*1000/math.tau,rtol=.002,atol=.0005),(i,delay,slope)
print('PASS',len(library))
