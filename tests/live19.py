from workmodel import *
from designs import library,solve
for i in [40,39,0,1,2,38]:
 b=library[i];m=Model(b);m.live=True;m.attach(b.fs,2.83)
 t=time.perf_counter()
 for _ in range(30):v=m.run(1600)
 print(i,'ms',round(1000*(time.perf_counter()-t)),'PR',v[332,4:6],'peak',v[334,2:4]*1000,'pred',solve(b,b.fs,2.83)[2],v[0,:3],flush=True)
 assert np.isfinite(v).all() and v[0,15]==48000 and v[334,5]>0 and v[0,2]!=0
 assert bool(v[332,4])==bool(b.pr_count)
 assert bool(v[332,5])==(b.pr_count==2)
 m.live=False;m.reset();v=m.run(24)
 assert v[0,15]==24 and not v[73,2]
print('PASS')
