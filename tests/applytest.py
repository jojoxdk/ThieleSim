"""Exercise real clicks, drive, damage, reapply, saved designs and original bench."""
import sys
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
from PIL import Image
io=im.get_io()
def tick():return canvas.draw()
def click(x,y):
 io.add_mouse_pos_event(x,y);tick();io.add_mouse_button_event(0,True);tick();io.add_mouse_button_event(0,False);tick();tick()
def key(k):
 io.add_key_event(k,True);tick();io.add_key_event(k,False);tick();tick()
def wait_apply():
 import time
 deadline=time.monotonic()+30
 while boxbench.opened and time.monotonic()<deadline:
  tick()
  assert not boxbench.buildError,boxbench.buildError
 assert not boxbench.opened and active.b==boxbench.b
tick();tick()
key(im.Key.f4)
click(155,164);assert boxbench.index==39,boxbench.index
click(142,43);wait_apply();assert active is not None,boxbench.message
for i in range(4):tick()
Image.fromarray(np.asarray(tick())).save('../active.png')
key(im.Key.space);assert running
for i in range(12):tick()
key(im.Key.space);assert not running
print(aa[0],aa[73],flush=True)
assert aa[0,2]!=0 and aa[0,7]!=0 and aa[73,2]==0
repair_design();params[9,1]=1;params[42,1]=.16;params[14,3]=MAX_GRIP
frame_design(True);tick();tick()
# The driver is framed inside the clear work area, not at the desktop midpoint.
cx,cy=grabber.project(active.mesh.p[active.mesh.parts['cap']].mean(0)[None,:],last,*canvas.get_logical_size())[0]
io.add_mouse_pos_event(cx,cy);tick();tick()
io.add_mouse_button_event(0,True);tick();tick()
assert held>=0,held
nodeid=held
p0=position(held)
io.add_mouse_pos_event(cx+230,cy+5)
for _ in range(14):tick()
print('node',nodeid,p0,position(nodeid),aa[73,2],flush=True)
assert np.linalg.norm(position(nodeid)-p0)>.0001 and aa[73,2]>0
io.add_mouse_button_event(0,False);tick()
repair_design();frame_design();section=9;dirty=True
tick();tick()
Image.fromarray(np.asarray(tick())).save('../activecut.png')
import tempfile
with tempfile.TemporaryDirectory(dir='.') as loc:
 boxbench.folder=pathlib.Path(loc)
 key(im.Key.f4);boxbench.select(1)
 boxbench.b=boxbench.replace(boxbench.b,V=2.8,length=96.,cone_mm=.32)
 boxbench.saveName='my edited slot';boxbench.store_design()
 boxbench.select(39);boxbench.recall(boxbench.folder/'my edited slot.json')
 assert boxbench.b.V==2.8 and boxbench.b.cone_mm==.32
 tick();key(im.Key.enter);wait_apply()
 assert active.b==boxbench.b and active.b.kind==2
 tick();tick();Image.fromarray(np.asarray(tick())).save('../slot14.png')
 assert np.isclose(active.mesh.sections[0]["cone"].mm,.32)
 assert np.isclose(params[1,0],2.8)
 v1=active.run(256).copy()
 assert abs(v1[0,5])>0
 boxbench.b=boxbench.replace(boxbench.b,length=73.)
 apply_design()
 v2=active.run(256).copy()
 assert abs(v1[0,5]-v2[0,5])>1.e-7
 prev=active;boxbench.b=boxbench.replace(boxbench.b,length=950.)
 apply_design();assert active is prev and 'Cannot' in boxbench.message
 dirty=True;tick();tick();assert sample>0
 load_preset(boxbench.HOME);tick();tick()
 assert active.b==boxbench.library[boxbench.HOME] and sample>0
 running=True;tick();assert aa[0,15]>0
print('PASS')
