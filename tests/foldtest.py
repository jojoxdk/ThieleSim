"""Use the workbench spring to load, unload and retest opposite sectors."""
from workmodel import *
from designs import library
m=Model(library[0]);m.attach(55,0);a=m.mesh
params[3,:3]=0
sheet=np.array(a.parts['cone']).reshape(9,48)
def snapshot():
 return np.frombuffer(q.read_buffer(state),'f').reshape(n,16)
def depth(y,k):
 ids=sheet[5,[k,k-4,(k+4)%48]]
 z=y[ids,2]-a.p[ids,2]
 return float(z[0]-.5*(z[1]+z[2]))
def press(k,offset,k0,ticks):
 j=sheet[5,k];params[15,:3]=snapshot()[j,:3]+[0,0,-offset]
 params[15,3]=j;params[14,3]=k0
 result=m.run(ticks);params[15,3]=-1
 return result
for d in [.0015,.002,.0025,.003]:
 m.reset()
 v=press(0,d,42000,240)
 pushed=snapshot()
 m.run(720);released=snapshot()
 rest=depth(released,0)
 change=[]
 for k in (0,24):
  before=depth(snapshot(),k)
  press(k,.001,60,40)
  change.append(abs(depth(snapshot(),k)-before))
  m.run(128)
 if d==.0015:
  assert v[73,2]==0 and abs(rest)>.0001 and change[0]>change[1]*1.2
 print('tool mm',d*1e3,'press / rest mm',depth(pushed,0)*1e3,rest*1e3,'fold',released[sheet[5,0],7],'torn',v[73,2],'response um',np.array(change)*1e6,flush=True)

