"""Exercise resize, real pointer input and the designer in an offscreen window."""
import sys
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
from PIL import Image
running=False
for w,h in [(1920,1080),(1280,720),(1366,768),(2560,1440),(1024,768),(2560,1080)]:
 canvas.set_logical_size(w,h)
 canvas.draw();canvas.draw()
 def save(label):
  image=Image.fromarray(np.asarray(canvas.draw()))
  image.save('../'+label+str(w)+'x'+str(h)+'.png')
 save('bench')
 assert prevSize[0]>=1720 and prevSize[1]>=960
 def click(x,y):
  factor=ui_scale(w,h)
  gui._on_mouse_move(dict(x=x*factor,y=y*factor))
  canvas.draw()
  for down in (True,False):
   im.get_io().add_mouse_button_event(0,down);canvas.draw()
  canvas.draw()
 click(50,93);assert tool==0
 click(125,93);assert tool==1
 print(w,h,prevSize,flush=True)
 if w==1280:
  width,height=prevSize
  click(510,height-173);assert dock==1
  click(100,height-239);assert dock==7
  click(840,18);assert page==2
  click(width-40,345);assert page==4
  click(width-107,345);assert page==3
  click(width-240,345);assert page==1
  click(width-300,345);assert page==0
  before=params[0,1]
  gui._on_mouse_move(dict(x=(width-106)*ui_scale(w,h),y=(height-97)*ui_scale(w,h)))
  canvas.draw();im.get_io().add_mouse_button_event(0,True);canvas.draw()
  gui._on_mouse_move(dict(x=(width-106)*ui_scale(w,h),y=(height-111)*ui_scale(w,h)))
  canvas.draw();im.get_io().add_mouse_button_event(0,False);canvas.draw()
  assert params[0,1]>before
  click(726,18);assert boxbench.opened
  canvas.draw();save('designer')
  click(115,129);assert boxbench.index==39
  click(140,45);assert not boxbench.opened and active.b==boxbench.library[39]
  running=False
