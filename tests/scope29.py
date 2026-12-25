"""Click the receiver controls and check their effect on the active model."""
import sys
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
io=im.get_io()
def click(x,y):
 io.add_mouse_pos_event(x,y)
 canvas.draw()
 for down in (True,False):
  io.add_mouse_button_event(0,down);canvas.draw()
 canvas.draw()
load_preset(40)
page=3
canvas.draw()
click(1650,466)
assert np.isclose(powerRun.target,15.),powerRun.target
click(1650,433)
assert np.isclose(powerRun.target,active.b.xmax_watts)
running=False
page=1;damageTab=3
params[0,:2]=55,4
def vent_test():
 global aa
 click(1650,788)
 assert timeline=='Cooling'
 for _ in range(60):
  if not running:break
  aa=advance_motion(96)
 assert active.tick==4800 and not running and params[44,0]==1
 assert aa[7,11]>0 and not aa[73,2]
 canvas.draw()
 print('Cooling',active.b.pole_diameter,aa[7,11],aa[1,4])
canvas.draw()
vent_test()
click(1775,788)
assert coolingRef and coolingRef[0]==active.b
click(1730,697)
assert boxbench.opened and not boxbench.guided
canvas.draw()
click(27,988)
assert boxbench.b.pole_mm>0
boxbench.b=boxbench.replace(boxbench.b,pole_mm=5.5)
canvas.draw()
click(150,43)
assert not boxbench.opened and active.b.pole_mm==5.5
assert powerRun is None
assert np.allclose(params[0,:2],coolingRef[1])
vent_test()
assert abs(aa[7,8])>0 and aa[7,11]>coolingRef[2]
assert aa[1,4]<coolingRef[3]
print('PASS',active.b.pole_mm,aa[7,8:12])
canvas.close()
