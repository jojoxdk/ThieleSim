import sys
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])

canvas.draw();canvas.draw()
def click(x,y):
 io=im.get_io()
 io.add_mouse_pos_event(x,y);canvas.draw()
 for down in (True,False):
  io.add_mouse_button_event(0,down);canvas.draw()
 return canvas.draw()
assert performance==active.profile==0
for i,stride in enumerate((1,2,4,6,8)):
 click(233,22);click(165,70+27*i)
 assert performance==active.profile==i
 before=active.tick
 aa=active.run(17)
 assert active.lastPass[2]==stride and active.tick==before+17
 assert np.isfinite(aa[0]).all()
assert studio.simple
repair_design()
tape.ms=8
begin_recording(False)
canvas.draw()
assert active.lastPass[2]==1 and tape.active
while tape.active:canvas.draw()
assert tape.signal is not None
active.run(17)
assert active.lastPass[2]==8
repair_design()
params[0,1]=0;params[14,3]=MAX_GRIP
a=active.mesh
i=a.parts['cone'][3*48+24];params[15,3]=i
for j in range(6):
 params[15,:3]=a.p[i]+np.array([-.002,0,.008])*(j+1)
 aa=active.run(24)
params[15,3]=-1
assert aa[73,2]>0
repair_design()
click(233,22);click(165,70)
assert performance==0 and not studio.simple
canvas.close()
print('Five contact schedules, precision bake, Minimum tear and reset passed')
