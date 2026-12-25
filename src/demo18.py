"""Generate the included take with the public solver and recording API."""
from workmodel import Model,params,root
from designs import HOME,library
from recorder import Tape
from experiments import soak_fixture
import numpy as np
from time import time_ns

def record(name,ms,overload):
 m=Model(library[HOME]);m.attach(m.b.fs,4.)
 if overload:
  soak_fixture(params);params[0,1]=65.
 t=Tape();t.ms=ms;t.start(m)
 params[44,1]=1.
 while t.active:t.capture(m.run(96))
 end=t.frames[-1][2]
 assert abs(t.signal).max()>0 and bool(end[73,2])==overload
 assert np.isfinite(end).all()
 if overload:assert end[6,12] in (1,2,4) and t.first_open() is not None
 else:assert end[6,12]==0 and end[67,7]==0
 path=root/(name+str(time_ns())+'.tmp')
 t.export(path)
 path.replace(root/(name+'.bin'))
 print('PASS',name,m.b.name,len(t.frames),'frames',abs(t.signal).max(),'Pa','open',end[67,15],'failure time',end[6,14],flush=True)

if __name__=='__main__':
 record('demo',120,False)
 record('overload',64,True)
