"""Ramp the actual sine drive at the rated free-air resonance. Monitor excursion and damage."""
from workmodel import *
from designs import library,solve
import sys
from collections import Counter
for index in list(map(int,sys.argv[1:])) or range(len(library)):
 b=library[index];m=Model(b);a=m.mesh;hz=b.fs
 m.attach(hz,0)
 volts=min(b.xmax/solve(b,hz,1)[2],b.xmax*.001*math.tau*hz*a.bl/1.414)*.5
 period=round(48000/hz);nsteps=min(160,period//2)
 print('TEST',index,hz,b.xmax,'mm',volts,flush=True)
 holding=0
 for cycle in range(18):
  params[0,1]=volts;peak=0.
  for j in range(0,period,nsteps):
   v=m.run(min(nsteps,period-j));peak=max(peak,abs(v[334,4])*1000)
   if v[73,2] or not np.isfinite(v).all():break
  peak=max(peak,1000*max(abs(v[334,2:4])))
  print(index,cycle,round(float(volts),3),round(float(peak),3),v[73,2],v[73,4:7],v[2,13],flush=True)
  if v[73,2] or not np.isfinite(v).all() or holding==3:break
  if holding or v[334,5]*1000>=b.xmax*.998:
   holding+=1
   volts*=np.clip((b.xmax/max(.01,peak))**.70,.8,1.04)
   continue
  volts*=np.clip((b.xmax/max(.01,peak))**.82,1.018,1.32)
 x=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)[:a.count]
 flags=np.frombuffer(q.read_buffer(cuts),'u4')
 damage=Counter((a.labels[i],a.labels[j],a.pairs[i,j][3]) for (i,j),key in a.damage.items() if flags[key])
 if damage:print('Failed edges',[(i,j,a.labels[i],a.labels[j]) for (i,j),key in a.damage.items() if flags[key]][:8],flush=True)
 print('RESULT',index,'mm',round(float(v[334,5]*1000),3),'last',round(float(peak),3),'of',b.xmax,'V',float(params[0,1]),'fold',x[:,7].max(),a.labels[x[:,7].argmax()] if x[:,7].max()>0 else '-','mounts lost',v[73,4:6],'open',v[67,15],'links',damage.most_common(4),flush=True)
