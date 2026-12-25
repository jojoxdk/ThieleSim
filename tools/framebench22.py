"""Measure full 1080p workbench with meters and offscreen presentation."""
import os,sys
sys.path.insert(0,os.getcwd())
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
canvas.draw()
assert filmSize==(1920,1080)
autoBatch=False
for idx in [40,39]:
 boxbench.select(idx);apply_design(persist=False)
 steps=48;running=True
 for glassCone,glassRoll in [(False,False),(True,True)]:
  for _ in range(5):canvas.draw()
  t=active.tick
  times=[]
  for _ in range(32):
   begin=time.perf_counter();image=canvas.draw();times.append(time.perf_counter()-begin)
  assert active.tick-t==32*steps and np.isfinite(aa).all()
  print(idx,'glass',glassCone,'48 tick frame ms',np.round(np.percentile(times,[10,50,90])*1000,2),'tick/s',round((active.tick-t)/sum(times)),'cuts',aa[73,2],flush=True)
 running=False
canvas.close()
