"""Compare an identical point-grabber test on the spider and foam, and a lateral coil load.
Read the applied spring force from the same implicit spring law as tools.wgsl.
"""
from workmodel import *
from designs import library,HOME
import sys
def measure(label,resetBody,advance,start,rows,inv,cutList):
 rows=np.array(rows)
 i=rows[len(rows)//2,17]
 left=rows[0,17];right=rows[-1,17]
 samples=[]
 resetBody();params[0,1]=0;params[3,:3]=0;params[15,3]=i
 grip=12000.;params[14,3]=grip
 for step in range(1,41):
  target=start[i]+[0,0,.00025*step]
  params[15,:3]=target
  v=advance(32)
  x=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)
  moved=x[:len(start),2]-start[:,2]
  depth=moved[i]-.5*(moved[left]+moved[right])
  damp=1.6*np.sqrt(grip/inv[i])
  force=np.linalg.norm(grip*(target-x[i,:3])-damp*x[i,4:7])/(1+inv[i]/48000*(damp+grip/48000))
  force=min(force,60*48000/inv[i])
  broken=np.count_nonzero(np.frombuffer(q.read_buffer(cuts),'u4')[cutList])
  samples.append([step*.25,depth*1000,force,broken])
  if broken:break
 print(label,'grip travel mm, indent mm, N, cuts',np.round(samples[3] if len(samples)>3 else samples[0],3),np.round(samples[-1],3),'peak sample N',round(max(s[2] for s in samples),3),flush=True)
 params[15,3]=-1
 return np.array(samples)

for index in [int(i) for i in sys.argv[1:]] or [0,39,HOME]:
 m=Model(library[index]);a=m.mesh;m.attach(m.b.fs,0.)
 for part in ['spider','surround']:
  rows=np.array(a.parts[part]).reshape(-1,48)
  if part=='surround':rows=rows[::2]
  if part=='spider' and len(rows)==8:rows=rows[:4]
  group=set(rows.ravel())
  tests=[key for (i,j),key in a.damage.items() if i in group or j in group]
  result=measure(str(index)+' '+part,m.reset,m.run,a.p,rows,a.inv,tests)

