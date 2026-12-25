"""Free flight, plate heating, seam failure and replay on the shared GPU solver."""
from workmodel import Model, q, stats, state
from designs import library
import numpy as np
import impact

m=Model(library[40])
m.attach(55,0)
for kind,speed,plate in [(0,27,True),(1,110,True),(0,115,True),(0,65,False),(2,12,False)]:
 m.reset()
 target=np.array([0,.096,.3]) if plate else None
 origin=np.array([0,.096,.38]) if plate else np.array([0.,0.,.048 if kind==2 else .08])
 impact.launch(m,kind,origin,np.array([0.,0.,-speed]),0.,target)
 b=m.projectile
 def read():
  return np.frombuffer(q.read_buffer(stats,impact.BASE*16,len(b.xyz)*32),'f').reshape(-1,8)
 initial=.5*b.mass[:b.shot].sum()*speed**2
 v=m.run(16)
 assert not v[45,10] and abs(read()[0,3]-20.)<.01
 for _ in range(14):v=m.run(16)
 y=read()
 assert np.isfinite(y).all() and v[45,12]>0
 kinetic=.5*b.mass@np.sum(y[:,4:7]**2,axis=1)
 heat=(b.mass*b.props[:,3])@(y[:,3]-20.)
 print(kind,speed,'J in, kinetic, thermal',initial,kinetic,heat,'peak C, breaks',v[45,8:12])
 if plate:
  assert 0<heat and heat+kinetic<=initial*1.01
  assert v[45,9]>20 and np.max(abs(y[b.shot:,6]))>.001
 elif kind==0:assert v[73,2]>0
 if speed==115:assert v[45,11]>50
 if speed==27:assert v[45,11]<10
 raw=impact.snapshot()
 impact.validate(v,raw)
 m.reset()
 impact.restore(v,raw)
 assert np.array_equal(y,read())
 impact.clear(m)
# A light hit should press the paper dome without crossing or cutting it.
# For harder hits require a physical tear before the marble goes through.
apex=m.mesh.parts['cap'][-1]
for speed in (1,6,12):
 m.reset()
 impact.launch(m,2,np.array([0.,0.,.015]),np.array([0.,0.,-speed]),650)
 b=m.projectile
 for _ in range({1:32,6:10,12:6}[speed]):
  v=m.run(10)
  dome=np.frombuffer(q.read_buffer(state,int(apex)*64,16),'f')[2]
  y=read()
  if not v[73,2]:assert y[:,2].min()>=dome-.0005,(speed,m.tick,dome,y[:,2].min())
 assert dome<m.mesh.p[apex,2]-.001 and np.mean(y[:,6])>-speed+.1
 if speed==1:assert not v[73,2]
 print(speed,'m/s, dome z (mm)',dome*1000,'broken links',v[73,2])
ball=impact.model(0,False)
assert len(ball.yarn)==1374 and np.isclose(ball.mass.sum(),.145)
assert np.all(ball.bonds[ball.yarn[:,2].astype(int),:2]==ball.yarn[:,:2])
assert impact.model(0,False,True).shot==1510
print('PASS')
