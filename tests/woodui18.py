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
boxbench.select(2);boxbench.b=boxbench.replace(boxbench.b,panel=0)
apply_design();dock=4;shockSpeed=15;autoBatch=False
tick();tick()
strike_panel();steps=64
for j in range(7):
 frame=tick()
 if j in (0,2,6):Image.fromarray(np.asarray(frame)).save('../wood'+str(j)+'_18.png')
running=False
print('face, layer, leak, peak',aa[6,:4],flush=True)
assert aa[6,0]>0 and aa[6,1]>0
hide=True;dist=.171;dirty=True
for j in range(6):tick()
Image.fromarray(np.asarray(tick())).save('../wooddetail18.png')
assert np.any(aa[6,:2])
print('PASS')
