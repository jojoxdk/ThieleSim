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
for i in range(4):tick()
key(im.Key.f4);boxbench.select(0);tick();tick()
click(150,54);assert active
frame_design(True);yaw=pitch=0
params[9,1]=1;params[14,3]=42000;steps=24
tick();tick()
io.add_mouse_pos_event(1110,540);tick();tick()
io.add_mouse_button_event(0,True);tick();tick()
target=held
assert target in active.mesh.parts['cone'],target
startDepth=depth
io.add_key_event(im.Key.mod_ctrl,True);io.add_key_event(im.Key.mod_shift,True);tick()
io.add_mouse_wheel_event(0,-8);tick();tick()
print('depth',depth-startDepth)
assert abs(depth-startDepth-.0008)<1e-6
io.add_mouse_button_event(0,False);io.add_key_event(im.Key.mod_shift,False);io.add_key_event(im.Key.mod_ctrl,False)
for _ in range(14):tick()
running=False
memory=bytes(q.read_buffer(state))
node=np.frombuffer(memory,'f').reshape(n,16)[target]
print('node',target,node[:8],'tears',aa[73,2])
assert node[7]>.1 and aa[73,2]==0
key(im.Key.f4);tick();key(im.Key.f4);tick()
assert bytes(q.read_buffer(state))==memory
io.add_mouse_pos_event(45,53);tick()
pivot=position(target).astype('d');dist=.065;yaw=.25;pitch=.04
for j in range(6):tick()
Image.fromarray(np.asarray(tick())).save('../crease15.png')
print('PASS')
