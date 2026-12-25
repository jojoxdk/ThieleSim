import sys
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
from PIL import Image
io=im.get_io()
def snap(name):
 for _ in range(2):pic=canvas.draw()
 Image.fromarray(np.asarray(pic)).save('../'+name+'.png')
def click(x,y):
 io.add_mouse_pos_event(x,y);canvas.draw()
 io.add_mouse_button_event(0,True);canvas.draw()
 io.add_mouse_button_event(0,False);canvas.draw();canvas.draw()
canvas.draw();load_preset(boxbench.HOME)
inspect_part(13);snap('web20panel')
if len(sys.argv)>2:
 x,y=map(int,sys.argv[1:3])
 click(x,y)
 assert running and np.isclose(params[1,1],.4) and np.isclose(params[0,1],.024)
 running=False
 click(x+134,y)
 assert aa[2,14]==144
 snap('web20cut')
 print('PASS')
canvas.close()
