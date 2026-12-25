"""Apply a design through the workbench and start the measured power hold."""
import sys
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
from PIL import Image

io=im.get_io()
def click(x,y):
 io.add_mouse_pos_event(x,y);canvas.draw()
 for down in (True,False):
  io.add_mouse_button_event(0,down);canvas.draw()
 canvas.draw()

canvas.draw();canvas.draw()
for ix in (43,112,113):
 io.add_key_event(im.Key.f4,True);canvas.draw()
 io.add_key_event(im.Key.f4,False);canvas.draw()
 boxbench.select(ix);canvas.draw();canvas.draw()
 wait_for_preview()
 assert draft.model.b==boxbench.b and draft.model.tick>0
 click(150,52)
 assert not boxbench.opened and active.b==boxbench.library[ix]
 width=prevSize[0]
 click(width-107,48+mic_top()+19)
 assert page==3
 click(width-148,48+mic_top()+86)
 assert selectedCase=="Power" and powerRun and running
 assert not active.live and active.tick==powerRun.time
 while running:aa=advance_motion(128)
 print(ix,powerRun.cycle,powerRun.measured,powerRun.target,aa[73,2],flush=True)
 assert powerRun.done and powerRun.passed and active.tick==powerRun.time
 assert not aa[73,2] and not aa[67,15] and aa[334,5]>0.
 if active.b.multiway:assert aa[335,0]!=0
 io.add_mouse_pos_event(12,12);canvas.draw()
 Image.fromarray(np.asarray(canvas.draw())).save('../power%d.png'%ix)
 repair_design()
 assert active.tick==0 and powerRun is None
print('PASS')
