"""Measure full 1080p workbench with meters and offscreen presentation."""
import os,sys
sys.path.insert(0,os.getcwd())
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
canvas.draw()
assert filmSize==(1920,1080)
autoBatch=False


load_preset(41);canvas.draw();hide=True;running=False;section=8;rig.lock='Box'
pivot=np.array([0.,.202,-.158]);yaw=.84;pitch=.21;dist=.79
a=active.mesh;ids=np.array(a.groups['Scroll']);print('nodes',a.count,'faces',len(a.faces),flush=True)
from PIL import Image
for j in range(2):
 if j:
  params[0,:2]=55,15
  for _ in range(6):aa=active.run(80)
  x=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)[ids,:3]
  dr=x-a.p[ids]
  print('mm max',np.max(np.linalg.norm(dr-dr.mean(0),axis=1))*1000,'cuts',aa[73,2],flush=True)
 dirty=True
 for _ in range(4):pic=canvas.draw()
 Image.fromarray(np.asarray(pic)).save('../shoulder'+os.path.basename(os.getcwd())+str(j)+'.png')
canvas.close()
