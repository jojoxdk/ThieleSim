"""Record a mouse drag and verify the exact solved node and flow on replay."""
import sys,tempfile
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
events=im.get_io()
def tick(count=1):
 for _ in range(count):canvas.draw()
def click(x,y):
 events.add_mouse_pos_event(x,y);tick()
 for down in (True,False):
  events.add_mouse_button_event(0,down);tick()
 tick()
def key(k):
 for down in (True,False):
  events.add_key_event(k,down);tick()
tick(2)
with tempfile.TemporaryDirectory() as folder:
 recorder.folder=pathlib.Path(folder)
 for here in (False,True):
  repair_design();frame_design(True);page=2
  params[9,1]=1;params[14,3]=MAX_GRIP
  tape.ms=5000 if here else 48
  tick(2);begin_recording(here);tick(2)
  assert tape.active and isinstance(tape.frames,recorder.DiskFrames)==here
  click(45,90);assert tool==0
  click(125,90);assert tool==1
  point=active.mesh.p[active.mesh.parts['cap']].mean(0)
  x,y=grabber.project(point[None,:],last,*canvas.get_logical_size())[0]
  events.add_mouse_pos_event(x,y);tick(2)
  events.add_mouse_button_event(0,True);tick()
  assert held>=0
  node=held;start=position(node)
  events.add_mouse_pos_event(x+210,y+8);tick(6)
  moved=position(node);index=len(tape.frames)-1
  assert np.linalg.norm(moved-start)>.0001 and tape.active
  events.add_mouse_button_event(0,False);tick()
  assert held<0 and params[15,3]<0
  if here:key(im.Key.space)
  else:tick(4)
  assert not tape.active and len(tape.frames)*96==active.tick
  assert np.isfinite(tape.signal).all() and max(abs(tape.signal))>0
  tape.show(index)
  assert np.array_equal(position(node),moved)
  print('PASS',here,len(tape.frames),node,'movement mm',np.linalg.norm(moved-start)*1000,'peak Pa',max(abs(tape.signal)))
  tape.frames=[];tape.flow=[]
canvas.close()
