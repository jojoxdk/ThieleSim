"""Measure full 1080p workbench with meters and offscreen presentation."""
import os,sys
sys.path.insert(0,os.getcwd())
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
canvas.draw()
assert filmSize==(1920,1080)
autoBatch=False

heat_test();steps=6;inspect_part(22);autoBatch=False;running=True
times=[]
for j in range(95):
 t0=time.perf_counter();img=canvas.draw();times.append(time.perf_counter()-t0)
 if j%15==0:print(j,aa[71,:3],aa[2,7],fumes.active,flush=True)
 if j in (30,60,90):
  from PIL import Image
  Image.fromarray(np.asarray(img)).save('../'+os.path.basename(os.getcwd())+str(j)+'.png')
print('ms',np.percentile(times[20:],[10,50,90])*1000)
canvas.close()
