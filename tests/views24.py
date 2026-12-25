import sys,time
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
from PIL import Image
canvas.draw()
io=im.get_io()
def click(x,y):
 io.add_mouse_pos_event(x,y);canvas.draw()
 for down in [True,False]:
  io.add_mouse_button_event(0,down);canvas.draw()
 canvas.draw()
boxbench.opened=True;canvas.draw();canvas.draw()
click(153,231)
assert boxbench.b.special,boxbench.b
Image.fromarray(np.asarray(canvas.draw())).save('../naut24editor.png')
click(142,43)
deadline=time.monotonic()+30
while boxbench.opened and time.monotonic()<deadline:
 canvas.draw()
 assert not boxbench.buildError,boxbench.buildError
assert not boxbench.opened and active.b.special, boxbench.message
for j in range(3):image=Image.fromarray(np.asarray(canvas.draw()))
image.save('../naut24desk.png')
inspect_part(9)
Image.fromarray(np.asarray(canvas.draw())).save('../naut24section.png')
inspect_part(8)
focus_head(2)
Image.fromarray(np.asarray(canvas.draw())).save('../naut24tweeter.png')
inspect_part(8)
hide=True
for title,yaw,pitch in [('angle',-.88,.11),('front',.0,.0),('profile',1.57,0.)]:
 pivot=np.array([0.,-.123,-.419]);dist=2.60;dirty=True
 image=Image.fromarray(np.asarray(canvas.draw()))
 image.save('../naut24'+title+'.png')
canvas.close()