"""Exercise panel impact in the workbench, including fresh fracture shading."""
import sys
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
from PIL import Image
def tick():
 frame=canvas.draw()
 assert frame is not None
 return frame
tick();tick()
boxbench.select(2);boxbench.b=boxbench.replace(boxbench.b,panel=1)
apply_design(persist=False);dock=4;shockSpeed=28;autoBatch=False
tick();tick()
strike_panel();steps=64
for j in range(7):
 frame=tick()
 if j in (0,2,6):Image.fromarray(np.asarray(frame)).save('../wood'+str(j)+'_26.png')
running=False
print('face, layer, leak, peak',aa[6,:4],flush=True)
assert aa[6,0]>0 and aa[6,1]>0
params[5,0]=-1;hide=True;dist=.075;dirty=True;yaw+=.55;pitch=.24
for j in range(6):tick()
Image.fromarray(np.asarray(tick())).save('../mdf26.png')
assert np.any(aa[6,:2])
raw=np.frombuffer(q.read_buffer(state),'f').reshape(-1,16)
count=np.count_nonzero(raw[:,15]==-4)
print('wood particles',count,'PASS')
assert count>0
canvas.close()
