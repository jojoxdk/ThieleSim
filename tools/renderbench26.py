"""Measure full 1080p workbench with meters and offscreen presentation."""
import os,sys
sys.path.insert(0,os.getcwd())
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
canvas.draw()
assert filmSize==(1920,1080)
autoBatch=False

heat_test();steps=6;inspect_part(22);autoBatch=False;running=True

for j in range(55):canvas.draw()
running=False
assert fumes.active
# Hold the exact same smoke time and force fresh raster, shadows and volume.
for k in range(2):
 hide=bool(k);inspect_part(22)
 for j in range(7):dirty=True;canvas.draw()
 elapsed=[];cpu=time.process_time()
 for j in range(65):
  dirty=True;t=time.perf_counter()
  canvas.draw()
  elapsed.append(time.perf_counter()-t)
 print('1080p, hide',hide,'ms',np.percentile(elapsed,[10,50,90])*1000,'CPU core equivalents',(time.process_time()-cpu)/sum(elapsed),flush=True)
canvas.close()
