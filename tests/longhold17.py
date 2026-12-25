"""Run from source root. Short sinusoidal ramps followed by constant drive."""
from workmodel import *
from designs import library
from collections import Counter
import sys
for index,hz,volts in [(39,36,28.5),(39,36,27.25)]:
 m=Model(library[index]);a=m.mesh;m.attach(hz,0.)
 print('Test',index,hz,volts,flush=True)
 for tick in range(0,48000,160):
  params[0,1]=volts*min(1.,(tick+80)*hz/(48000*3))
  v=m.run(160)
  if tick%3200==0 or tick==47840 or (v[73,2] and tick%960==0):
   x=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)[:a.count]
   print(m.tick,'last mm',np.round(v[334,2:4]*1000,3),'peak mm',round(v[334,5]*1000,3),'peak offset mm',round(v[334,9]*1000,3),'peak tilt deg',round(np.rad2deg(v[334,11]),3),'max C',round(x[a.parts['winding'],8].max(),1),'rub',v[2,12],'fold',x[:,7].max(),'cut',v[73,2],'mounts',v[73,4:6],'open',v[67,15],flush=True)
   assert np.isfinite(x).all()
   if v[73,2]:
    flags=np.frombuffer(q.read_buffer(cuts),'u4')
    print(Counter((a.labels[i],a.labels[j],a.pairs[i,j][3]) for (i,j),key in a.damage.items() if flags[key]).most_common(6),flush=True)
    for (i,j),flag in a.damage.items():
     if flags[flag] and a.labels[i]=='Former' and a.labels[j]=='Winding':
      print(i-a.parts['former'][0],j-a.parts['winding'][0],'gap,rest mm',1e3*np.linalg.norm(x[i,:3]-x[j,:3]),1e3*np.linalg.norm(a.p[i]-a.p[j]),'T',x[i,8],x[j,8])
      break
    if v[73,2]>150 or v[67,15]:break
