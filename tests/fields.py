"""Drive the workbench, check the signed overlays and sample the actual gas grid."""
import sys
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
from PIL import Image

def capture(kind):
 global fieldMode,dirty,sample
 fieldMode=kind
 dirty=True
 sample=0
 for _ in range(3):result=np.asarray(canvas.draw()).copy()
 return result

canvas.draw();canvas.draw()
running=False;page=4
for index in [0,1,41,109,112,113]:
 load_preset(index)
 assert active.b==boxbench.library[index]
 a=active.mesh
 params[0,:2]=active.b.audition
 for k in range(5):aa=active.run(96)
 assert abs(aa[0,2])>0
 if active.b.area:assert abs(aa[0,5])>0
 if active.b.multiway:
  assert np.all(abs(aa[335,:12:4])>0)
 if active.b.family=='horn' or active.b.special:
  cells=np.frombuffer(q.read_buffer(stats,1500*16,16*(24 if active.b.family=='horn' else 64)),'f').reshape(-1,4)
  assert np.isfinite(cells).all() and np.any(cells[:,1])
 before=capture(0)
 for kind in (1,2,3):
  if kind==2 and not (active.b.area or active.b.family=='horn'):continue
  image=capture(kind)
  delta=abs(image[240:820,360:1500,:3].astype(float)-before[240:820,360:1500,:3])
  print(index,kind,'changed pixels',np.sum(delta.max(2)>16),flush=True)
  assert np.sum(delta.max(2)>16)>10
  if index in (0,41,112):Image.fromarray(image).save('../field%d-%d.png'%(index,kind))
 if index==0:
  heat_test();running=False
  for j in range(16):
   aa=active.run(80);dirty=True;canvas.draw()
  cells=np.frombuffer(q.read_buffer(fumes.air),'f').reshape(-1,8)
  assert np.isfinite(cells).all() and np.max(cells[:,4])>0 and np.max(cells[:,5])>0
  for kind in (4,5,6):assert np.any(capture(kind)!=before)
print('PASS')
