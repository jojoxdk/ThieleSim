import sys
sys.argv.append('--test')
exec(open('app.py',encoding='utf8').read().split("if test:\n import io")[0])
from PIL import Image
def screen_tick():
 frame=canvas.draw()
 assert np.isfinite(aa).all()
 return frame
def shot(name):
 Image.fromarray(np.asarray(screen_tick())).save('../'+name+'18.png')
screen_tick();screen_tick();shot('bench')
for dock in range(7):screen_tick();screen_tick()
for name,key,desc in cards:
 launch(key)
 screen_tick();screen_tick()
 assert active.tick>0 and np.isfinite(aa).all(),key
 if key=='Glass':shot('glass')
 print(key,active.tick,aa[0,1],aa[73,2],flush=True)
print('PASS')
