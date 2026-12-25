"""Time pointer input through the completed offscreen workbench frame."""
import sys,time
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
ui_rects={}
def watch(name):
 draw=getattr(im,name)
 def capture(label,*args,**kwargs):
  result=draw(label,*args,**kwargs)
  if im.is_item_visible():
   x,y=im.get_item_rect_min();w,h=im.get_item_rect_size()
   ui_rects.setdefault(label.strip(),(x+min(39,w*.5),y+h*.5))
  return result
 setattr(im,name,capture)
for method in ('button','combo','begin_combo','checkbox','selectable'):watch(method)
events=im.get_io()
times=[]
def tick():
 ui_rects.clear()
 start=time.perf_counter();canvas.draw()
 return time.perf_counter()-start
def press(label):
 if label not in ui_rects:
  print('missing',label,list(ui_rects)[:35]);raise AssertionError(label)
 events.add_mouse_pos_event(*ui_rects[label]);tick()
 cost=0
 for down in (True,False):
  events.add_mouse_button_event(0,down);cost+=tick()
 cost+=tick()
 times.append((cost,label));print(label,round(cost,3),flush=True)
def close():
 for down in (True,False):
  events.add_key_event(im.Key.escape,down);tick()
 tick()
tick();tick()
assert tape.ms==5000
for shot in views.portraits:
 press('Views     V');tick()
 press(shot.title+'##lens')
 assert section==shot.key and not browser.open
 assert np.isclose(last[3,3],views.aperture(section)) and last[4,1]==8
press('Home')
for label in ('Views     V','Ortho   O','Ortho   O','Home','Driver','Flex','Home','Axial 1x','Full 3D'):
 press(label)
 if label=='Views     V':close()
for label in ('##performance','Follow','##floor'):
 press(label);close()
for label in ['Damage','Replay','Tests','Fields','Meters','Impact','Amplifier','Probe','Faults','Materials','Advanced','Takes','Receiver','Ball','Baseball','.50','Marble','Probe','Nodes','Orbit','Run','Pause','Step','Repair','Design   F4','Nautilus    /    four-way spiral','Devialet    /    Phantom I 108','Guitar combos    /    20 models','New speaker','##starter','##printExamples']:
 press(label)
 if label.startswith('##'):close()
for label in ['##import','Cone','Surround','Material','Radiator','Layout']:
 if label in ui_rects:press(label);close()
press('Library')
press('W3-1876S    /    twin ND90-PR')
wait_for_preview()
press('Apply to workbench     Enter')
assert not boxbench.opened and active.b==boxbench.library[boxbench.HOME]
def wait_for_ui(done):
 deadline=time.monotonic()+30
 while not done():
  assert tick()<2
  assert time.monotonic()<deadline
press('Replay')
for label,expected in [('Physical Microphone',True),('Virtual Microphone',False)]:
 press(label)
 wait_for_ui(lambda:micBuild is None)
 assert bool(active.mesh.kit)==expected,kitNotice
 if expected:
  tick();press('USB port');assert dist<.12
tick()
press('Meters')
press('New speaker');press('##printExamples')
press(next(b.alias for b in boxbench.library if b.print_id==1))
assert boxbench.b.print_id==1
press('Apply to workbench     Enter')
wait_for_ui(lambda:not boxbench.opened)
assert active.b.print_id==1
tick();press('Run');press('Pause')
print('worst',max(times))
canvas.close()
assert max(times)[0]<2


