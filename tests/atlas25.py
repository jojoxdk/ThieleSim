"""Click and hover tests in the running offscreen workbench."""
import sys
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
from PIL import Image
io=im.get_io()
def tick(n=1,name=None):
 for _ in range(n):pix=canvas.draw()
 if name:Image.fromarray(np.asarray(pix)).save('../'+name+'.png')
def click(x,y):
 io.add_mouse_pos_event(x,y);tick()
 for down in (True,False):
  io.add_mouse_button_event(0,down);tick()
 tick(2)
def key(k):
 for down in (True,False):
  io.add_key_event(k,down);tick()
tick(3)
load_preset(40);tick(2)
io.add_mouse_pos_event(682,68)
tick(3,'linehint25')
io.add_mouse_pos_event(1100,950);tick(2)
key(im.Key.v);tick(3,'atlas25')
assert browser.open
click(360,335)
assert section==20 and not browser.open
print('chosen',section,flush=True)
tick(2,'choice25')
rig.squeeze=375.
inspect_part(18);tick(3,'press25')
click(590,197)
print('press',active.tick,rig.tracker.bursts,flush=True)
assert running
for j in range(28):
 tick()
 if rig.tracker.bursts:break
assert rig.tracker.bursts>0
io.add_mouse_pos_event(1170,782)
# A burst spans several frames. Check peak coverage across its lifetime.
peak=0
for n in range(12):
 tick(1,'burst25' if n==0 else None)
 film=np.frombuffer(q.read_buffer(frame,0,1920*1080*32),'f').reshape(-1,8)
 peak=max(peak,np.count_nonzero(film[:,3]==111))
print('peak direct spark pixels',peak,flush=True)
assert peak>50
print('impacts',active.tick,rig.tracker.bursts,flush=True)
repair_design()
inspect_part(29);tick(3)
rig.limit=.05;io.add_mouse_pos_event(660,515);tick(2);key(im.Key.p);io.add_mouse_pos_event(220,450)
assert rig.measure is not None
params[13,1]=1300;steps=12;running=True;autoBatch=False
tick(25,'monitor25')
assert len(rig.series)>20 and max(mm for _,mm in rig.series)>.001
io.add_mouse_pos_event(660,515);tick(2);key(im.Key.p);assert rig.measure is None
canvas.close()
print('PASS')