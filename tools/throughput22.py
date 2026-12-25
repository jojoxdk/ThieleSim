"""Full solver wall time including command recording and synchronous telemetry."""
import os,sys,time
sys.path.insert(0,os.getcwd())
from workmodel import *
from designs import library
for driver in list(map(int,sys.argv[1:])) or [40,39,0]:
 t=time.perf_counter()
 m=Model(library[driver]);m.attach(m.b.fs,2.83)
 build=time.perf_counter()-t
 m.run(96);elapsed=[]
 for j in range(20):
  t=time.perf_counter()
  v=m.run(48)
  elapsed.append(1000*(time.perf_counter()-t))
  assert np.isfinite(v).all() and v[73,2]==0
 print(driver,'load s',round(build,3),'ms/48 p10,50,90',np.round(np.percentile(elapsed,[10,50,90]),2),'ticks/s',round(48000/np.median(elapsed)),'peak mm',round(float(v[334,5]*1000),4),'pressure',round(float(v[0,2]),3),flush=True)
