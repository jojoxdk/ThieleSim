"""Offscreen images of the library paper cone during real overdrive."""
import sys
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
from PIL import Image
canvas.draw();canvas.draw()
boxbench.select(40)
boxbench.b=boxbench.replace(boxbench.b,cone=1)
apply_design(persist=False)
running=False
frame_design(True);yaw=.35;pitch=.1
active.attach(55,24)
for tick in (0,14,22,30):
 if tick:aa=active.run(48*(tick-previous))
 previous=tick
 dirty=True;canvas.draw()
 img=Image.fromarray(np.asarray(canvas.draw()))
 img.save('../paper-%d.png'%tick)
 print(tick,aa[73,2],flush=True)
