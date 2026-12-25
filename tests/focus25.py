"""Check optical visibility for actual crimp impacts, including occlusion."""
import sys
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
from PIL import Image
canvas.draw()
load_preset(40);canvas.draw()
for spoke in range(6):
 repair_design()
 rig.spoke=spoke
 impact_spoke()
 running=False
 for j in range(12):
  aa=active.run(4)
  dirty=True;pix=canvas.draw()
  f=np.frombuffer(q.read_buffer(frame,0,1920*1080*32),'f').reshape(-1,8)
  visible=np.flatnonzero((f[:,3]==111)&(f[:,0]>1))
  sparks=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)
  sparks=sparks[sparks[:,15]==-3,:3]
  print(spoke,active.tick,rig.tracker.bursts,len(sparks),len(visible),grabber.project(sparks,last,1920,1080).mean(0) if len(sparks) else '',flush=True)
  if j in (1,3,5,9):Image.fromarray(np.asarray(pix)).save('../burst%d_%d.png'%(spoke,j))
canvas.close()