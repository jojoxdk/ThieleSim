"""Exercise a connected physical shell, rear wave, ball, grab, direct motors and microphone."""
from workmodel import *
from designs import library,replace,solve
from assembly import save,load
from recorder import Tape,load_take
from tempfile import TemporaryDirectory
from pathlib import Path
b=next(b for b in library if b.special)
with TemporaryDirectory() as td:
 path=Path(td)/'Line.json'
 edit=replace(b,damping=2.6,feed=4)
 save(path,edit,5100.,2.83)
 assert load(path)==(edit,5100.,2.83)
def positions():
 return np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)[:a.count]
def pressure():
 return np.frombuffer(q.read_buffer(stats,1500*16,64*16),'f').reshape(-1,4)[:,0]
readings=[]
for stock in [b,replace(b,damping=2.6)]:
 m=Model(stock);a=m.mesh;m.attach(75.,3.)
 assert abs(a.mass.sum()-86.5)<1.e-5 and a.mass.min()>0
 assert np.allclose(np.ptp(a.p,axis=0)*1000,b.box(),atol=.001)
 seen={0};queue=[0]
 for i in queue:
  start,count=a.nodes[i,12:14].astype(int)
  for j in a.links[start:start+count,0].astype(int):
   if j not in seen:seen.add(j);queue.append(j)
 assert len(seen)==a.count,(a.count-len(seen))
 assert np.linalg.norm(a.load[:,4:7].sum(0)+[0,0,a.sd])<1.e-5
 v=m.run(48);p=pressure()
 assert abs(p[0])>.01 and p[-1]==0
 sample=[]
 for h in range(20):
  v=m.run(96);sample.append(v[0,2])
 assert not v[73,2] and not v[67,15] and np.isfinite(positions()).all()
 assert abs(pressure()[-1])>.001
 readings.append(np.array(sample))
 print('Connected',len(seen),'damping',stock.damping,'throat, tip Pa',pressure()[[0,-1]],'cuts',v[73,2],flush=True)
assert np.max(abs(readings[0]-readings[1]))>.1
for j in range(3):
 m.b=a.b=replace(stock,feed=j+2)
 m.reset();params[48,2]=j+3;params[0,:2]=[350.,1600.,5100.][j],3.
 tape=Tape();tape.ms=8;tape.locations=a.mic;tape.start(m);params[44,1]=1
 while tape.active:
  v=m.run(96);tape.capture(v)
 sample=np.concatenate(tape.flow)[:,16+j]
 print('Direct',j,'A,V,C,open',v[335,j*4:j*4+4], 'flow',abs(sample).max(),flush=True)
 assert abs(sample).max()>0 and np.isfinite(tape.signal).all() and not v[73,2]
 assert abs(v[335,4*j])>.001 and v[335,4*j+2]>20 and abs(v[0,0])<1e-6
 with TemporaryDirectory() as td:
  path=Path(td)/'mic.cltake';tape.export(path)
  assert load_take(path)[0]==m.b
 tape.monitor.close()
m.reset();params[0,1]=0
i=max(a.groups['Scroll'],key=lambda i:a.p[i,0])
params[4]=[*a.p[i],.021];params[4,0]+=.026
params[5]=1,.08,14000.,.4;params[6]=-5,0,0,1
v=m.run(160)
print('Shell probe force',v[4,12],flush=True)
assert v[4,12]>0
m.reset();params[5,0]=-1;params[15,3]=i;params[14,3]=1000000
for j in range(10):
 params[15,:3]=a.p[i]+[.025*(j+1),0,0]
 v=m.run(48)
flags=np.frombuffer(q.read_buffer(cuts),'u4')
broken=[key for edge,key in a.damage.items() if i in edge and flags[key]]
print('Shell pull',positions()[i,:3]-a.p[i],len(broken),flush=True)
assert np.linalg.norm(positions()[i,:3]-a.p[i])>.001
# A sharp pull on the thin tip puts the fibers into direct tension.
m.reset();i=a.groups['Scroll'][-2]
params[15,3]=i;params[15,:3]=a.p[i]+[.16,0,0]
v=m.run(96)
flags=np.frombuffer(q.read_buffer(cuts),'u4')
broken=[key for edge,key in a.damage.items() if i in edge and flags[key]]
print('Tip edges severed',len(broken),flush=True)
assert len(broken)>0
params[15,3]=-1
m.reset();assert not np.any(np.frombuffer(q.read_buffer(cuts),'u4'))
print('PASS')
