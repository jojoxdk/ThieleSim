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
tick();tick()
for design in [0,1,2,39,boxbench.HOME]:
 key(im.Key.f4)
 boxbench.select(design);tick();tick()
 wait_for_preview()
 assert draft.model.b==boxbench.b and draft.model.tick>0
 if design==39:Image.fromarray(np.asarray(tick())).save('../draft15.png')
 click(150,52);assert active and active.b==boxbench.b
 a=active.mesh;tick();tick()
 tape.ms=12;page=2;tick();click(1620,741)
 for i in range(10):tick()
 assert tape.signal is not None and len(tape.frames)==6 and np.max(abs(tape.signal))>0,(tape.msg,tape.ms)
 first=tape.signal.copy();tape.mic[2]=.8;tape.mix()
 assert len(tape.signal)>len(first)
 wav=tape.save();assert wav.read_bytes()[44:]==tape.signal.astype('<f4').tobytes()
 print(design,'mic Pa',np.max(abs(first)),np.max(abs(tape.signal)),flush=True)
 tape.show(0);tape.show(5);repair_design()
 params[0,1]=0;params[43,:3]=.055,260,0
 v=active.run(384)
 pos=np.frombuffer(q.read_buffer(state),'f').reshape(n,16)
 movement=np.mean(pos[a.parts['rim'],2]-a.p[a.parts['rim'],2])
 print('detached',v[73,4],movement,flush=True)
 assert v[73,4]==a.b.bolts and movement>.003
 if design==39:
  aa=v;dirty=True;yaw=.91;tick();tick()
  Image.fromarray(np.asarray(tick())).save('../detach15.png')
  repair_design();params[43]=.055,260,0,1
  v=active.run(384)
  print("PR pull",v[73,4:6],flush=True)
  assert v[73,5]==a.b.pr.bolts and v[73,4]==0
 frame_design();heat_test();running=False;steps=32
 # Allow the same propagation time as the flame test for thicker pulp.
 for i in range(26):
  aa=active.run(80);dirty=True;tick()
  if i>=4 and aa[2,1]>0:break
 gas=np.frombuffer(q.read_buffer(stats,40960*16,fumes.size),'f').reshape(-1,4)
 result=np.frombuffer(q.read_buffer(state),'f').reshape(n,16)
 cone=result[a.parts['cone']]
 print('CONE ONLY',aa[2,:3],np.max(cone[:,10]),np.count_nonzero(cone[:,12]),flush=True)
 assert aa[2,1]>0 and np.any(cone[:,10]>0)
 print('heat',aa[1,4:8],aa[67,7],aa[73,7],aa[71,1],gas[:,0].max(),flush=True)
 assert aa[67,7]>0 and aa[73,7]>0 and np.isfinite(gas).all() and gas[:,0].max()>0
 if design==39:
  frame_design(True);tick();tick()
  Image.fromarray(np.asarray(tick())).save('../fire15.png')
 repair_design()
 # Separately pull on the middle of a turn and verify the resulting electrical break.
 params[44,0]=1;params[44,2]=0;params[9,0]=0;params[0,1]=2
 j=a.parts['winding'][550];params[15]=[*list(a.p[j]+[.06,0,0]),j];params[14,3]=9000
 v=active.run(96)
 print('moderate tension',v[73,6],flush=True)
 if v[73,6]==0:
  sample=position(j)
  q.write_buffer(state,j*64,(sample+4.*(a.p[j]-a.p[j-1])).astype('f'))
  v=active.run(2)
 print('breaks',v[73,6],v[67,15],v[0,1],flush=True)
 assert v[73,6]>0 and v[67,15]==1 and v[0,1]==0
 repair_design()
load_preset(boxbench.HOME);tick();tick()
print('PASS')
