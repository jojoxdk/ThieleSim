"""Click and hover tests in the running offscreen workbench."""
import sys
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
io=im.get_io()
def tick(n=1):
 for _ in range(n):pix=canvas.draw()
 return np.asarray(pix).copy()
def click(x,y):
 io.add_mouse_pos_event(x,y);tick()
 for down in (True,False):
  io.add_mouse_button_event(0,down);tick()
 tick(2)
def key(k):
 for down in (True,False):
  io.add_key_event(k,down);tick()
tick(3)
load_preset(40)
running=False
tick(4)
assert browser.rear and browser.rearStyle==0 and insideLight>0
step=active.tick
def rear():
 return tick(2)[680:860,1210:1540,:3].astype(float)
bright=rear()
click(1497,648)
assert browser.rearStyle==2 and lightStyle==0
assert abs(rear()-bright).mean()>4
click(1536,649)
assert not browser.rear
click(1180,69)
assert browser.rear
click(1424,68)
assert lightStyle==-1 and browser.rearStyle==2
click(1516,68)
assert lightStyle==2
click(155,394)
assert studio.simple
click(155,394)
assert not studio.simple
for j in range(6):click(1312+73*j,20)
assert params[10,3]==63
assert active.tick==step
click(1680,345)
assert page==1
click(1745,405)
assert damageTab==1
click(1860,405)
assert damageTab==2
click(1620,405)
assert damageTab==0
click(1300,65)
assert browser.open
click(380,340)
assert not browser.open and section==20
checkStats=np.zeros_like(aa)
for entry,label in [(None,'HEALTHY'),((73,6),'DAMAGED'),((1,8),'SHORTED'),((67,15),'OPEN')]:
 if entry:checkStats[entry]=1
 assert rack.condition(checkStats)[0]==label
print('PASS')
canvas.close()
